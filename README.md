# DataShine

数据分析全流程微服务平台：公开网页采集、微博授权扫码采集、CSV 分析与质量画像、方法/图表智能推荐、全量可视化、DeepAnalyze 风格分析报告，以及 MCP（Model Context Protocol）多工具封装。

仓库地址：<https://github.com/tangmingchang/DataShine>

## 架构

| 服务 | 端口 | 说明 |
|------|------|------|
| gateway | 8100 | 前端工作台 + API 聚合 |
| analysis-service | 8101 | CSV 分析、推荐、报告 |
| crawler-service | 8102 | 公开网页 / 微博采集 |
| analyst-mcp | stdio | FastMCP 工具服务 |

## 环境要求

- Windows / macOS / Linux
- Python 3.10+（推荐 3.11+）
- （可选）Docker Desktop：一键编排
- 微博扫码采集需要本机可运行 Chromium（Playwright）

## 快速开始（本机 Python）

```bash
git clone https://github.com/tangmingchang/DataShine.git
cd DataShine

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python -m playwright install chromium

# Windows
set PYTHONPATH=%CD%
# PowerShell:
$env:PYTHONPATH=(Get-Location).Path
# macOS / Linux:
# export PYTHONPATH=$PWD
```

分别启动三个 HTTP 服务（三个终端）：

```bash
python -m uvicorn services.analysis_service.app.main:app --host 127.0.0.1 --port 8101
python -m uvicorn services.crawler_service.app.main:app --host 127.0.0.1 --port 8102
python -m uvicorn services.gateway.gateway_app.main:app --host 127.0.0.1 --port 8100
```

浏览器打开：<http://127.0.0.1:8100>

## 使用 Docker Compose

```bash
git clone https://github.com/tangmingchang/DataShine.git
cd DataShine
docker compose up --build -d
```

打开：<http://127.0.0.1:8100>

停止：

```bash
docker compose down
```

## MCP（可选）

本地调试：

```bash
# 需已安装 mcp CLI：pip install "mcp[cli]"
mcp dev services/mcp_service/analyst_mcp/server.py
```

Cline / Cursor 配置可参考 `.cline_mcp_settings.example.json`，将其中的 `cwd` / `PYTHONPATH` 改为你的本机绝对路径。

主要工具：

- `get_web_content`：公开网页正文（课程标准工具名）
- `analyze_csv` / `recommend_charts` / `generate_analysis_report`
- 微博合规章略与采集计划相关工具

> 微博搜索页等需登录的站点请使用工作台「扫码采集」，不要用匿名 `get_web_content`。

## 测试

```bash
pytest -q
```

## 目录结构（节选）

```text
.
├── docker-compose.yml
├── requirements.txt
├── services/
│   ├── gateway/
│   ├── analysis_service/
│   ├── crawler_service/
│   └── mcp_service/
├── scripts/
├── tests/
└── .cline_mcp_settings.example.json
```

## 说明

- 本项目面向课程实践与学习演示；微博采集遵循用户扫码授权与限速，不绕过验证码。
- 请勿提交 `.env.aliyun`、登录态等敏感文件；仓库已提供 `.env.aliyun.example` 作为模板。
- 可视化图表体系参考 [Beautiful-Visualization-with-Python](https://github.com/Easy-Shu/Beautiful-Visualization-with-Python)；报告流水线参考 [DeepAnalyze](https://github.com/ruc-datalab/DeepAnalyze)。

## License

课程实践项目，按需自用 / 学习。
