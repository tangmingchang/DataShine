# -*- coding: utf-8 -*-
"""生成正式课程实验报告：截图随正文穿插。"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
HOMEWORK = ROOT.parent
ASSETS = ROOT / "docs" / "report_assets"
OUT = HOMEWORK / "微服务架构实践大作业报告（学号+姓名待填写）.docx"
OUT_COPY = ROOT / "docs" / "generated" / "微服务架构实践大作业报告（学号+姓名待填写）.docx"

BLUE = RGBColor(46, 116, 181)
DARK = RGBColor(31, 77, 120)
GRAY = RGBColor(89, 89, 89)
FILL = "F2F4F7"

REGISTRY = "crpi-sn0bkn9lknqqh80j.cn-beijing.personal.cr.aliyuncs.com"
NAMESPACE = "datashine"
TAG = "v1.0.0"

# 实验证据截图
FIG = {
    "python": ASSETS / "backup_02.png",
    "pip": ASSETS / "backup_13.png",
    "mcp_dev": ASSETS / "backup_18.png",
    "mcp_tools": ASSETS / "backup_19.png",
    "mcp_web": ASSETS / "backup_20.png",
    "cline_cfg": ASSETS / "backup_21.png",
    "cline_web": ASSETS / "backup_22.png",
    "cline_report": ASSETS / "backup_23.png",
    "docker_build": ASSETS / "backup_24.png",
    "docker_images": ASSETS / "backup_03.png",
    "compose_up": ASSETS / "backup_04.png",
    "aliyun_login": ASSETS / "backup_05.png",
    "aliyun_push": ASSETS / "backup_06.png",
}

# 平台业务界面
UI = {
    "crawl_run": HOMEWORK / "爬虫进行页面.png",
    "crawl": HOMEWORK / "数据采集.png",
    "ingest": HOMEWORK / "数据接入与画像.png",
    "overview": HOMEWORK / "数据总览.png",
    "report": HOMEWORK / "智能推荐与分析报告.png",
    "viz": HOMEWORK / "可视化工坊图表.png",
    "viz_custom": HOMEWORK / "可视化工坊自定义.png",
    "methods": HOMEWORK / "扩展分析方法库.png",
    "mcp_ui": HOMEWORK / "模型可调用工具.png",
}


def set_font(run, size=None, color=None, bold=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    if bold is not None:
        run.bold = bold


def shade(cell, fill=FILL):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_p(doc, text="", size=12, bold=False, center=False, after=6, color=None, first_line=True):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.5
    if first_line and text and not center:
        p.paragraph_format.first_line_indent = Pt(24)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    set_font(run, size=size, bold=bold, color=color)
    return p


def add_h(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    if p.runs:
        set_font(p.runs[0], size=16 if level == 1 else 13, bold=True, color=BLUE if level == 1 else DARK)


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(item)
        set_font(run, size=12)


def add_code(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Pt(12)
    run = p.add_run(text)
    set_font(run, size=9)
    run.font.name = "Consolas"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Inches(widths[i])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        shade(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        set_font(run, size=10.5, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].width = Inches(widths[i])
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            run = cells[i].paragraphs[0].add_run(str(val))
            set_font(run, size=10)
    add_p(doc, "", after=4, first_line=False)
    return table


def add_figure(doc, path: Path, caption: str, width=5.5):
    if not path or not path.exists() or path.stat().st_size < 1000:
        return False
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_p(doc, caption, center=True, size=10.5, color=GRAY, first_line=False, after=10)
    return True


def configure(doc):
    sec = doc.sections[0]
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.1)
    sec.right_margin = Inches(1.1)


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT_COPY.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    configure(doc)
    n = 0  # 图号

    def fig(path, caption, width=5.5):
        nonlocal n
        n += 1
        add_figure(doc, path, f"图 {n}  {caption}", width=width)

    # 封面
    add_p(doc, "微服务架构实践大作业", size=22, bold=True, center=True, after=14, first_line=False)
    add_p(doc, "项目名称：DataShine 数据分析师全流程微服务平台", size=14, center=True, after=10, first_line=False)
    add_p(doc, "学    号：________________", size=12, center=True, after=4, first_line=False)
    add_p(doc, "姓    名：________________", size=12, center=True, after=4, first_line=False)
    add_p(doc, "专    业：________________", size=12, center=True, after=4, first_line=False)
    add_p(doc, "指导教师：________________", size=12, center=True, after=4, first_line=False)
    add_p(doc, "提交日期：2026 年 7 月 19 日", size=12, center=True, after=18, first_line=False)

    # 一
    add_h(doc, "一、实验目的", 1)
    add_p(
        doc,
        "本实验以“面向数据分析师的全流程业务系统”为明确目标，设计并实现一套可运行的微服务平台 DataShine。"
        "通过本实验，掌握按业务边界拆分服务、经 API 网关协作联调的工程方法；依据《MCP 服务实验指导书》，"
        "使用 FastMCP 将平台能力封装为符合 Model Context Protocol（MCP）标准的多工具服务，并完成与 Cline "
        "等 AI 客户端的集成验证；同时完成 Docker 多服务容器化构建，并将镜像推送至阿里云容器镜像仓库。"
        "最终形成“采集—接入—分析—可视化—报告—工具化调用—容器交付”的完整实践闭环。",
    )

    # 二
    add_h(doc, "二、实验环境", 1)
    add_bullets(
        doc,
        [
            "操作系统：Windows 11",
            "编程语言：Python 3.13.9",
            "软件/工具：Cursor / Visual Studio Code、Docker Desktop、Docker Compose、PowerShell、Anaconda、Cline（MCP 客户端）、MCP Inspector、阿里云容器镜像服务（个人版，北京地域）、Playwright/Chromium",
            "关键依赖：FastAPI、uvicorn、pandas、requests、BeautifulSoup、mcp（FastMCP）、Playwright、python-docx 等（见项目 requirements.txt）",
        ],
    )
    add_p(doc, "本机 Python 版本与依赖安装过程如下所示。", first_line=False, after=4)
    fig(FIG["python"], "实验环境：Python 版本检查")
    fig(FIG["pip"], "实验环境：安装项目依赖（含 mcp、pandas 等）")

    # 三
    add_h(doc, "三、实验内容", 1)
    add_p(
        doc,
        "实验围绕课程三项核心交付展开：微服务业务系统、MCP 服务封装与 Docker 容器化推送。系统按职责拆分为"
        " Gateway、Analysis Service、Crawler Service 与 Analyst MCP 四个服务，覆盖公开网页抓取、微博用户授权"
        "扫码采集、CSV 数据接入与质量画像、统计分析与方法/图表推荐、全量数据可视化、DeepAnalyze 风格可审查"
        "分析报告，以及面向 AI 助手的多工具 MCP 调用。",
    )
    add_table(
        doc,
        ["服务", "端口/协议", "职责", "镜像"],
        [
            ["gateway", "8100/HTTP", "前端工作台与 API 聚合代理", "datashine-gateway"],
            ["analysis-service", "8101/HTTP", "CSV 分析、推荐、报告生成", "datashine-analysis"],
            ["crawler-service", "8102/HTTP", "公开网页抓取、微博授权采集", "datashine-crawler"],
            ["analyst-mcp", "stdio/MCP", "FastMCP 多工具服务", "datashine-mcp"],
        ],
        [1.5, 1.4, 2.5, 1.5],
    )
    add_p(doc, "相对课程基础要求，本项目在以下方面形成加分亮点：", first_line=False, after=4)
    add_bullets(
        doc,
        [
            "MCP 不仅实现课程标准工具 get_web_content，还封装 analyze_csv、recommend_charts、generate_analysis_report 及微博合规章略等工具，形成“采集+分析+报告”可编排能力。",
            "业务工作台覆盖数据分析师完整链路，可视化基于全量聚合，并支持自选列作图与图表导出。",
            "分析报告参考 DeepAnalyze 流水线（Understand→Prepare→Analyze→Visualize→Conclude），输出可审查结构。",
            "四服务独立 Dockerfile + Compose 编排，并已推送至阿里云个人版镜像仓库命名空间 datashine。",
        ],
    )
    add_p(
        doc,
        "平台侧对 MCP 可调用工具进行了集中展示，便于对照服务端工具注册结果。",
        first_line=False,
        after=4,
    )
    fig(UI["mcp_ui"], "平台工作台：模型可调用工具一览")

    # 四
    add_h(doc, "四、实验步骤", 1)

    add_h(doc, "1. 需求分析", 2)
    add_p(
        doc,
        "数据分析师日常工作包含数据获取、质量检查、统计建模、可视化表达与报告沉淀。单体应用难以独立演进与部署；"
        "微服务按边界拆分有利于联调、排障与容器化交付。同时，大模型助手普及后，将业务能力以 MCP 工具形式暴露，"
        "可实现自然语言驱动的服务调用。据此确定功能需求如下。",
    )
    add_table(
        doc,
        ["模块", "需求描述", "实现位置"],
        [
            ["数据采集", "公开网页抽取；微博扫码授权采集；结果转 CSV", "crawler-service / gateway"],
            ["数据接入与画像", "CSV 导入、字段角色识别、质量报告", "analysis-service / gateway"],
            ["分析与推荐", "描述统计、相关分析、方法/图表推荐", "analysis-service"],
            ["可视化", "全量聚合作图、自选列、多图表类型、导出", "gateway 前端"],
            ["分析报告", "DeepAnalyze 风格可审查报告", "analysis-service"],
            ["MCP", "多工具封装并接入 Cline", "analyst-mcp"],
            ["部署交付", "Docker 构建与阿里云镜像推送", "Dockerfile / Compose / ACR"],
        ],
        [1.4, 3.0, 2.0],
    )

    add_h(doc, "2. 功能实现", 2)
    add_p(
        doc,
        "在统一 Python 依赖环境下完成工程搭建：安装 requirements.txt，以 PYTHONPATH 指向项目根目录，"
        "分别启动 Analysis（8101）、Crawler（8102）与 Gateway（8100），或通过 docker compose up -d 一键编排。"
        "前端工作台按“数据采集 → 数据接入 → 推荐与报告 → 可视化 → 方法库 → MCP”组织交互；后端以 REST "
        "接口协作，核心能力沉淀于 analysis_core 与 crawler_core，供 HTTP 服务与 MCP 工具复用，避免逻辑分叉。",
    )

    add_p(
        doc,
        "采集侧：公开网页采用 requests + BeautifulSoup 抽取标题、正文与链接；微博采集采用 Playwright 可见浏览器，"
        "由用户扫码登录后滚动目标页，拦截页面 API JSON 并解析 DOM，采集上限可配置至 10000，登录态缓存于本地 "
        "storage state，符合“用户授权、限速、不绕过验证码”的合规边界。平台数据采集界面与采集过程如下。",
    )
    fig(UI["crawl"], "数据采集模块界面")
    fig(UI["crawl_run"], "微博/公开源采集任务执行过程")

    add_p(
        doc,
        "数据接入后，系统自动完成字段角色识别与质量画像，并在总览页呈现规模、质量与关键指标，为后续推荐与作图提供依据。",
    )
    fig(UI["ingest"], "数据接入与字段画像")
    fig(UI["overview"], "数据总览与关键指标")

    add_p(
        doc,
        "分析与可视化侧：完成字段类型/角色推断、缺失与重复检查、数值摘要与相关矩阵，并生成 chart_series "
        "供前端全量聚合绘图。方法推荐与分析报告模块输出可审查结论；可视化工坊参考《Python 数据可视化之美》"
        "图表体系组织类型库，支持用户自选 X/Y 列、聚合方式与样式，并可导出 PNG/SVG。报告模块以 DeepAnalyze "
        "思路组织本地流水线（Understand→Prepare→Analyze→Visualize→Conclude）。",
    )
    fig(UI["report"], "智能推荐与分析报告")
    fig(UI["viz"], "可视化工坊（全量数据作图）")
    fig(UI["viz_custom"], "自选列自定义可视化")
    fig(UI["methods"], "扩展分析方法库")

    add_p(
        doc,
        "MCP 侧：基于 FastMCP 创建服务 datashine-analyst-platform，以 stdio 传输运行。除课程标准工具 "
        "get_web_content 外，注册 analyze_csv、recommend_charts、generate_analysis_report、"
        "fetch_public_web_content、parse_public_html、plan_weibo_collection、parse_weibo_html、"
        "weibo_authorized_collection_strategy 等工具，使 AI 客户端可完成“取数—分析—出报告”编排。",
    )

    add_h(doc, "3. MCP 服务调试与 Cline 集成", 2)
    add_p(
        doc,
        "按《MCP 服务实验指导书》完成验证。首先使用 mcp dev 启动 MCP Inspector，本地代理监听成功后打开调试界面。",
    )
    fig(FIG["mcp_dev"], "MCP Inspector 启动（mcp dev）")

    add_p(
        doc,
        "连接成功后，Inspector 显示服务名为 datashine-analyst-platform，并列举已注册工具。可见除 "
        "get_web_content 外，还包含 analyze_csv、recommend_charts、generate_analysis_report 等分析类工具，"
        "体现多功能 MCP 封装。",
    )
    fig(FIG["mcp_tools"], "MCP 工具列表与 get_web_content 调用成功")

    add_p(
        doc,
        "对公开网页执行 get_web_content，返回标题、描述、正文字数与正文摘要等结构化结果，验证课程标准工具可用。",
    )
    fig(FIG["mcp_web"], "get_web_content 返回公开网页抽取结果")

    add_p(
        doc,
        "随后将服务写入 Cline MCP 配置：command 为 python -m services.mcp_service.analyst_mcp.server，"
        "cwd 与 PYTHONPATH 指向工程根目录。配置保存后服务呈现在线状态（绿色指示）。",
    )
    fig(FIG["cline_cfg"], "Cline MCP 配置与在线状态")

    add_p(
        doc,
        "在 Cline 对话中以自然语言请求获取公开网页内容，客户端自动选择 datashine-analyst-platform 上的网页工具并完成调用。",
    )
    fig(FIG["cline_web"], "Cline 自然语言调用网页内容工具")

    add_p(
        doc,
        "进一步验证分析能力：向 Cline 提供样例 CSV，依次调用 analyze_csv 与 generate_analysis_report，"
        "生成 DeepAnalyze 风格可审查报告（含数据规模、质量、互动指标与相关性等结论），说明 MCP 已超越单一爬虫场景。",
    )
    fig(FIG["cline_report"], "Cline 调用 analyze_csv → generate_analysis_report")

    add_h(doc, "4. Docker 容器化与阿里云镜像推送", 2)
    add_p(
        doc,
        "各服务分别编写 Dockerfile：基于 python:3.11-slim，安装依赖后以非 root 用户运行；"
        "docker-compose.yml 编排网络与端口映射。本地执行 docker compose build，四服务镜像构建成功。",
    )
    fig(FIG["docker_build"], "Docker Compose 四服务镜像构建成功")
    fig(FIG["docker_images"], "本地镜像列表（含 datashine-*）")

    add_p(
        doc,
        "执行 docker compose up -d 完成编排启动，gateway、analysis、crawler 与 analyst-mcp 容器进入运行状态，"
        "可通过 http://127.0.0.1:8100 访问工作台。",
    )
    fig(FIG["compose_up"], "Docker Compose 编排启动")

    add_p(
        doc,
        "镜像推送至阿里云个人版实例（北京）。命名空间为 datashine，仓库地址前缀为 "
        f"{REGISTRY}/{NAMESPACE}/。完成 docker login 认证后，通过推送脚本完成打标签与上传，"
        f"版本标签为 {TAG}。",
    )
    fig(FIG["aliyun_login"], "登录阿里云个人版容器镜像仓库")
    fig(FIG["aliyun_push"], "四服务镜像推送完成及仓库地址输出")

    add_p(doc, "推送成功后的镜像地址如下：", first_line=False, after=4)
    add_code(
        doc,
        "\n".join(
            f"{REGISTRY}/{NAMESPACE}/{name}:{TAG}"
            for name in ("datashine-gateway", "datashine-analysis", "datashine-crawler", "datashine-mcp")
        ),
    )

    # 五
    add_h(doc, "五、结果展示", 1)
    add_p(
        doc,
        "综合上述实现与联调过程，实验达到预期目标：微服务业务链路可运行，MCP 多工具可被 Inspector 与 Cline 调用，"
        "Docker 镜像可构建并已推送至阿里云。主要验证结果汇总如下（对应截图已分别穿插于第四部分各步骤中）。",
    )
    add_table(
        doc,
        ["验证项", "结果"],
        [
            ["服务健康检查 /health", "gateway / analysis / crawler 正常"],
            ["业务工作台", "采集、接入、总览、推荐报告、可视化、方法库可用"],
            ["MCP 工具注册", "Inspector 可见多工具（含分析与报告类）"],
            ["MCP 网页抽取", "公开网页调用成功，返回结构化正文"],
            ["Cline 集成", "MCP 在线；支持网页工具与分析报告工具编排"],
            ["Docker 构建与启动", "四镜像 build 成功，compose 编排启动成功"],
            ["阿里云推送", f"已推送至 {REGISTRY}/{NAMESPACE}，标签 {TAG}"],
            ["自动化测试", "相关 pytest 用例通过"],
        ],
        [2.4, 4.0],
    )

    # 六
    add_h(doc, "六、结论与未来展望", 1)
    add_p(
        doc,
        "本实验完成了课程要求的基础目标：在明确业务场景下实现可运行的微服务系统，完成 MCP 封装与 "
        "Docker/阿里云交付。实践表明，将分析与采集核心逻辑同时暴露为 HTTP API 与 MCP 工具，既能支撑"
        "传统 Web 工作台，也能支撑 AI 客户端的自然语言编排，显著提升系统可扩展性与演示价值。",
    )
    add_p(
        doc,
        "项目亮点集中在三方面：其一，MCP 多工具覆盖“取数—分析—报告”，不止于单一爬虫演示；其二，"
        "可视化与报告面向全量数据与可审查结构，贴合数据分析师真实工作流；其三，容器化与云镜像推送形成"
        "可复现交付物。后续可在任务队列、多用户权限、结果版本管理，以及 DeepAnalyze 远程大模型增强方面继续深化。",
    )

    # 七
    add_h(doc, "七、参考资料", 1)
    add_bullets(
        doc,
        [
            "《微服务期末大作业课程要求》《MCP 服务实验指导书》",
            "Model Context Protocol 官方文档：https://modelcontextprotocol.io",
            "DeepAnalyze 开源项目：https://github.com/ruc-datalab/DeepAnalyze",
            "《Python 数据可视化之美》配套仓库：https://github.com/Easy-Shu/Beautiful-Visualization-with-Python",
            "Docker / Docker Compose 官方文档；阿里云容器镜像服务（ACR）文档",
            "FastAPI、pandas、Playwright、BeautifulSoup 官方文档",
        ],
    )

    # 八
    add_h(doc, "八、附录", 1)
    add_h(doc, "附录 A 项目目录结构（节选）", 2)
    add_code(
        doc,
        "data-analyst-platform/\n"
        "  docker-compose.yml\n"
        "  requirements.txt\n"
        "  .cline_mcp_settings.example.json\n"
        "  services/gateway/\n"
        "  services/analysis_service/\n"
        "  services/crawler_service/\n"
        "  services/mcp_service/analyst_mcp/server.py\n"
        "  scripts/push_aliyun_images.ps1\n"
        "  tests/",
    )

    add_h(doc, "附录 B 阿里云镜像推送记录", 2)
    add_table(
        doc,
        ["镜像", "仓库地址", "标签"],
        [
            ["datashine-gateway", f"{REGISTRY}/{NAMESPACE}/datashine-gateway", TAG],
            ["datashine-analysis", f"{REGISTRY}/{NAMESPACE}/datashine-analysis", TAG],
            ["datashine-crawler", f"{REGISTRY}/{NAMESPACE}/datashine-crawler", TAG],
            ["datashine-mcp", f"{REGISTRY}/{NAMESPACE}/datashine-mcp", TAG],
        ],
        [1.6, 4.0, 0.9],
    )

    add_h(doc, "附录 C 关键接口一览", 2)
    add_table(
        doc,
        ["方法", "路径", "说明"],
        [
            ["GET", "/health", "网关聚合健康检查"],
            ["POST", "/api/v1/analysis/run", "CSV 分析画像"],
            ["POST", "/api/v1/skill/report", "生成可审查报告"],
            ["POST", "/api/v1/public/fetch", "公开网页抓取"],
            ["POST", "/api/v1/weibo/collect", "微博扫码采集"],
        ],
        [1.0, 2.6, 2.8],
    )

    doc.save(OUT)
    doc.save(OUT_COPY)
    print(OUT)
    print(OUT_COPY)
    print("figures", n)


if __name__ == "__main__":
    build()
