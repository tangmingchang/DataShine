# DataShine 平台完善实施计划

## Context

DataShine 是数据分析全流程微服务平台（gateway 8100 / analysis 8101 / crawler 8102 / analyst-mcp stdio）。用户要求按「INTERACTION ATLAS」编辑年鉴参考图全面改版 UI，接入 DeepSeek API（报告洞察 + 推荐增强 + 新增数据问答助手），并新增 matplotlib 服务端绘图（可视化工坊 Python 渲染模式 + 报告配图内嵌）。用户已提供 DeepSeek API Key，实施时写入项目根 `.env`（已被 .gitignore 覆盖）。

参考图设计 token（已分析）：
- 奶油底 `#F7F5F0` / 墨黑 `#0A0A0A` / 荧光黄绿点缀 `#D4F542` / 次级灰 `#8A8A8A` / 细边框 `#E5E5E5` / 选择蓝 `#3B82F6` / 状态色 绿`#00B074` 蓝`#2D84EE` 红`#FF4B4B`
- 编辑排版：超大粗黑标题+荧光绿圆点句号、编号双语卡片头（中文主标+英文小字大写 letter-spacing）、黑白灰+单强调色纪律
- 标志性交互：⌘K 命令面板、Animated Number、骨架屏、Toast 堆叠、Segmented Control、Before/After 滑块

## 阶段 0：配置基座

| 文件 | 改动 |
|---|---|
| `requirements.txt` | 追加 `matplotlib`、`python-dotenv` |
| `.env.example`（新建） | `DEEPSEEK_API_KEY=` / `DEEPSEEK_BASE_URL=https://api.deepseek.com` / `DEEPSEEK_MODEL=deepseek-chat` / `DEEPSEEK_TIMEOUT=45` |
| `.env`（新建，不入库） | 填入用户提供的真实 Key |
| `.gitignore` | 追加 `!.env.example`（当前 `.env.*` 规则会忽略模板） |
| `docker-compose.yml` | analysis-service / gateway 透传 `DEEPSEEK_*` 环境变量 |
| `services/analysis_service/app/main.py` | 启动处 `load_dotenv()` |

## 阶段 1：DeepSeek Client（分析服务）

**新建 `services/analysis_service/app/llm_client.py`**：
- `deepseek_status() -> dict`：`{enabled, model, api_key_configured, base_url}`
- `chat_complete(messages, *, temperature=0.2, max_tokens=1500) -> str | None`：httpx POST `{base}/chat/completions`；任何异常返回 `None`（调用方以 None 判定降级到规则引擎，绝不抛出）
- `build_profile_digest(profile) -> dict`：压缩 profile 为安全摘要（shape/quality/numeric top5/categorical top5/相关 top5/时序峰值/top_terms），控制 token 预算

**降级策略（全局统一）**：`chat_complete` 返回 None → 走现有规则引擎，结果标 `engine: "rule"`；成功标 `engine: "deepseek"`。本地流水线永不阻断。

**改造点**：
- `deepanalyze_bridge.py`：`_try_remote_deepanalyze` 优先走 `llm_client`（`DEEPANALYZE_*` 变量保留为覆盖项）；`deepanalyze_status()` 合并 deepseek 状态
- `report_skill.py`：`build_skill_report` 尾部可选 LLM 增强（追加「LLM 洞察」finding + 重写 executive_summary）；`render_report_html` 支持内嵌 base64 配图
- `main.py` 新端点：`POST /api/v1/qa/ask`、`GET /api/v1/llm/status`

**问答助手交互**：前端在 04 推荐板块侧新增对话卡片；提交 `POST /api/v1/qa/ask` body `{question, profile, history}` → 后端 digest + system prompt（禁止编造数字）→ `chat_complete`；None 则用 `build_local_pipeline` 生成规则答案；响应 `{answer, engine, model}`。

## 阶段 2：matplotlib 渲染

**新建 `services/analysis_service/app/chart_renderer.py`**：
- `matplotlib.use("Agg")`；中文字体探测序列 `["Microsoft YaHei","SimHei","Noto Sans CJK SC"]`，写入 `rcParams`；`axes.unicode_minus=False`
- `render_chart(spec: dict) -> tuple[bytes, str]`：支持 bar/hbar/line/scatter/histogram/pie/heatmap

**端点 `POST /api/v1/render/chart`**：
- 请求：`{type, title, subtitle?, data(按类型: categories+values / x+y / values / matrix+labels), style{palette?, accent:"#D4F542", figsize?, dpi:150, value_labels?}, format:"png"|"svg"}`
- 响应：原始字节 `image/png`（或 svg）；422 带 detail

**接线**：analysis `main.py` 加端点；gateway `main.py` 新写 raw 二进制代理（复用 `_post_json` 会丢 bytes）；报告 `as_html` 分支接受可选 charts spec 渲染 base64 内嵌；前端可视化工坊加「渲染引擎」分段控制器（ECharts 本地 / Python 服务端）。

## 阶段 3：UI 改版（token → 布局 → 组件 → 交互）

1. **token 层**：重写 `styles.css` `:root` 变量区为参考图色板；保留全部既有 class 名先换肤
2. **布局层**：`index.html` 各板块卡片头改双语编号制、荧光绿圆点标题；**保留全部 id / data-section 钩子**（app.js 强依赖）
3. **组件层**（CSS 新增 + app.js 尾部追加 `ui2_` 前缀区块）：
   - ⌘K 命令面板：dialog + 模糊过滤 + 模块跳转 + 快捷操作
   - Animated Number：`ui2_animateNumber(el, target)`（IntersectionObserver + rAF），替换总览统计赋值（约 3-5 处）
   - 骨架屏：`.skeleton` shimmer 替换加载文案位
   - Toast 堆叠：**改造 `showToast` 内部为容器队列，签名不变**（100+ 调用处零改动）
   - Segmented Control 通用样式；Before/After 滑块（规则 vs LLM 推荐对比）
4. **交互层**：Cmd/Ctrl+K 注册、滚动 reveal、hover 微动效

**app.js 增量策略（关键风险控制）**：100KB 文件不重写；只在尾部追加新命名空间区块；对既有函数仅 showToast 一处内部替换（签名不变）；每落地一个组件立即回归对应 section。

## 阶段 4：MCP / 测试 / 文档

- `services/mcp_service/analyst_mcp/server.py`：新增 `ask_data_question`、`render_chart` 工具
- `tests/test_llm_client.py`（新）：mock httpx — 无 Key 降级/超时降级/正常返回
- `tests/test_chart_renderer.py`（新）：各 type 断言 PNG magic bytes、中文标题不抛异常
- `tests/test_service_contracts.py`：扩展新代理端点
- `README.md`：.env 配置、新端点、⌘K 用法

## 验证方案

```powershell
pip install -r requirements.txt
# 三个终端分别启动 8101 / 8102 / 8100（见 README）
pytest -q
```

手动验收：①无 Key → 报告/问答走规则引擎显示「规则引擎」徽标；②配 Key → 报告出现 LLM 洞察；③错误 Key → 优雅降级不报错；④中文标题柱状图 PNG 无方块字；⑤⌘K 跳转七模块；⑥Before/After 滑块可用；⑦报告 HTML 导出含内嵌图；⑧七模块全流程回归（CSV 导入→分析→推荐→可视化→报告）。

## 风险与注意事项

1. **.env**：真实 Key 不入仓库；提醒用户该 Key 已出现在对话中，若仓库公开建议轮换
2. **DeepSeek 超时**：默认 45s；qa 端点 60s；失败不阻断本地流水线
3. **matplotlib 字体**：Windows 优先 YaHei；Docker 需装 fonts-noto-cjk（本地运行为主，注明即可）
4. **app.js 回归**：分批提交、签名不变原则、每批全模块点检
5. **gateway 二进制代理**：必须 raw 转发，不能用现有 JSON 辅助函数
