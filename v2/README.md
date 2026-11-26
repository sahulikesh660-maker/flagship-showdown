# FLAGSHIP SHOWDOWN — v2

A branded, product-first 48 s vertical comparison film: **iPhone 18 Pro Max** vs
**OPPO Find X10 Pro Max**, in natural Hinglish for an Indian tech audience.

This version replaces the rejected first cut. The brief was: real product photos, a
consistent brand identity, no dashboard of gauges, and no repeated 13-minute renders.

## What changed from v1

- Correct, high-resolution **official** product artwork for both phones, visually checked
  before compositing. Both phones are now hero-sized and recognizable in every key scene.
- A single brand system: `FLAGSHIP SHOWDOWN` wordmark, EP 01 tag, ice-blue (Apple) / mint
  (OPPO) accents, one type scale, consistent lower-thirds and progress rail.
- Gauges replaced by product panels, real spec numbers and short kinetic headlines.
- 10 scenes cut exactly to the ten voiceover beats; transitions vary (wipe / flash / push).
- Workflow changed: stills → 4 s motion test → **one** final render.

## Run it

```bash
python3 render_v2.py --stills 1.5,6.5,24.0,42.5,46.0 --scale 0.5
python3 render_v2.py --clip 0 4 --scale 0.5 --out qc/test_hook.mp4
python3 render_v2.py --final          # 1080x1920, 30 fps, H.264 + AAC
```

Requires Python 3, Pillow, numpy and FFmpeg (libx264 + AAC). No browser, GPU or
network needed at render time. Every frame is a pure function of time; no random seeds
change between runs.

## Scene map (aligned to the VO)

| # | Time | Scene | Hero visual |
| --- | --- | --- | --- |
| 1 | 0.00–4.25 | Hook | `200MP ×3` vs `48MP ×3`, both phones slide in, "असली किंग कौन?" |
| 2 | 4.25–9.52 | Setup | front+back pair, names, ₹1,79,900 vs ₹1,99,999 |
| 3 | 9.52–16.05 | Camera | official camera-module macros, OPPO versatility call |
| 4 | 16.05–21.22 | Performance | AnTuTu + Geekbench bars, SPLIT verdict |
| 5 | 21.22–27.63 | Battery | 8000 mAh / 43h, PCMark 20h43m, OPPO verdict |
| 6 | 27.63–30.75 | Display | front panels, 6.9" vs 6.78", 144Hz / 3000 nits |
| 7 | 30.75–36.81 | Software | Apple Intelligence / ColorOS 17 cards |
| 8 | 36.81–40.78 | Value | prices, ₹20,099 gap, "WORTH IT?" |
| 9 | 40.78–44.47 | Verdict | six evidence-backed category calls |
| 10 | 44.47–48.00 | CTA | A/B tiles, comment + follow, brand lockup |

## Facts

`../flagship-showdown-research.md` is the source of truth (15 dated references).
Claims on screen are labelled: "Apple claim", "91mobiles measured", "on paper".
No camera sample, benchmark or battery result was invented. The video-winner call is
marked provisional because no independent head-to-head video test was found.

## Brand system

- Wordmark: Bebas Neue, `FLAGSHIP` white + `SHOWDOWN` mint, small mint square, EP tag.
- Accents: Apple `#7CA7FF`, OPPO `#2BE5B0`, ink `#F3F6FA`, background `#06070A`.
- Type: Archivo Black (numbers/headlines), Bebas Neue (labels), Inter (prices/copy),
  Noto Sans Devanagari (Hindi hook).
- UI: top rail from scene 2, bottom category + `NN / 10` counter, progress line.
- Motion: ease-out entrances, gentle float, wipe/flash/push transitions, no frozen hold.

## Honest limits

- This Android/arm64 phone has no Chrome/Chromium binary, so Remotion, HyperFrames,
  Three.js/WebGL and Motion Canvas cannot render here. The compositor is Pillow + numpy
  piped to FFmpeg. The editable HyperFrames v1 project remains in
  `../flagship-showdown/`; it cannot be rendered on this device.
- Delivery is 1080×1920 (Instagram-standard 9:16) to respect the low-storage constraint;
  the creative source is defined at 1440×2560 design units and can be re-rendered at 1.33×.
- Only official still product renders are used. No genuine video footage or camera sample
  was obtainable under a usable licence; none was faked.

## Files

- `render_v2.py` — the complete deterministic renderer.
- `assets/img/` — manufacturer product cutouts.
- `assets/fonts/` — bundled SIL-OFL fonts.
- `qc/` — contact sheets, full-resolution stills and motion test clips.
- `out/flagship-showdown-v2.mp4` — final delivery.
- `ASSET_MANIFEST.md` — image URLs, licences and audio credits.
