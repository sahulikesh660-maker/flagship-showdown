#!/usr/bin/env python3
"""Synthesize the three SFX the cached Openverse/bundled library did not cover."""
import os
import subprocess
import wave

import numpy as np

OUT = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging"
SR = 44100
rng = np.random.default_rng(77)


def save(name, sig):
    sig = np.asarray(sig, dtype=np.float32)
    peak = np.max(np.abs(sig)) or 1.0
    sig = sig * (0.89 / peak)
    wav = os.path.join(OUT, "_build", name + ".wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((sig * 32767).astype("<i2").tobytes())
    mp3 = os.path.join(OUT, name + ".mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav,
                    "-c:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    print(name, len(sig) / SR, "s ->", mp3)


def click(start, dur, gain, n_total):
    n = int(dur * SR)
    s = rng.normal(0, 1, n).astype(np.float32) * np.exp(-np.linspace(0, 16, n))
    ring = np.sin(2 * np.pi * 2400 * np.arange(n) / SR) * np.exp(-np.linspace(0, 30, n))
    out = np.zeros(n_total, dtype=np.float32)
    i = int(start * SR)
    out[i:i + n] = (s * 0.7 + ring * 0.3) * gain
    return out


# 1) camera shutter: mirrored clack + two precise clicks + short body
n = int(0.42 * SR)
shutter = np.zeros(n, dtype=np.float32)
shutter += click(0.02, 0.05, 0.85, n)
shutter += click(0.10, 0.06, 1.0, n)
shutter += click(0.18, 0.04, 0.5, n)
x = np.arange(n) / SR
shutter += np.sin(2 * np.pi * 160 * x) * np.exp(-np.linspace(0, 30, n)) * 0.12
save("sfx_camera_shutter", shutter)

# 2) power-up: rising harmonic sweep with a bright final flash
dur = 1.15
n = int(dur * SR)
x = np.arange(n) / SR
phase = 2 * np.pi * np.cumsum(180 + 1100 * (x / dur) ** 2) / SR
power = np.zeros(n, dtype=np.float32)
for k, a in enumerate((1.0, 0.45, 0.22, 0.1), 1):
    power += a * np.sin(phase * k)
env = np.sin(np.pi * np.clip(x / dur, 0, 1)) ** 0.7
power *= env * np.exp(-np.linspace(0, 1.2, n))
power[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))
save("sfx_power_up", power)

# 3) final cinematic impact: sub boom + noise burst + inharmonic metal ring + tail
dur = 2.6
n = int(dur * SR)
x = np.arange(n) / SR
freq = 28 + 95 * np.exp(-x * 4.5)
boom = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-x * 1.5)
noise = rng.normal(0, 1, n).astype(np.float32) * np.exp(-x * 5.0)
ring = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 2.2)
           for f in (311, 523, 741, 1109, 1733))
tail = rng.normal(0, 1, n).astype(np.float32) * np.exp(-x * 1.1) * 0.04
impact = boom * 0.9 + noise * 0.28 + ring * 0.12 + tail
impact[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
save("sfx_final_cinematic_impact", impact)
