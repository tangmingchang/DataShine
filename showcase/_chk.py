# -*- coding: utf-8 -*-
import subprocess, os
from PIL import Image

VIDEO = os.path.join("..", "DataShine演示视频-2min.mp4")
frames = [300, 900, 1692, 1980, 3165, 3199, 3300, 3450, 3580]
os.makedirs("out/chk", exist_ok=True)
for i, f in enumerate(frames):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VIDEO,
                    "-vf", f"select=eq(n\\,{f})", "-vsync", "0", "-frames:v", "1",
                    f"out/chk/f{i}.png"], check=True)
imgs = [Image.open(f"out/chk/f{i}.png").resize((640, 360)) for i in range(len(frames))]
sheet = Image.new("RGB", (640 * 3, 360 * 3), "black")
for i, im in enumerate(imgs):
    sheet.paste(im, ((i % 3) * 640, (i // 3) * 360))
sheet.save("out/chk/sheet.png")
print("ok", sheet.size, "frames(s):", [round(f/30, 1) for f in frames])
