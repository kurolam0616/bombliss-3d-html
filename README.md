# 1010! Bombliss 3D — a single-file 3D web remake

**One HTML file. Double-click to play. Offline. Zero external requests.**
A 3D (Three.js r128) remake of **1010! Bombliss** — the 10×10 block-puzzle / bomb-chain game —
with landscape **and** portrait layouts, a low-performance mode, four languages, an illustrated how-to-play
guide and a generated background-music loop.

![Title screen](screenshots/01-title-en-landscape.png)
![Gameplay](screenshots/07-game-casual-ja-landscape.png)

> **Play:** open [`Bombliss-3D.html`](Bombliss-3D.html) in Chrome / Edge / Firefox / Safari (desktop or mobile),
> or grab the same file from the **Releases** page. That single 1.76 MB file contains everything
> (Three.js r128, the game, 111 strings × 4 languages, and the 58-second BGM loop as base64).

---

## Features (v1.3.0)

### Game
- 10 × 10 board, no gravity, **no rotation**; 3 pieces in the tray, place one per turn.
- Fill a whole row or column to blast. The blast size is set by how many rows **+** columns you completed at once:
  `1 → Cross (5 cells) · 2 → Cross+ (9) · 3 → 5×5 · 4 → 7×7 · 5+ → 9×9`.
- Only bombs caught in the blast detonate; detonating another bomb starts a **chain (BFS waves)** — later waves score more.
- **2×2 bombs merge instantly into one big bomb** (always 7×7) — physics-free, it just happens.
- Every 8 turns an **all-bomb piece** is offered (see the counter ring in the HUD).
- Score per cleared cell: `1 × (1 + chain wave) + rows·cols completed this turn`.
- 4 modes: **CASUAL / NORMAL / EXPERT / CUSTOM** (pick shapes, bombs per piece, all-bomb interval).
  - CASUAL: 24 shapes, 1–2 bombs per piece; from turn 21 the 5-block shapes join (29 shapes).
  - NORMAL: 38 shapes, 0–1 bombs per piece, 40 % of draws come from the bomb pool.
  - EXPERT: 41 weighted shapes (165 entries), 0–1 bombs per piece.
- 42 piece shapes in 11 groups, deterministic RNG (mulberry32) so `?seed=N` replays the same game.

### 3D presentation
- Board, tray and pieces are real 3D geometry (Three.js r128, instanced meshes).
- **Cube bombs** (bevelled cube + cube-face texture + metal cap + curved fuse + spark), **one big cube bomb** for a merged 2×2,
  and a pooled **flame system** on every blast: fireballs, rising flame tongues, embers, scorch marks, shockwave, shake.
- Low-performance mode keeps flames (fewer sprites, no embers, Lambert materials, no shadows).

### Platform
- **Landscape and portrait** — the camera refits to the board + tray bounding box on `resize` / `orientationchange`;
  in portrait the tray moves below the board. No letterboxing.
- **Low-performance mode**: `?lowperf=1|0`, a `QUALITY` chip in the UI, and auto-detection
  (>26 ms average frame time, ≤2 cores, or ≤2 GB device memory) → toast + remember choice.
  LOW = 0.75 pixel ratio, no shadows, no anti-alias, plain boxes, no embers, ~30 fps cap.
- **Touch-friendly controls**: while dragging, the piece floats above your finger (the drop target sits 2 cells / ≥56 px above the fingertip) and a ghost shows on the board; releasing on an invalid spot or tapping an occupied cell never cancels the piece — it stays in hand so you can drag again (only CANCEL / Esc / gamepad B / tapping the same tray slot puts it back). Tray and board hit areas are enlarged, every touch button is ≥ 44 px.
- Keyboard, touch/pointer (tap-tap or drag-and-drop), and gamepad input. `prefers-reduced-motion` respected.

### Languages (formal written Chinese / English / Japanese)
- **繁體中文 · 简体中文 · English · 日本語** — 111 keys each, switchable live from the title screen;
  auto-detected from the browser, or forced with `?lang=`.

### Illustrated how-to-play
- 9 illustrated sections (basic rules, three steps, blast-size grid table, bombs & chains, big bomb,
  all-bomb gauge, scoring, difficulties, controls) drawn with pure DOM/CSS + inline SVG.

### BGM
- One randomly generated instrumental loop (58 s seamless, −16 LUFS, 96 kbps mp3, embedded as base64).
- Starts after the first user gesture, volume 0.32, ducks on pause, toggle with the `MUSIC` chip or the `B` key.

## Controls

| Action | Keyboard | Touch / mouse | Gamepad |
|---|---|---|---|
| Pick a piece | ←→ / Q E / Tab | tap tray piece | D-pad |
| Move | arrows / WASD | drag (piece floats above your finger) or tap a cell | stick / D-pad |
| Place | Enter / Space | release on a valid cell, or tap it | A |
| Cancel | Esc | CANCEL button (an invalid drop just keeps the piece in hand) | B |
| Pause | P | PAUSE | Start |
| Sound / Music | M / B | SOUND · MUSIC chips | Y |
| Language | L | language chips | — |
| Reset camera tilt | R | two-finger drag | — |

## URL parameters & console hooks

`?seed=N` · `?speed=0` (instant animations) · `?lowperf=1|0` · `?lang=zh-Hant|zh-Hans|en|ja` · `?bgm=0|1` ·
`?screen=game&difficulty=casual` · `?auto=1` (bot plays to game over) · `?selftest=1` (62 built-in assertions)

```js
window.__BL // newGame, snapshot, pick, moveTo, place, advanceWave, tapPiece, tapCell, setSpeed,
            // lowPerf/setLowPerf, layout, info, screen, visual, fxDemo, lang/setLang/strings,
            // bgm/setBgm, difficulty, autoPlay, startAt, setMuted, pause…
```

## Verification (headless Chromium 156 + SwiftShader, run by the author)

| Check | Result |
|---|---|
| `?selftest=1` | **70 / 70** assertions, `[ready] Bombliss-3D 1.3.0`, 0 console errors |
| Logic parity vs the reference core | 7 seeded traces, **463 actions** × 20 snapshot fields → **0 mismatch** |
| Big-bomb rendering vs board state | 46 merged states → greedy 2×2 cover → 0 mismatch |
| i18n | 4 × 111 strings match `verification/i18n/strings.json` exactly; live switching; no overflow |
| Touch (CDP touch events, 390×844 & 1440×900) | drag lift = 2 cells (60 px portrait / 136 px landscape), floating piece visible, invalid release keeps `dragging` (turn count stays 0), occupied-cell tap keeps the piece, CANCEL / re-tap slot / Esc cancel, tray hit padding + board border tolerance, touch buttons ≥ 44 px, mouse path matches |
| Layout | 1440×900 landscape and 390×844 portrait: board + tray inside viewport, no overlap |
| Low-performance | pixel ratio 0.75, shadows off, 17 draw calls (HIGH 18), flames still visible |
| BGM | `<audio loop>` data-URI mp3, 58 s, plays after first gesture, toggle persisted |
| Soak | 600 turns: geometries 34→34, textures 9→9 (no leak) |

The scripts, reports and the expected parity traces live in [`verification/`](verification/).

## Repo layout

```
Bombliss-3D.html               the game (single file, 1.7 MB)
screenshots/                   UI screenshots (EN / 简中 / 日本語, landscape + portrait)
docs/RULES.md                  canonical game rules (v1.0 → v1.2 deltas)
docs/SPEC-v1.2.md              spec for v1.2 (difficulty, i18n, guide, BGM, hooks/selftest)
docs/SPEC-v1.3.md              spec for v1.3 (touch-friendly controls)
verification/                  test scripts, reports, i18n tables, BGM generator + metadata
```

## How it was made

- Rules come from the 2D reference project [`kurolam0616/1010-bombliss-unified`](https://github.com/kurolam0616/1010-bombliss-unified)
  (v3.2.0 canon, itself a TrimUI Smart Pro port). The 3D web build keeps that logic 1:1 and adds
  presentation, shape pools (v1.1), cube bombs + flames (v1.1.1), and v1.2.
- The single-file implementation was written by **Antigravity (agy)** from written specs + a hand-off pack;
  the specs, i18n text, difficulty tuning (bot simulations), BGM generator and the verification suite were
  written by the author, and every version was independently re-tested before release.
- `verification/gen_bgm.py` generates a track with RunComfy ACE-Step 1.5 and folds it into a seamless loop with ffmpeg
  (crossfade + loudnorm). The current track: chiptune + marimba, 104 bpm, seed 1890528536 (`verification/bgm_metadata.json`).

## Version history

- **v1.3.0** — touch-friendly controls: 2-cell `lift` + floating piece above the finger, invalid drop no longer cancels
  (the piece stays in hand; only CANCEL / Esc / B / re-tap puts it back), larger tray/board hit areas and ≥ 44 px touch buttons,
  updated touch hints in 4 languages, 70 selftest assertions.
- **v1.2.0** — difficulty rework (`casual / normal / expert`), CASUAL gains 5-block shapes from turn 21,
  all-bomb interval 5→8, 4-language i18n, illustrated how-to-play guide, embedded 58 s BGM, storage v3 (migrates v2).
- **v1.1.1** — cube-shaped bombs (bevelled cube + cap + fuse + spark), one big cube bomb for 2×2 merges.
- **v1.1.0** — blast flames (fireballs, flame tongues, embers, scorch), 18 new shapes (42 shapes / 11 groups), new pools (24 / 38 / 32 / 165).
- **v1.0.0** — 3D remake: board, tray, blasts, chains, landscape/portrait fit, low-performance mode.

## License & disclaimer

Code and text: MIT — see [LICENSE](LICENSE).
This is a **fan-made, non-commercial** remake inspired by *1010!* and *Bombliss*; it is not affiliated with or
endorsed by the original rights holders. All trademarks belong to their respective owners.
