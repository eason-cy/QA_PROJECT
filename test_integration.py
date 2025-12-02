import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import Base, engine, get_db
from app.core.models import Task, TaskExecution, TaskStatus
from sqlalchemy.orm import sessionmaker
from sqlalchemy import inspect
import json
import uuid

# 创建测试数据库
Base.metadata.create_all(bind=engine)

# 创建测试会话
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 测试客户端
client = TestClient(app)

# 覆盖依赖注入的数据库会话
@pytest.fixture
def db():
    """创建一个测试数据库会话"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture(autouse=True)
def setup_test_data(db):
    """设置测试数据"""
    # 清空现有数据
    db.query(TaskExecution).delete()
    db.query(Task).delete()
    db.commit()
    
    # 创建测试任务
    test_task = Task(
        task_id="test_task_001",
        excel_url="https://example.com/test.xlsx",
        api_url="https://example.com/api/test",
        mapping_rule=json.dumps({"id": "ID", "name": "Name", "score": "Score"})
    )
    db.add(test_task)
    db.commit()
    
    yield
    
    # 清理测试数据
    db.query(TaskExecution).delete()
    db.query(Task).delete()
    db.commit()

def test_task_execution_table_exists():
    """测试TaskExecution表是否正确创建"""
    # 检查表是否存在
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "task_executions" in tables
    
    # 检查字段是否存在
    columns = [col["name"] for col in inspector.get_columns("task_executions")]
    assert "execution_id" in columns
    assert "task_config_id" in columns
    assert "status" in columns
    assert "result_json" in columns
    assert "created_at" in columns

def test_submit_task_async():
    """测试异步提交任务接口"""
    # 提交任务请求
    response = client.post(
        "/api/v1/compare/task",
        json={"task_id": "test_task_001"}
    )
    
    # 验证响应
    assert response.status_code == 200
    response_data = response.json()
    assert response_data["status"] == "received"
    assert "execution_id" in response_data
    
    # 验证TaskExecution记录已创建
    execution_id = response_data["execution_id"]
    db = TestingSessionLocal()
    task_execution = db.query(TaskExecution).filter(
        TaskExecution.execution_id == execution_id
    ).first()
    assert task_execution is not None
    assert task_execution.status == TaskStatus.PENDING
    assert task_execution.task_config_id == "test_task_001"
    db.close()

def test_get_task_status():
    """测试获取任务状态接口"""
    # 首先提交任务
    submit_response = client.post(
        "/api/v1/compare/task",
        json={"task_id": "test_task_001"}
    )
    assert submit_response.status_code == 200
    execution_id = submit_response.json()["execution_id"]
    
    # 查询任务状态
    status_response = client.get(f"/api/v1/task/{execution_id}/status")
    assert status_response.status_code == 200
    
    # 验证状态信息
    status_data = status_response.json()
    assert "status" in status_data
    
    # 测试不存在的execution_id
    invalid_response = client.get("/api/v1/task/invalid_execution_id/status")
    assert invalid_response.status_code == 404

def test_task_execution_lifecycle(db):
    """测试任务执行生命周期"""
    # 创建一个测试任务执行记录
    execution_id = str(uuid.uuid4())
    task_execution = TaskExecution(
        execution_id=execution_id,
        task_config_id="test_task_001",
        status=TaskStatus.PENDING
    )
    db.add(task_execution)
    db.commit()
    
    # 验证初始状态
    assert task_execution.status == TaskStatus.PENDING
    
    # 更新为RUNNING状态
    task_execution.status = TaskStatus.RUNNING
    db.commit()
    assert task_execution.status == TaskStatus.RUNNING
    
    # 更新为SUCCESS状态并添加结果
    result_data = {"is_match": True, "details": []}
    task_execution.status = TaskStatus.SUCCESS
    task_execution.result_json = json.dumps(result_data)
    db.commit()
    assert task_execution.status == TaskStatus.SUCCESS
    assert json.loads(task_execution.result_json) == result_data
    
    # 验证从数据库读取的结果
    db.refresh(task_execution)
    assert task_execution.status == TaskStatus.SUCCESS
    assert json.loads(task_execution.result_json) == result_data

if __name__ == "__main__":
    pytest.main([__file__, "-v"])