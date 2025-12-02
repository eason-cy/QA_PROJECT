from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError, DatabaseError
from app.schemas.request import CompareRequest, TaskRequest
from app.core.fetcher import FileFetcher
from app.core.comparator import ExcelComparator
from app.core.database import get_db
from app.core.models import Task, TaskExecution, TaskStatus
from app.core.adapter import DataAdapter
from app.core.scheduler import task_manager
import logging
import shutil
import os
import json
import pandas as pd
import uuid
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter()

# ==========================================
# 场景 1: 手动输入 URL 进行比对 (Day 1 完成)
# ==========================================
@router.post("/compare/urls")
async def compare_online_vs_test(request: CompareRequest):
    """
    场景1实现：接收线上和测试环境的URL，下载并比对
    """
    fetcher = FileFetcher()
    comparator = ExcelComparator()
    
    files_to_clean = [] 

    try:
        online_file_path = fetcher.fetch_from_url(str(request.online_url))
        files_to_clean.append(online_file_path)
        
        test_file_path = fetcher.fetch_from_url(str(request.test_url))
        files_to_clean.append(test_file_path)

        # 调用 Comparator 的文件比对方法
        report = comparator.compare_files(
            file_path_a=online_file_path, 
            file_path_b=test_file_path
        )
        
        report["task_id"] = request.task_id
        report["environment_mapping"] = {
            "base": "Online (线上环境)",
            "test": "Test (测试环境)"
        }

        return report

    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"服务内部错误: {str(e)}")
    finally:
        for f in files_to_clean:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except:
                    pass

# ==========================================
# 场景 2: 根据 TaskID 自动查库比对 (异步实现)
# ==========================================
@router.post("/compare/task")
def compare_by_task_id(request: TaskRequest, db: Session = Depends(get_db)):
    """
    场景2实现：根据 TaskID 自动查库，拉取 Excel 和 API 数据进行比对
    异步实现：接收请求后立即返回execution_id，任务后台执行
    """
    try:
        # 1. 查库获取任务配置
        task_config = db.query(Task).filter(Task.task_id == request.task_id).first()
        if not task_config:
            raise HTTPException(status_code=404, detail=f"任务 {request.task_id} 不存在")
            
    except OperationalError:
        # 对应文档：数据库连接失败
        logger.error("数据库连接失败")
        raise HTTPException(status_code=503, detail="数据库连接失败或文件被锁定")
    except DatabaseError as e:
        # 对应文档：数据库查询异常
        logger.error(f"数据库内部错误: {e}")
        raise HTTPException(status_code=500, detail="数据库查询发生未知错误")

    try:
        # 2. 生成唯一的execution_id
        execution_id = str(uuid.uuid4())
        
        # 3. 将任务参数封装
        task_params = {
            "task_id": task_config.task_id,
            "excel_url": task_config.excel_url,
            "api_url": task_config.api_url,
            "mapping_rule": task_config.mapping_rule
        }
        
        # 4. 创建TaskExecution记录，初始状态为PENDING
        task_execution = TaskExecution(
            execution_id=execution_id,
            task_config_id=task_config.task_id,
            status=TaskStatus.PENDING
        )
        db.add(task_execution)
        db.commit()
        
        # 5. 提交任务到线程池
        task_manager.submit_task(task_params)
        
        # 6. 立即返回响应
        return {
            "status": "received",
            "execution_id": execution_id
        }
        
    except Exception as e:
        logger.exception("提交任务失败")
        raise HTTPException(status_code=500, detail=f"服务内部错误: {str(e)}")

# ==========================================
# 场景 3: 查询任务执行状态
# ==========================================
@router.get("/task/{execution_id}/status")
def get_task_status(execution_id: str):
    """
    查询任务执行状态
    
    响应格式：
    - 运行中：{"status": "RUNNING", "progress": "xx%"}
    - 成功：{"status": "SUCCESS", "result": {...}}
    - 失败：{"status": "FAILED", "error_msg": "..."}
    """
    # 调用任务管理器获取任务状态
    status_info = task_manager.get_task_status(execution_id)
    
    if not status_info:
        raise HTTPException(status_code=404, detail=f"任务执行ID {execution_id} 不存在")
    
    return status_info