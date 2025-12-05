from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.models import Task, TaskExecution
from app.core.fetcher import FileFetcher
from app.core.comparator import ExcelComparator
from app.core.adapter import DataAdapter
import json
import os
import pandas as pd
import logging

logger = logging.getLogger(__name__)

def background_compare_task(execution_id: str, task_id: str):
    """
    这是一个后台任务函数，它不会阻塞 API 接口的返回。
    """
    # ⚠️ 注意：后台任务需要自己创建新的 DB 会话
    db: Session = SessionLocal()
    
    try:
        # 1. 更新状态为 RUNNING
        execution = db.query(TaskExecution).filter(TaskExecution.execution_id == execution_id).first()
        if execution:
            execution.status = "RUNNING"
            db.commit()

        # 2. 获取任务配置
        task_config = db.query(Task).filter(Task.task_id == task_id).first()
        if not task_config:
            raise ValueError(f"任务配置 {task_id} 找不到")

        # === 核心业务逻辑 (复用 Day 2 的代码) ===
        fetcher = FileFetcher()
        comparator = ExcelComparator()
        temp_file = None
        
        # 下载 Excel
        temp_file = fetcher.fetch_from_url(task_config.excel_url)
        df_excel = pd.read_excel(temp_file)
        
        # 获取 API 数据
        api_json = fetcher.fetch_json(task_config.api_url)
        mapping = json.loads(task_config.mapping_rule)
        df_api = DataAdapter.json_to_dataframe(api_json, mapping)
        
        # 比对
        report = comparator.compare_mixed(df_excel, df_api)
        report["task_id"] = task_id
        report["mode"] = "Scene 2: Async Background Task"
        report["environment_mapping"] = {
            "base": "Online Excel",
            "test": "Mock API Data"
        }
        # === 逻辑结束 ===

        # 3. 更新状态为 COMPLETED 并保存结果
        # 重新获取对象以防 session 过期
        execution = db.query(TaskExecution).filter(TaskExecution.execution_id == execution_id).first()
        execution.status = "COMPLETED"
        execution.result = json.dumps(report) # 把字典转成字符串存库
        db.commit()
        logger.info(f"后台任务 {execution_id} 执行成功")

    except Exception as e:
        logger.error(f"后台任务 {execution_id} 失败: {e}")
        execution = db.query(TaskExecution).filter(TaskExecution.execution_id == execution_id).first()
        if execution:
            execution.status = "FAILED"
            execution.error_msg = str(e)
            db.commit()
    finally:
        # 清理资源
        db.close()
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except:
                pass