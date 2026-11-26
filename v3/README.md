# FLAGSHIP SHOWDOWN v3 — style-sampled edition

A six-scene, 48 s, 9:16 typographic product film in the supplied reference style:
dark near-black canvas, electric-blue second line, pill labels, scene counters,
white product panels, dark spec cards and navy footer bands.

**Matchup:** Apple iPhone 18 Pro Max vs Samsung Galaxy S26 Ultra (as in the reference).

## Style grammar taken from the reference

- Two-line headline: white first line + blue second line, light Inter weight.
- Small blue-tinted pill (`01 — DISPLAY`) top-left, `NN / 06` counter top-right.
- White rounded photo panels with the real official product renders.
- Dark rounded spec cards: brand label, large number, blue sub-label, grey detail.
- Wide cinematic banner for each category (camera / chip / battery).
- Navy footer band with the category takeaway, plus a small source line.
- Motion: staggered rise-and-fade, card scale-in, subtle product float, wipe/push/flash cuts.

## Scenes

| # | Time | Headline | Category |
| --- | --- | --- | --- |
| 1 | 0–7.5 | TWO TITANS. / ONE CROWN. | Face-off |
| 2 | 7.5–15.5 | YOUR WORLD. / YOUR SCREEN. | Display |
| 3 | 15.5–23.5 | MEGAPIXELS? / OR MAGIC? | Camera |
| 4 | 23.5–31.5 | BUILT TO / DOMINATE. | Performance |
| 5 | 31.5–39.5 | POWER. / WITHOUT LIMITS. | Battery + S Pen |
| 6 | 39.5–48 | TWO PHILOSOPHIES. / ONE CHOICE. | Verdict / CTA |

## Sound

Music bed + seven placed SFX (impact at the cuts), no narration — the style is
typography-led. Mixed to roughly −14 LUFS with a limiter. Source files are the same
locally synthesized / CC-licensed assets used in v2 (`../media-manifest.md`).

## Facts

Display, camera, chip and battery figures are the ones in the supplied reference frames,
kept with their original qualifiers ("manufacturer-rated", "no unverified benchmark
scores", "megapixels ≠ camera winner"). No camera sample or benchmark was fabricated.

## Assets

- Apple: official product renders from apple.com (product-viewer / contrast images).
- Samsung: official Galaxy S26 Ultra feature imagery from samsung.com/in, including the
  cobalt-violet front+back product shot and the camera / chip / battery banners.
- Fonts: Inter (Light / Regular / Medium) and Noto Sans Devanagari, SIL OFL.

## Render

```bash
python3 render_v3.py --stills 3.5,11,19,27,35,43 --scale 0.5
python3 render_v3.py --clip 0 3 --scale 0.5 --out qc/motion_test.mp4
python3 build_v3.py      # 6 chunks -> concat -> mux -> compact MP4
```

Browser rendering is unavailable on this Android/arm64 device, so the compositor is
Pillow + numpy piped to FFmpeg. Delivery: 1080×1920, 30 fps, H.264/AAC.
