from jinja2 import Environment, FileSystemLoader
import os
from datetime import datetime
import json

class ReportGenerator:
    def __init__(self):
        # 指定模板文件夹的位置
        template_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates')
        self.env = Environment(loader=FileSystemLoader(template_dir))

    def generate_html(self, result_json: dict) -> str:
        """
        核心方法：将 JSON 结果渲染成 HTML 字符串
        """
        template = self.env.get_template('report.html')
        
        # 准备渲染需要的数据
        render_data = {
            "task_id": result_json.get("task_id", "Unknown"),
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": result_json.get("mode", "Standard Compare"),
            "env_mapping": result_json.get("environment_mapping", {"base": "Base", "test": "Test"}),
            "is_match": result_json.get("is_match", False),
            "details": result_json.get("details", [])
        }

        return template.render(render_data)