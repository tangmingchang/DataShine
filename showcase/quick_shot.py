# -*- coding: utf-8 -*-
"""Direct one-shot renderer: load page, call renderFrame(t), screenshot. Bypasses any mp4/frame-index doubt."""
import base64, http.server, socketserver, threading, functools, os, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8941

def main():
    page_path = sys.argv[1]
    t = float(sys.argv[2])
    out = sys.argv[3]
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=swiftshader", "--hide-scrollbars"])
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(f"http://127.0.0.1:{PORT}/{page_path}?seg=1&t0=0&speed=1&dur=8&cachebust={time.time()}", wait_until="load")
        deadline = time.time() + 15
        while time.time() < deadline:
            if pg.evaluate("window.__ready === true"): break
            time.sleep(0.1)
        pg.evaluate(f"window.renderFrame({t})")
        cdp = pg.context.new_cdp_session(pg)
        shot = cdp.send("Page.captureScreenshot", {"format": "png"})
        os.makedirs(os.path.dirname(os.path.join(ROOT, out)), exist_ok=True)
        open(os.path.join(ROOT, out), "wb").write(base64.b64decode(shot["data"]))
        b.close()
    httpd.shutdown()
    print("shot ->", out)

main()
