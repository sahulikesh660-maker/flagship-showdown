# Media asset manifest — copy_guru_ai

Staging folder: `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/`
Author: media sub-agent (team: media). Date: 2026-11-26.

## Provider / sign-in status

- `auth status`: **not signed in to HeyGen.** Per delegation, no sign-in prompt was issued and no wait occurred.
- HeyGen catalog music, HeyGen generated images and HeyGen Voice Turbo: **unavailable**. No prices were quoted.
- Local Kokoro TTS could not be installed: this Android/Python 3.14 environment has no `onnxruntime` / `espeakng-loader` wheels, so `npx hyperframes tts` is unavailable.
- Fallbacks used: **edge-tts** (`hi-IN-MadhurNeural`, no sign-in) for the voiceover; **local NumPy synthesis** for the music bed and three SFX; **reused cached Openverse / bundled SFX** via `media-use resolve --local-only --reuse` for the other four; **official Apple/OPPO product-page images** fetched directly.
- No generated image is presented as a real phone test or a real camera sample. No camera sample was captured or fabricated.

## Assets

All paths absolute. Deliverables total **1,969,002 bytes (~1.88 MiB)** across 13 files (9 audio + 4 images); whole staging folder incl. small build scripts/ledger ≈ 2.5 MB.

### Voiceover

| Asset | Path | Type / duration / size | Source & licence |
| --- | --- | --- | --- |
| Continuous Hindi/Hinglish VO | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/voiceover_hindi_hinglish.mp3` | voiceover, 49.36 s, 593,324 B, MP3 96 kbps mono | Synthesized with edge-tts 7.3.1, voice `hi-IN-MadhurNeural` (Microsoft Edge neural voice, free public endpoint, **no account/sign-in**); rate +24%, pitch +5 Hz. One continuous file with 0.15–0.28 s gaps between beats. Build script: `_build/make_vo.py`, `_build/assemble_vo.py` (in staging folder). |

### Music

| Asset | Path | Type / duration / size | Source & licence |
| --- | --- | --- | --- |
| Continuous cinematic electronic bed | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/music_bed_cinematic_electronic.mp3` | music, 50.00 s, 801,270 B, MP3 128 kbps stereo, integrated −14.6 LUFS, LRA 4.0 LU, true peak −6.7 dBFS | **Locally synthesized** from scratch with NumPy (`_build/make_music.py`): F-minor progression, 120 BPM, sub/kick with sidechain ducking, hats, 16th arp with delay, lead, pad, 3-bar rising riser + snare roll, final impact at 46 s and decaying tail. No third-party audio, no HeyGen catalog track (unavailable). Free to use with this project. Continuous, no interruptions. |

### Sound effects (one file each)

| Asset | Path | Duration / size | Source & licence |
| --- | --- | --- | --- |
| Deep bass impact | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/sfx_deep_bass_impact.mp3` | 2.00 s, 49,360 B | Openverse via HyperFrames cache: "Stinger 3.wav" by **AudioPapkin**, **CC0 1.0**, https://freesound.org/people/AudioPapkin/sounds/441342 — reused SHA `528e286aae8acdfe`. |
| Digital whoosh | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/sfx_digital_whoosh.mp3` | 3.16 s, 69,196 B | Openverse: "Deep Whoosh #1" by **Kinoton**, **CC0 1.0**, https://freesound.org/people/Kinoton/sounds/351256 — reused SHA `8e4dccf0697f7faf`. |
| Mechanical transition | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/sfx_mechanical_transition.mp3` | 2.00 s, 47,535 B | Openverse: "Suspense Whoosh/Transition" by **tyops**, **CC BY 4.0** — attribution required in the published video: https://freesound.org/people/tyops/sounds/275143 , https://creativecommons.org/licenses/by/4.0/ — reused SHA `ab322fc60a0ead5a`. |
| Camera shutter | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/sfx_camera_shutter.mp3` | 0.42 s, 7,984 B | **Locally synthesized** (mechanical triple click + body resonance), `_build/make_sfx.py`; no third-party source. |
| Power-up | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/sfx_power_up.mp3` | 1.15 s, 19,687 B | **Locally synthesized** (rising harmonic sweep + flash), `_build/make_sfx.py`; no third-party source. |
| Precision UI beep | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/sfx_precision_ui_beep.mp3` | 0.32 s, 8,453 B | Openverse: "Chime Notification" by **Jofae**, **CC0 1.0**, https://freesound.org/people/Jofae/sounds/380482 — reused SHA `31e06d1c9339980f`. |
| Final cinematic impact | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/sfx_final_cinematic_impact.mp3` | 2.60 s, 42,674 B | **Locally synthesized** (sub boom + noise burst + inharmonic metal ring + tail), `_build/make_sfx.py`; no third-party source. |

Ledger with original provenance: `media-staging/.media/manifest.jsonl` and `.media/audio/sfx/CREDITS.md`.

### Official product imagery

These are **official product renders / marketing images from the manufacturers' own sites**, not independent tests, not camera samples. Copyright remains with the respective company; use for editorial commentary/illustration with attribution. They are **not** Creative Commons and **not** licensed for reuse as your own product photography.

| Asset | Path | Dimensions / size | Source URL & licence note |
| --- | --- | --- | --- |
| iPhone 18 Pro — official camera close-up render | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/apple_iphone18pro_camera_official.jpg` | 748×494, 69,439 B | https://www.apple.com/v/iphone-18-pro/e/images/overview/aio/hero__elo7tt0mnqy6_large.jpg — © Apple Inc. Official product imagery, editorial/reference use; rights remain with Apple. |
| iPhone 18 Pro — official "18" marketing hero | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/apple_iphone18pro_hero_official.webp` | 1200×630, 10,830 B (locally converted from Apple PNG to WebP) | https://www.apple.com/v/iphone-18-pro/e/images/meta/iphone-18-pro_overview__bl9no3txkonm_og.png — © Apple Inc. Official marketing image, editorial/reference use; rights remain with Apple. |
| OPPO Find X10 Pro Max — official product render (front + back) | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/oppo_findx10promax_product_official.png` | 480×600, 201,312 B | https://www.oppo.com/content/dam/oppo_com/common/mkt/v2-2/find-x10-series-en/list-page/find-x10-pro-max/480-600-white.png — © OPPO. Official product imagery, editorial/reference use; rights remain with OPPO. |
| OPPO Find X10 Pro Max — official camera-module render | `/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/media-staging/oppo_findx10promax_camera_official.webp` | 818×900, 47,938 B (locally downscaled from OPPO 2991×3291 PNG to WebP) | https://www.oppo.com/content/dam/oppo_com/oppo/product-asset-library/find-x/find-x10-series-en/find-x10-pro-max/en/white-gray/v1/assets/camera-en-phone.png — © OPPO. Official product render, editorial/reference use; rights remain with OPPO. |

Source pages verified (HTTP 200, correct titles):
- https://www.apple.com/iphone-18-pro/ — "iPhone 18 Pro and iPhone 18 Pro Max - Apple"
- https://www.oppo.com/en/smartphones/series-find-x/find-x10-pro-max/ — "OPPO Find X10 Pro Max - Triple 200MP Camera System | OPPO Global"

The OPPO product page also hosts a landscape photo labelled as camera imagery; it was **deliberately excluded** because it is a camera sample, not a product render, and must not be presented as a test. No generated phone image and no fake camera sample was created.

## Exact voiceover script + timing (for captions)

Source of truth: `_build/vo_timing.json` in the staging folder. Times are approximate (derived from the decoded line lengths plus the inserted gaps); the final continuous MP3 is 49.358 s. Spoken text is exactly the text below; capitalisation in the brief ("CAMERA KING KAUN?", "Itne paise dena worth it hai?") is a style cue — TTS normalises case.

| # | Start | End | Exact spoken line | Required element |
| --- | --- | --- | --- | --- |
| 1 | 0.00 | 4.22 | `200MP vs iPhone! Camera king kaun?` | hook "200MP vs iPhone!" + "CAMERA KING KAUN?" |
| 2 | 4.37 | 9.51 | `Dono flagship. Dono statement. Ab comparison shuru.` | setup |
| 3 | 9.79 | 16.22 | `Camera: official figures, sensor aur processing. Low light yahi asli test hai.` | camera beat |
| 4 | 16.50 | 21.54 | `Gaming: high refresh, powerful chip, aur cooling. Stable speed?` | gaming beat |
| 5 | 21.82 | 28.13 | `Battery: official capacity aur fast charging. Numbers official, verdict practical.` | battery beat |
| 6 | 28.41 | 31.34 | `Display: crisp, bright, buttery smooth.` | display beat |
| 7 | 31.62 | 37.57 | `Features: AI tools, updates, aur ecosystem. Chhoti cheezein, bada farq.` | features beat |
| 8 | 37.85 | 41.65 | `Ab asli sawaal: itne paise dena worth it hai?` | value question "Itne paise dena worth it hai?" |
| 9 | 41.93 | 45.45 | `Value? Aapka budget, aapka use.` | value framing |
| 10 | 45.73 | 49.36 | `A ya B? Comment karo aur follow karo.` | close |

Fact-safety: the only numeric claim is the hook's "200MP", corroborated by OPPO's official product-page title ("Triple 200MP Camera System"). All other spec language uses "official figures"/"official capacity" or poses a question; no invented benchmark, battery, charging or camera numbers, and no "winner" claim.

## What could not be obtained

- HeyGen sign-in: absent (by instruction, not requested). Catalog music, AI-generated images and Voice Turbo were therefore unavailable.
- Kokoro on-device TTS: unavailable — no wheels for this Android Python 3.14 environment (`onnxruntime`, `espeakng-loader` missing).
- No official *footage/video* of the phones was collected; only official still product imagery. No real-world test footage or camera sample is included.
