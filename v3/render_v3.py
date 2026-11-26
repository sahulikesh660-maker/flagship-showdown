#!/usr/bin/env python3
"""FLAGSHIP SHOWDOWN v3 — style-sampled dark-card / blue-accent typographic film.

Reuses the v2 deterministic compositor helpers; own brand grammar, six scenes,
music + SFX only (no narration). Pillow + numpy -> FFmpeg. No browser needed.
"""
import os
import subprocess
import sys
import math
import time

import numpy as np
from PIL import Image, ImageDraw

V2 = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/flagship-showdown-v2"
sys.path.insert(0, V2)
import render_v2 as R

PROJ = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/flagship-showdown-v3"
STAG = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging"
R.IMG = os.path.join(PROJ, "assets", "img")
OUT = os.path.join(PROJ, "out", "flagship-showdown-v3.mp4")
W0, H0 = 1080, 1920
FPS, DUR = 30, 48.0

WHITE = (243, 246, 250)
GREY = (142, 152, 166)
DIM = (103, 112, 128)
BLUE = (58, 155, 255)
NAVY = (20, 40, 66)
CARD = (17, 21, 28)
BORDER = (35, 43, 55)
PANEL = (245, 246, 248)
BASE = (8, 9, 12)

SCENES = [
    (0.0, 7.5, "TITANS", "impact"),
    (7.5, 15.5, "DISPLAY", "wipe"),
    (15.5, 23.5, "CAMERA", "push"),
    (23.5, 31.5, "PERFORMANCE", "wipe"),
    (31.5, 39.5, "BATTERY", "flash"),
    (39.5, 48.0, "CHOICE", "impact"),
]

SFX = [
    ("sfx_deep_bass_impact.mp3", 0.0, 0.28),
    ("sfx_digital_whoosh.mp3", 7.5, 0.22),
    ("sfx_mechanical_transition.mp3", 15.5, 0.20),
    ("sfx_camera_shutter.mp3", 23.5, 0.20),
    ("sfx_power_up.mp3", 31.5, 0.20),
    ("sfx_digital_whoosh.mp3", 39.5, 0.20),
    ("sfx_final_cinematic_impact.mp3", 39.5, 0.28),
]


def base():
    return R.make_bg((11, 12, 16), (6, 7, 10), grid=False).copy()


def pill(b, text, y, t, delay=0.0, w=None):
    a = R.appear(t, delay, 0.4)
    s = R.tspr(text, 24, "body", "Medium", WHITE)
    sw = s.width / R.K
    w = w or sw + 36
    h = 48
    ov = Image.new("RGBA", (R.k(w), R.k(h)), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([0, 0, R.k(w) - 1, R.k(h) - 1],
                                         radius=R.k(h / 2), fill=(24, 52, 88, 255))
    b.paste(ov, (R.k(64), R.k(y)), ov)
    R.paste(b, s, 64 + 18, y + 12, alpha=a)


def counter(b, idx, t):
    a = R.appear(t, 0.2, 0.5)
    R.label(b, f"{idx + 1:02d} / 06", 1016, 100, 26, "body", GREY, "rt", alpha=a)


def headline(b, l1, l2, t):
    a = R.appear(t, 0.0, 0.5)
    dy = R.slide(t, 0.0, 0.6, 38)[0]
    R.label(b, l1, 64, 205 + dy, 80, "body", WHITE, weight="Regular", alpha=a)
    a2 = R.appear(t, 0.12, 0.5)
    dy2 = R.slide(t, 0.12, 0.6, 38)[0]
    R.label(b, l2, 64, 300 + dy2, 80, "body", BLUE, weight="Light", alpha=a2)


def kicker(b, text, t, delay=0.22, y=420):
    a = R.appear(t, delay, 0.5)
    R.label(b, text, 64, y, 27, "body", GREY, weight="Regular", alpha=a)


def panel(b, name, x, y, w, h, t, delay=0.35):
    a = R.appear(t, delay, 0.6)
    sc = 0.94 + 0.06 * R.ease((t - delay) / 0.6)
    float_y = math.sin(t * 1.15 + x / 260) * 5
    ov = Image.new("RGBA", (R.k(w), R.k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([0, 0, R.k(w) - 1, R.k(h) - 1], radius=R.k(34), fill=PANEL + (255,))
    b.paste(ov, (R.k(x), R.k(y)), ov)
    im = R.fit_h(name, h - 28)
    iw, ih = im.size
    nw, nh = int(iw * sc), int(ih * sc)
    if nw != iw:
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    R.paste(b, im, x + (w - nw / R.K) / 2, y + 14 + float_y, alpha=a)
    return a


def banner(b, name, y, h, t, delay=0.3, x=64, w=952):
    a = R.appear(t, delay, 0.6)
    im = R.cover(name, w, h)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1],
                                           radius=R.k(28), fill=255)
    b.paste(im, (R.k(x), R.k(y)), mask)
    # soft bottom shade
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for i in range(R.k(90)):
        sd.line([(0, im.height - R.k(90) + i), (im.width, im.height - R.k(90) + i)],
                fill=(4, 6, 10, int(150 * i / R.k(90))))
    sh.putalpha(Image.composite(sh.getchannel("A"), Image.new("L", im.size, 0), mask))
    b.paste(sh, (R.k(x), R.k(y)), sh)
    return a


def spec_card(b, x, y, w, h, brand, big, s1, s2, color, t, delay):
    a = R.appear(t, delay, 0.55)
    dy = R.slide(t, delay, 0.6, 26)[0]
    ov = Image.new("RGBA", (R.k(w), R.k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([0, 0, R.k(w) - 1, R.k(h) - 1], radius=R.k(30),
                        fill=CARD + (255,), outline=BORDER + (255,), width=R.k(2))
    b.paste(ov, (R.k(x), R.k(y + dy)), ov)
    R.label(b, brand, x + 28, y + dy + 26, 27, "body", GREY, weight="Regular", alpha=a)
    bsize = 78
    while bsize > 48 and R.tw(big, bsize, "body", "Regular") > w - 60:
        bsize -= 2
    R.label(b, big, x + 28, y + dy + 74, bsize, "body", WHITE, weight="Regular", alpha=a)
    R.label(b, s1, x + 28, y + dy + 178, 27, "body", color, weight="Medium", alpha=a)
    R.label(b, s2, x + 28, y + dy + 224, 24, "body", GREY, weight="Regular", alpha=a)
    return a


def footer(b, text, t, delay=0.6, color=WHITE, size=33, y=1690):
    a = R.appear(t, delay, 0.5)
    dy = R.slide(t, delay, 0.55, 38)[0]
    w, h = 1000, 100
    ov = Image.new("RGBA", (R.k(w), R.k(h)), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([0, 0, R.k(w) - 1, R.k(h) - 1],
                                         radius=R.k(32), fill=(19, 38, 62, 255))
    b.paste(ov, (R.k(40), R.k(y + dy)), ov)
    R.label(b, text, 540, y + dy + 27, size, "body", color, "ct", weight="Medium", alpha=a)


def source(b, text, y=1852):
    R.label(b, text, 540, y, 21, "body", DIM, "ct", weight="Regular")


def names(b, left, right, t, delay=0.6):
    a = R.appear(t, delay, 0.5)
    R.label(b, left, 64, 952, 29, "body", WHITE, weight="Medium", alpha=a)
    R.label(b, right, 550, 952, 29, "body", WHITE, weight="Medium", alpha=a)


def s1(t, b):
    pill(b, "THE ULTIMATE FLAGSHIP SHOWDOWN", 100, t, 0.04)
    counter(b, 0, t)
    headline(b, "TWO TITANS.", "ONE CROWN.", t)
    kicker(b, "ONE RING TO RULE THEM ALL.", t, 0.3)
    panel(b, "apple_frontback.png", 64, 530, 466, 400, t, 0.35)
    panel(b, "sam_cobalt.png", 550, 530, 466, 400, t, 0.45)
    names(b, "IPHONE 18", "GALAXY S26", t, 0.6)
    R.label(b, "PRO MAX", 64, 996, 24, "body", GREY, weight="Regular", alpha=R.appear(t, 0.7, 0.5))
    R.label(b, "ULTRA", 550, 996, 24, "body", GREY, weight="Regular", alpha=R.appear(t, 0.7, 0.5))
    R.label(b, "ONE TITLE. TWO CONTENDERS.", 540, 1420, 30, "body", GREY, "ct",
            weight="Regular", alpha=R.appear(t, 0.85, 0.5))
    footer(b, "TWO WORLDS. ONE DECISION.", t, 0.9)
    source(b, "OFFICIAL PRODUCT IMAGERY · APPLE / SAMSUNG")
    return b


def s2(t, b):
    pill(b, "01 — DISPLAY", 100, t)
    counter(b, 1, t)
    headline(b, "YOUR WORLD.", "YOUR SCREEN.", t)
    kicker(b, "BOTH 6.9 INCH. BOTH 120HZ. THEN WHAT CHANGES?", t)
    panel(b, "apple_frontback.png", 64, 530, 466, 400, t, 0.35)
    panel(b, "sam_front.png", 550, 530, 466, 400, t, 0.45)
    spec_card(b, 64, 990, 466, 300, "APPLE", '6.9"', "Super Retina XDR", "OLED · 120Hz", BLUE, t, 0.45)
    spec_card(b, 550, 990, 466, 300, "SAMSUNG", '6.9"', "Dynamic AMOLED 2X", "QHD+ · 120Hz", BLUE, t, 0.55)
    R.label(b, "BOTH 120HZ · THE PANEL MAKES THE DIFFERENCE", 540, 1420, 28, "body", GREY, "ct",
            weight="Regular", alpha=R.appear(t, 0.85, 0.5))
    footer(b, "THE TWIST", t, 0.95)
    source(b, "DISPLAY SPECS · OFFICIAL SOURCES")
    return b


def s3(t, b):
    pill(b, "02 — CAMERA", 100, t)
    counter(b, 2, t)
    headline(b, "MEGAPIXELS?", "OR MAGIC?", t)
    banner(b, "sam_camera.jpg", 470, 220, t, 0.3)
    spec_card(b, 64, 730, 466, 300, "APPLE", "48MP", "iPhone Pro Fusion", "4x tele · 8x optical-quality", BLUE, t, 0.4)
    spec_card(b, 550, 730, 466, 300, "SAMSUNG", "200MP", "Galaxy Wide Camera", "5x optical · 10x optical-quality", BLUE, t, 0.5)
    a = R.appear(t, 0.8, 0.5)
    R.label(b, "THE REAL CAMERA TEST", 64, 1080, 46, "body", WHITE, weight="Regular", alpha=a)
    R.label(b, "LOW LIGHT", 64, 1170, 29, "body", GREY, weight="Medium", alpha=a)
    R.label(b, "किसकी रात की तस्वीर बेहतर?", 64, 1214, 26, "deva", GREY, weight="Regular", alpha=a)
    R.label(b, "ZOOM TEST", 64, 1290, 29, "body", GREY, weight="Medium", alpha=a)
    R.label(b, "दूर की डिटेल कौन बचाता है?", 64, 1334, 26, "deva", GREY, weight="Regular", alpha=a)
    R.label(b, "REAL PHOTOS, NOT JUST SPECS.", 540, 1440, 30, "body", GREY, "ct",
            weight="Regular", alpha=R.appear(t, 0.95, 0.5))
    footer(b, "MEGAPIXELS ≠ REAL-WORLD CAMERA WINNER", t, 1.0, size=30)
    source(b, "CAMERA SPECS · OFFICIAL SOURCES · NO SAMPLE CLAIMS")
    return b


def s4(t, b):
    pill(b, "03 — PERFORMANCE", 100, t)
    counter(b, 3, t)
    headline(b, "BUILT TO", "DOMINATE.", t)
    banner(b, "sam_chip.jpg", 470, 220, t, 0.3)
    spec_card(b, 64, 730, 466, 300, "APPLE", "A20 Pro", "Apple Silicon", "Neural Engine · GPU", BLUE, t, 0.4)
    spec_card(b, 550, 730, 466, 300, "SAMSUNG", "Snapdragon", "Customized Elite", "NPU · CPU · GPU", BLUE, t, 0.5)
    a = R.appear(t, 0.8, 0.5)
    R.label(b, "NOT JUST BENCHMARKS.", 64, 1080, 46, "body", WHITE, weight="Regular", alpha=a)
    R.label(b, "Gaming FPS · Heat · Sustained performance · AI processing", 64, 1150, 26,
            "body", GREY, weight="Regular", alpha=a)
    R.label(b, "SUSTAINED > PEAK.", 540, 1440, 30, "body", GREY, "ct",
            weight="Regular", alpha=R.appear(t, 0.95, 0.5))
    footer(b, "REAL-WORLD TEST", t, 1.0, color=BLUE)
    source(b, "NO UNVERIFIED BENCHMARK SCORES")
    return s4_extra(t, b)


def s4_extra(t, b):
    return b


def s5(t, b):
    pill(b, "04 — BATTERY & EXTRAS", 100, t)
    counter(b, 4, t)
    headline(b, "POWER.", "WITHOUT LIMITS.", t)
    banner(b, "sam_battery.jpg", 470, 220, t, 0.3)
    spec_card(b, 64, 730, 466, 300, "APPLE", "43h", "Video playback*", "Apple rated", BLUE, t, 0.4)
    spec_card(b, 550, 730, 466, 300, "SAMSUNG", "31h", "Video playback*", "Samsung rated", BLUE, t, 0.5)
    a = R.appear(t, 0.85, 0.5)
    R.label(b, "S PEN", 64, 1080, 46, "body", WHITE, weight="Regular", alpha=a)
    R.label(b, "Samsung का built-in stylus — एक अलग ही काम करने वाला टूल.", 64, 1140, 25,
            "deva", GREY, weight="Regular", alpha=a)
    R.label(b, "RATED CLAIMS · REAL-WORLD USAGE VARIES.", 540, 1440, 28, "body", GREY, "ct",
            weight="Regular", alpha=R.appear(t, 0.95, 0.5))
    footer(b, "*MANUFACTURER RATED · CONDITIONS VARY", t, 1.0, size=25)
    source(b, "BATTERY CLAIMS · MANUFACTURER DATA")
    return b


def s6(t, b):
    pill(b, "05 — THE CHOICE", 100, t)
    counter(b, 5, t)
    headline(b, "TWO PHILOSOPHIES.", "ONE CHOICE.", t)
    panel(b, "apple_frontback.png", 64, 520, 466, 480, t, 0.35)
    panel(b, "sam_cobalt.png", 550, 520, 466, 480, t, 0.45)
    a = R.appear(t, 0.6, 0.5)
    R.label(b, "IPHONE", 64, 1030, 29, "body", WHITE, weight="Medium", alpha=a)
    R.label(b, "Video · Apple ecosystem", 64, 1074, 25, "body", GREY, weight="Regular", alpha=a)
    R.label(b, "SAMSUNG", 550, 1030, 29, "body", WHITE, weight="Medium", alpha=a)
    R.label(b, "Zoom · S Pen · Privacy Display", 550, 1074, 25, "body", GREY, weight="Regular", alpha=a)
    footer(b, "FOLLOW @YOURTECHPAGE", t, 0.9, color=BLUE)
    R.label(b, "YOUR WINNER?", 540, 1630, 44, "body", WHITE, "ct", weight="Regular",
            alpha=R.appear(t, 0.8, 0.5))
    source(b, "FLAGSHIP SHOWDOWN · EP 01")
    return b


FNS = [s1, s2, s3, s4, s5, s6]


def render_frame(t, scale=1.0):
    R.K = scale
    t = max(0.0, min(t, DUR - 1 / FPS))
    idx = max(i for i, s in enumerate(SCENES) if t >= s[0])
    st, en, nm, tr = SCENES[idx]
    img = FNS[idx](t - st, base())
    img = R.apply_trans(img, tr, (t - st) / 0.28)
    gr = R.grains()[int(t * FPS) % len(R.grains())]
    img = Image.alpha_composite(img.convert("RGBA"), gr).convert("RGB")
    return img


def audio_inputs():
    cmd = ["-i", os.path.join(STAG, "music_bed_cinematic_electronic.mp3")]
    for f, _, _ in SFX:
        cmd += ["-i", os.path.join(STAG, f)]
    return cmd


def audio_chain(offset=1):
    mu = offset
    p = [f"[{mu}:a]atrim=0:48,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=0.58[mu]"]
    for i, (_, at, gain) in enumerate(SFX):
        ms = int(at * 1000)
        p.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=%.3f,adelay=%d|%d[s%d]" %
                 (offset + 1 + i, gain, ms, ms, i))
    p.append("[mu]" + "".join(f"[s{i}]" for i in range(len(SFX))) +
             f"amix=inputs={1 + len(SFX)}:duration=first:dropout_transition=0:normalize=0[mix0]")
    p.append("[mix0]loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.87,volume=0.78[aout]")
    return p


def encode(t0, t1, out, scale, with_audio):
    R.K = scale
    n = int(round((t1 - t0) * FPS))
    w, h = R.k(W0), R.k(H0)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-"]
    if with_audio:
        cmd += audio_inputs()
    cmd += ["-map", "0:v"]
    if with_audio:
        cmd += ["-map", "[aout]", "-filter_complex", ";".join(audio_chain(1))]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]
    if with_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-an"]
    cmd.append(out)
    print("ffmpeg:", " ".join(cmd[:10]), "...", flush=True)
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    tstart = time.time()
    try:
        for i in range(n):
            p.stdin.write(render_frame(t0 + i / FPS, scale).tobytes())
            if i % 150 == 0:
                print(f"frame {i}/{n} {time.time()-tstart:.1f}s", flush=True)
        p.stdin.close()
        rc = p.wait()
    except Exception as e:
        p.kill(); raise e
    print(f"done in {time.time()-tstart:.1f}s -> {out} ({os.path.getsize(out)} bytes, exit {rc})", flush=True)
    return rc


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--clip", nargs=2, type=float, default=None)
    ap.add_argument("--mux", default=None)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    os.makedirs(os.path.join(PROJ, "qc"), exist_ok=True)
    os.makedirs(os.path.join(PROJ, "out"), exist_ok=True)
    if a.stills:
        for s in a.stills.split(","):
            t = float(s)
            f = os.path.join(PROJ, "qc", f"still_{t:05.2f}.png")
            render_frame(t, a.scale).save(f)
            print(f, flush=True)
        return
    if a.clip:
        encode(a.clip[0], a.clip[1], a.out or os.path.join(PROJ, "qc", "clip.mp4"), a.scale, False)
        return
    if a.mux:
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-i", a.mux] + audio_inputs()
        cmd += ["-map", "0:v", "-map", "[aout]", "-filter_complex", ";".join(audio_chain(1)),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", a.out or OUT]
        rc = subprocess.run(cmd).returncode
        print("mux exit", rc, flush=True)
        sys.exit(rc)


if __name__ == "__main__":
    main()
