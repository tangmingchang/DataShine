# -*- coding: utf-8 -*-
"""Scan for faint yellow-green blobs (particle suspects) outside known elements."""
import sys
from PIL import Image
import numpy as np

path = sys.argv[1]
img = np.array(Image.open(path).convert("RGB")).astype(int)
h, w, _ = img.shape
r, g, b = img[:,:,0], img[:,:,1], img[:,:,2]
# faint accent: yellowish-green, brighter green channel, muted blue
m = (r > 195) & (g > 220) & (g < 250) & (b > 95) & (b < 225) & (g > r + 8)
# exclude known elements: code window (x<700, y 180-860), underline band (y 425-475), paper bg
m[:int(h*0.16), :] = False
m[int(h*0.80):, :] = False
m[:, :int(w*0.38)] = False  # left 38% (terminal + pill)
ys, xs = np.nonzero(m)
print(f"faint-particle suspect pixels outside known zones: {len(xs)}")
if len(xs):
    from collections import Counter
    cnt = Counter((int(x/60)*60, int(y/60)*60) for x, y in zip(xs, ys))
    for (cx, cy), n in sorted(cnt.items(), key=lambda kv: -kv[1])[:10]:
        print(f"  blob ({cx},{cy}) px={n}")
