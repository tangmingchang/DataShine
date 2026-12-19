# -*- coding: utf-8 -*-
"""Detect accent-colored pixels in a frame -> cluster positions (verify no stray particles)."""
import sys
from PIL import Image
import numpy as np

path = sys.argv[1]
img = np.array(Image.open(path).convert("RGB")).astype(int)
h, w, _ = img.shape
# accent D4F542 = (212,245,66); tolerance
m = (np.abs(img[:,:,0]-212)<30) & (np.abs(img[:,:,1]-245)<25) & (np.abs(img[:,:,2]-66)<45)
ys, xs = np.nonzero(m)
print(f"frame: {path}  size: {w}x{h}  accent pixels: {len(xs)}")
if len(xs):
    # cluster coarsely
    from collections import Counter
    cnt = Counter((int(x/80)*80, int(y/80)*80) for x, y in zip(xs, ys))
    for (cx, cy), n in sorted(cnt.items(), key=lambda kv: -kv[1])[:12]:
        # scale coords to 1920x1080 reference
        print(f"  cluster near ({cx*w//1920},{cy*h//1080}) scaled->({cx},{cy}) px={n}")
