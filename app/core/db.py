import json
from app.core.database import engine, SessionLocal, Base
from app.core.models import Task

def init_db():
    """初始化数据库表结构和测试数据"""
    
    # 1. 自动建表 (相当于执行 CREATE TABLE)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()

    # 2. 检查是否已有数据 (防止重复插入)
    existing_task = db.query(Task).filter(Task.task_id == "task_1001").first()
    if existing_task:
        print("ℹ️  测试数据已存在，跳过插入。")
        db.close()
        return

    # 3. 准备测试数据
    # 这里的映射规则非常有含金量：它定义了如何把复杂的 JSON 拍平成表格
    mapping_rule = {
        "ID": "id",
        "Name": "user.full_name",  # 对应 JSON 里的 user: { full_name: "..." }
        "Score": "exam_score"
    }

    new_task = Task(
        task_id="task_1001",
        # 你的 Mock 文件服务器地址 (昨天的 9000 端口)
        excel_url="http://127.0.0.1:9000/test_prod.xlsx",
        # 马上要写的 Mock UI 接口地址
        api_url="http://127.0.0.1:8000/mock/ui_data",
        mapping_rule=json.dumps(mapping_rule)
    )

    db.add(new_task)
    db.commit()
    print("✅ 数据库表结构创建成功！")
    print("✅ 测试任务 task_1001 已插入！")
    db.close()

if __name__ == "__main__":
    init_db()