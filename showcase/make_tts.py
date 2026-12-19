# -*- coding: utf-8 -*-
"""Generate Chinese narration WAVs via Windows SAPI (Microsoft Huihui)."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))

PS_TMPL = r'''
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice("Microsoft Huihui Desktop")
$s.Rate = 2
$s.SetOutputToWaveFile("{out}")
$s.Speak("{text}")
$s.Dispose()
'''

for item in TL["narration"]:
    out = os.path.join(ROOT, "out", f"vox_{item['id']}.wav")
    if os.path.exists(out):
        continue
    ps = PS_TMPL.format(out=out.replace("\\", "\\\\"), text=item["text"])
    r = subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("TTS FAIL", item["id"], r.stderr[:200]); sys.exit(1)
    print("vox ok:", item["id"])
print("all narration generated")
