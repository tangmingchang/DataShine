# -*- coding: utf-8 -*-
"""Render shots per timeline (default timeline.json; pass timeline_v2.json for the 3-min cut).
Targets: space-separated keys like `open r01 r03 tease flash end`, or `demos` / `missing`.
Plan is written to out/plan_<timeline-stem>.json with (file, start) entries.
"""
import argparse, json, os, subprocess, sys, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))

ap = argparse.ArgumentParser()
ap.add_argument("--timeline", default="timeline.json")
ap.add_argument("targets", nargs="*")
args = ap.parse_args()
TL = json.load(open(os.path.join(ROOT, args.timeline), encoding="utf-8"))
only = set(args.targets) if args.targets else None

plan_name = f"plan_{os.path.splitext(args.timeline)[0]}.json"

def enc(s):
    return urllib.parse.quote(str(s), safe="")

# ---- build shot list: (key, page, dur, t0, speed, query, start, outfile) ----
shots = []

def add_shot(key, page, dur, out, t0=0, speed=1, query="", start=0.0):
    shots.append(dict(key=key, page=page, dur=dur, out=out, t0=t0, speed=speed, query=query, start=start))

op, od = TL["opening"]["start"], TL["opening"]["dur"]
add_shot("open", TL["opening"]["file"], od, "out/opening.mp4", start=op)

CARD_DUR = TL.get("cardDur", 1.0)
SEG_DUR = TL.get("segDur", 3.0)
DEMO_DUR = TL.get("demoDur", 13.0)
DEMO_SPEED = TL.get("demoSpeed", 1.0)
TOTAL_ROUNDS = len(TL["rounds"])
t_cur = op + od
for r in TL["rounds"]:
    k = r["k"]
    key = f"r{k:02d}"
    qs = f"l1={enc(r['line1'])}&kw={enc(r['kw'])}&accent={enc(r['accent'])}&layout={r['layout']}&idx={k:02d}&total={TOTAL_ROUNDS}"
    add_shot(f"{key}_card", "card.html", CARD_DUR, f"out/{key}_card.mp4", query=qs, start=t_cur)
    add_shot(f"{key}_seg", r["seg"], SEG_DUR, f"out/{key}_seg.mp4", t0=r["t0"], speed=r["speed"], start=t_cur+CARD_DUR)
    if "demo" in r:
        add_shot(f"{key}_demo", r["demo"], DEMO_DUR, f"out/{key}_demo.mp4", speed=DEMO_SPEED,
                 start=t_cur+CARD_DUR+SEG_DUR)
    t_cur += CARD_DUR + SEG_DUR + (DEMO_DUR if "demo" in r else 0)

p = TL["tease"]["params"]
qs = f"l1={enc(p['l1'])}&kw={enc(p['kw'])}&accent={enc(p['accent'])}&layout={p['layout']}&idx={enc(p['idx'])}&total={enc(p['total'])}"
add_shot("tease", TL["tease"]["file"], TL["tease"]["dur"], "out/tease_card.mp4", query=qs, start=TL["tease"]["start"])
add_shot("flash", TL["flash"]["file"], TL["flash"]["dur"], "out/flash.mp4", start=TL["flash"]["start"])
add_shot("end", TL["ending"]["file"], TL["ending"]["dur"], "out/ending.mp4", start=TL["ending"]["start"])

# ---- filter ----
def wanted(s):
    if only is None: return True
    if "all" in only: return True
    if "demos" in only and s["key"].endswith("_demo"): return True
    if "segs" in only and s["key"].endswith("_seg"): return True
    if "cards" in only and s["key"].endswith("_card"): return True
    if "missing" in only and not os.path.exists(os.path.join(ROOT, s["out"])): return True
    base = s["key"].rsplit("_", 1)[0]
    return s["key"] in only or base in only

todo = [s for s in shots if wanted(s)]
print(f"shots to render: {len(todo)} / {len(shots)}")
for s in todo:
    cmd = [sys.executable, os.path.join(ROOT, "render_segment.py"),
           "--page", s["page"], "--dur", str(s["dur"]), "--t0", str(s["t0"]),
           "--speed", str(s["speed"]), "--out", s["out"]]
    if s["query"]:
        cmd += ["--query", s["query"]]
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        sys.exit(f"FAILED: {s['out']}")

# ---- merge plan ----
plan_path = os.path.join(ROOT, "out", plan_name)
existing = {}
if os.path.exists(plan_path):
    for f, at in json.load(open(plan_path, encoding="utf-8")):
        existing[f] = at
for s in shots:   # full structure (not only rendered) keeps plan complete
    existing[s["out"]] = s["start"]
plan = sorted(existing.items(), key=lambda kv: kv[1])
json.dump(plan, open(plan_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"plan: {len(plan)} shots ->", plan_path)
