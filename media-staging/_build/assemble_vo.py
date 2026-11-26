#!/usr/bin/env python3
"""Concatenate the timed VO lines into one continuous MP3 and emit exact caption times."""
import json
import os
import subprocess
import wave

OUT = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging"
BUILD = os.path.join(OUT, "_build")
SR = 24000

rows = json.load(open(os.path.join(BUILD, "vo_lines.json")))


def frames_of(path):
    with wave.open(path, "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        return w.readframes(w.getnframes())


pieces = []
timing = []
cursor = 0
for i, r in enumerate(rows):
    wav = os.path.join(BUILD, r["id"] + ".wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", r["path"],
                    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", wav], check=True)
    audio = frames_of(wav)
    start = cursor / SR
    pieces.append(audio)
    cursor += len(audio) // 2
    timing.append({"id": r["id"], "text": r["text"],
                   "start_s": round(start, 2), "end_s": round(cursor / SR, 2)})
    gap = r["gap_after_s"]
    if gap > 0:
        pieces.append(b"\x00\x00" * int(round(gap * SR)))
        cursor += int(round(gap * SR))

full_wav = os.path.join(BUILD, "vo_full.wav")
with wave.open(full_wav, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(b"".join(pieces))

final_mp3 = os.path.join(OUT, "voiceover_hindi_hinglish.mp3")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", full_wav,
                "-c:a", "libmp3lame", "-b:a", "96k", "-ar", str(SR), "-ac", "1",
                final_mp3], check=True)

json.dump({"voice": "hi-IN-MadhurNeural (edge-tts, no sign-in)",
           "rate": "+24%", "pitch": "+5Hz", "total_duration_s": round(cursor / SR, 2),
           "lines": timing},
          open(os.path.join(BUILD, "vo_timing.json"), "w"), indent=2, ensure_ascii=False)
for t in timing:
    print(f"{t['start_s']:6.2f} - {t['end_s']:6.2f}  {t['id']:9s}  {t['text']}")
print("TOTAL", round(cursor / SR, 2), "s")
