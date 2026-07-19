from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "数据分析师全流程平台实践报告（学号+姓名待填写）.docx"
SHOT = ROOT / "outputs" / "platform-screenshot.png"


BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
GRAY = RGBColor(89, 89, 89)
LIGHT_FILL = "F2F4F7"


def set_font(run, name="Calibri", size=None, color=None, bold=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run._element.rPr.rFonts.set(qn("w:ascii"), name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    if bold is not None:
        run.bold = bold


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in {"top": top, "start": start, "bottom": bottom, "end": end}.items():
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def add_para(doc, text="", style=None, size=11, color=None, bold=False, after=6):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.1
    run = p.add_run(text)
    set_font(run, size=size, color=color, bold=bold)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.167
    run = p.add_run(text)
    set_font(run, size=11)


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.paragraph_format.space_before = Pt(16 if level == 1 else 12)
    p.paragraph_format.space_after = Pt(8 if level == 1 else 6)
    run = p.runs[0]
    set_font(run, size=16 if level == 1 else 13, color=BLUE if level < 3 else DARK_BLUE, bold=True)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Inches(widths[i])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, LIGHT_FILL)
        set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(header)
        set_font(run, size=10, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].width = Inches(widths[i])
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cells[i])
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == len(row) - 1 else WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(str(value))
            set_font(run, size=10)
    add_para(doc, "", after=4)
    return table


def configure_doc(doc):
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)
    for style_name in ["Normal", "List Bullet", "List Number"]:
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        style.font.size = Pt(11)
    for level, size, color in [(1, 16, BLUE), (2, 13, BLUE), (3, 12, DARK_BLUE)]:
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        style.font.size = Pt(size)
        style.font.color.rgb = color
    header = section.header.paragraphs[0]
    header.text = "DataShine Analyst Platform | 微服务架构实践"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header.runs:
        set_font(run, size=9, color=GRAY)


def build():
    doc = Document()
    configure_doc(doc)

    add_para(doc, "课程设计报告", size=12, color=GRAY, bold=True, after=4)
    title = add_para(doc, "面向数据分析师的全流程服务平台", size=24, color=RGBColor(0, 0, 0), bold=True, after=6)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_para(doc, "项目名称：DataShine Analyst Platform", size=12, color=GRAY, after=2)
    add_para(doc, "提交信息：学号、姓名待填写；日期：2026年7月18日", size=11, color=GRAY, after=14)
    add_para(
        doc,
        "本项目从原四柱八字主题切换为数据分析师专业平台，围绕数据采集、数据质量检查、统计分析、可视化推荐、微博授权采集策略与 MCP 服务封装完成课程实践。",
        size=11,
        after=12,
    )

    add_heading(doc, "一、项目目标与业务定位", 1)
    add_para(
        doc,
        "平台定位为面向初级到中级数据分析师的一站式工作台。用户可以导入 CSV 数据、抓取公开网页文本、按合规策略采集微博公开帖子，然后进行数据概览、描述性统计、相关性分析和图表推荐。",
    )
    for item in [
        "完成微服务拆分：分析服务、爬取服务、网关前端、MCP 服务各自独立。",
        "覆盖作业基础步骤：Python 服务开发、依赖管理、接口测试、Docker 编排、报告整理。",
        "完成加分方向：将核心能力封装为 MCP 工具，便于大模型调用。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "二、参考资料与方法库设计", 1)
    add_para(
        doc,
        "分析方法参考 jinhualee/datashine 的课程体系，抽象为描述性统计、参数估计、假设检验、回归分析、方差分析、聚类分析、主成分分析和非参数统计。可视化方法参考 Easy-Shu/Beautiful-Visualization-with-Python 的图表分类，抽象为类别比较、数据关系、数据分布、时间序列、整体局部和高维关系图表。",
    )
    add_table(
        doc,
        ["模块", "参考来源", "平台实现"],
        [
            ["统计分析", "datashine", "CSV 字段识别、描述统计、相关性矩阵、质量报告"],
            ["图表推荐", "Beautiful Visualization with Python", "折线图、柱状图、散点图、直方图、箱线图、热力图推荐"],
            ["数据采集", "课程 MCP 实验要求", "公开网页抓取、微博授权采集方案、HTML/JSON 解析"],
            ["模型工具化", "Model Context Protocol", "封装为 analyze_csv、fetch_public_web_content 等工具"],
        ],
        [1.2, 2.1, 3.2],
    )

    add_heading(doc, "三、系统架构", 1)
    add_para(
        doc,
        "系统采用网关加微服务结构。前端由 Gateway 统一提供，前端请求由网关转发到分析服务与爬取服务。MCP 服务复用同一套核心函数，避免接口逻辑与模型工具逻辑不一致。",
    )
    add_table(
        doc,
        ["服务", "端口", "职责"],
        [
            ["gateway", "8100", "提供 Web 工作台，代理分析与爬取接口"],
            ["analysis-service", "8101", "CSV 分析、质量检查、方法库和图表推荐"],
            ["crawler-service", "8102", "公开网页解析、微博策略与帖子 HTML 解析"],
            ["analyst-mcp", "stdio", "将平台能力封装成 MCP tools"],
        ],
        [1.6, 1.0, 3.9],
    )

    add_heading(doc, "四、核心功能实现", 1)
    for item in [
        "CSV 分析：使用 pandas/numpy 完成字段类型推断、数值字段统计、分类字段频次、相关性矩阵、缺失值和重复行检查。",
        "图表推荐：根据字段类型自动推荐折线图、分组柱状图、散点图、箱线图、直方图、相关性热力图和堆积面积图。",
        "公开网页抓取：使用 requests 与 BeautifulSoup 提取标题、描述、正文段落和链接，限制为 http/https URL。",
        "微博采集：提供可见浏览器扫码登录脚本，由用户自行授权；脚本读取正常渲染页面中的公开帖子内容并导出 CSV。",
        "MCP 封装：FastMCP 注册 analyze_csv、recommend_charts、fetch_public_web_content、parse_weibo_html、plan_weibo_collection 等工具。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "五、微博采集合规策略", 1)
    add_para(
        doc,
        "微博数据采集部分用于课程实验演示，采用最小化、可追溯、用户授权原则。系统不绕过验证码、不破解接口、不伪造身份、不抓取未授权或非公开内容。遇到权限提示、验证码、登录失效或频控时，任务应停止并由用户自行处理。",
    )
    add_table(
        doc,
        ["环节", "设计", "边界"],
        [
            ["登录", "Playwright 打开可见浏览器，用户扫码", "不收集账号密码，不隐藏登录动作"],
            ["采集", "限速滚动读取 DOM 或用户导出的 HTML", "默认 3 秒间隔，单任务不超过 200 条"],
            ["字段", "文本、作者、时间、互动数、公开链接", "不采集私信、手机号、身份证等敏感信息"],
            ["用途", "课程实验、小样本分析", "不用于监控、骚扰、画像追踪"],
        ],
        [1.1, 2.5, 2.9],
    )

    add_heading(doc, "六、运行与测试结果", 1)
    add_para(doc, "本地测试命令：pytest -q。结果：8 passed。Docker Compose 配置校验命令：docker compose config --quiet，结果通过。")
    add_para(doc, "本地服务验证：GET /health 能分别返回 gateway、analysis、crawler 三个服务的 ok 状态；前端样例数据自动分析为 8 行 6 列。")
    if SHOT.exists():
        add_para(doc, "平台运行截图：", bold=True, after=4)
        doc.add_picture(str(SHOT), width=Inches(6.2))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_heading(doc, "七、部署与提交说明", 1)
    add_para(
        doc,
        "项目根目录为 data-analyst-platform。可通过 pip 安装依赖后分别启动三个 uvicorn 服务，也可通过 docker compose up --build 启动。MCP 调试可执行 mcp dev services/mcp_service/analyst_mcp/server.py，并将 .cline_mcp_settings.example.json 内容复制到 Cline 对应配置。",
    )
    add_table(
        doc,
        ["文件", "说明"],
        [
            ["README.md", "运行、测试、MCP、Docker 和微博脚本说明"],
            ["docker-compose.yml", "分析、爬取、网关、MCP 四个服务编排"],
            ["services/*/Dockerfile", "各服务容器镜像构建文件"],
            ["tests", "核心函数与服务契约测试"],
            ["scripts/weibo_qr_collect.py", "用户授权微博扫码采集脚本"],
        ],
        [2.1, 4.2],
    )

    add_heading(doc, "八、总结", 1)
    add_para(
        doc,
        "本平台把课程中的微服务开发、MCP 服务封装和 Docker 部署要求结合到一个数据分析业务场景中。相比单一演示接口，系统提供了从采集到分析再到可视化展示的完整链路，并保留了微博采集的合规边界说明，适合作为期末大作业提交与课堂演示。",
    )

    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
