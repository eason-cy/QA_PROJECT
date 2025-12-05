from pydantic import BaseModel, HttpUrl

class CompareRequest(BaseModel):
    # 这里明确区分了两个环境的输入
    online_url: HttpUrl  # 线上环境文件的下载链接
    test_url: HttpUrl    # 测试环境文件的下载链接
    
    # 还可以加一个 task_id 方便追踪
    task_id: str = "default_task"
class TaskRequest(BaseModel):
    task_id: str