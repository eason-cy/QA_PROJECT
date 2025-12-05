# Data Verifier Service - 数据一致性校验服务

## 1. 项目简介
本项目是为数据披露报表业务设计的自动化回归测试服务。
核心功能是实现 **Excel 下载文件** 与 **UI 接口数据** 的自动化一致性比对。支持高并发异步调度，并提供可视化的 HTML 差异报告。

## 2. 核心特性
*   **异构比对**：独创 Adapter 适配器，支持 Excel (二维表) 与 API JSON (嵌套结构) 的自动映射与比对。
*   **高并发架构**：基于 FastAPI BackgroundTasks + SQLAlchemy 实现异步任务调度，支持 50+ QPS 并发提交。
*   **可视化报告**：集成 Jinja2 模板引擎，生成红绿高亮的 HTML 差异报表。
*   **多模式触发**：支持 CLI 命令行工具与 RESTful API 两种触发方式。

## 3. 技术选型
*   **语言**: Python 3.12
*   **Web框架**: FastAPI (高性能异步框架)
*   **数据处理**: Pandas (向量化计算引擎)
*   **数据库**: SQLite + SQLAlchemy ORM (企业级持久化层设计)
*   **测试**: Pytest + Pytest-HTML

## 4. 快速开始

### 4.1 环境准备
```bash
# 1. 进入项目目录
cd data_verifier_service

# 2. 创建并激活虚拟环境
python -m venv venv
.\venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt