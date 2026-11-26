# THE ULTIMATE FLAGSHIP SHOWDOWN

A 48-second vertical (9:16) Hindi/Hinglish smartphone comparison film: **iPhone 18 Pro Max vs OPPO Find X10 Pro Max**, made for Instagram Reels.

## Deliverable

- `flagship-showdown-final.mp4` — 1080×1920, 30 fps, H.264/AAC, ~48 s, sound-designed (Hindi/Hinglish voiceover, continuous music bed, timed SFX).

## What is in this repo

| Path | What it is |
|---|---|
| `flagship-showdown-final.mp4` | The delivered, QC'd video |
| `flagship-showdown-research.md` | 15-source verification dossier: specs, India prices, benchmarks, verdict evidence, source log (accessed 26 Nov 2026) |
| `media-manifest.md` | Voiceover script with timings, music/SFX assets, licence and source notes |
| `media-staging/` | Voiceover, music, SFX and official product imagery |
| `flagship-showdown/` | Editable HyperFrames composition (9:16, 1440×2560, 30 fps, 9 scenes, GSAP timelines) |
| `flagship-showdown-render/` | Phone-compatible PIL+FFmpeg renderer, source of the delivered MP4, QA frames and render notes |

## Editorial rules followed

- Every spec, price, benchmark and battery figure is sourced and dated in `flagship-showdown-research.md`; source tags appear on screen.
- Official brand claims (e.g. "43h video", "3600 nits local peak", "17-stop HDR") are labelled as claims, never as measured results.
- No invented camera samples, benchmark scores or software screens. Official product renders are shown as renders, not as camera tests.
- The video verdict is deliberately provisional where the evidence is thin: no independent head-to-head video test exists, and the performance result is a split call (Apple CPU / OPPO AnTuTu).

## Why two render pipelines

The editable HyperFrames project is the authored composition. This device is Android/arm64, where HyperFrames cannot launch a Chrome headless shell and no system Chromium is available. The delivered MP4 was therefore rendered by a deterministic PIL+numpy+FFmpeg implementation of the same nine-scene design, with the same official imagery, verified on-screen copy, captions and audio mix. `flagship-showdown/` remains the source of truth for further editing in the HyperFrames desktop app.

## Attribution

- Product imagery: © Apple Inc. and © OPPO, used as editorial product renders with attribution in the film.
- SFX "Suspense Whoosh/Transition" by **tyops**, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — credited in the film's final frame.
- Other SFX: CC0 (AudioPapkin, Kinoton, Jofae) or locally synthesized.
- Music bed and voiceover generated for this project (locally synthesized music; edge-tts `hi-IN-MadhurNeural` voiceover).

## Limitations

- No official product video footage or genuine camera samples were available; the film uses official still product renders and honest spec/data visuals.
- HeyGen sign-in was unavailable, so catalog music, generated imagery and Voice Turbo were not used.
- Prices were correct as of 26 November 2026 and can change.
