import requests
from pathlib import Path
import uuid
import logging

# 配置日志
logger = logging.getLogger(__name__)

class FileFetcher:
    def __init__(self, save_dir: str = "data"):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

    def fetch_from_url(self, url: str) -> str:
        """
        下载文件并返回路径。
        严格处理网络异常，对应文档【场景1异常处理】要求。
        """
        # 1. 校验 URL 格式 (简单防呆)
        if not url.startswith(("http://", "https://")):
            raise ValueError(f"无效的 URL 协议: {url}")

        try:
            # 2. 发起请求 (设置超时，防止死等)
            logger.info(f"开始下载: {url}")
            response = requests.get(url, timeout=10, stream=True)
            
            # 3. 检查 HTTP 状态码 (404, 500 等)
            response.raise_for_status() 

            # 4. 检查 Content-Type (可选，防止下载了 HTML 却硬说是 Excel)
            content_type = response.headers.get("Content-Type", "")
            # 注意：有些服务器配置不规范，可能返回 application/octet-stream，所以这里只做警告不报错
            if "html" in content_type:
                logger.warning(f"警告: 下载的文件可能是 HTML 页面而非 Excel. Type: {content_type}")

            # 5. 保存文件
            filename = f"{uuid.uuid4()}.xlsx"
            file_path = self.save_dir / filename
            
            with open(file_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"下载成功: {file_path}")
            return str(file_path)

        except requests.exceptions.HTTPError as e:
            # 对应文档：接口报错/文件不存在
            raise RuntimeError(f"下载失败 [HTTP错误]: {e.response.status_code} - {url}")
        except requests.exceptions.ConnectionError:
            # 对应文档：网络异常
            raise RuntimeError(f"下载失败 [网络不通]: 无法连接到服务器 {url}")
        except requests.exceptions.Timeout:
            # 对应文档：网络异常
            raise RuntimeError(f"下载失败 [连接超时]: 服务器响应过慢 {url}")
        except Exception as e:
            raise RuntimeError(f"下载失败 [未知错误]: {str(e)}")
    def fetch_json(self, url: str) -> any:
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            # 核心改进：捕获 JSON 解析错误
            return response.json()
            
        except requests.exceptions.JSONDecodeError:
            # 对应文档：返回格式异常
            raise RuntimeError(f"API 返回格式异常: 期望 JSON，但收到其他格式 (可能是 HTML 报错页)。URL: {url}")
        except Exception as e:
            raise RuntimeError(f"API 请求失败: {url} - {str(e)}")