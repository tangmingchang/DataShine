# -*- coding: utf-8 -*-
"""Capture real-platform section screenshots via Playwright (needs services running on 8100)."""
import os, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(ROOT), "screenshots")
os.makedirs(OUT, exist_ok=True)

BASE = "http://127.0.0.1:8100"

SECTIONS = [
    ("crawler",  "01_数据采集"),
    ("overview", "02_数据总览"),
    ("ingest",   "03_数据导入与画像"),
    ("recommend", "04_智能推荐与报告"),
    ("visuals",  "05_可视化工坊"),
    ("sql",      "06_SQL实验室"),
    ("stats",    "07_统计工作台"),
    ("methods",  "08_方法库"),
    ("mcp",      "09_MCP生态"),
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1.5)
    # block external requests (fonts/CDN) so screenshots don't stall
    page.route("**/*", lambda route: route.continue_()
               if route.request.url.startswith("http://127.0.0.1") or route.request.url.startswith("file://")
               else route.abort())
    page.goto(BASE + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    page.screenshot(path=os.path.join(OUT, "00_平台首页.png"), full_page=False)

    # load sample data & run analysis
    page.click("#loadWeiboSample")
    # wait until toast says 分析完成 (or overview gets numbers)
    deadline = time.time() + 90
    done = False
    while time.time() < deadline:
        try:
            if page.locator("#runAnalysis").inner_text().strip() == "运行分析":
                done = True
                break
        except Exception:
            pass
        time.sleep(1)
    print("analysis done:", done)
    time.sleep(2)

    # run one SQL sample query
    try:
        page.locator("#crawler").scroll_into_view_if_needed()
        page.locator("#sql").scroll_into_view_if_needed()
        page.wait_for_timeout(800)
        chips = page.locator("#sqlExampleChips .sql-chip")
        if chips.count() > 0:
            chips.nth(2).click()   # GROUP BY aggregation example
            page.wait_for_timeout(300)
            page.locator("#runSqlBtn").click()
            page.wait_for_timeout(4000)
    except Exception as e:
        print("sql sample skip:", e)

    # run one statistical test with defaults
    try:
        page.locator("#stats").scroll_into_view_if_needed()
        page.wait_for_timeout(800)
        page.locator("#runStatBtn").click()
        page.wait_for_timeout(4000)
    except Exception as e:
        print("stats skip:", e)

    for sec_id, name in SECTIONS:
        el = page.locator(f"#{sec_id}")
        el.scroll_into_view_if_needed()
        time.sleep(1.2)
        try:
            el.screenshot(path=os.path.join(OUT, f"{name}.png"))
        except Exception as e:
            print("fallback full for", sec_id, e)
            page.screenshot(path=os.path.join(OUT, f"{name}.png"))
        print("shot:", name)

    # insights block (01b)
    try:
        el = page.locator("#insights")
        el.scroll_into_view_if_needed()
        time.sleep(1.0)
        el.screenshot(path=os.path.join(OUT, "10_洞察卡.png"))
        print("shot: 10_洞察卡")
    except Exception as e:
        print("insights skip:", e)

    # literature page
    page.goto(BASE + "/literature", wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    page.screenshot(path=os.path.join(OUT, "11_文献图谱.png"), full_page=False)
    print("shot: 11_文献图谱")

    browser.close()
print("saved ->", OUT)
