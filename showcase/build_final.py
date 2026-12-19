# -*- coding: utf-8 -*-
"""Final assembly: concat all shots per out/plan_<timeline>.json -> synth music -> final MP4."""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out")

ap = argparse.ArgumentParser()
ap.add_argument("--timeline", default="timeline_v2.json")
args = ap.parse_args()
TL = json.load(open(os.path.join(ROOT, args.timeline), encoding="utf-8"))
plan_path = os.path.join(OUT, f"plan_{os.path.splitext(args.timeline)[0]}.json")
plan = json.load(open(plan_path, encoding="utf-8"))

# 1. verify all shots exist & count frames
total = 0
lines = []
for f, at in plan:
    p = os.path.join(ROOT, f)
    if not os.path.exists(p):
        sys.exit(f"missing shot: {f}")
    r = subprocess.run(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
                        "-show_entries","stream=nb_read_frames","-of","json",p],
                       capture_output=True, text=True)
    n = int(json.loads(r.stdout)["streams"][0]["nb_read_frames"])
    total += n
    lines.append(f"file '{os.path.abspath(p)}'")

# expected frames from timeline structure
CARD_DUR = TL.get("cardDur", 1.0)
SEG_DUR = TL.get("segDur", 3.0)
DEMO_DUR = TL.get("demoDur", 13.0)
expect = round(TL["opening"]["dur"]*30)
for r in TL["rounds"]:
    expect += round(CARD_DUR*30) + round(SEG_DUR*30)
    if "demo" in r:
        expect += round(DEMO_DUR*30)
expect += round(TL["tease"]["dur"]*30) + round(TL["flash"]["dur"]*30) + round(TL["ending"]["dur"]*30)

print(f"total frames: {total} (expect {expect})")
if total != expect:
    sys.exit("frame count mismatch!")

concat_list = os.path.join(OUT, "concat.txt")
open(concat_list, "w", encoding="utf-8").write("\n".join(lines))

# 2. concat video
silent = os.path.join(OUT, "silent.mp4")
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",concat_list,"-c","copy",silent], check=True)

# 3. synth audio (music only, no narration)
subprocess.run([sys.executable, os.path.join(ROOT, "synth_audio.py"), args.timeline], check=True)

# 4. mux + final encode (2-pass ~3.4 Mbps)
final = os.path.join(os.path.dirname(ROOT), TL.get("final", "DataShine演示视频.mp4"))
rate = "3400k"
stats = os.path.join(OUT, "2pass.log")
for pass_ in (1, 2):
    cmd = ["ffmpeg","-y","-loglevel","error","-i",silent,"-i",os.path.join(OUT,"audio_mix.wav"),
           "-c:v","libx264","-b:v",rate,"-maxrate",rate,"-bufsize","6800k",
           "-pass",str(pass_),"-passlogfile",stats,
           "-c:a","aac","-b:a","192k","-ar","48000",
           "-pix_fmt","yuv420p","-movflags","+faststart","-shortest",final]
    subprocess.run(cmd, check=True)

size = os.path.getsize(final)/1048576
dur = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","json",final],
                     capture_output=True, text=True)
print("final ->", final, f"{size:.1f} MB, {float(json.loads(dur.stdout)['format']['duration']):.2f}s")
