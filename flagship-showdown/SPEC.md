# SPEC — Flagship Showdown (Phase 1: motion structure)

## GOAL
The viewer feels a 48-second, no-breath flagship phone duel — camera, power, battery, display and features decided in six quick verdicts — and is pushed to comment A or B. No claim is made until research verifies it: this build is motion + neutral graphics only, zero numbers on screen.

## OUTPUT
HyperFrames project, **1440 × 2560 px** (9:16 Reels), **30 fps**, H.264/AAC on final render. Render is explicitly NOT done in this phase. Root `data-duration="48"`.

## TIME
- 48 s × 30 fps = **1440 frames**.
- Music clock: **120 BPM** → 15 frames/beat, 60 frames/bar = 2.000 s. Cuts land on bar lines; new visual event every 1 bar (2 s), inside the brief's 1.5–3 s window.
- Scene slots (local seconds; host start → host end):
  1. `hook` 0–3 (90 f)
  2. `faceoff` 3–7 (120 f)
  3. `camerawar` 7–13 (180 f)
  4. `performance` 13–18 (150 f)
  5. `battery` 18–23 (150 f)
  6. `display` 23–28 (150 f)
  7. `smart` 28–35 (210 f)
  8. `verdict` 35–43 (240 f)
  9. `final` 43–48 (150 f)
- Final scene is 43–48 s (5 s) so the film stays at 48 s, inside the requested 45–50 s. Its last line holds ≥ 2 s.

## LOOK
- **Ground**: `#05060B` near-black, solid fill; all atmosphere is a *local* radial glow, never a full-frame linear gradient (avoids H.264 banding). Vignette 8% via a radial overlay child. Grain 0% (no footage).
- **Ink**: `#F2F5FA` off-white. Secondary text `#9AA7B8`.
- **Accent 1 — electric blue** `#2F80FF`: one highlighted word per shot at full saturation; atmosphere at 18% opacity; energy, meters and hero gain.
- **Accent 2 — warm orange** `#FF7A1A`: rival side, collision fragments and the two A/B chips only. Never behind text.
- **Metallic silver** `#C7D0DC`: phone frames and scoreboard, built from a 5-stop linear gradient — 0% `#F5F8FF`, 35% `#8C97A6`, 55% `#E8EEF7`, 75% `#5A6573`, 100% `#D6DEE9` — simulating roughness ≈ 0.45. Highlight edges via `border`/`box-shadow`, not CSS filters.
- **Display face**: Archivo Black 900, tracking −0.02em, line-height 0.92. Hero line = 7.5% of short side = **108 px** at 1440 wide (vertical social scale); a two-word kicker = **60 px**.
- **Body face**: Inter 700/500, tracking +0.08em for uppercase labels at **30 px** minimum; never below **28 px** at this canvas.
- **Medium**: a CSS-built product studio — layered 3D-ish planes, reflective gradients, a contact shadow `rgba(0,0,0,0.55)` blur 40 px offset `0 24px`, no WebGL, no 3D library. Depth from `perspective: 1400px`, `translateZ` layers, parallax and camera moves.
- **Light**: warm key from upper-left (135° gradient), cool blue rim from behind/right, two soft horizontal strip reflections on metal.

## OBJECTS
- **Phone** (both sides): 360 × 740 px, radius 96 px, silver frame, dark reflective screen `#0B1020` with a diagonal specular sweep, pill island, triple-lens module (3 concentric lens circles + flash), side button. Reads as a phone without a label.
- **Lens rings / sensor**: concentric divs, 3 rings, glare arc; used in the camera-war diagrams.
- **Chip**: 260 × 260 px square, radius 28 px, silver die + 8 circuit traces + inner core.
- **Battery**: 300 × 560 px rounded body, terminal cap, energy cable, filling gauge.
- **Scoreboard**: 6 vertically stacked rows (NOT a row of three cards): category label, two brand chips, VS divider, crown token.
- **UI panels** (smart): abstract rows, bars and toggles only — no invented software screens or brand UI.

## MOTION
- **Ease by role**: arrivals `expo.out` (0.22–0.35 s); camera/colour moves `power2.inOut` (scene-length); exits `power3.in` (0.12–0.20 s); zoom-through `power3.in` (0.35 s); badge land `back.out(1.4)`.
- **Camera**: one continuous move per scene, `power2.inOut`, total travel 600–1600 px / 12–26° rotation over the slot. The camera wrapper (`.camera`, `perspective:1400px`) is tweened, never text layers.
- **Overlap**: next element enters when the previous is 35% done. Stagger: words 90 ms, list rows 110 ms, particles seeded.
- **Entrances vary** per shot: blur-in, scale-through, horizontal wipe, slot roll, iris — never the same fade-and-slide.
- **Titles land dead still** and hold ≥ 0.5 s + 0.3 s/word; then exit with the scene.
- **Particles**: 12–24 divs per burst, positions from a seeded mulberry32 PRNG (constant seed per scene), tweened on `x/y/scale/opacity` only. No unseeded `Math.random()`.
- **No** `Date.now()`, timers, `repeat:-1`, network fetches, media play/pause, tweened `display/visibility/autoAlpha` on a `.clip`, or CSS transforms on GSAP-animated elements.

## SHOTS
| # | Frames | One hero move | What the viewer reads | Sound (phase 2) | Handoff |
|---|--------|---------------|-----------------------|-----------------|---------|
| 1 hook | 0–90 | two phones fly toward camera, light collision | "IPHONE VS OPPO" / "KAUN HAI ASLI KING?" (frame 0 already bold) | riser + impact | fragments become orbiting phones |
| 2 faceoff | 90–210 | orbital camera while both phones rotate 3D, camera modules explode outward | "FACE OFF" + both product names | whoosh | lens ring carries into next shot |
| 3 camerawar | 210–390 | split panes separate, lens rings/zoom rings scale, sensor callouts assemble | "CAMERA TEST!" | ticks | ring iris into chip |
| 4 performance | 390–540 | camera dives into chip, meters and bars grow | "POWER VS POWER" | low pulse + ticks | cable/bars become battery gauge |
| 5 battery | 540–690 | giant battery rises, energy cable snakes in, gauge fills | "BATTERY KA BOSS?" | charge sweep | battery edge becomes screen edge |
| 6 display | 690–840 | macro push across dark studio glass, brightness/refresh arcs sweep | "PREMIUM FEEL KAUNSA?" | soft tick | glass panel flips into UI panel |
| 7 smart | 840–1050 | three abstract UI panels assemble in spatial depth, one rolls through options | "FEATURES THAT ACTUALLY MATTER" | three pops | panels stack into scoreboard rows |
| 8 verdict | 1050–1290 | 3D scoreboard assembles mid-air, 6 rows reveal one by one | 6 categories + two brand chips each (no winner asserted yet) | riser + 6 ticks | rows collapse into two hero phones |
| 9 final | 1290–1440 | phones orbit then split into two hero shots, A/B chips land | "YOUR PICK" / "IPHONE OR OPPO?" / "COMMENT A OR B" / "FOLLOW FOR MORE" | final hit + fade | loop-ready hold ≥ 2 s |

## BANNED
- dark void with small things floating in its middle → every shot has a built surface / hero object ≥ 40% of frame;
- purple/blue mesh gradients, glass cards, neon-orb decoration → only solid + local radial glow; particles are motivated by the collision;
- everything centred, everything fading and sliding up → varied entrances, deliberate asymmetry, titles land still;
- three cards in a row, KPI grids → verdict is a vertical 6-row stack;
- docked logo, corner brackets, HUD decoration → no logo anywhere yet;
- invented specs, scores, percentages, prices, camera samples, software screens, winner claims → **zero digits on screen** in this phase; all copy is variable-driven and neutral.

## QA
Snapshot and inspect: t = 0 (thumbnail/hook), 1.6 (collision), 4.6 (face-off orbit), 9.0 (camera war), 15.0 (chip dive), 20.5 (battery fill), 25.5 (display macro), 31.0 (UI panels), 38.0 / 41.0 (scoreboard), 45.0 / 47.0 (final). Verify: no digits visible anywhere; all text inside x 144–1296 / y 256–2304; a new event each bar; continuous camera motion in all 9 scenes.

## PHASE 2 WIRING (deferred — do not build now)
Research files `flagship-showdown-research.md` and `media-manifest.md` are owned by another agent. On receipt: wire verified figures into the `data-var-text` slots listed in `REVIEW.md`, add source/date labels, add the real music/voice/SFX as timed `<audio>` with ids, then run check → review → render (H.264/AAC).
