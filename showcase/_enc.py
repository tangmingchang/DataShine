# -*- coding: utf-8 -*-
import subprocess, os, json

OUT = "out"
FINAL = os.path.join("..", "DataShine演示视频-2min.mp4")
rate = "3400k"

for p in (1, 2):
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-i", os.path.join(OUT, "silent.mp4"),
           "-i", os.path.join(OUT, "audio_mix.wav"),
           "-c:v", "libx264", "-preset", "medium", "-b:v", rate, "-maxrate", rate,
           "-bufsize", "6800k", "-pass", str(p), "-passlogfile", os.path.join(OUT, "2pass.log"),
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest", FINAL]
    subprocess.run(cmd, check=True)
    print("pass", p, "done", flush=True)

info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
                       "-of", "json", FINAL], capture_output=True, text=True)
d = json.loads(info.stdout)["format"]
print("final:", FINAL, "%.2fs" % float(d["duration"]), "%.1f MB" % (int(d["size"]) / 1048576))
