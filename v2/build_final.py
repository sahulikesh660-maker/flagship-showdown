#!/usr/bin/env python3
"""Render the film scene-by-scene (memory-safe), concat, then mux the real audio."""
import os
import subprocess
import sys
import time

P = os.path.dirname(os.path.abspath(__file__))
BOUNDS = [0.0, 4.25, 9.52, 16.05, 21.22, 27.63, 30.75, 36.81, 40.78, 44.47, 48.0]
PY = sys.executable


def run(cmd):
    print("RUN", " ".join(cmd), flush=True)
    rc = subprocess.run(cmd, cwd=P).returncode
    if rc:
        raise SystemExit(f"FAILED ({rc}): {' '.join(cmd)}")
    return rc


t0 = time.time()
for i in range(10):
    a, b = BOUNDS[i], BOUNDS[i + 1]
    out = f"out/chunk_{i:02d}.mp4"
    run([PY, "render_v2.py", "--clip", str(a), str(b), "--scale", "1.0", "--out", out])
    print(f"CHUNK {i + 1}/10 done in {time.time() - t0:.0f}s", flush=True)

with open(os.path.join(P, "out", "concat.txt"), "w") as f:
    for i in range(10):
        f.write(f"file 'chunk_{i:02d}.mp4'\n")

run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-f", "concat", "-safe", "0",
     "-i", "out/concat.txt", "-c", "copy", "out/video_only.mp4"])
run([PY, "render_v2.py", "--mux", "out/video_only.mp4", "--out", "out/flagship-showdown-v2.mp4"])
print(f"BUILD COMPLETE in {time.time() - t0:.0f}s", flush=True)
