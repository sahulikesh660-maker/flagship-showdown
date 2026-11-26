#!/usr/bin/env python3
"""Synthesize a continuous ~50s futuristic cinematic electronic music bed (no sign-in, local DSP)."""
import os
import subprocess
import numpy as np

OUT = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging"
SR = 44100
DUR = 50.0
N = int(SR * DUR)
rng = np.random.default_rng(20261126)
t = np.arange(N) / SR
BPM = 120.0
BEAT = 60.0 / BPM          # 0.5s
BAR = BEAT * 4             # 2.0s

L = np.zeros(N, dtype=np.float32)
R = np.zeros(N, dtype=np.float32)


def add(buf, start, sig, gain=1.0, pan=0.0):
    i = int(round(start * SR))
    sig = np.asarray(sig, dtype=np.float32)
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), N - i)
    if n <= 0:
        return
    gl = gain * np.sqrt((1 - pan) / 2)
    gr = gain * np.sqrt((1 + pan) / 2)
    buf[0][i:i + n] += sig[:n] * gl
    buf[1][i:i + n] += sig[:n] * gr


buf = (L, R)


def env(n, attack, decay, sustain=0.0, hold=0.0, curve=4.0):
    a = max(1, int(attack * SR))
    d = max(1, int(decay * SR))
    h = max(0, int(hold * SR))
    total = min(n, a + d + h)
    e = np.zeros(total, dtype=np.float32)
    if a:
        e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if d:
        e[a:a + d] = np.exp(-np.linspace(0, curve, d))
    if h:
        e[a + d:a + d + h] = sustain
    out = np.zeros(n, dtype=np.float32)
    out[:total] = e
    return out


def tone(freq, dur, harmonics=(1.0,), detune=0.0, phase=0.0, vib=0.0):
    n = int(dur * SR)
    x = np.arange(n) / SR
    s = np.zeros(n, dtype=np.float32)
    f = freq * (1 + detune)
    p = 2 * np.pi * f * x + phase
    if vib:
        p += vib * np.sin(2 * np.pi * 5 * x)
    for k, amp in enumerate(harmonics, start=1):
        s += amp * np.sin(p * k + 0.4 * k)
    return s


def kick(dur=0.45, f0=160, f1=48, gain=1.0):
    n = int(dur * SR)
    x = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-x * 22)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-x * 9)
    click = rng.normal(0, 1, n) * np.exp(-x * 220) * 0.18
    return ((body + click) * gain).astype(np.float32)


def noise_slice(dur, bright=True):
    n = int(dur * SR)
    x = rng.normal(0, 1, n).astype(np.float32)
    if bright:
        # one-pole highpass via FFT (fast, no scipy)
        spec = np.fft.rfft(x)
        freqs = np.fft.rfftfreq(n, 1 / SR)
        spec *= (freqs / (freqs + 1800.0))
        x = np.fft.irfft(spec, n).astype(np.float32)
    return x


def hat(dur=0.08, gain=0.5):
    return (noise_slice(dur) * np.exp(-np.linspace(0, 7, int(dur * SR))) * gain).astype(np.float32)


def snare(dur=0.25, gain=0.55):
    n = int(dur * SR)
    x = noise_slice(dur, bright=False) * np.exp(-np.linspace(0, 12, n))
    body = np.sin(2 * np.pi * 185 * np.arange(n) / SR) * np.exp(-np.linspace(0, 20, n)) * 0.4
    return ((x * 0.9 + body) * gain).astype(np.float32)


def pluck(freq, dur, gain=0.5, bright=6):
    harm = tuple(1.0 / (k ** 1.25) for k in range(1, bright + 1))
    return tone(freq, dur, harm) * env(int(dur * SR), 0.004, dur * 0.85) * gain


def pad(freqs, dur, gain=0.25):
    n = int(dur * SR)
    s = np.zeros(n, dtype=np.float32)
    for f in freqs:
        for d in (-0.004, 0.0, 0.004):
            s += tone(f, dur, (1.0, 0.35, 0.12), detune=d) * (1.0 / len(freqs) / 3)
    a = env(n, 0.35, dur * 0.6)
    trem = 1.0 + 0.08 * np.sin(2 * np.pi * 0.7 * np.arange(n) / SR)
    return (s * a * trem * gain).astype(np.float32)


def sidechain(sig, starts, beat_len=BEAT, depth=0.55):
    """Duck sustained elements under each kick for a controlled, punchy low end."""
    g = np.ones(len(sig), dtype=np.float32)
    for st in starts:
        i = int(round(st * SR))
        j = min(len(sig), i + int(0.32 * SR))
        if i < 0 or j <= i:
            continue
        x = np.arange(j - i) / SR
        g[i:j] = np.minimum(g[i:j], (1 - depth) + depth * (1 - np.exp(-x * 11)))
    return sig * g


def delay_send(sig, delay_s, feedback, gain, n=N):
    out = np.zeros(n, dtype=np.float32)
    d = int(delay_s * SR)
    s = np.asarray(sig, dtype=np.float32)
    out[:min(len(s), n)] += s[:min(len(s), n)] * gain
    for fb in (feedback, feedback ** 2, feedback ** 3, feedback ** 4):
        shift = int(d * (1 + 0.0))
        amp = gain * fb
        for k in range(1, 5):
            pos = shift * k
            if pos >= n:
                break
            seg = s[:min(len(s), n - pos)]
            out[pos:pos + len(seg)] += seg * (amp * (feedback ** (k - 1)))
    return out


# ---- chord / note data (F minor cinematic progression) ----
CHORDS = [
    (87.31, [174.61, 207.65, 261.63, 311.13]),   # Fm
    (69.30, [138.59, 174.61, 207.65, 261.63]),   # Db
    (103.83, [155.56, 207.65, 261.63, 311.13]),  # Ab
    (77.78, [155.56, 196.00, 233.08, 311.13]),   # Eb
]
kick_starts = []
KICK = kick()
SNARE = snare()
HAT = hat()

for bar in range(25):
    bstart = bar * BAR
    root, notes = CHORDS[bar % 4]
    # ---- pads, continuous across all bars ----
    add(buf, bstart, pad(notes, BAR * 1.02, gain=0.16 if bar < 4 else 0.22), pan=-0.08)

    # ---- bass line: controlled root/octave/fifth eighths ----
    bass_pat = [1.0, 1.0, 2.0, 1.0, 1.5, 1.0, 2.0, 1.0]
    bass_gain = 0.32 if bar < 4 else (0.42 if bar < 20 else 0.5)
    for i, mul in enumerate(bass_pat):
        st = bstart + i * BEAT / 2
        f = root * mul
        s = tone(f, BEAT * 0.46, (1.0, 0.22, 0.08)) * env(int(BEAT * 0.46 * SR), 0.006, BEAT * 0.42)
        add(buf, st, s * bass_gain)
    # ---- kick ----
    if bar >= 1 and bar < 23:
        for b in range(4):
            st = bstart + b * BEAT
            kick_starts.append(st)
            add(buf, st, KICK * (0.95 if bar < 20 else 1.05))
    elif bar == 23:  # final impact bar
        add(buf, bstart, KICK * 1.15)
    # ---- snare / clap on 2 and 4 ----
    if 4 <= bar < 23:
        for b in (1, 3):
            add(buf, bstart + b * BEAT, SNARE * 0.5, pan=0.05)
    # ---- hats ----
    if bar >= 2:
        step = BEAT / (2 if bar < 20 else 4)
        count = int(BAR / step)
        for i in range(count):
            st = bstart + i * step
            g = 0.16 if i % 2 == 0 else 0.26
            if bar >= 20:
                g = 0.24 if i % 4 == 0 else 0.13
            add(buf, st, HAT * g, pan=0.22 if i % 2 else -0.18)
    # ---- arpeggio (16ths), with echo ----
    if bar >= 1:
        step = BEAT / 4
        for i in range(16):
            st = bstart + i * step
            note = notes[i % len(notes)] * (2 if i in (7, 15) else 1)
            g = 0.12 if bar < 12 else 0.16
            add(buf, st, pluck(note, 0.17, g, 5), pan=0.18 if i % 2 else -0.22)
    # ---- lead melody from the lift ----
    if 12 <= bar < 23:
        mel = [notes[0], notes[1], notes[2], notes[3] * 2, notes[2], notes[1]]
        for i, f in enumerate(mel):
            st = bstart + i * (BEAT / 2)
            s = tone(f, BEAT * 0.48, (1.0, 0.5, 0.28, 0.15)) * env(int(BEAT * 0.48 * SR), 0.008, BEAT * 0.44)
            add(buf, st, s * 0.20, pan=0.12)
    # ---- riser into the climax (last 3 bars) ----
    if 20 <= bar < 23:
        st = bstart
        n = int(BAR * SR)
        x = np.arange(n) / SR
        noise = noise_slice(BAR, bright=False)
        # rising sweep: amplify progressively higher bands by multiplying with a rising chirp
        sweep = np.sin(2 * np.pi * (180 * x + 900 * x * x / BAR))
        r = (noise * 0.5 + sweep * 0.5) * (x / BAR) ** 1.6
        add(buf, st, r * 0.30, pan=0.0)
        # accelerating snare roll
        for i in range(8):
            pos = BAR * (1 - (0.72 ** i))
            add(buf, bstart + pos, SNARE * (0.16 + 0.03 * i), pan=0.15 if i % 2 else -0.15)

# ---- final cinematic impact at 46.0s ----
n_imp = int(2.5 * SR)
x_imp = np.arange(n_imp) / SR
boom = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-x_imp * 3) + 32) / SR) * np.exp(-x_imp * 1.8)
burst = noise_slice(2.5, bright=False) * np.exp(-x_imp * 3.5)
impact = (boom * 0.85 + burst * 0.30).astype(np.float32)
add(buf, 46.0, impact, gain=1.0)
# sustained chord after the hit
add(buf, 46.0, pad(CHORDS[0][1], 3.6, gain=0.32), pan=-0.05)
add(buf, 46.0, tone(87.31, 3.6, (1.0, 0.3, 0.1)) * np.exp(-np.linspace(0, 3.0, int(3.6 * SR))) * 0.3)

# ---- sidechain the low end under kicks (applied to the whole mix gently) ----
for ch in (0, 1):
    buf[ch][:] = sidechain(buf[ch], kick_starts, depth=0.38)

# ---- simple stereo ambience: short feedback delays + FFT reverb tail ----
IR_LEN = int(1.6 * SR)
ir = rng.normal(0, 1, IR_LEN).astype(np.float32) * np.exp(-np.linspace(0, 5.5, IR_LEN))
ir[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
ir_fft = np.fft.rfft(ir, N)
for ch in (0, 1):
    wet = np.fft.irfft(np.fft.rfft(buf[ch]) * ir_fft, N).astype(np.float32)
    buf[ch][:] = buf[ch] + wet * 0.14

# ---- section energy envelope: quiet intro -> groove -> lift -> build -> impact ----
breaks_t = np.array([0, 4, 8, 12, 22, 24, 36, 42, 45.5, 46, 47.5, 50])
breaks_g = np.array([0.42, 0.48, 0.72, 0.78, 0.78, 0.92, 0.94, 0.98, 1.0, 1.0, 0.85, 0.0])
section = np.interp(t, breaks_t, breaks_g).astype(np.float32)

# ---- fade in/out, soft clip, normalize ----
fade_in = int(0.35 * SR)
fade_out = int(1.2 * SR)
for ch in (0, 1):
    buf[ch][:] *= section
    buf[ch][:fade_in] *= np.linspace(0, 1, fade_in)
    buf[ch][-fade_out:] *= np.linspace(1, 0, fade_out)
    buf[ch][:] = np.tanh(buf[ch] * 1.15)

peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
scale = min(1.0, 0.95 / peak)
mix = np.stack([L * scale, R * scale], axis=-1)
mix = np.clip(mix, -0.99, 0.99)
raw = os.path.join(OUT, "_build", "music_raw.wav")
with open(raw, "wb") as f:
    import wave
    w = wave.open(f, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
    w.close()

final = os.path.join(OUT, "music_bed_cinematic_electronic.mp3")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw,
                "-c:a", "libmp3lame", "-b:a", "128k", final], check=True)
print("wrote", final)
