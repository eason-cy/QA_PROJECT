import typer
import sys
import os
import json
import pandas as pd
from typing import Optional
from app.core.fetcher import FileFetcher
from app.core.comparator import ExcelComparator
from app.core.adapter import DataAdapter
from app.core.database import SessionLocal
from app.core.models import Task
from app.core.reporter import ReportGenerator

# 初始化 Typer 应用
app = typer.Typer(help="字节跳动训练营 - 数据一致性校验 CLI 工具")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.command()
def url(
    online_url: str = typer.Option(..., help="线上 Excel URL"),
    test_url: str = typer.Option(..., help="测试 Excel URL"),
    report: bool = typer.Option(False, help="是否生成 HTML 报告文件")
):
    """
    [场景1] 手动模式：直接对比两个文件的 URL
    """
    typer.secho("🚀 启动手动对比模式...", fg=typer.colors.BLUE)
    
    fetcher = FileFetcher()
    comparator = ExcelComparator()
    temp_files = []

    try:
        # 1. 下载
        typer.echo(f"   ⬇️  正在下载线上文件: {online_url}")
        path_a = fetcher.fetch_from_url(online_url)
        temp_files.append(path_a)
        
        typer.echo(f"   ⬇️  正在下载测试文件: {test_url}")
        path_b = fetcher.fetch_from_url(test_url)
        temp_files.append(path_b)

        # 2. 比对
        typer.echo("   🔍 正在执行 Pandas 比对算法...")
        result = comparator.compare_files(path_a, path_b)
        
        # 3. 输出结果
        _print_result(result)

        # 4. 生成报告
        if report:
            _generate_local_report(result, "manual_url_test")

    except Exception as e:
        typer.secho(f"❌ 发生错误: {e}", fg=typer.colors.RED)
    finally:
        _clean_up(temp_files)

@app.command()
def task(
    task_id: str = typer.Option(..., help="数据库中的任务 ID"),
    report: bool = typer.Option(True, help="是否生成 HTML 报告文件")
):
    """
    [场景2] 自动模式：根据 TaskID 查库，自动拉取 API 数据并对比
    """
    typer.secho(f"🚀 启动自动任务模式 (ID: {task_id})...", fg=typer.colors.BLUE)
    
    db = next(get_db())
    fetcher = FileFetcher()
    comparator = ExcelComparator()
    temp_file = None

    try:
        # 1. 查库
        task_config = db.query(Task).filter(Task.task_id == task_id).first()
        if not task_config:
            typer.secho(f"❌ 错误: 任务 ID '{task_id}' 在数据库中不存在！", fg=typer.colors.RED)
            raise typer.Exit(code=1)
        
        typer.secho(f"   ✅ 成功获取配置 (Excel URL + API URL)", fg=typer.colors.GREEN)

        # 2. 下载 Excel
        typer.echo(f"   ⬇️  下载 Excel: {task_config.excel_url}")
        temp_file = fetcher.fetch_from_url(task_config.excel_url)
        df_excel = pd.read_excel(temp_file)

        # 3. 请求 API 并适配
        typer.echo(f"   🌐 请求 API: {task_config.api_url}")
        api_json = fetcher.fetch_json(task_config.api_url)
        
        typer.echo("   🔄 执行 Adapter 数据清洗...")
        mapping = json.loads(task_config.mapping_rule)
        df_api = DataAdapter.json_to_dataframe(api_json, mapping)

        # 4. 比对
        result = comparator.compare_mixed(df_excel, df_api)
        
        # 补全元数据 (为了报告好看)
        result["task_id"] = task_id
        result["mode"] = "CLI Task Mode"
        result["environment_mapping"] = {"base": "Online Excel", "test": "API Data"}

        # 5. 输出结果
        _print_result(result)

        # 6. 生成报告
        if report:
            _generate_local_report(result, task_id)

    except Exception as e:
        typer.secho(f"❌ 执行失败: {e}", fg=typer.colors.RED)
    finally:
        if temp_file and os.path.exists(temp_file):
            try: os.remove(temp_file)
            except: pass

def _print_result(result: dict):
    """辅助函数：在终端打印漂亮的摘要"""
    if result["is_match"]:
        typer.secho("\n✨✨✨ 校验通过：数据完全一致！ ✨✨✨", fg=typer.colors.GREEN, bold=True)
    else:
        typer.secho(f"\n🚫 校验不通过：发现 {len(result['details'])} 个差异", fg=typer.colors.RED, bold=True)
        # 简单打印前3个
        for i, diff in enumerate(result['details'][:3]):
            typer.echo(f"   [{i+1}] Sheet: {diff.get('sheet')} | 列: {diff.get('column')} | 基准: {diff.get('base_value')} <--> 测试: {diff.get('test_value')}")
        if len(result['details']) > 3:
            typer.echo(f"   ... (还有 {len(result['details'])-3} 条)")

def _generate_local_report(result: dict, filename_prefix: str):
    """辅助函数：生成本地 HTML 文件"""
    reporter = ReportGenerator()
    html = reporter.generate_html(result)
    filename = f"report_{filename_prefix}.html"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)
    typer.secho(f"\n📄 HTML 报告已生成: {os.path.abspath(filename)}", fg=typer.colors.CYAN)

def _clean_up(files):
    for f in files:
        if f and os.path.exists(f):
            try: os.remove(f)
            except: pass

if __name__ == "__main__":
    app()