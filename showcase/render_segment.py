# -*- coding: utf-8 -*-
"""Deterministic segment renderer: static server + Playwright headless Chromium + ffmpeg pipe.

Usage:
  python render_segment.py --page segs/seg01.html --dur 3.0 --t0 0.35 --speed 1.35 --out out/r01_seg.mp4
"""
import argparse, http.server, json, os, socketserver, subprocess, sys, threading, functools, base64, time

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8931

def serve_forever():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd

def ffprobe_frames(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
             "-show_entries", "stream=nb_read_frames", "-of", "json", path],
            capture_output=True, text=True, timeout=60)
        return int(json.loads(out.stdout)["streams"][0]["nb_read_frames"])
    except Exception as e:
        return -1

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", required=True)
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--t0", type=float, default=0)
    ap.add_argument("--speed", type=float, default=1)
    ap.add_argument("--query", default="")   # extra query string, e.g. l1=...&kw=...
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    httpd = serve_forever()
    os.makedirs(os.path.dirname(os.path.join(ROOT, args.out)) or ROOT, exist_ok=True)
    out_path = os.path.join(ROOT, args.out)

    fps = 30
    n = round(args.dur * fps)
    q = f"seg=1&t0={args.t0}&speed={args.speed}&dur={args.dur}"
    if args.query:
        q += "&" + args.query
    url = f"http://127.0.0.1:{PORT}/{args.page}?{q}"

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(args=[
            "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--hide-scrollbars", "--force-device-scale-factor=1",
        ])
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(url, wait_until="load", timeout=30000)

        # wait for readiness
        deadline = time.time() + 20
        while time.time() < deadline:
            state = page.evaluate("() => ({ready: window.__ready === true, err: window.__bootError || null})")
            if state["err"]:
                print("BOOT ERROR:", state["err"]); sys.exit(2)
            if state["ready"]:
                break
            time.sleep(0.1)
        else:
            print("TIMEOUT waiting for __ready"); sys.exit(3)
        page.evaluate("() => document.fonts ? document.fonts.ready.then(()=>1) : 1")

        cdp = page.context.new_cdp_session(page)

        enc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps),
             "-i", "pipe:0", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
             "-pix_fmt", "yuv420p", out_path],
            stdin=subprocess.PIPE)

        t0 = time.time()
        for i in range(n):
            page.evaluate("t => window.renderFrame(t)", i / fps)
            shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 92})
            enc.stdin.write(base64.b64decode(shot["data"]))
        enc.stdin.close()
        enc.wait()
        browser.close()
        httpd.shutdown()

        if errors:
            print("PAGE WARNINGS:", errors[:5])
        frames = ffprobe_frames(out_path)
        expect = n
        status = "OK" if frames == expect else f"MISMATCH got {frames} expect {expect}"
        dt = time.time() - t0
        print(f"[render] {args.out}: {frames}/{expect} frames  {dt:.1f}s  {status}")
        if frames != expect:
            sys.exit(4)

if __name__ == "__main__":
    main()
