# DataShine

数据分析全流程微服务平台：公开网页采集、微博授权扫码采集、CSV 分析与质量画像、方法/图表智能推荐、全量可视化、DeepAnalyze 风格分析报告，以及 MCP（Model Context Protocol）多工具封装。

v2.0「Interaction Atlas Edition」新增：DeepSeek 智能洞察（报告 / 推荐 / 数据问答）、matplotlib 服务端绘图、编辑年鉴风格 UI 与 ⌘K 命令面板。

仓库地址：<https://github.com/tangmingchang/DataShine>

## 架构

| 服务 | 端口 | 说明 |
|------|------|------|
| gateway | 8100 | 前端工作台 + API 聚合 |
| analysis-service | 8101 | CSV 分析、推荐、报告、LLM 问答、matplotlib 渲染 |
| crawler-service | 8102 | 公开网页 / 微博采集 |
| analyst-mcp | stdio | FastMCP 工具服务 |

## 环境要求

- Windows / macOS / Linux
- Python 3.10+（推荐 3.11+）
- （可选）Docker Desktop：一键编排
- 微博扫码采集需要本机可运行 Chromium（Playwright）

## DeepSeek API 配置（可选，推荐）

复制 `.env.example` 为 `.env` 并填入 Key（`.env` 已被 `.gitignore` 忽略，不会提交）：

```ini
DEEPSEEK_API_KEY=sk-xxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_TIMEOUT=45
```

- 配置后：报告自动获得「LLM 洞察」、推荐对比由 DeepSeek 点评、可对当前数据集自然语言问答
- 未配置或调用失败：自动降级为本地规则引擎，功能不中断（界面显示「规则引擎」徽标）
- 也可通过 `DEEPANALYZE_BASE_URL / DEEPANALYZE_API_KEY / DEEPANALYZE_MODEL` 接入任意 OpenAI 兼容端点（优先级高于 DeepSeek）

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
- `ask_data_question`：数据集自然语言问答（DeepSeek，降级规则引擎）
- `render_chart`：matplotlib 渲染图表并保存为 PNG/SVG 文件（`charts/` 目录）
- `run_sql`：对 CSV 文本执行单条只读 DuckDB SQL（表名固定 `data`，供 Cline / Claude 自然语言转 SQL 查询）
- `run_stat_test`：SPSS 风格统计检验（t 检验 / ANOVA / 卡方 / 相关 / 正态性 / 线性·逻辑回归），返回统计量、df、p 值、显著性星号、效应量与中文结论
- 微博合规章略与采集计划相关工具

> 微博搜索页等需登录的站点请使用工作台「扫码采集」，不要用匿名 `get_web_content`。

## 主要 API（v2.0 新增）

| 端点 | 说明 |
|------|------|
| `POST /api/v1/qa/ask` | 数据问答：`{question, profile, history}` → `{answer, engine, model}` |
| `POST /api/v1/llm/recommend` | 推荐点评：规则推荐 + DeepSeek 排序理由 |
| `GET /api/v1/llm/status` | LLM 配置状态（是否启用 / 模型 / 端点） |
| `POST /api/v1/render/chart` | matplotlib 渲染：`{type, title, data, style, format}` → PNG/SVG 字节 |
| `POST /api/v1/sql/query` | SQL 实验室：`{csv_text, sql, max_rows}` → DuckDB 只读查询 `{columns, rows, row_count, truncated, elapsed_ms}` |
| `POST /api/v1/stat/run` | 统计工作台：`{csv_text, test, params}` → SPSS 风格检验结果 + AI 中文解读 |

## SQL 实验室（DuckDB）

工作台「06 SQL 实验室」板块：对当前载入的数据集直接运行只读 SQL。

- CSV 注册为内存表 `data`（首行为表头，支持中文列名）
- 仅允许**单条语句**；`COPY / ATTACH / INSTALL / EXPORT / PRAGMA / CREATE` 等写操作关键词直接拒绝（HTTP 422）
- 结果最多返回 `max_rows`（默认 500，上限 5000）行，超出标记 `truncated`；执行超过 30s 看门狗自动中断
- 示例查询 chips 根据当前字段自动生成（GROUP BY / 聚合 / 均值排行）
- 查询结果可一键转为 matplotlib 柱状图；`Ctrl+Enter` 快捷运行

## 统计工作台（SPSS 风格）

工作台「07 统计工作台」板块：基于 scipy.stats + statsmodels 的专业统计检验，不依赖任何闭源软件。

支持 9 类检验（`POST /api/v1/stat/run`，`test` 字段）：

| test | 检验 | 关键参数 |
|------|------|----------|
| `independent_t` | 独立样本 t 检验（Welch） | `value` 数值列、`group` 分组列（可指定 `group_a` / `group_b`） |
| `paired_t` | 配对样本 t 检验 | `col_a` / `col_b` 两个数值列 |
| `anova` | 单因素方差分析 | `value` 数值列、`group` 因子列 |
| `chi_square` | 卡方独立性检验 | `row` / `col` 两个类别列，输出列联表 |
| `pearson` | Pearson 积差相关 | `col_a` / `col_b`，Fisher z 95% CI |
| `spearman` | Spearman 秩相关 | `col_a` / `col_b` |
| `normality` | 正态性检验 | `col`（n≤5000 用 Shapiro-Wilk，否则 D'Agostino） |
| `linear_regression` | 多元线性回归（OLS） | `y` 因变量、`x` 自变量数组（系数表 / R² / F） |
| `logistic_regression` | 二元逻辑回归（Logit） | `y` 二分类列、`x` 自变量数组（OR / McFadden R²） |

- 统一输出：统计量、自由度 df、p 值、显著性星号（`*` p<0.05 · `**` p<0.01 · `***` p<0.001）、效应量（Cohen's d / η² / Cramér's V 等）、95% CI、样本量与明细表
- 每次检验附带 AI 中文解读（DeepSeek，未配置时自动降级为规则结论，`engine` 字段标识）
- 非法列名 / 类型不符 / 样本不足返回可读中文错误（HTTP 422）；`Ctrl+Enter` 快捷运行
- 前端字段下拉根据当前数据画像自动填充（数值列优先），检验类型切换时表单联动重建

## 文献阅读页

工作台顶栏「文献」入口，或直接访问 <http://127.0.0.1:8100/literature>。

收录 10 篇数据科学智能体方向的前瞻论文（arXiv 2024—2025），按「自主智能体 / 综述全景 / 能力评测」三条线索编排：

- PDF 全文随仓库分发，存放于 `services/gateway/gateway_app/static/papers/`，可离线阅读
- 支持主题筛选、标题/作者/关键词搜索、「只看未读」
- 内置 PDF 阅读器，可跳转 arXiv 摘要页或在浏览器新标签打开
- 阅读进度保存在浏览器 localStorage，不上传服务端

## 工作台快捷键

- `⌘K` / `Ctrl+K`：命令面板（模块跳转 + 导入 / 分析 / 报告 / 问答 / 切换渲染引擎）
- 可视化工坊「渲染引擎」分段控制器：前端 SVG ↔ Python 服务端（matplotlib）
- 推荐对比卡片支持拖拽滑块（规则引擎 ↔ LLM 增强）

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
- 请勿提交 `.env`、`.env.aliyun`、登录态等敏感文件；仓库已提供 `.env.example` / `.env.aliyun.example` 作为模板。
- Docker 部署时 matplotlib 中文字体需在镜像内安装 `fonts-noto-cjk`（本地 Windows/macOS 运行会自动探测微软雅黑 / 苹方 / 思源黑体）。
- 可视化图表体系参考 [Beautiful-Visualization-with-Python](https://github.com/Easy-Shu/Beautiful-Visualization-with-Python)；报告流水线参考 [DeepAnalyze](https://github.com/ruc-datalab/DeepAnalyze)；UI 风格参考 INTERACTION ATLAS 编辑年鉴设计语言。

## License

课程实践项目，按需自用 / 学习。
