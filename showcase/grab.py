# -*- coding: utf-8 -*-
"""Extract frames from segment mp4 -> contact sheet (or single frames)."""
import subprocess, sys, os

def extract(video, times, out_prefix):
    root = os.path.dirname(os.path.abspath(__file__))
    v = os.path.join(root, video)
    outs = []
    for t in times:
        o = os.path.join(root, f"out/{out_prefix}_{t}.jpg")
        subprocess.run(["ffmpeg","-y","-loglevel","error","-ss",str(t),"-i",v,"-frames:v","1","-q:v","2",o], check=True)
        outs.append(o)
    return outs

def sheet(jpgs, out, cols=5, w=480):
    root = os.path.dirname(os.path.abspath(__file__))
    inputs = []
    for f in jpgs:
        inputs += ["-i", os.path.join(root, f)]
    n = len(jpgs)
    fc = ""
    h = round(w*1080/1920)
    for i in range(n):
        fc += f"[{i}:v]scale={w}:{h}[a{i}];"
    rows = (n+cols-1)//cols
    label = "out" if rows == 1 else None
    for r in range(rows):
        row_idxs = list(range(r*cols, min((r+1)*cols, n)))
        row_inputs = "".join(f"[a{i}]" for i in row_idxs)
        lab = "out" if rows == 1 else f"r{r}"
        if len(row_idxs) == 1:
            fc += f"[a{row_idxs[0]}]pad={cols*w}:{h}:(ow-iw)/2:0:color=white[{lab}];"
        else:
            fc += f"{row_inputs}hstack=inputs={len(row_idxs)}[{lab}];"
    if rows > 1:
        fc += "".join(f"[r{r}]" for r in range(rows)) + "vstack=inputs=%d[out]" % rows
    subprocess.run(["ffmpeg","-y","-loglevel","error"]+inputs+["-filter_complex",fc,"-map","[out]","-frames:v","1",os.path.join(root,out)], check=True)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "sheet":
        video, out, times = sys.argv[2], sys.argv[3], sys.argv[4:]
        jpgs = extract(video, [float(t) for t in times], os.path.basename(out))
        sheet(jpgs, out)
        print("sheet ->", out)
    else:
        video, t, out = sys.argv[2], float(sys.argv[3]), sys.argv[4]
        extract(video, [t], os.path.basename(out))
        print("frame ->", out)
