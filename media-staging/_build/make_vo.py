#!/usr/bin/env python3
"""Generate the Hindi/Hinglish voiceover, line by line, with no sign-in (edge-tts)."""
import asyncio
import json
import os
import subprocess

import edge_tts

OUT = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging"
LINES = os.path.join(OUT, "_build", "voice_lines")
os.makedirs(LINES, exist_ok=True)

VOICE = "hi-IN-MadhurNeural"
RATE = "+24%"
PITCH = "+5Hz"
VOLUME = "+0%"

LINES_TEXT = [
    ("hook",       "200MP vs iPhone! Camera king kaun?"),
    ("setup",      "Dono flagship. Dono statement. Ab comparison shuru."),
    ("camera",     "Camera: official figures, sensor aur processing. Low light yahi asli test hai."),
    ("gaming",     "Gaming: high refresh, powerful chip, aur cooling. Stable speed?"),
    ("battery",    "Battery: official capacity aur fast charging. Numbers official, verdict practical."),
    ("display",    "Display: crisp, bright, buttery smooth."),
    ("features",   "Features: AI tools, updates, aur ecosystem. Chhoti cheezein, bada farq."),
    ("value",      "Ab asli sawaal: itne paise dena worth it hai?"),
    ("verdict",    "Value? Aapka budget, aapka use."),
    ("close",      "A ya B? Comment karo aur follow karo."),
]

GAPS = [0.15, 0.28, 0.28, 0.28, 0.28, 0.28, 0.28, 0.28, 0.28]


async def synth(item):
    lid, text = item
    path = os.path.join(LINES, lid + ".mp3")
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH, volume=VOLUME)
    await comm.save(path)
    return lid, text, path


def duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


async def main():
    results = await asyncio.gather(*(synth(x) for x in LINES_TEXT))
    rows = []
    for (lid, text, path), gap in zip(results, GAPS + [0.0]):
        rows.append({"id": lid, "text": text, "path": path,
                     "duration_s": round(duration(path), 3), "gap_after_s": gap})
    with open(os.path.join(OUT, "_build", "vo_lines.json"), "w") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    total = sum(r["duration_s"] + r["gap_after_s"] for r in rows)
    for r in rows:
        print(f"{r['id']:9s} {r['duration_s']:5.2f}s  {r['gap_after_s']:.2f}  {r['text']}")
    print(f"TOTAL (approx, incl. gaps): {total:.2f}s")


asyncio.run(main())
