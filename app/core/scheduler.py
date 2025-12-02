from concurrent.futures import ThreadPoolExecutor, Future
import uuid
import logging
import time
from typing import Dict, Any, Optional, List
from app.core.models import TaskExecution, TaskStatus
from app.core.database import SessionLocal
from app.core.fetcher import FileFetcher
from app.core.comparator import ExcelComparator
from app.core.adapter import DataAdapter
import json
import pandas as pd
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TaskManager:
    def __init__(self, max_workers: int = 5):
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.task_queue: List[Dict[str, Any]] = []
        
    def _update_task_status(self, execution_id: str, status: TaskStatus, **kwargs):
        """更新任务状态到数据库"""
        db = SessionLocal()
        try:
            task_execution = db.query(TaskExecution).filter(
                TaskExecution.execution_id == execution_id
            ).first()
            if task_execution:
                task_execution.status = status
                if "result_json" in kwargs:
                    task_execution.result_json = kwargs["result_json"]
                db.commit()
        except Exception as e:
            logger.error(f"更新任务状态失败: {e}")
            db.rollback()
        finally:
            db.close()
    
    def _task_executor(self, execution_id: str, task_config: Dict[str, Any]):
        """任务执行器，负责执行具体的任务逻辑"""
        fetcher = FileFetcher()
        comparator = ExcelComparator()
        
        try:
            # 更新任务状态为RUNNING
            self._update_task_status(execution_id, TaskStatus.RUNNING)
            
            # 下载Excel文件
            temp_file = fetcher.fetch_from_url(task_config["excel_url"])
            df_excel = pd.read_excel(temp_file)
            
            # 请求API数据
            api_json = fetcher.fetch_json(task_config["api_url"])
            
            # 将JSON转换为DataFrame
            mapping = json.loads(task_config["mapping_rule"])
            df_api = DataAdapter.json_to_dataframe(api_json, mapping)
            
            # 比较两个DataFrame
            report = comparator.compare_mixed(df_excel, df_api)
            
            report["task_id"] = task_config["task_id"]
            report["mode"] = "Scene 2: Excel vs API Data"
            report["environment_mapping"] = {
                "base": "Excel File (线上Excel)",
                "test": "API Data (UI接口)"
            }
            
            # 更新任务状态为SUCCESS
            self._update_task_status(
                execution_id, 
                TaskStatus.SUCCESS, 
                result_json=json.dumps(report)
            )
            
        except Exception as e:
            logger.error(f"任务执行失败: {e}")
            # 更新任务状态为FAILED
            self._update_task_status(execution_id, TaskStatus.FAILED)
        finally:
            if 'temp_file' in locals() and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except:
                    pass
    
    def submit_task(self, task_config: Dict[str, Any]) -> str:
        """提交任务到线程池
        
        Args:
            task_config: 任务配置字典
            
        Returns:
            str: 生成的execution_id
        """
        # 生成唯一的execution_id
        execution_id = str(uuid.uuid4())
        
        # 提交任务到线程池
        future = self.executor.submit(
            self._task_executor, 
            execution_id, 
            task_config
        )
        
        # 保存任务信息
        self.tasks[execution_id] = {
            "future": future,
            "status": TaskStatus.PENDING,
            "submitted_at": time.time()
        }
        
        return execution_id
    
    def get_task_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态
        
        Args:
            execution_id: 任务执行ID
            
        Returns:
            Optional[Dict[str, Any]]: 任务状态信息
        """
        # 从数据库获取最新状态，不依赖内存中的tasks字典
        db = SessionLocal()
        try:
            task_execution = db.query(TaskExecution).filter(
                TaskExecution.execution_id == execution_id
            ).first()
            if not task_execution:
                return None
            
            status_info = {
                "status": task_execution.status.value
            }
            
            if task_execution.status == TaskStatus.RUNNING:
                status_info["progress"] = "50%"  # 简化实现，实际可以根据任务进度动态计算
            elif task_execution.status == TaskStatus.SUCCESS:
                if task_execution.result_json:
                    status_info["result"] = json.loads(task_execution.result_json)
            elif task_execution.status == TaskStatus.FAILED:
                status_info["error_msg"] = "任务执行失败"
            
            return status_info
        finally:
            db.close()
    
    def shutdown(self):
        """关闭线程池"""
        self.executor.shutdown()

# 创建全局任务管理器实例
task_manager = TaskManager(max_workers=5)