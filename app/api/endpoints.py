from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError, DatabaseError
from app.schemas.request import CompareRequest, TaskRequest
from app.core.fetcher import FileFetcher
from app.core.comparator import ExcelComparator
from app.core.database import get_db
from app.core.models import Task
from app.core.adapter import DataAdapter
from app.core.worker import background_compare_task
from fastapi import BackgroundTasks
from app.core.models import TaskExecution
from fastapi.responses import HTMLResponse # <--- 新增这个
from app.core.reporter import ReportGenerator # <--- 新增这个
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
# 场景 2: 根据 TaskID 自动查库比对 (Day 2 新增)
# ==========================================
@router.post("/compare/task")
def compare_by_task_id(request: TaskRequest, db: Session = Depends(get_db)):
    """
    场景2实现：根据 TaskID 自动查库，拉取 Excel 和 API 数据进行比对
    """
    fetcher = FileFetcher()
    comparator = ExcelComparator()

    try:
        # 1. 查库 (增加 try-except 包裹)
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

    temp_file = None
    try:
        # 2. [左手] 下载 Excel 文件 (线上环境)
        temp_file = fetcher.fetch_from_url(task_config.excel_url)
        # 读取 Excel (转为 DataFrame)
        df_excel = pd.read_excel(temp_file)

        # 3. [右手] 请求 Mock UI 接口 (API环境)
        api_json = fetcher.fetch_json(task_config.api_url)
        
        # 4. [适配] 将 JSON 转换为 DataFrame
        # 这一步用到了我们刚才写的 Adapter
        mapping = json.loads(task_config.mapping_rule)
        df_api = DataAdapter.json_to_dataframe(api_json, mapping)

        # 5. [比对] 调用 Comparator 的混合比对方法
        # 此时 df_excel 和 df_api 长得已经一模一样了
        report = comparator.compare_mixed(df_excel, df_api)
        
        report["task_id"] = request.task_id
        report["mode"] = "Scene 2: Excel vs API Data"
        report["environment_mapping"] = {
            "base": "Excel File (线上Excel)",
            "test": "API Data (UI接口)"
        }
        
        return report

 # 捕获我们自定义抛出的 RuntimeError (比如 fetcher 里的报错)
    except RuntimeError as e:
        logger.error(f"运行时错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    # 捕获 JSON 解析错误 (mapping_rule 格式不对)
    except json.JSONDecodeError:
        logger.error("字段映射规则 (mapping_rule) 不是有效的 JSON 格式")
        raise HTTPException(status_code=500, detail="任务配置错误: 字段映射规则格式无效")
    except Exception as e:
        logger.exception("未捕获的异常") # 打印完整堆栈
        raise HTTPException(status_code=500, detail=f"服务内部错误: {str(e)}")
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except:
                pass
# === Day 3 新增：异步提交接口 ===
@router.post("/async/submit")
def submit_async_task(
    request: TaskRequest, 
    background_tasks: BackgroundTasks, # FastAPI 自带的后台任务机制
    db: Session = Depends(get_db)
):
    """
    异步提交比对任务。
    返回 execution_id，客户端需要轮询查询结果。
    """
    # 1. 校验任务是否存在
    task_config = db.query(Task).filter(Task.task_id == request.task_id).first()
    if not task_config:
        raise HTTPException(status_code=404, detail="任务配置不存在")

    # 2. 生成执行记录 ID
    exec_id = str(uuid.uuid4())

    # 3. 在数据库创建一条 PENDING 记录
    new_execution = TaskExecution(
        execution_id=exec_id,
        task_id=request.task_id,
        status="PENDING"
    )
    db.add(new_execution)
    db.commit()

    # 4. 关键点：将耗时任务移交给后台线程池
    background_tasks.add_task(background_compare_task, exec_id, request.task_id)

    return {
        "msg": "任务已提交，正在后台处理",
        "execution_id": exec_id,
        "query_url": f"/api/v1/task/{exec_id}/status"
    }

# === Day 3 新增：结果查询接口 ===
@router.get("/task/{execution_id}/status")
def get_task_status(execution_id: str, db: Session = Depends(get_db)):
    """
    轮询接口：查询任务是否跑完，跑完则返回 Report
    """
    execution = db.query(TaskExecution).filter(TaskExecution.execution_id == execution_id).first()
    if not execution:
        raise HTTPException(status_code=404, detail="执行记录不存在")

    response = {
        "execution_id": execution.execution_id,
        "status": execution.status,
        "created_at": execution.created_at
    }

    # 如果完成了，把结果由字符串转回 JSON 返回
    if execution.status == "COMPLETED" and execution.result:
        response["report"] = json.loads(execution.result)
    
    if execution.status == "FAILED":
        response["error"] = execution.error_msg

    return response
    # === Day 4 新增：获取 HTML 报告接口 ===
@router.get("/task/{execution_id}/report", response_class=HTMLResponse)
def get_task_report(execution_id: str, db: Session = Depends(get_db)):
    """
    直接在浏览器渲染 HTML 报告
    """
    # 1. 查库
    execution = db.query(TaskExecution).filter(TaskExecution.execution_id == execution_id).first()
    if not execution:
        return HTMLResponse(content="<h1>执行记录不存在</h1>", status_code=404)

    if execution.status != "COMPLETED":
        return HTMLResponse(content=f"<h1>任务尚未完成，当前状态: {execution.status}</h1>")

    if not execution.result:
        return HTMLResponse(content="<h1>任务已完成，但无结果数据</h1>")

    # 2. 生成 HTML
    try:
        result_data = json.loads(execution.result)
        reporter = ReportGenerator()
        html_content = reporter.generate_html(result_data)
        return HTMLResponse(content=html_content)
    except Exception as e:
        return HTMLResponse(content=f"<h1>生成报告失败: {str(e)}</h1>", status_code=500)