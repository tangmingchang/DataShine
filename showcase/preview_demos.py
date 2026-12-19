# -*- coding: utf-8 -*-
"""Quick visual check: render 3 sample frames of each demo page via Playwright (file:// + query)."""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out", "preview")
os.makedirs(OUT, exist_ok=True)

demos = [f"demo{i:02d}" for i in range(1, 12)]
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    for d in demos:
        f = os.path.join(ROOT, "segs", d + ".html")
        from pathlib import Path
        url = Path(f).as_uri() + "?seg=1&t0=0&speed=1&dur=13"
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(url, wait_until="load", timeout=30000)
        import time
        deadline = time.time() + 15
        while time.time() < deadline:
            st = page.evaluate("() => window.__ready === true")
            if st: break
            time.sleep(0.1)
        for tt in (2.5, 6.5, 11.5):
            page.evaluate("t => window.renderFrame(t)", tt)
            page.screenshot(path=os.path.join(OUT, f"{d}_{tt}.png"))
        print(d, "ERRORS:" if errs else "ok", errs[:3] if errs else "")
    browser.close()
print("previews ->", OUT)
