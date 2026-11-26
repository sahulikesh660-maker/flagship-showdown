#!/usr/bin/env python3
"""
Flagship Showdown — phone-compatible deterministic fallback renderer.

Renders a 1080x1920 @30fps, 48.0 s vertical film with PIL + numpy, pipes raw RGB
frames to ffmpeg via stdin and mixes the real VO / music / SFX in the same encode.

Every frame is a pure function of time t. All randomness uses fixed per-scene seeds.
No network, no headless browser, no GPU required.

Usage:
  python3 render.py            # full render
  python3 render.py --preview  # fast: 5 sample frames as PNG, no ffmpeg encode
"""

import argparse
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------------------
# Paths & constants
# --------------------------------------------------------------------------------------
ROOT = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai"
STAGING = os.path.join(ROOT, "media-staging")
OUTDIR = os.path.join(ROOT, "flagship-showdown-render")
OUT = os.path.join(OUTDIR, "flagship-showdown-final.mp4")

W, H = 1080, 1920
FPS = 30
DURATION = 48.0
NFRAMES = int(FPS * DURATION)
BW, BH = 360, 640  # low-res field for atmosphere; upscaled per frame

BLACK = (5, 6, 11)
INK = (242, 245, 250)
SILVER = (199, 208, 220)
BLUE = (47, 128, 255)
ORANGE = (255, 122, 26)
MUTED = (154, 167, 184)

VO_SPEED = 48.0 / 49.358  # 0.972493...

# Scene boundaries re-timed to the ten voiceover beats. Times are AFTER the
# VO_SPEED atempo scale, so each visual now sits over its matching spoken line.
SCENES = [
    (0.0, 4.2), (4.2, 9.4), (9.4, 16.0), (16.0, 21.2), (21.2, 27.5),
    (27.5, 30.7), (30.7, 36.8), (36.8, 44.5), (44.5, 48.0),
]
XFADE = 0.30  # short cross-dissolve at each scene boundary (kept seek-safe)

# Ten Hinglish caption lines from media-manifest.md; times scaled by VO_SPEED.
CAPTIONS = [
    (0.00, 4.22, "200MP vs iPhone! Camera king kaun?"),
    (4.37, 9.51, "Dono flagship. Dono statement. Ab comparison shuru."),
    (9.79, 16.22, "Camera: official figures, sensor aur processing. Low light yahi asli test hai."),
    (16.50, 21.54, "Gaming: high refresh, powerful chip, aur cooling. Stable speed?"),
    (21.82, 28.13, "Battery: official capacity aur fast charging. Numbers official, verdict practical."),
    (28.41, 31.34, "Display: crisp, bright, buttery smooth."),
    (31.62, 37.57, "Features: AI tools, updates, aur ecosystem. Chhoti cheezein, bada farq."),
    (37.85, 41.65, "Ab asli sawaal: itne paise dena worth it hai?"),
    (41.93, 45.45, "Value? Aapka budget, aapka use."),
    (45.73, 49.36, "A ya B? Comment karo aur follow karo."),
]
CAPTIONS = [(a * VO_SPEED, min(b * VO_SPEED, DURATION), s) for a, b, s in CAPTIONS]

SFX = [
    ("sfx_deep_bass_impact.mp3", 0.0, 0.24),
    ("sfx_digital_whoosh.mp3", 3.0, 0.20),
    ("sfx_mechanical_transition.mp3", 7.0, 0.18),
    ("sfx_camera_shutter.mp3", 9.5, 0.22),
    ("sfx_power_up.mp3", 13.0, 0.20),
    ("sfx_precision_ui_beep.mp3", 28.0, 0.18),
    ("sfx_final_cinematic_impact.mp3", 46.0, 0.30),
]

# --------------------------------------------------------------------------------------
# Caches
# --------------------------------------------------------------------------------------
_FONT_CACHE = {}
_TEXT_CACHE = {}
_WRAP_CACHE = {}


def font(size, bold=True):
    key = (int(size), bool(bold))
    if key not in _FONT_CACHE:
        path = "/system/fonts/DroidSans-Bold.ttf" if bold else "/system/fonts/DroidSans.ttf"
        _FONT_CACHE[key] = ImageFont.truetype(path, int(size))
    return _FONT_CACHE[key]


def text_width(s, f):
    k = (s, f.size)
    if k not in _TEXT_CACHE:
        b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), s, font=f)
        _TEXT_CACHE[k] = b[2] - b[0]
    return _TEXT_CACHE[k]


def fit_font(s, max_w, size, min_size=20, bold=True):
    f = font(size, bold)
    while text_width(s, f) > max_w and f.size > min_size:
        f = font(f.size - 2, bold)
    return f


def wrap_text(s, max_w, size, bold=True):
    key = (s, max_w, size, bold)
    if key in _WRAP_CACHE:
        return _WRAP_CACHE[key]
    f = font(size, bold)
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    _WRAP_CACHE[key] = lines
    return lines


def draw_text(img, xy, s, size, color=INK, bold=True, anchor="mm", max_w=None,
              stroke=0, stroke_color=(0, 0, 0), alpha=255, shadow=False):
    """Draw text directly onto an RGB image. Fade is approximated against the dark ground."""
    f = fit_font(s, max_w, size) if max_w else font(size, bold)
    d = ImageDraw.Draw(img)
    a = max(0, min(1, alpha / 255.0))
    bg = np.array(BLACK, dtype=float)
    col = tuple(int(round(c * a + bg[i] * (1 - a))) for i, c in enumerate(color))
    sc = tuple(int(round(c * a + bg[i] * (1 - a))) for i, c in enumerate(stroke_color))
    if shadow:
        d.text((xy[0] + 3, xy[1] + 4), s, font=f, fill=(0, 0, 0), anchor=anchor,
               stroke_width=stroke, stroke_fill=(0, 0, 0))
    d.text(xy, s, font=f, fill=col, anchor=anchor, stroke_width=stroke, stroke_fill=sc)


def fade(u, a, b):
    """Smooth 0->1 ramp between local times a and b."""
    if u <= a:
        return 0.0
    if u >= b:
        return 1.0
    x = (u - a) / (b - a)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_inout(x):
    x = min(1.0, max(0.0, x))
    return -0.5 * (math.cos(math.pi * x) - 1)


def back_out(x):
    x = min(1.0, max(0.0, x))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# --------------------------------------------------------------------------------------
# Atmosphere (low-res analytic field, upscaled once per frame)
# --------------------------------------------------------------------------------------
YY, XX = np.mgrid[0:BH, 0:BW].astype(np.float32)


def atmos(glows, streaks=()):
    """glows: list of (cx, cy, radius, rgb, intensity) in low-res coordinates."""
    a = np.zeros((BH, BW, 3), np.float32)
    a[:] = np.array(BLACK, np.float32)
    for cx, cy, r, rgb, intensity in glows:
        d2 = (XX - cx) ** 2 + (YY - cy) ** 2
        g = np.exp(-d2 / (2.0 * r * r)) * intensity * 0.38
        a += g[:, :, None] * np.array(rgb, np.float32)
    for cx, cy, rx, ry, ang, rgb, intensity in streaks:
        # cheap elongated glow
        ca, sa = math.cos(ang), math.sin(ang)
        dx, dy = XX - cx, YY - cy
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        g = np.exp(-0.5 * ((u / rx) ** 2 + (v / ry) ** 2)) * intensity * 0.45
        a += g[:, :, None] * np.array(rgb, np.float32)
    # vignette
    nx = (XX / BW - 0.5) * 2
    ny = (YY / BH - 0.5) * 2
    vig = 1.0 - 0.28 * np.clip(nx * nx + ny * ny, 0, 2) / 2
    a *= vig[:, :, None]
    out = np.clip(a, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB").resize((W, H), Image.Resampling.BICUBIC)


# --------------------------------------------------------------------------------------
# Sprite helpers
# --------------------------------------------------------------------------------------
def feather_mask(w, h, inner=0.72, outer=1.04):
    """Soft elliptical mask so rectangular photos melt into the black ground."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    r = np.sqrt(nx * nx + ny * ny)
    m = np.clip((outer - r) / (outer - inner), 0, 1)
    return Image.fromarray((m * 255).astype(np.uint8), "L")


def trapezoid(img, yaw, pitch=0.0):
    """Cheap 3D yaw/pitch: map a trapezoid onto the source rectangle."""
    w, h = img.size
    yf = max(0.55, 1.0 - abs(yaw) * 0.011)
    pf = max(0.55, 1.0 - abs(pitch) * 0.011)
    dx = (w - w * yf) / 2
    dy = (h - h * pf) / 2
    if yaw >= 0:
        tl, tr = dx * 2, w
    else:
        tl, tr = 0, w - dx * 2
    quad = (tl, dy, tr, dy, w - dx * 2, h - dy, dx * 2, h - dy)
    return img.transform((w, h), Image.Transform.QUAD, quad,
                         resample=Image.Resampling.BICUBIC)


def place(img, cx, cy, w, h, yaw=0.0, roll=0.0, alpha=255, feather=False,
          base_scale_cache=None):
    """Scale, fake-3D, rotate and alpha-composite a sprite centred at (cx,cy)."""
    w, h = int(w), int(h)
    if w < 2 or h < 2:
        return
    src = img.resize((w, h), Image.Resampling.BICUBIC)
    src = trapezoid(src, yaw)
    if abs(roll) > 0.05:
        src = src.rotate(roll, resample=Image.Resampling.BICUBIC, expand=True)
    if feather:
        m = feather_mask(src.width, src.height)
        if alpha != 255:
            m = m.point(lambda p: p * alpha // 255)
        src.putalpha(m)
    elif src.mode == "RGBA":
        if alpha != 255:
            a = src.getchannel("A").point(lambda p: p * alpha // 255)
            src.putalpha(a)
    elif alpha != 255:
        src = src.convert("RGBA")
        src.putalpha(src.getchannel("A").point(lambda p: p * alpha // 255))
    # local compositing only: crop target region
    x0, y0 = int(cx - src.width / 2), int(cy - src.height / 2)
    if x0 >= W or y0 >= H or x0 + src.width <= 0 or y0 + src.height <= 0:
        return
    IMG.alpha_composite(src, (x0, y0))


def overlay():
    global OVERLAY, OD
    OVERLAY = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    OD = ImageDraw.Draw(OVERLAY)


def flush_overlay(img):
    img.alpha_composite(OVERLAY)


def ring(cx, cy, r, color, width=4, alpha=200):
    OD.ellipse((cx - r, cy - r * 0.62, cx + r, cy + r * 0.62),
               outline=color + (int(alpha),), width=max(1, int(width)))


def trail(points, color, alpha=180, width=5):
    for i in range(len(points) - 1):
        a = alpha * (i + 1) / len(points)
        OD.line((points[i], points[i + 1]), fill=color + (int(a),), width=width)


def particle_burst(seed, count, cx, cy, local_t, t0, life=1.4, speed=320,
                   colors=None, size=5):
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0, 2 * math.pi, count)
    sp = rng.uniform(0.25, 1.0, count) * speed
    delay = rng.uniform(0, 0.35, count)
    sz = rng.uniform(0.5, 1.5, count) * size
    if colors is None:
        colors = [SILVER, BLUE, ORANGE]
    for i in range(count):
        age = local_t - delay[i]
        if age < 0 or age > life:
            continue
        k = age / life
        x = cx + math.cos(ang[i]) * sp[i] * age
        y = cy + math.sin(ang[i]) * sp[i] * age * 0.75 + 120 * k * k
        a = int(255 * (1 - k) ** 1.5)
        s = max(1, sz[i] * (1 - 0.4 * k))
        OD.ellipse((x - s, y - s, x + s, y + s), fill=colors[i % len(colors)] + (a,))


def rounded_panel(box, fill, outline=None, width=3, radius=18, alpha=255):
    OD.rounded_rectangle(box, radius=radius, fill=fill + (int(alpha),),
                         outline=(outline + (int(alpha),)) if outline else None,
                         width=width)


def glow_line(x1, y1, x2, y2, color, alpha=200, width=3):
    OD.line((x1, y1, x2, y2), fill=color + (int(alpha),), width=width)


# --------------------------------------------------------------------------------------
# Assets
# --------------------------------------------------------------------------------------
class Assets:
    def __init__(self):
        p = lambda f: os.path.join(STAGING, f)
        self.apple_hero = Image.open(p("apple_iphone18pro_hero_official.webp")).convert("RGB")
        self.apple_cam = Image.open(p("apple_iphone18pro_camera_official.jpg")).convert("RGB")
        self.oppo_prod = Image.open(p("oppo_findx10promax_product_official.png")).convert("RGBA")
        self.oppo_cam = Image.open(p("oppo_findx10promax_camera_official.webp")).convert("RGBA")
        # cut the empty black border of the Apple hero a little
        self.apple_hero = self.apple_hero.crop((70, 120, 1130, 470))
        # pre-scale to manageable source sizes (cached)
        self.apple_hero_s = self._scale(self.apple_hero, 900)
        self.apple_cam_s = self._scale(self.apple_cam, 700)
        self.oppo_prod_s = self._scale(self.oppo_prod, 560)
        self.oppo_cam_s = self._scale(self.oppo_cam, 640)

    @staticmethod
    def _scale(im, maxdim):
        w, h = im.size
        k = min(1.0, maxdim / max(w, h))
        return im.resize((max(1, int(w * k)), max(1, int(h * k))), Image.Resampling.LANCZOS)


# --------------------------------------------------------------------------------------
# Shared caption / tiny-print layer
# --------------------------------------------------------------------------------------
def draw_caption(img, t):
    active = [c for c in CAPTIONS if c[0] <= t < c[1]]
    if not active:
        return
    # at most two lines at a time; choose the most recently started line
    s = active[-1][2]
    lines = wrap_text(s, 840, 42, bold=True)
    lines = lines[:2]
    size = 42
    while len(lines) > 2 or any(text_width(l, font(size, True)) > 840 for l in lines):
        size -= 2
        lines = wrap_text(s, 840, size, bold=True)[:2]
        if size < 28:
            break
    y0 = 1592 - (len(lines) - 1) * 26
    for i, line in enumerate(lines):
        draw_text(img, (540, y0 + i * 52), line, size, INK, True,
                  stroke=4, stroke_color=(0, 0, 0), shadow=True)


def tiny(img, s, y, color=MUTED, size=25):
    draw_text(img, (540, y), s, size, color, False, max_w=880)


# --------------------------------------------------------------------------------------
# Scenes
# --------------------------------------------------------------------------------------
def scene_hook(img, A, t, u):
    a = atmos([
        (110, 330 + 60 * u, 150, BLUE, 0.42 + 0.14 * u),
        (255, 320 - 40 * u, 140, ORANGE, 0.38 + 0.18 * u),
        (180, 470, 220, SILVER, 0.10),
    ], [(175, 210, 110, 24, -0.5, SILVER, 0.10)])
    img.paste(a)
    overlay()
    # moving light trails behind the phones
    for k in range(3):
        pts = []
        for j in range(8):
            q = j / 7
            pts.append((int(270 - 120 * q + 40 * k), int(560 - 260 * q + 30 * k * u)))
        trail(pts, BLUE if k != 1 else ORANGE, 90, 3)
    # phones fly toward camera
    s = 0.86 + 0.24 * ease_inout(u)
    pa = 0.88 + 0.12 * ease_out(u * 1.5)
    place(A.apple_cam_s, 415 - 45 * u, 850 + 100 * (1 - u),
          660 * s, 430 * s, yaw=-22 + 12 * u, roll=-14 + 9 * u,
          alpha=int(255 * pa), feather=True)
    pb = 0.88 + 0.12 * ease_out(u * 1.4)
    place(A.oppo_prod_s, 670 + 30 * u, 880 + 90 * (1 - u),
          480 * s, 600 * s, yaw=20 - 10 * u, roll=13 - 8 * u, alpha=int(255 * pb))
    # collision
    if u > 0.68:
        k = (u - 0.68) / 0.32
        ring(540, 810, 80 + 420 * k, ORANGE, width=8, alpha=200 * (1 - k))
        ring(540, 810, 40 + 260 * k, BLUE, width=5, alpha=220 * (1 - k))
        particle_burst(101, 22, 540, 810, u - 0.68, 0, life=0.9, speed=300, size=5)
    flush_overlay(img)
    draw_text(img, (540, 330), "200MP VS iPHONE", 88, INK, True, max_w=860,
              stroke=2, stroke_color=(0, 0, 0))
    draw_text(img, (540, 452), "KAUN HAI ASLI KING?", 62, SILVER, True, max_w=860,
              stroke=3, stroke_color=(0, 0, 0))
    tiny(img, "OPPO India · 26.11.26", 1705)
    draw_caption(img, t)


def scene_faceoff(img, A, t, u):
    a = atmos([
        (100 + 40 * math.sin(u * math.pi * 2), 320, 180, BLUE, 0.40),
        (260 - 40 * math.sin(u * math.pi * 2), 330, 170, ORANGE, 0.38),
        (180, 470, 230, SILVER, 0.08),
    ])
    img.paste(a)
    overlay()
    dx = 300 + 55 * math.sin(u * math.pi)
    yy = 830 + 36 * math.cos(u * math.pi * 2)
    sc = 0.82 + 0.16 * ease_inout(u)
    place(A.apple_hero_s, 540 - dx, yy,
          520 * sc, 174 * sc, yaw=-18 * math.sin(u * math.pi * 2),
          roll=-4 + 3 * u, feather=True)
    place(A.oppo_prod_s, 540 + dx, yy,
          360 * sc, 450 * sc, yaw=16 * math.sin(u * math.pi * 2), roll=4 - 3 * u)
    # orbiting lens rings between them
    for i in range(3):
        r = 60 + i * 46 + 16 * math.sin(u * math.pi * 2 + i)
        ring(540, yy - 30, r, SILVER, width=3, alpha=110 - i * 25)
    glow_line(540, 620, 540, 1180, SILVER, 70, 3)
    particle_burst(202, 14, 540, yy, u, 0, life=1.6, speed=170, size=3)
    flush_overlay(img)
    draw_text(img, (300, 1400), "iPhone 18 Pro Max", 42, BLUE, True, max_w=430)
    # 32 px at x=790 -> box 615..965, fully inside the 108..972 title-safe band.
    draw_text(img, (790, 1400), "OPPO Find X10 Pro Max", 32, ORANGE, True, max_w=430)
    draw_text(img, (540, 1400), "VS", 66, SILVER, True)
    tiny(img, "26.11.26", 1705)
    draw_caption(img, t)


def scene_camera(img, A, t, u):
    a = atmos([
        (70, 330, 180, ORANGE, 0.40),
        (290, 320, 180, BLUE, 0.38),
        (180, 480, 220, SILVER, 0.07),
    ])
    img.paste(a)
    overlay()
    sep = 28 + 26 * ease_inout(u)
    sc = 0.92 + 0.13 * u
    # two separated panes, continuous counter-rotation
    place(A.oppo_cam_s, 348 - sep, 880 + 20 * math.sin(u * math.pi),
          340 * sc, 374 * sc, yaw=-12 + 24 * u, roll=-3 + 6 * u)
    place(A.apple_cam_s, 735 + sep, 880 - 20 * math.sin(u * math.pi),
          460 * sc, 304 * sc, yaw=12 - 24 * u, roll=3 - 6 * u, feather=True)
    # zoom rings counter-rotating (ellipses with sweeping arcs)
    for i in range(4):
        rr = 110 + i * 58 + 46 * ((u * 1.3 + i * 0.21) % 1)
        ring(540, 870, rr, BLUE if i % 2 else ORANGE, width=4,
             alpha=150 * (1 - ((u * 1.3 + i * 0.21) % 1)))
    for k in range(2):
        x = 300 - sep if k == 0 else 780 + sep
        glow_line(x, 660, 540, 620, BLUE if k else ORANGE, 90, 2)
        glow_line(x, 1080, 540, 1120, BLUE if k else ORANGE, 70, 2)
    particle_burst(303, 18, 540, 870, u, 0, life=2.0, speed=200, size=4)
    flush_overlay(img)
    draw_text(img, (540, 300), "CAMERA TEST", 94, INK, True, max_w=860, stroke=2)
    draw_text(img, (540, 430), "3×200MP vs 48MP TRIO", 50, SILVER, True, max_w=860)
    # Both callouts shrunk to 28 px: 129..501 and 618..962, inside title-safe.
    draw_text(img, (315, 1390), "OPPO · WIDE + ULTRA + TELE", 28, ORANGE, True, max_w=420)
    draw_text(img, (790, 1390), "APPLE · 48MP f/1.48–f/4.0", 28, BLUE, True, max_w=420)
    tiny(img, "Apple India / OPPO India · 26.11.26", 1705)
    draw_caption(img, t)


def draw_chip(img, cx, cy, size, u):
    overlay()
    half = size / 2
    rounded_panel((cx - half, cy - half, cx + half, cy + half),
                  (38, 48, 66), outline=SILVER, width=5, radius=28, alpha=235)
    rounded_panel((cx - half * 0.66, cy - half * 0.66, cx + half * 0.66, cy + half * 0.66),
                  (20, 30, 50), outline=BLUE, width=3, radius=18, alpha=235)
    for i in range(8):
        x = cx - half + 20 + i * (size - 40) / 7
        a = int(150 * fade(u, 0.1 + i * 0.06, 0.4 + i * 0.06))
        glow_line(x, cy - half, x, cy - half - 26, BLUE, a, 3)
        glow_line(x, cy + half, x, cy + half + 26, BLUE, a, 3)
    for i in range(4):
        rr = 22 + i * 16
        OD.regular_polygon((cx, cy, rr), 6, rotation=i * 15,
                           fill=None, outline=SILVER + (120,), width=2)
    flush_overlay(img)


def gauge(img, x0, x1, y, p, color, label, label_y):
    overlay()
    rounded_panel((x0, y, x1, y + 26), (26, 34, 48), outline=(70, 84, 104), radius=13)
    if p > 0:
        rounded_panel((x0 + 3, y + 3, x0 + 3 + (x1 - x0 - 6) * p, y + 23),
                      color, radius=11, alpha=235)
    for i in range(12):
        xx = x0 + (x1 - x0) * (i + 1) / 13
        glow_line(xx, y + 30, xx, y + 38, SILVER, 90, 2)
    flush_overlay(img)
    draw_text(img, ((x0 + x1) / 2, label_y), label, 34, color, True, max_w=440)


def scene_perf(img, A, t, u):
    a = atmos([
        (180, 330, 200, BLUE, 0.40),
        (0, 400, 160, ORANGE, 0.28),
        (180, 490, 220, SILVER, 0.08),
    ])
    img.paste(a)
    overlay()
    sz = 320 + 150 * ease_inout(u)
    draw_chip(img, 540, 830, sz, u)
    particle_burst(404, 16, 540, 830, u, 0, life=1.7, speed=190, size=3)
    flush_overlay(img)
    p = ease_out(min(1.0, u * 1.5))
    gauge(img, 130, 950, 1290, p, BLUE, "APPLE · GEEKbench CPU LEAD", 1360)
    gauge(img, 130, 950, 1425, p * 0.97, ORANGE, "OPPO · AnTuTu LEAD", 1490)
    draw_text(img, (540, 300), "POWER VS POWER", 86, INK, True, max_w=860, stroke=2)
    draw_text(img, (540, 430), "A20 PRO vs DIMENSITY 9600 PRO", 46, SILVER, True, max_w=860)
    tiny(img, "91mobiles · 26.11.26", 1705)
    draw_caption(img, t)


def battery_shape(img, cx, cy, w, h, p, rise, u):
    overlay()
    y = cy + (1 - rise) * 200
    rounded_panel((cx - w / 2, y - h / 2, cx + w / 2, y + h / 2),
                  (28, 36, 52), outline=SILVER, width=6, radius=38)
    rounded_panel((cx - 44, y - h / 2 - 26, cx + 44, y - h / 2 + 6),
                  SILVER, radius=10)
    inner_top = y - h / 2 + 30
    inner_bot = y + h / 2 - 30
    fill_top = inner_bot - (inner_bot - inner_top) * p
    rounded_panel((cx - w / 2 + 22, fill_top, cx + w / 2 - 22, inner_bot),
                  BLUE, radius=22, alpha=210)
    for i in range(9):
        yy = inner_top + (inner_bot - inner_top) * (i + 1) / 10
        glow_line(cx - w / 2 + 30, yy, cx + w / 2 - 30, yy, SILVER, 55, 2)
    # snaking energy cable
    pts = []
    for i in range(16):
        q = i / 15
        pts.append((int(cx + w / 2 + 40 + 80 * math.sin(q * math.pi * 2 + u * 3)),
                    int(y - h / 2 + 20 + q * (h - 40))))
    trail(pts, ORANGE, 170, 4)
    flush_overlay(img)
    return y


def scene_battery(img, A, t, u):
    a = atmos([
        (180, 340, 200, BLUE, 0.34),
        (20, 440, 180, ORANGE, 0.22),
        (180, 500, 240, SILVER, 0.07),
    ])
    img.paste(a)
    p = ease_out(min(1.0, u * 1.35))
    rise = ease_out(min(1.0, u * 1.8))
    cy = battery_shape(img, 540, 860, 360, 620, p, rise, u)
    overlay()
    particle_burst(505, 20, 540, cy + 180, u, 0, life=2.2, speed=150, size=4)
    flush_overlay(img)
    draw_text(img, (540, 1210), "8000 mAh", 100, SILVER, True, max_w=860,
              alpha=int(255 * fade(u, 0.22, 0.48)), stroke=2)
    tiny(img, "OPPO India · 26.11.26", 1280)
    draw_text(img, (540, 300), "BATTERY KA BOSS?", 90, INK, True, max_w=860, stroke=2)
    draw_text(img, (540, 1460), "91mobiles PCMark: 20h43m", 40, BLUE, True, max_w=860)
    tiny(img, "91mobiles · 26.11.26", 1510)
    draw_caption(img, t)


def scene_display(img, A, t, u):
    a = atmos([
        (40, 330, 190, ORANGE, 0.30),
        (320, 330, 190, BLUE, 0.42),
        (180, 490, 230, SILVER, 0.08),
    ], [(175, 300 + 180 * ((u * 1.4) % 1), 170, 26, 0.0, SILVER, 0.14)])
    img.paste(a)
    overlay()
    # dark glass panel / macro push
    sc = 1.0 + 0.28 * u
    pw, ph = 760 * sc, 620 * sc
    rounded_panel((540 - pw / 2, 850 - ph / 2, 540 + pw / 2, 850 + ph / 2),
                  (10, 16, 30), outline=(70, 88, 118), width=4, radius=44)
    sw = 540 - pw / 2 + ((u * 1.6) % 1) * pw
    glow_line(sw, 850 - ph / 2 + 40, sw - 180, 850 + ph / 2 - 40, SILVER, 110, 6)
    for i in range(3):
        rr = 170 + 70 * i + 40 * u
        OD.arc((540 - rr, 850 - rr * 0.7, 540 + rr, 850 + rr * 0.7),
               start=-40 + 30 * u, end=140 + 30 * u,
               fill=(BLUE if i % 2 else ORANGE) + (150,), width=5)
    flush_overlay(img)
    place(A.apple_hero_s, 540 - 430 + 30 * u, 1510 - 60 * u, 300, 100,
          yaw=-10, roll=-4, feather=True, alpha=170)
    place(A.oppo_prod_s, 540 + 400 - 30 * u, 1510 - 60 * u, 200, 250,
          yaw=12, roll=4, alpha=170)
    draw_text(img, (540, 300), "PREMIUM FEEL", 92, INK, True, max_w=860, stroke=2)
    draw_text(img, (540, 430), "6.78″ 120Hz vs 6.9″ 120Hz", 50, SILVER, True, max_w=860)
    draw_text(img, (300, 1390), "APPLE · 3000 NITS PEAK", 32, BLUE, True, max_w=420)
    draw_text(img, (790, 1390), "OPPO · 2000 NITS HBM", 32, ORANGE, True, max_w=420)
    tiny(img, "Apple India / OPPO India · 26.11.26", 1705)
    draw_caption(img, t)


def ui_panel(img, cx, cy, w, h, p, color, seed, u):
    overlay()
    z = 0.7 + 0.3 * p
    w, h = w * z, h * z
    rounded_panel((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2),
                  (16, 23, 37), outline=SILVER, width=3, radius=22, alpha=230)
    rng = np.random.default_rng(seed)
    widths = rng.uniform(0.35, 0.9, 6)
    for i in range(6):
        yy = cy - h / 2 + 30 + i * (h - 60) / 6
        ln = w * widths[i] * ease_out(min(1.0, p * 1.6 - i * 0.07))
        rounded_panel((cx - w / 2 + 20, yy, cx - w / 2 + 20 + ln, yy + 12),
                      color, radius=6, alpha=180)
        OD.ellipse((cx + w / 2 - 34, yy - 2, cx + w / 2 - 18, yy + 14),
                   outline=color + (150,), width=2)
    flush_overlay(img)


def scene_smart(img, A, t, u):
    a = atmos([
        (90, 340, 190, BLUE, 0.36),
        (270, 340, 180, ORANGE, 0.26),
        (180, 490, 230, SILVER, 0.07),
    ])
    img.paste(a)
    ps = [ease_out(min(1.0, max(0.0, (u - 0.05 - i * 0.11) * 3.2))) for i in range(3)]
    ui_panel(img, 540 - 330 + 26 * math.sin(u * 3), 890 + 24 * u, 300, 450,
             ps[0], BLUE, 606, u)
    ui_panel(img, 540, 830 + 30 * math.sin(u * 2.2), 330, 520, ps[1], SILVER, 607, u)
    ui_panel(img, 540 + 330 - 26 * math.sin(u * 3), 890 - 24 * u, 300, 450,
             ps[2], ORANGE, 608, u)
    overlay()
    particle_burst(609, 18, 540, 850, u, 0, life=2.4, speed=210, size=4)
    flush_overlay(img)
    draw_text(img, (540, 275), "FEATURES THAT", 76, INK, True, max_w=860, stroke=2)
    draw_text(img, (540, 385), "ACTUALLY MATTER", 76, INK, True, max_w=860, stroke=2)
    draw_text(img, (300, 1465), "iOS 27 · SIRI AI", 36, BLUE, True, max_w=430)
    # 28 px at x=785 -> 609..962, inside the title-safe band.
    draw_text(img, (785, 1465), "ColorOS 17 · AI MIND PILOT", 28, ORANGE, True, max_w=430)
    tiny(img, "Apple India / OPPO India · 26.11.26", 1705)
    draw_caption(img, t)


VERDICT_ROWS = [
    ("Camera", "OPPO", ORANGE),
    ("Video", "APPLE", BLUE),
    ("Performance", "SPLIT", SILVER),
    ("Battery", "OPPO", ORANGE),
    ("Display", "OPPO", ORANGE),
    ("Value", "APPLE", BLUE),
]


def scene_verdict(img, A, t, u):
    a = atmos([
        (180 + 30 * math.sin(u * math.pi * 2), 330, 210, BLUE, 0.34),
        (10, 380, 180, ORANGE, 0.24),
        (180, 500, 240, SILVER, 0.08),
    ])
    img.paste(a)
    overlay()
    sway = 16 * math.sin(u * math.pi * 2)
    rounded_panel((126, 430 + sway, 954, 1360 + sway), (12, 18, 30),
                  outline=SILVER, width=4, radius=26, alpha=215)
    for i, (cat, win, col) in enumerate(VERDICT_ROWS):
        # Tight stagger: with the scene re-timed to 36.8 s, all six rows have
        # settled to the exact same x/box geometry by the 38 s QA frame.
        age = u - (0.005 + i * 0.018)
        if age <= 0:
            continue
        p = back_out(min(1.0, age / 0.055))
        xoff = (1 - p) * 120
        y = 490 + sway + i * 143
        rounded_panel((156 + xoff, y, 924 + xoff, y + 112), (26, 35, 51),
                      outline=(88, 102, 124), width=2, radius=16, alpha=245)
        # chip
        rounded_panel((690 + xoff, y + 20, 894 + xoff, y + 92), col,
                      outline=INK, width=2, radius=13, alpha=215)
        OD.text((792 + xoff, y + 56), win, font=font(38, True),
                fill=(5, 6, 11), anchor="mm")
        OD.text((200 + xoff, y + 56), cat, font=font(40, True),
                fill=INK, anchor="lm")
        OD.line((640 + xoff, y + 24, 640 + xoff, y + 88), fill=SILVER + (120,), width=2)
        if age < 0.35:
            particle_burst(700 + i, 8, 792 + xoff, y + 56, age, 0,
                           life=0.5, speed=130, size=3, colors=[col])
    flush_overlay(img)
    draw_text(img, (540, 1410), "*video: pro workflow, no head-to-head test", 25,
              MUTED, False, max_w=860)
    tiny(img, "Sources: Apple India / OPPO India / 91mobiles · 26.11.26", 1700, size=23)
    draw_caption(img, t)


def scene_final(img, A, t, u):
    a = atmos([
        (80 + 100 * math.sin(u * math.pi * 2), 330, 190, BLUE, 0.42),
        (280 - 100 * math.sin(u * math.pi * 2), 330, 190, ORANGE, 0.40),
        (180, 500, 240, SILVER, 0.08),
    ])
    img.paste(a)
    split = ease_inout(min(1.0, u * 1.5))
    dx = 60 + 300 * split
    sc = 0.80 + 0.18 * math.sin(min(1.0, u) * math.pi)
    place(A.apple_hero_s, 540 - dx, 880 - 30 * math.sin(u * math.pi * 2),
          480 * sc, 160 * sc, yaw=-14 * (1 - split), roll=-5 * (1 - split),
          feather=True)
    place(A.oppo_prod_s, 540 + dx, 880 + 30 * math.sin(u * math.pi * 2),
          330 * sc, 415 * sc, yaw=14 * (1 - split), roll=5 * (1 - split))
    overlay()
    for i in range(3):
        ring(540, 880, 170 + 90 * i + 30 * u, SILVER, width=3, alpha=80 * (1 - u * 0.5))
    # A / B chips land with overshoot
    for k, (lab, col, x) in enumerate([("A", BLUE, 540 - dx), ("B", ORANGE, 540 + dx)]):
        p = back_out(min(1.0, max(0.0, (u - 0.18 - k * 0.06) * 4)))
        s = 0.5 + 0.5 * p
        r = 54 * s
        OD.ellipse((x - r, 1190 - r, x + r, 1190 + r), fill=col + (235,),
                   outline=INK + (235,), width=3)
        OD.text((x, 1190), lab, font=font(int(62 * s), True), fill=(5, 6, 11), anchor="mm")
    particle_burst(808, 18, 540, 900, u, 0, life=2.2, speed=230, size=4)
    flush_overlay(img)
    draw_text(img, (540, 280), "SAB KUCH DEKH LIYA?", 76, INK, True, max_w=860, stroke=2)
    draw_text(img, (540, 405), "YOUR PICK: IPHONE OR OPPO?", 50, SILVER, True, max_w=860)
    draw_text(img, (540, 1390), "COMMENT A OR B", 64, ORANGE, True, max_w=860, stroke=2)
    draw_text(img, (540, 1490), "FOLLOW FOR REAL TECH COMPARISONS", 34, INK, True,
              max_w=860)
    tiny(img, "Imagery: Apple / OPPO (editorial) · SFX: tyops, CC BY 4.0", 1705, size=23)
    draw_caption(img, t)


SCENE_FNS = [scene_hook, scene_faceoff, scene_camera, scene_perf, scene_battery,
             scene_display, scene_smart, scene_verdict, scene_final]


def frame_at(t, A):
    global IMG
    idx = min(8, max(0, next((i for i, (a, b) in enumerate(SCENES) if a <= t < b), 8)))
    t0, t1 = SCENES[idx]
    u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
    img = Image.new("RGBA", (W, H), BLACK + (255,))
    IMG = img
    # Passing absolute t keeps the caption layer locked to the voiceover even
    # while two scenes are being dissolved across a boundary.
    SCENE_FNS[idx](img, A, t, u)
    cur = img.convert("RGB")
    if idx > 0 and (t - t0) < XFADE:
        prev_img = Image.new("RGBA", (W, H), BLACK + (255,))
        IMG = prev_img
        SCENE_FNS[idx - 1](prev_img, A, t, 1.0)
        prev = prev_img.convert("RGB")
        return Image.blend(prev, cur, ease_inout((t - t0) / XFADE))
    return cur


# --------------------------------------------------------------------------------------
# Audio + ffmpeg
# --------------------------------------------------------------------------------------
def audio_inputs():
    """VO = input `offset`, music = offset+1, SFX start at offset+2."""
    cmd = ["-i", os.path.join(STAGING, "voiceover_hindi_hinglish.mp3"),
           "-i", os.path.join(STAGING, "music_bed_cinematic_electronic.mp3")]
    for f, _, _ in SFX:
        cmd += ["-i", os.path.join(STAGING, f)]
    return cmd


def audio_chain_parts(offset=1):
    """VO stretched to 48 s, music ducked under VO, SFX placed, LUFS normalized.

    `offset` is the index of the first audio input (1 when a raw video stream is
    input 0, 0 in audio-only mode).
    """
    vo, mu = offset, offset + 1
    parts = []
    parts.append("[%d:a]atempo=%.6f,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[vo]" % (vo, VO_SPEED))
    parts.append("[%d:a]atrim=0:48,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[mu0]" % mu)
    parts.append("[vo]asplit=2[vo_mix][vo_sc]")
    parts.append("[mu0]volume=0.34[mu1]")
    parts.append("[mu1][vo_sc]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=350:makeup=1[mu2]")
    for i, (_, at, gain) in enumerate(SFX):
        ms = int(at * 1000)
        parts.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=%.3f,adelay=%d|%d[s%d]" %
                     (offset + 2 + i, gain, ms, ms, i))
    labels = ["[vo_mix]", "[mu2]"] + ["[s%d]" % i for i in range(len(SFX))]
    parts.append("".join(labels) + "amix=inputs=%d:duration=first:dropout_transition=0:normalize=0[mix0]" % len(labels))
    parts.append("[mix0]loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.87[aout]")
    return parts


def ffmpeg_cmd():
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
        "-r", str(FPS), "-i", "-",
    ] + audio_inputs()
    cmd += ["-filter_complex", ";\n".join(audio_chain_parts(1))]
    cmd += [
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", "%.3f" % DURATION, "-movflags", "+faststart", OUT,
    ]
    return cmd


def ffmpeg_video_cmd(out, nframes):
    """Video-only chunk; identical x264 settings to the full encode."""
    return [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
        "-r", str(FPS), "-i", "-", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-frames:v", str(nframes), "-movflags", "+faststart", out,
    ]


def ffmpeg_audio_cmd(out):
    """Single 48 s audio mix, encoded once, then stream-copied onto the video."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning"] + audio_inputs()
    cmd += ["-filter_complex", ";\n".join(audio_chain_parts(0))]
    cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k",
            "-ar", "48000", "-ac", "2", "-t", "%.3f" % DURATION, out]
    return cmd


def main():
    global IMG, OVERLAY, OD
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="render sample PNGs only")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=NFRAMES)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--video-only", action="store_true", help="video chunk, no audio")
    ap.add_argument("--mux-audio", action="store_true", help="render the 48 s audio mix only")
    args = ap.parse_args()
    os.makedirs(OUTDIR, exist_ok=True)
    A = Assets()

    if args.preview:
        for t in [0.0, 8.0, 20.0, 28.0, 38.0, 47.0]:
            p = os.path.join(OUTDIR, "preview_%04d.png" % int(t))
            frame_at(t, A).save(p)
            print("preview", p)
        return

    if args.mux_audio:
        cmd = ffmpeg_audio_cmd(args.out)
        proc = subprocess.run(cmd, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            print(proc.stderr.decode("utf-8", "replace"), file=sys.stderr)
            raise SystemExit("audio mux failed with code %d" % proc.returncode)
        print("audio mix done -> %s (%d bytes)" % (args.out, os.path.getsize(args.out)))
        return

    if args.video_only:
        cmd = ffmpeg_video_cmd(args.out, args.end - args.start)
    else:
        cmd = ffmpeg_cmd()
    print("ffmpeg:", " ".join(cmd[:8]), "...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    t_start = time.time()
    try:
        for i in range(args.start, args.end):
            frame = frame_at(i / FPS, A)
            proc.stdin.write(frame.tobytes())
            if i % 150 == 0:
                el = time.time() - t_start
                print("frame %d/%d  %.1fs elapsed" % (i, args.end, el), flush=True)
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        rc = proc.wait()
    except Exception:
        proc.kill()
        raise
    if rc != 0:
        print(err, file=sys.stderr)
        raise SystemExit("ffmpeg failed with code %d" % rc)
    print("done in %.1fs -> %s (%d bytes)" % (time.time() - t_start, args.out, os.path.getsize(args.out)))


if __name__ == "__main__":
    main()
