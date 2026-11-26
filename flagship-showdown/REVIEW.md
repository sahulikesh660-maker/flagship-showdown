# REVIEW — Flagship Showdown (Phase 2a: figures wired)

## Status
9:16 **1440 × 2560**, **30 fps**, root **48 s** (1440 frames), 9 scene compositions. Phase 1 built the motion; **Phase 2a wires the verified figures** from `flagship-showdown-research.md` and the supplied scope decision. **No render, no GitHub push** — audio manifest is still pending and the delivery render command will come from Jarvis.

Scope in the film: **iPhone 18 Pro Max** (₹1,79,900) vs **OPPO Find X10 Pro Max** (₹1,99,999). The source log is accessed 26.11.26; every on-screen number carries a tiny title-safe source/date line.

## Slots filled (exact values)
| Scene | Slot | Value on screen | Source/date tag |
|---|---|---|---|
| hook | `hook-title` | `200MP VS iPHONE` | `OPPO India · 26.11.26` (`hook-source`) |
| hook | `hook-sub` | `KAUN HAI ASLI KING?` | — |
| faceoff | `faceoff-name-a` | `iPhone 18 Pro Max` | `Apple India / OPPO India · 26.11.26` (`faceoff-source`) |
| faceoff | `faceoff-name-b` | `OPPO Find X10 Pro Max` | same |
| camerawar | `cw-title` | `CAMERA TEST` | `OPPO India / Apple India · 26.11.26` (`cw-source`) |
| camerawar | `cw-sub` | `3×200MP vs 48MP TRIO` | same |
| camerawar | `cw-tag-l` | `OPPO · WIDE + ULTRA + TELE` | same |
| camerawar | `cw-tag-r` | `APPLE · 48MP f/1.48–f/4.0` | same |
| performance | `perf-title` | `POWER VS POWER` | `91mobiles · 26.11.26` (`perf-source`) |
| performance | `perf-sub` | `A20 PRO vs DIMENSITY 9600 PRO` | same |
| performance | `perf-label-a` | `APPLE · GEEKbench CPU LEAD` | same |
| performance | `perf-label-b` | `OPPO · AnTuTu LEAD` | same |
| battery | `batt-value` | `8000 mAh` (+ `TYPICAL`) | `8000 mAh: OPPO India · PCMark: 91mobiles · 26.11.26` (`batt-source`) |
| battery | `batt-second` (new) | `91mobiles PCMark: 20h43m` | same |
| battery | `batt-apple` (new) | `43h video — Apple claim` | `Apple India · 26.11.26 · CLAIM` |
| display | `dsp-title` | `PREMIUM FEEL` | `Apple India / OPPO India · 26.11.26` (`dsp-source`) |
| display | `dsp-tag` | `6.78″ 120Hz vs 6.9″ 120Hz` | same |
| display | `dsp-label-a` | `APPLE · 3000 NITS PEAK` | same |
| display | `dsp-label-b` | `OPPO · 2000 NITS HBM` | same |
| smart | `smart-line-1` | `iOS 27 · SIRI AI` | `Apple India / OPPO India · 26.11.26` (`smart-source`) |
| smart | `smart-line-2` | `ColorOS 17 · AI MIND PILOT` | same |
| smart | `smart-roll-1/2/3` | `CAMERA` / `BATTERY` / `AI` | same |
| verdict | `verdict-winner-0..5` | `OPPO`, `APPLE`, `SPLIT`, `OPPO`, `OPPO`, `APPLE` | `Sources: Apple India / OPPO India / 91mobiles · 26.11.26` (`verdict-sources`) |
| verdict | new note | `*pro workflow, no head-to-head video test` | tied to the VIDEO winner |
| final | `final-kicker` | `SAB KUCH DEKH LIYA?` | no numbers |
| final | `final-question` | `YOUR PICK: IPHONE OR OPPO?` | no numbers |
| final | `final-cta` | `COMMENT A OR B` | no numbers |
| final | `final-follow` | `FOLLOW FOR REAL TECH COMPARISONS` | no numbers |

The six verdict winners were hidden/empty in phase 1; each now **reveals with its own tween** at 1.25 / 2.30 / 3.35 / 4.40 / 5.45 / 6.50 s, just after its row lands. The video footnote tween follows the APPLE video winner. Comparison bars remain neutral — Geekbench and AnTuTu are different tests, never scaled on one axis.

## Truth guardrails honoured
Banned phrases absent: `43h tested`, `3600 nits full-screen`, `200MP = better`, `80W = 80 min`, Apple RAM assertions, OPPO marketing images as camera samples, back-material claims. Apple's `43h video` is labelled **claim** and kept visually separate from 91mobiles' measured PCMark result; the two are not presented as one comparable test. Camera copy describes hardware, not superiority.

## Resolved — display size aligned to scope
`dsp-tag` now reads `6.78″ 120Hz vs 6.9″ 120Hz`. The earlier `6.3″` value described the iPhone 18 Pro, not the scope phone — the **6.9″ iPhone 18 Pro Max** (research §2.1). QC flagged the mismatch as P1; the string was corrected in both the editable composition reference and the fallback renderer. No motion change.

## What I measured
- `check --json` after wiring: **lint 0 errors, 0 warnings**; `layout`, `motion`, `contrast`, `craft` all 0/0.
- Fit adjustments made for the longer copy: face-off product names reduced 74→52 px; display gauge labels moved up and re-sized to stay inside title-safe.
- Contract unchanged: one paused timeline per scene, no unseeded randomness/timers/network, transforms only, no CSS transform on GSAP-animated elements.

## What I could NOT verify
- Runtime check and `snapshot --review` both abort with **`Unsupported platform: android arm64`** — no Chrome headless shell for this architecture. No browser binary was found for `HYPERFRAMES_BROWSER_PATH`. **No rendered frames were captured or looked at**; appearance is reviewed by code only. The cache-permission error from phase 1 is gone (Jarvis patched that guard), so this is now the sole runtime blocker.
- Sound: still absent (`audio_none` info kept on purpose); the audio manifest is pending.

## Beat-by-beat (code review, not rendered frames)
HOOK: frame 0 already bold `200MP VS iPHONE`. FACE OFF: both full product names. CAMERA WAR: sourced lens/aperture callouts. PERFORMANCE: chip dive + neutral bars under Geekbench/AnTuTu labels. BATTERY: 8000 mAh + PCMark on the battery, Apple claim separately labelled. DISPLAY: sourced brightness/HBM labels. SMART: sourced OS/AI lines. VERDICT: six sourced winners reveal one by one with footnote + source line. FINAL: pick/comment/follow CTAs.

Weakest shot remains CAMERA WAR's split panes; consider a single morphing lens if a visual review flags it.

## Next
When the audio manifest arrives: add timed `<audio>` elements in `index.html`, each with an `id`, `data-start`, `data-duration`, `data-track-index` and `src="assets/..."`; then re-run check and snapshot on a supported runtime, and render only with Jarvis's exact command and settings.

## Delivery note
Render/publish intentionally skipped. A HyperFrames usage note may be sent to the person's account by the CLI; no permission was requested, per instruction.
