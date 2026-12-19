# -*- coding: utf-8 -*-
import json
p = "timeline_2min.json"
d = json.load(open(p, encoding="utf-8"))
for r in d["rounds"]:
    r["speed"] = 2.5
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("seg speeds:", [r["speed"] for r in d["rounds"]])
