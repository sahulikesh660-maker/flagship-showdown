#!/usr/bin/env python3
"""Chunked, memory-safe build: 6 scenes -> concat -> music/SFX mux -> compact."""
import os
import subprocess
import sys
import time

P = os.path.dirname(os.path.abspath(__file__))
BOUNDS = [0.0, 7.5, 15.5, 23.5, 31.5, 39.5, 48.0]
PY = sys.executable


def run(cmd):
    print("RUN", " ".join(cmd), flush=True)
    rc = subprocess.run(cmd, cwd=P).returncode
    if rc:
        raise SystemExit(f"FAILED ({rc}): {' '.join(cmd)}")


t0 = time.time()
for i in range(6):
    run([PY, "render_v3.py", "--clip", str(BOUNDS[i]), str(BOUNDS[i + 1]),
         "--scale", "1.0", "--out", f"out/chunk_{i}.mp4"])
    print(f"CHUNK {i + 1}/6 done in {time.time() - t0:.0f}s", flush=True)

with open(os.path.join(P, "out", "concat.txt"), "w") as f:
    for i in range(6):
        f.write(f"file 'chunk_{i}.mp4'\n")

run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-f", "concat", "-safe", "0",
     "-i", "out/concat.txt", "-c", "copy", "out/video_only.mp4"])
run([PY, "render_v3.py", "--mux", "out/video_only.mp4", "--out", "out/raw_final.mp4"])
run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-i", "out/raw_final.mp4",
     "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
     "-c:a", "copy", "out/flagship-showdown-v3.mp4"])
for f in ["out/chunk_0.mp4", "out/chunk_1.mp4", "out/chunk_2.mp4", "out/chunk_3.mp4",
          "out/chunk_4.mp4", "out/chunk_5.mp4", "out/video_only.mp4", "out/raw_final.mp4",
          "out/concat.txt"]:
    try:
        os.remove(os.path.join(P, f))
    except OSError:
        pass
print(f"BUILD COMPLETE in {time.time() - t0:.0f}s", flush=True)
