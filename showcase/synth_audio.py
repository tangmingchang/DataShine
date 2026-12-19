# -*- coding: utf-8 -*-
"""Music mix for the final video: user-provided BGM (bgm_user.mp3).
Loops/trims to the timeline duration, 1s fade-in, 3.5s fade-out -> out/audio_mix.wav
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
BGM = os.path.join(ROOT, "bgm_user.mp3")
OUT = os.path.join(ROOT, "out")

tl = sys.argv[1] if len(sys.argv) > 1 else "timeline_v2.json"
TL = json.load(open(os.path.join(ROOT, tl), encoding="utf-8"))
DUR = TL["total"]

if not os.path.exists(BGM):
    sys.exit(f"missing user BGM: {BGM}")

fade_out = 3.5
mix = os.path.join(OUT, "audio_mix.wav")
cmd = [
    "ffmpeg", "-y", "-loglevel", "error",
    "-stream_loop", "-1", "-i", BGM,
    "-t", str(DUR),
    "-af", f"afade=t=in:st=0:d=1,afade=t=out:st={DUR - fade_out:.2f}:d={fade_out},volume=0.9",
    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
    mix,
]
subprocess.run(cmd, check=True)
r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","json",mix],
                   capture_output=True, text=True)
print(f"audio -> {mix} ({float(json.loads(r.stdout)['format']['duration']):.2f}s, bgm=user mp3)")
