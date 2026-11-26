#!/usr/bin/env python3
"""
FLAGSHIP SHOWDOWN v2 — branded 9:16 product-first comparison film.
Deterministic PIL + numpy compositor; raw RGB piped to FFmpeg with the real
VO / music / SFX mix. No browser, no GPU, no fake footage.

Usage:
  python3 render_v2.py --stills 1.0,3.0,6.0 --scale 0.5
  python3 render_v2.py --clip 0 4 --scale 0.5 --out qc/test_hook.mp4
  python3 render_v2.py --final
"""
import argparse
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = "/data/user/0/ai.antigem/files/home/projects/copy_guru_ai"
PROJ = os.path.join(ROOT, "flagship-showdown-v2")
IMG = os.path.join(PROJ, "assets", "img")
FNT = os.path.join(PROJ, "assets", "fonts")
STAG = os.path.join(ROOT, "media-staging")
OUT = os.path.join(PROJ, "out", "flagship-showdown-v2.mp4")

W0, H0 = 1080, 1920
FPS = 30
DUR = 48.0
NFR = int(FPS * DUR)
K = 1.0

INK = (243, 246, 250)
MUT = (142, 151, 166)
DIM = (86, 94, 108)
BASE = (6, 7, 10)
MINT = (43, 229, 176)
BLUE = (124, 167, 255)
WHITE = (255, 255, 255)
CARD = (15, 18, 24)
LINE = (34, 40, 50)

FONT_PATH = {
    "display": "ArchivoBlack-Regular.ttf",
    "cond": "BebasNeue-Regular.ttf",
    "body": "Inter.ttf",
    "deva": "NotoSansDevanagari.ttf",
}
WEIGHTS = {"body": "Bold", "deva": "Bold", "display": "Regular", "cond": "Regular"}

_fonts = {}
_texts = {}
_bgs = {}
_resized = {}
_reflect = {}
_vign = None
_grain = []


def k(v):
    return max(0, int(round(v * K)))


def font(size, kind="body", weight=None):
    size = k(size)
    if size < 1:
        size = 1
    w = weight or WEIGHTS[kind]
    key = (size, kind, w)
    if key not in _fonts:
        f = ImageFont.truetype(os.path.join(FNT, FONT_PATH[kind]), size)
        if kind in ("body", "deva") and w != "Regular":
            try:
                f.set_variation_by_name(w)
            except Exception:
                pass
        _fonts[key] = f
    return _fonts[key]


def tspr(text, size, kind="body", weight=None, color=INK, tracking=0):
    key = (text, size, kind, weight or WEIGHTS[kind], tuple(color), tracking, K)
    if key in _texts:
        return _texts[key]
    f = font(size, kind, weight)
    pad = k(6)
    if not text:
        out = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        _texts[key] = out
        return out
    if tracking:
        chars = list(text)
        widths = [f.getlength(c) for c in chars]
        tw = sum(widths) + tracking * (len(chars) - 1) * K
        asc, desc = f.getmetrics()
        out = Image.new("RGBA", (int(tw) + pad * 2, asc + desc + pad * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(out)
        x = float(pad)
        for c, cw in zip(chars, widths):
            d.text((x, pad), c, font=f, fill=color)
            x += cw + tracking * K
        bbox = out.getbbox()
        out = out.crop(bbox) if bbox else out
    else:
        bb = f.getbbox(text)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(out).text((pad - bb[0], pad - bb[1]), text, font=f, fill=color)
    _texts[key] = out
    return out


def tw(text, size, kind="body", weight=None, tracking=0):
    return tspr(text, size, kind, weight, INK, tracking).width / K


def paste(base, spr, x, y, anchor="lt", alpha=1.0):
    if alpha <= 0.004:
        return
    if alpha < 0.996:
        spr = spr.copy()
        spr.putalpha(spr.getchannel("A").point(lambda v: int(v * alpha)))
    w, h = spr.size
    px, py = k(x), k(y)
    if anchor[0] == "c":
        px -= w // 2
    elif anchor[0] == "r":
        px -= w
    if anchor[1] == "m":
        py -= h // 2
    elif anchor[1] == "b":
        py -= h
    base.paste(spr, (int(px), int(py)), spr)


def label(base, text, x, y, size, kind="cond", color=INK, anchor="lt",
          weight=None, tracking=0, alpha=1.0):
    paste(base, tspr(text, size, kind, weight, color, tracking), x, y, anchor, alpha)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(v):
    v = clamp(v)
    return 1.0 - (1.0 - v) ** 3


def einout(v):
    v = clamp(v)
    return 3 * v * v - 2 * v * v * v


def back(v):
    v = clamp(v)
    c = 1.70158
    return 1 + (c + 1) * (v - 1) ** 3 + c * (v - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def appear(t, start, dur=0.55):
    return ease((t - start) / dur)


def slide(t, start, dur=0.8, dist=80, axis="y"):
    v = 1.0 - ease((t - start) / dur)
    return (dist * v, 0.0) if axis == "y" else (0.0, dist * v)


# ---------------------------------------------------------------- backgrounds
def make_bg(top, bottom, glows=(), grid=True):
    key = (top, bottom, glows, grid, K)
    if key in _bgs:
        return _bgs[key]
    fw, fh = max(2, k(270)), max(2, k(480))
    yy = np.linspace(0, 1, fh)[:, None, None]
    arr = np.array(top, dtype=np.float32)[None, None, :] * (1 - yy) + \
        np.array(bottom, dtype=np.float32)[None, None, :] * yy
    arr = np.repeat(arr, fw, axis=1)
    gy, gx = np.mgrid[0:fh, 0:fw]
    for cx, cy, r, col, inten in glows:
        d = np.sqrt(((gx / fw - cx) / r) ** 2 + ((gy / fh - cy) / r) ** 2)
        f = np.clip(1 - d, 0, 1) ** 2 * (inten / 255.0)
        arr += np.array(col, dtype=np.float32)[None, None, :] * f[:, :, None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize(
        (k(W0), k(H0)), Image.Resampling.BILINEAR)
    if grid:
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        step = k(90)
        for x in range(0, k(W0), step):
            d.line([(x, 0), (x, k(H0))], fill=(120, 140, 170, 9), width=1)
        for y in range(0, k(H0), step):
            d.line([(0, y), (k(W0), y)], fill=(120, 140, 170, 9), width=1)
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    _bgs[key] = img
    return img


def vignette():
    global _vign
    if _vign is None:
        w, h = k(W0), k(H0)
        gy, gx = np.mgrid[0:h, 0:w]
        d = np.sqrt(((gx - w / 2) / (w / 2)) ** 2 + ((gy - h / 2) / (h / 2)) ** 2)
        a = np.clip((d - 0.48) / 0.72, 0, 1) ** 2 * 130
        _vign = Image.fromarray(np.dstack([
            np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8),
            np.zeros((h, w), np.uint8), a.astype(np.uint8)]), "RGBA")
    return _vign


def grains():
    global _grain
    if not _grain:
        rng = np.random.default_rng(20261126)
        for _ in range(6):
            a = rng.integers(0, 12, (k(270), k(480)), dtype=np.uint8)
            a = Image.fromarray(a, "L").resize((k(W0), k(H0)), Image.Resampling.BILINEAR)
            aa = np.asarray(a, np.uint8)
            _grain.append(Image.fromarray(
                np.dstack([np.full_like(aa, 220), np.full_like(aa, 230),
                           np.full_like(aa, 240), aa]), "RGBA"))
    return _grain


# ---------------------------------------------------------------- products
def load(name):
    return Image.open(os.path.join(IMG, name)).convert("RGBA")


def fit_h(name, h):
    h = k(h)
    key = (name, h)
    if key not in _resized:
        im = load(name)
        w = max(1, int(round(im.width * h / im.height)))
        _resized[key] = im.resize((w, h), Image.Resampling.LANCZOS)
    return _resized[key]


def front(name):
    key = ("FRONT", name)
    if key not in _resized:
        im = load(name)
        w, h = im.size
        c = im.crop((int(w * 0.47), 0, w, h))
        bb = c.getbbox()
        c = c.crop(bb) if bb else c
        _resized[key] = c
    return _resized[key]


def fit_front(name, h):
    h = k(h)
    key = ("FRONTFIT", name, h)
    if key not in _resized:
        im = front(name)
        w = max(1, int(round(im.width * h / im.height)))
        _resized[key] = im.resize((w, h), Image.Resampling.LANCZOS)
    return _resized[key]


def shadow(h, w, strength=105):
    key = ("SH", h, w, strength)
    if key not in _resized:
        im = Image.new("L", (max(4, w), max(4, h // 2)), 0)
        d = ImageDraw.Draw(im)
        d.ellipse([w // 12, h // 14, w - w // 12, h // 2 - h // 14], fill=strength)
        _resized[key] = im.filter(ImageFilter.GaussianBlur(max(4, k(26))))
    return _resized[key]


def glow_sprite(w, h, color, intensity=150):
    key = ("GLOW", w, h, color, intensity)
    if key not in _resized:
        w, h = max(1, int(w)), max(1, int(h))
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        a = (np.clip(1 - d, 0, 1) ** 2 * intensity).astype(np.uint8)
        _resized[key] = Image.fromarray(np.dstack([
            np.full((h, w), color[0], np.uint8), np.full((h, w), color[1], np.uint8),
            np.full((h, w), color[2], np.uint8), a]), "RGBA")
    return _resized[key]


def product(base, name, h, cx, bottom, alpha=1.0, float_y=0.0, glow=None, reflect=False):
    im = fit_h(name, h)
    w, hh = im.size
    x, y = k(cx) - w // 2, k(bottom) - hh + k(float_y)
    if glow:
        g = glow_sprite(w * 1.7, hh * 1.25, glow, 130)
        base.paste(g, (x - (g.width - w) // 2, y - (g.height - hh) // 3), g)
    sh = shadow(hh, w)
    base.paste(Image.new("RGB", sh.size, (0, 0, 0)), (x, k(bottom) - sh.height // 2), sh)
    if reflect:
        key = ("REF", name, h)
        if key not in _reflect:
            r = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            grad = Image.linear_gradient("L").resize(r.size).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            a = ImageChops.multiply(r.getchannel("A"), grad).point(lambda v: int(v * 0.22))
            r.putalpha(a)
            _reflect[key] = r
        base.paste(_reflect[key], (x, k(bottom) + k(8)), _reflect[key])
    paste(base, im, x / K, y / K, alpha=alpha)


def cover(name, w, h):
    h, w = k(h), k(w)
    key = ("COVER", name, w, h)
    if key not in _resized:
        im = load(name)
        s = max(w / im.width, h / im.height)
        nw, nh = max(1, int(im.width * s)), max(1, int(im.height * s))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        _resized[key] = im.crop(((nw - w) // 2, (nh - h) // 2, (nw - w) // 2 + w, (nh - h) // 2 + h))
    return _resized[key]


def panel(base, name, x, y, w, h, tint):
    """Photo panel with rounded corners and a bottom gradient for legibility."""
    mask = Image.new("L", (k(w), k(h)), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, k(w) - 1, k(h) - 1], radius=k(26), fill=255)
    im = cover(name, w, h)
    base.paste(im, (k(x), k(y)), mask)
    gw, gh = k(w), k(h)
    gkey = ("PG", gw, gh)
    if gkey not in _resized:
        a = np.zeros((gh, gw), np.uint8)
        start = max(0, gh - k(240))
        for yy in range(start, gh):
            a[yy] = int(210 * ((yy - start) / max(1, gh - start)) ** 2)
        _resized[gkey] = Image.fromarray(np.dstack([
            np.full((gh, gw), 4, np.uint8), np.full((gh, gw), 5, np.uint8),
            np.full((gh, gw), 8, np.uint8), a]), "RGBA")
    gr = _resized[gkey].copy()
    gr.putalpha(ImageChops.multiply(gr.getchannel("A"), mask))
    base.paste(gr, (k(x), k(y)), gr)
    ov = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([0, 0, k(w) - 1, k(h) - 1], radius=k(26),
                                         outline=tint + (90,), width=k(2))
    base.paste(ov, (k(x), k(y)), ov)


def card(base, x, y, w, h, border=LINE):
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, k(w) - 1, k(h) - 1], radius=k(26), fill=CARD + (255,),
                        outline=border + (255,), width=k(2))
    base.paste(im, (k(x), k(y)), im)


def bar(base, x, y, w, h, frac, color, p=1.0):
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([k(x), k(y), k(x + w), k(y + h)], radius=k(h / 2), fill=(22, 27, 35))
    fw = max(k(h), k(w * frac * p))
    if fw > k(h) // 2:
        d.rounded_rectangle([k(x), k(y), k(x + fw), k(y + h)], radius=k(h / 2), fill=color)


def pill(base, text, x, y, size=25, fg=BASE, fill=MINT, padx=20, pady=9,
         anchor="lt", alpha=1.0, kind="cond"):
    s = tspr(text, size, kind, None, fg)
    w, h = s.width / K + padx * 2, s.height / K + pady * 2
    if anchor[0] == "c":
        x -= w / 2
    elif anchor[0] == "r":
        x -= w
    ov = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([0, 0, k(w) - 1, k(h) - 1], radius=k(h / 2),
                                         fill=fill + (int(255 * alpha),))
    base.paste(ov, (k(x), k(y)), ov)
    paste(base, s, x + padx, y + pady, alpha=alpha)


def rule(base, x, y, w, color=LINE, thick=2):
    ImageDraw.Draw(base).line([(k(x), k(y)), (k(x + w), k(y))], fill=color, width=k(thick))


def source(base, text, y=1650):
    rule(base, 72, y - 26, 936, (28, 33, 42), 1)
    label(base, text, 540, y, 24, "cond", DIM, "ct", tracking=1)


def number(base, value, x, y, size, color, suffix="", anchor="lt", kind="display"):
    txt = f"{value:,}" if isinstance(value, int) else str(value)
    label(base, txt, x, y, size, kind, color, anchor)
    if suffix:
        sw = tw(txt, size, kind)
        label(base, suffix, x + sw + 10, y + size * 0.42, size * 0.34, "cond", color, anchor)


# ---------------------------------------------------------------- scenes
def s1(t, b):
    d = ImageDraw.Draw(b)
    g1 = glow_sprite(900, 1100, BLUE, 105)
    g2 = glow_sprite(900, 1100, MINT, 105)
    b.paste(g1, (k(-250), k(620)), g1)
    b.paste(g2, (k(430), k(620)), g2)
    a = appear(t, 0.0, 0.3)
    label(b, "EP 01 · THE FLAGSHIP SHOWDOWN", 540, 250, 30, "cond", MUT, "ct", tracking=4, alpha=a)

    e = appear(t, 0.0, 0.35)
    dy = slide(t, 0.0, 0.5, 46)[0]
    paste(b, tspr("200MP", 100, "display", None, MINT), 72, 330 + dy, alpha=e)
    label(b, "×3", 72, 452 + dy, 54, "cond", MINT, alpha=e)
    label(b, "OPPO FIND X10 PRO MAX", 72, 520 + dy, 27, "cond", MUT, alpha=e)

    e2 = appear(t, 0.06, 0.4)
    paste(b, tspr("48MP", 100, "display", None, WHITE), 1008, 330 + dy, "rt", alpha=e2)
    label(b, "×3", 1008, 452 + dy, 54, "cond", BLUE, "rt", alpha=e2)
    label(b, "IPHONE 18 PRO MAX", 1008, 520 + dy, 27, "cond", MUT, "rt", alpha=e2)

    ev = back(clamp((t - 0.12) / 0.34))
    label(b, "VS", 540, 390, 76, "cond", DIM, "ct", alpha=ev)

    float1 = math.sin(t * 1.6) * 8
    float2 = math.sin(t * 1.6 + 1.4) * 8
    product(b, "apple_frontback.png", 600, 270, 1470, alpha=appear(t, 0.12, 0.55),
            float_y=float1 + slide(t, 0.12, 0.65, 190)[1], glow=BLUE, reflect=True)
    product(b, "oppo_product.png", 600, 800, 1470, alpha=appear(t, 0.2, 0.55),
            float_y=float2 + slide(t, 0.2, 0.65, 190)[1], glow=MINT, reflect=True)

    e3 = appear(t, 0.65, 0.6)
    paste(b, tspr("असली किंग कौन?", 72, "deva", None, WHITE), 540, 1550 + slide(t, 0.65, 0.6, 40)[0], "ct", alpha=e3)
    if t > 3.4:
        a2 = (t - 3.4) / 0.85
        flash = Image.new("RGB", b.size, (255, 255, 255))
        b.paste(Image.blend(b, flash, (1 - a2) * 0.22))
    return b


def s2(t, b):
    b.paste(make_bg((9, 11, 16), (4, 5, 8), ((0.14, 0.55, 0.42, BLUE, 55), (0.86, 0.55, 0.42, MINT, 55))))
    e = appear(t, 0.05, 0.5)
    label(b, "DONO FLAGSHIP.", 72, 235 + slide(t, 0.05, 0.6, 34)[0], 84, "display", WHITE, alpha=e)
    label(b, "DONO STATEMENT.", 72, 340 + slide(t, 0.18, 0.6, 34)[0], 66, "display", MINT,
          alpha=appear(t, 0.18, 0.6))

    ec = appear(t, 0.3, 0.65)
    card(b, 70, 500, 440, 830)
    card(b, 570, 500, 440, 830)
    dy = slide(t, 0.3, 0.8, 50)[0]
    product(b, "apple_frontback.png", 400, 290, 960, alpha=ec, float_y=dy, glow=BLUE)
    product(b, "oppo_product.png", 400, 790, 960, alpha=ec, float_y=dy, glow=MINT)
    rule(b, 100, 1010, 380, LINE, 1)
    rule(b, 600, 1010, 380, LINE, 1)
    label(b, "IPHONE 18 PRO MAX", 290, 1050, 34, "cond", BLUE, "ct", alpha=ec)
    label(b, "₹1,79,900", 290, 1105, 68, "body", WHITE, "ct", alpha=ec)
    label(b, "6.9\" · A20 PRO", 290, 1195, 28, "cond", MUT, "ct", alpha=ec)
    label(b, "OPPO FIND X10 PRO MAX", 790, 1050, 34, "cond", MINT, "ct", alpha=ec)
    label(b, "₹1,99,999", 790, 1105, 68, "body", WHITE, "ct", alpha=ec)
    label(b, "6.78\" · 12GB + 512GB", 790, 1195, 28, "cond", MUT, "ct", alpha=ec)

    ev = back(clamp((t - 0.95) / 0.4))
    ov = Image.new("RGBA", (k(96), k(96)), (0, 0, 0, 0))
    ImageDraw.Draw(ov).ellipse([0, 0, k(95), k(95)], fill=MINT + (255,))
    b.paste(ov, (k(492), k(892)), ov)
    label(b, "VS", 540, 940, 46, "cond", BASE, "cm", alpha=ev)

    label(b, "AB COMPARISON SHURU.", 540, 1480, 48, "cond", WHITE, "ct", alpha=appear(t, 1.1, 0.6))
    source(b, "Apple India · OPPO India · prices as on 26 Nov 2026")
    return b


def s3(t, b):
    b.paste(make_bg((8, 10, 14), (4, 5, 8), ((0.5, 0.45, 0.55, MINT, 34),)))
    d = ImageDraw.Draw(b)
    cx, cy = k(540), k(760)
    for r in (300, 470, 660, 860):
        v = int(12 + 8 * math.sin(t * 1.2 + r / 240))
        d.ellipse([cx - k(r), cy - k(r), cx + k(r), cy + k(r)], outline=(30, 48, 46, v), width=k(2))
    label(b, "CAMERA", 72, 230, 96, "display", WHITE, alpha=appear(t, 0.05, 0.5))
    label(b, "LOW LIGHT = ASLI TEST", 72, 340, 34, "cond", MUT, alpha=appear(t, 0.2, 0.5))
    p = appear(t, 0.15, 0.7)
    panel(b, "oppo_macro.png", 60 + slide(t, 0.15, 0.8, 60)[1], 400, 460, 740, MINT)
    panel(b, "apple_silver.png", 560 + slide(t, 0.28, 0.8, 60)[1], 400, 460, 740, BLUE)
    label(b, "OPPO", 92, 1010, 36, "cond", MINT, alpha=p)
    label(b, "200MP ×3", 92, 1062, 68, "display", WHITE, alpha=p)
    label(b, "iPHONE", 592, 1010, 36, "cond", BLUE, alpha=p)
    label(b, "48MP ×3", 592, 1062, 68, "display", WHITE, alpha=p)
    e = appear(t, 2.9, 0.6)
    pill(b, "CAMERA: OPPO — MORE VERSATILE", 540, 1250, 30, BASE, MINT, 22, 11, "ct", alpha=e)
    label(b, "91mobiles head-to-head · natural look: Apple", 540, 1318, 25, "cond", MUT, "ct", alpha=e)
    source(b, "OPPO India · Apple India · 91mobiles camera test (Pro Max)")
    return b


def s4(t, b):
    b.paste(make_bg((9, 11, 16), (4, 5, 8), ((0.82, 0.32, 0.38, BLUE, 46), (0.18, 0.32, 0.38, MINT, 46))))
    label(b, "PERFORMANCE", 72, 225, 88, "display", WHITE, alpha=appear(t, 0.05, 0.5))
    pill(b, "SPLIT CALL", 1008, 250, 28, BASE, MUT, 18, 9, "rt")
    rows = [
        ("AnTuTu", 4214275, 3478833, 4214275, 1.0, 0.825),
        ("GEEK BENCH SINGLE", 3174, 4704, 4704, 0.675, 1.0),
        ("GEEK BENCH MULTI", 10328, 12645, 12645, 0.817, 1.0),
    ]
    for i, (name, ov, iv, mx, of, iff) in enumerate(rows):
        y = 500 + i * 245
        ap = appear(t, 0.35 + i * 0.22, 0.5)
        label(b, name, 72, y, 30, "cond", MUT, alpha=ap)
        pa = ease((t - (0.5 + i * 0.22)) / 1.1)
        bar(b, 72, y + 48, 760, 40, of, MINT, pa)
        bar(b, 72, y + 102, 760, 40, iff, BLUE, pa)
        label(b, "OPPO", 78, y + 55, 22, "cond", BASE, alpha=ap)
        label(b, "APPLE", 78, y + 109, 22, "cond", BASE, alpha=ap)
        label(b, f"{int(ov*pa):,}", 1008, y + 48, 38, "body", WHITE, "rt", alpha=ap)
        label(b, f"{int(iv*pa):,}", 1008, y + 102, 38, "body", WHITE, "rt", alpha=ap)
    float1 = math.sin(t * 1.4) * 5
    product(b, "apple_silver.png", 250, 265, 1530, alpha=appear(t, 0.4, 0.7), float_y=float1, glow=BLUE)
    product(b, "oppo_product.png", 250, 810, 1530, alpha=appear(t, 0.5, 0.7), float_y=float1, glow=MINT)
    source(b, "91mobiles benchmarks · Apple scores = iPhone 18 Pro Max")
    return b


def s5(t, b):
    b.paste(make_bg((6, 13, 12), (3, 5, 7), ((0.24, 0.52, 0.45, MINT, 80), (0.8, 0.42, 0.35, BLUE, 40))))
    label(b, "BATTERY", 72, 225, 96, "display", WHITE, alpha=appear(t, 0.05, 0.5))
    e = appear(t, 0.25, 0.6)
    label(b, "OPPO", 72, 370, 34, "cond", MINT, alpha=e)
    label(b, "8000", 72, 410, 150, "display", WHITE, alpha=e)
    label(b, "mAh", 495, 520, 52, "cond", MINT, alpha=e)
    label(b, "80W wired · 50W wireless", 72, 600, 30, "cond", MUT, alpha=e)
    label(b, "iPHONE", 1008, 370, 34, "cond", BLUE, "rt", alpha=e)
    label(b, "43h", 1008, 410, 140, "display", WHITE, "rt", alpha=e)
    label(b, "video playback · Apple claim", 1008, 600, 30, "cond", MUT, "rt", alpha=e)
    rule(b, 72, 700, 936, LINE, 2)
    e2 = appear(t, 1.2, 0.6)
    label(b, "20h 43m", 72, 760, 68, "display", MINT, alpha=e2)
    label(b, "PCMark battery · 91mobiles measured", 72, 850, 28, "cond", MUT, alpha=e2)
    label(b, "50% in ~15 min with 60W adapter", 1008, 760, 28, "cond", WHITE, "rt", alpha=e2)
    label(b, "Apple claim · charger sold separately", 1008, 850, 26, "cond", MUT, "rt", alpha=e2)
    e3 = appear(t, 2.6, 0.6)
    pill(b, "BATTERY: OPPO", 540, 1000, 32, BASE, MINT, 22, 11, "ct", alpha=e3)
    product(b, "oppo_product.png", 250, 300, 1560, alpha=appear(t, 0.6, 0.8), glow=MINT)
    product(b, "apple_frontback.png", 270, 800, 1560, alpha=appear(t, 0.7, 0.8), glow=BLUE)
    source(b, "OPPO India · Apple India · 91mobiles PCMark (different test methods)")
    return b


def s6(t, b):
    b.paste(make_bg((8, 10, 16), (4, 5, 8), ((0.5, 0.35, 0.5, MINT, 60),)))
    label(b, "DISPLAY", 72, 225, 92, "display", WHITE, alpha=appear(t, 0.05, 0.5))
    dy = slide(t, 0.2, 0.7, 80)[0]
    product(b, "oppo_product.png", 560, 275, 1080, alpha=appear(t, 0.15, 0.6), float_y=dy, glow=MINT)
    product(b, "apple_frontback.png", 560, 805, 1080, alpha=appear(t, 0.25, 0.6), float_y=dy, glow=BLUE)
    e = appear(t, 0.9, 0.6)
    label(b, "6.78\"", 275, 1130, 84, "display", WHITE, "ct", alpha=e)
    label(b, "144Hz gaming", 275, 1230, 32, "cond", MINT, "ct", alpha=e)
    label(b, "6.9\"", 805, 1130, 84, "display", WHITE, "ct", alpha=e)
    label(b, "3000 nits outdoor peak", 805, 1230, 30, "cond", BLUE, "ct", alpha=e)
    pill(b, "ON PAPER: OPPO", 540, 1350, 30, BASE, MINT, 20, 10, "ct", alpha=appear(t, 1.7, 0.5))
    source(b, "Apple India · OPPO India · peak-brightness figures are not like-for-like")
    return b


def icon(d, kind, x, y, col):
    kk = k(1)
    if kind == "spark":
        pts = [(0, -26), (6, -6), (26, 0), (6, 6), (0, 26), (-6, 6), (-26, 0), (-6, -6)]
        d.polygon([(k(x + px), k(y + py)) for px, py in pts], fill=col)
    elif kind == "shield":
        d.polygon([(k(x), k(y - 26)), (k(x + 22), k(y - 16)), (k(x + 22), k(y + 8)),
                   (k(x), k(y + 26)), (k(x - 22), k(y + 8)), (k(x - 22), k(y - 16))], outline=col, width=k(3))
    elif kind == "bolt":
        d.polygon([(k(x + 4), k(y - 28)), (k(x - 18), k(y + 2)), (k(x - 2), k(y + 2)),
                   (k(x - 6), k(y + 28)), (k(x + 20), k(y - 4)), (k(x + 2), k(y - 4))], fill=col)
    elif kind == "cam":
        d.rounded_rectangle([k(x - 26), k(y - 16), k(x + 26), k(y + 16)], radius=k(6), outline=col, width=k(3))
        d.ellipse([k(x - 9), k(y - 9), k(x + 9), k(y + 9)], outline=col, width=k(3))


def feat_card(b, x, y, ic, title, sub, col, p):
    card(b, x, y, 440, 250)
    icon(ImageDraw.Draw(b), ic, x + 60, y + 62, col)
    label(b, title, x + 108, y + 40, 34, "cond", WHITE, alpha=p)
    label(b, sub, x + 108, y + 88, 25, "cond", MUT, alpha=p)
    rule(b, x + 30, y + 160, 380, LINE, 1)


def s7(t, b):
    b.paste(make_bg((8, 10, 15), (4, 5, 8), ((0.2, 0.5, 0.4, BLUE, 38), (0.8, 0.5, 0.4, MINT, 38))))
    label(b, "CHHOTI CHEEZEIN.", 72, 225, 72, "display", WHITE, alpha=appear(t, 0.05, 0.5))
    label(b, "BADA FARQ.", 72, 315, 72, "display", MINT, alpha=appear(t, 0.18, 0.5))
    p1 = appear(t, 0.5, 0.5)
    p2 = appear(t, 0.85, 0.5)
    feat_card(b, 70, 470, "spark", "APPLE INTELLIGENCE", "Siri AI · on-device tools", BLUE, p1)
    feat_card(b, 570, 470, "shield", "7 YEARS SECURITY", "91mobiles · iOS updates", BLUE, p1)
    feat_card(b, 70, 760, "bolt", "COLOROS 17 · AI", "Mind Pilot · Photo Agent", MINT, p2)
    feat_card(b, 570, 760, "cam", "6 YEARS SECURITY", "91mobiles · ColorOS 17", MINT, p2)
    product(b, "apple_frontback.png", 230, 280, 1560, alpha=appear(t, 0.7, 0.7), glow=BLUE)
    product(b, "oppo_product.png", 230, 800, 1560, alpha=appear(t, 0.8, 0.7), glow=MINT)
    source(b, "Apple India · OPPO India · 91mobiles (update years)")
    return b


def s8(t, b):
    b.paste(make_bg((10, 10, 14), (4, 5, 8), ((0.5, 0.45, 0.5, WHITE, 26),)))
    label(b, "VALUE", 72, 225, 92, "display", WHITE, alpha=appear(t, 0.05, 0.5))
    e = appear(t, 0.3, 0.6)
    label(b, "IPHONE 18 PRO MAX", 72, 380, 32, "cond", BLUE, alpha=e)
    label(b, "₹1,79,900", 72, 430, 76, "body", WHITE, alpha=e)
    label(b, "256GB · Apple India", 72, 530, 26, "cond", MUT, alpha=e)
    label(b, "OPPO FIND X10 PRO MAX", 1008, 380, 32, "cond", MINT, "rt", alpha=e)
    label(b, "₹1,99,999", 1008, 430, 76, "body", WHITE, "rt", alpha=e)
    label(b, "12GB + 512GB · OPPO India", 1008, 530, 26, "cond", MUT, "rt", alpha=e)
    rule(b, 72, 620, 936, LINE, 2)
    e2 = back(clamp((t - 0.9) / 0.5))
    pill(b, "₹20,099 KA GAP", 540, 690, 34, BASE, MINT, 24, 12, "ct", alpha=e2)
    label(b, "WORTH IT?", 540, 790, 120, "display", WHITE, "ct", alpha=appear(t, 1.35, 0.6))
    product(b, "apple_frontback.png", 280, 275, 1530, alpha=appear(t, 0.6, 0.7), glow=BLUE)
    product(b, "oppo_product.png", 280, 805, 1530, alpha=appear(t, 0.7, 0.7), glow=MINT)
    source(b, "Apple India · OPPO India · prices as on 26 Nov 2026")
    return b


def s9(t, b):
    b.paste(make_bg((9, 11, 16), (3, 4, 7), ((0.5, 0.2, 0.45, WHITE, 25),)))
    label(b, "FINAL CALL", 72, 215, 92, "display", WHITE, alpha=appear(t, 0.05, 0.5))
    rows = [("CAMERA", "OPPO", MINT), ("VIDEO", "APPLE*", BLUE), ("PERFORMANCE", "SPLIT", MUT),
            ("BATTERY", "OPPO", MINT), ("DISPLAY", "OPPO", MINT), ("VALUE", "APPLE", BLUE)]
    for i, (cat, win, col) in enumerate(rows):
        y = 390 + i * 175
        p = appear(t, 0.3 + i * 0.09, 0.45)
        dx = slide(t, 0.3 + i * 0.09, 0.6, 50)[1]
        label(b, cat, 72 + dx, y, 46, "cond", WHITE, alpha=p)
        pill(b, win, 1008, y + 2, 30, BASE, col, 22, 10, "rt", alpha=p)
        rule(b, 72, y + 88, 936, (24, 29, 37), 1)
    label(b, "*Video call provisional — no independent head-to-head video test.", 540, 1510,
          25, "cond", MUT, "ct", alpha=appear(t, 1.3, 0.6))
    source(b, "Evidence: Apple India · OPPO India · 91mobiles")
    return b


def s10(t, b):
    b.paste(make_bg((10, 12, 18), (4, 6, 8), ((0.5, 0.5, 0.55, MINT, 60),)))
    e = back(clamp((t - 0.05) / 0.5))
    label(b, "A ya B?", 540, 360 + slide(t, 0.05, 0.6, 50)[0], 130, "display", WHITE, "ct", alpha=e)
    p1 = back(clamp((t - 0.4) / 0.5))
    p2 = back(clamp((t - 0.55) / 0.5))
    card(b, 70, 650, 450, 330, BLUE)
    card(b, 560, 650, 450, 330, MINT)
    label(b, "A", 295, 690, 110, "display", BLUE, "ct", alpha=p1)
    label(b, "iPHONE 18 PRO MAX", 295, 830, 30, "cond", WHITE, "ct", alpha=p1)
    label(b, "B", 785, 690, 110, "display", MINT, "ct", alpha=p2)
    label(b, "FIND X10 PRO MAX", 785, 830, 30, "cond", WHITE, "ct", alpha=p2)
    label(b, "COMMENT · FOLLOW", 540, 1090, 58, "cond", WHITE, "ct", alpha=appear(t, 1.15, 0.5))
    rule(b, 300, 1200, 480, LINE, 2)
    label(b, "FLAGSHIP", 540, 1240, 46, "cond", WHITE, "ct", alpha=appear(t, 1.35, 0.5), tracking=5)
    label(b, "SHOWDOWN · EP 01", 540, 1300, 28, "cond", MINT, "ct", alpha=appear(t, 1.45, 0.5), tracking=4)
    product(b, "apple_frontback.png", 230, 285, 1760, alpha=appear(t, 0.9, 0.6), glow=BLUE)
    product(b, "oppo_product.png", 230, 795, 1760, alpha=appear(t, 1.0, 0.6), glow=MINT)
    return b


SCENES = [
    (0.00, 4.25, "HOOK", "none", s1),
    (4.25, 9.52, "SETUP", "wipe", s2),
    (9.52, 16.05, "CAMERA", "flash", s3),
    (16.05, 21.22, "PERFORMANCE", "push", s4),
    (21.22, 27.63, "BATTERY", "wipe", s5),
    (27.63, 30.75, "DISPLAY", "flash", s6),
    (30.75, 36.81, "SOFTWARE", "push", s7),
    (36.81, 40.78, "VALUE", "wipe", s8),
    (40.78, 44.47, "VERDICT", "flash", s9),
    (44.47, 48.00, "FOLLOW", "impact", s10),
]


def apply_trans(img, kind, p):
    if p >= 1 or kind == "none":
        return img
    if kind in ("flash", "impact"):
        amt = (1 - p) ** 2 * (0.62 if kind == "impact" else 0.42)
        return Image.blend(img, Image.new("RGB", img.size, WHITE), amt)
    if kind == "push":
        s = 1 + 0.11 * (1 - ease(p))
        nw, nh = int(img.width * s), int(img.height * s)
        im = img.resize((nw, nh), Image.Resampling.BILINEAR)
        x, y = (nw - img.width) // 2, (nh - img.height) // 2
        return im.crop((x, y, x + img.width, y + img.height))
    if kind == "wipe":
        edge = int(img.width * ease(p))
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).rectangle([0, 0, edge, img.height], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(k(16)))
        return Image.composite(img, Image.new("RGB", img.size, BASE), mask)
    return img


def ui(b, idx, t):
    d = ImageDraw.Draw(b)
    if idx == 0:
        return
    if idx == 9:
        return
    sq = k(10)
    d.rectangle([k(72), k(96), k(72) + sq, k(96) + sq], fill=MINT)
    label(b, "FLAGSHIP", 92, 86, 30, "cond", WHITE)
    label(b, "SHOWDOWN", 92 + tw("FLAGSHIP", 30, "cond") + 10, 86, 30, "cond", MINT)
    label(b, f"EP 01 / {idx + 1:02d}", 1008, 86, 26, "cond", DIM, "rt")
    rule(b, 72, 134, 936, LINE, 1)
    label(b, SCENES[idx][2], 72, 1790, 26, "cond", MUT)
    label(b, f"{idx + 1:02d} / 10", 1008, 1790, 26, "cond", MUT, "rt")
    rule(b, 72, 1854, 936, (30, 35, 44), 2)
    rule(b, 72, 1854, 936 * clamp(t / DUR), MINT, 2)


def render_frame(t, scale=1.0):
    global K
    K = scale
    t = clamp(t, 0, DUR - 1 / FPS)
    idx = max(i for i, s in enumerate(SCENES) if t >= s[0])
    st, en, nm, tr, fn = SCENES[idx]
    local = t - st
    base = make_bg((6, 7, 10), (4, 5, 8), grid=False)
    img = fn(local, base.copy())
    img = apply_trans(img, tr, local / 0.28)
    ui(img, idx, t)
    img = Image.alpha_composite(img.convert("RGBA"), vignette()).convert("RGB")
    gr = grains()[int(t * FPS) % len(grains())]
    img = Image.alpha_composite(img.convert("RGBA"), gr).convert("RGB")
    return img


def audio_inputs():
    cmd = ["-i", os.path.join(STAG, "voiceover_hindi_hinglish.mp3"),
           "-i", os.path.join(STAG, "music_bed_cinematic_electronic.mp3")]
    for f, _, _ in SFX:
        cmd += ["-i", os.path.join(STAG, f)]
    return cmd


SFX = [
    ("sfx_deep_bass_impact.mp3", 0.0, 0.24),
    ("sfx_digital_whoosh.mp3", 4.25, 0.20),
    ("sfx_camera_shutter.mp3", 9.52, 0.22),
    ("sfx_mechanical_transition.mp3", 16.05, 0.18),
    ("sfx_power_up.mp3", 21.22, 0.20),
    ("sfx_precision_ui_beep.mp3", 27.63, 0.18),
    ("sfx_digital_whoosh.mp3", 30.75, 0.18),
    ("sfx_mechanical_transition.mp3", 36.81, 0.16),
    ("sfx_precision_ui_beep.mp3", 40.78, 0.16),
    ("sfx_final_cinematic_impact.mp3", 44.47, 0.30),
]
VO_SPEED = 48.0 / 49.358


def audio_chain(offset=1):
    vo, mu = offset, offset + 1
    p = ["[%d:a]atempo=%.6f,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[vo]" % (vo, VO_SPEED),
         "[%d:a]atrim=0:48,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[mu0]" % mu,
         "[vo]asplit=2[vo_mix][vo_sc]", "[mu0]volume=0.32[mu1]",
         "[mu1][vo_sc]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=350:makeup=1[mu2]"]
    for i, (_, at, gain) in enumerate(SFX):
        ms = int(at * 1000)
        p.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=%.3f,adelay=%d|%d[s%d]" %
                 (offset + 2 + i, gain, ms, ms, i))
    p.append("".join(["[vo_mix]", "[mu2]"] + ["[s%d]" % i for i in range(len(SFX))]) +
             "amix=inputs=%d:duration=first:dropout_transition=0:normalize=0[mix0]" % (2 + len(SFX)))
    p.append("[mix0]loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.87[aout]")
    return p


def encode(t0, t1, out, scale, with_audio):
    global K
    K = scale
    n = int(round((t1 - t0) * FPS))
    w, h = k(W0), k(H0)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-"]
    if with_audio:
        cmd += audio_inputs()
    cmd += ["-map", "0:v"]
    if with_audio:
        cmd += ["-map", "[aout]", "-filter_complex", ";".join(audio_chain(1))]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"]
    if with_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-an"]
    cmd.append(out)
    print("ffmpeg:", " ".join(cmd[:12]), "...", flush=True)
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    tstart = time.time()
    try:
        for i in range(n):
            t = t0 + i / FPS
            p.stdin.write(render_frame(t, scale).tobytes())
            if i % 150 == 0:
                print(f"frame {i}/{n}  {time.time()-tstart:.1f}s elapsed", flush=True)
        p.stdin.close()
        rc = p.wait()
    except Exception as e:
        p.kill()
        raise e
    print(f"done in {time.time()-tstart:.1f}s -> {out} ({os.path.getsize(out)} bytes, exit {rc})", flush=True)
    return rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--clip", nargs=2, type=float, default=None)
    ap.add_argument("--final", action="store_true")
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
        out = a.out or os.path.join(PROJ, "qc", "test_clip.mp4")
        encode(a.clip[0], a.clip[1], out, a.scale, False)
        return
    if a.mux:
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-i", a.mux]
        cmd += audio_inputs()
        cmd += ["-map", "0:v", "-map", "[aout]", "-filter_complex", ";".join(audio_chain(1)),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", a.out or OUT]
        print("muxing:", " ".join(cmd[:6]), "...", flush=True)
        rc = subprocess.run(cmd).returncode
        print(f"mux exit={rc} -> {a.out or OUT}", flush=True)
        sys.exit(rc)
    if a.final:
        rc = encode(0, DUR, a.out or OUT, 1.0, True)
        sys.exit(rc)


if __name__ == "__main__":
    main()
