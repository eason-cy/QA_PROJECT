from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from app.core.database import Base
import enum

class TaskStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"

class Task(Base):
    __tablename__ = "tasks"

    # 任务ID (主键)
    task_id = Column(String(50), primary_key=True, index=True)
    
    # Excel 下载地址
    excel_url = Column(String(500), nullable=False)
    
    # UI 接口地址
    api_url = Column(String(500), nullable=False)
    
    # 字段映射规则 (存 JSON 字符串)
    mapping_rule = Column(Text, nullable=False)

class TaskExecution(Base):
    __tablename__ = "task_executions"
    
    # 执行ID (主键，UUID格式)
    execution_id = Column(String(36), primary_key=True, index=True)
    
    # 关联任务配置ID
    task_config_id = Column(String(50), ForeignKey("tasks.task_id"), nullable=False, index=True)
    
    # 任务状态
    status = Column(Enum(TaskStatus), nullable=False, default=TaskStatus.PENDING, index=True)
    
    # 存储比对结果的JSON格式数据
    result_json = Column(Text, nullable=True)
    
    # 任务创建时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)