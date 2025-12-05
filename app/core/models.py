from sqlalchemy import Column, String, Text, DateTime, Integer
from sqlalchemy.sql import func
from app.core.database import Base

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
# === 新增：任务执行记录表 ===
class TaskExecution(Base):
    __tablename__ = "task_executions"

    # 执行记录 ID (UUID)
    execution_id = Column(String(50), primary_key=True, index=True)
    # 关联的任务 ID
    task_id = Column(String(50), index=True)
    # 状态: PENDING(等待), RUNNING(进行中), COMPLETED(完成), FAILED(失败)
    status = Column(String(20), default="PENDING")
    # 存储最终的比对报告 (JSON 字符串)
    result = Column(Text, nullable=True)
    # 错误信息 (如果有)
    error_msg = Column(Text, nullable=True)
    # 创建时间
    created_at = Column(DateTime(timezone=True), server_default=func.now())