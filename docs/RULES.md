# 1010! Bombliss — Canon Rules

This file is the spec. If a rule changes it changes **here first**, then in `src/core/`, then every
target is rebuilt. The reference for "what the game actually does" is the TSP edition
(`1010-bombliss@de86c17`, `pygame/`), whose unmodified copy of the logic lives in `reference/pygame/`
and is re-run by `npm run test:parity`.

Platform: TrimUI Smart Pro build = the canon *rules and controls*. Presentation is 1280×720 landscape
letterboxed into whatever the host offers; portrait is not a second layout.

---

## 1. Board and placement

| Thing | Value |
|---|---|
| Grid | 10 × 10 cells |
| Cell states | `0` empty, `1` block, `2` bomb, `3` large bomb |
| Gravity | **none** — a piece stays where it lands |
| Anchor | the piece's bounding-box top-left sits on the cursor cell |
| Legal placement | every block inside the board **and** on an empty cell |
| Rotation | **none** (v3.2.0) — a piece is placed exactly as it was generated |
| Cursor clamp | rows/cols clamped to 0…9 |
| Drag cancel | returns the piece to the tray, no state change |

Picking a piece sets state `dragging`; placing removes it from the tray; the tray refills to 3 at the
end of the turn. Three offered pieces, one placed per turn.

## 2. Blast shapes (rows + columns that are complete)

`total = filledRows + filledCols`. Any non-empty cell counts as filled, bombs included.

| total | name | shape | cells |
|---|---|---|---|
| 1 | `Cross` | centre + 4 orthogonal neighbours | 5 |
| 2 | `Cross+` | orthogonal rays of length 2 | 9 |
| 3 | `5x5` | full square | 25 |
| 4 | `7x7` | full square | 49 |
| ≥5 | `9x9` | full square | 81 |

A **large bomb** always uses `7x7` regardless of `total`. Cells outside the board are dropped.

## 3. Bombs and the chain

- Bombs that get detonated are the bombs (`2`/`3`) sitting **in the complete rows/columns**.
- **2 × 2 merge is immediate and permanent (v3.2.0).** Every placement re-scans the board and promotes
  any 2 × 2 square of bombs to four large bombs, which stay purple until they detonate. The reference
  only merged inside the blast resolver and rolled the merge back when nothing exploded, so a completed
  bomb square was invisible until a line happened to clear — the merge never changed the blast result,
  only whether the player could see it.
- Waves are breadth-first: wave *w*'s blast cells that contain bombs become wave *w+1*'s bombs.
  A bomb is detonated at most once per turn.
- Within one wave the cell order is irrelevant (all cleared in the same batch, same multiplier); the
  parity gate compares waves and cell *sets*, not iteration order.

## 4. Scoring

For every cell cleared in wave `w` of a turn:

```
score += 1 * (1 + w) + totalFilled
```

with `w` zero-based and `totalFilled = filledRows + filledCols` for that turn. A single-line clear of
`k` cells is therefore `k * (1 + 1)`. There is no bonus for board occupancy and no penalty.

## 5. Piece economy

- Tray of 3. Every piece carries per-block bomb flags.
- **All-bomb piece**: every block is a bomb (`isBombPiece`). Spawned when the refill finds
  `bombInterval > 0 && bombPieceCounter == 0`.
- The counter starts at `bombInterval`, is decremented by one for each normal piece placed (never below
  zero), and is reset to `bombInterval` when an all-bomb piece is placed.
- Reference quirk kept on purpose: the counter is *not* consumed when the all-bomb piece is generated,
  so consecutive refills keep producing all-bomb pieces until one is actually placed.
- Default interval is 5 for every difficulty except custom.

## 6. Difficulty pools

`ALL_PIECES` = 24 shapes in 8 groups (1-, 2-, 3-, 4-block, 5-straight, 5-shape, 6-block, 9-block 3×3).

| Difficulty | Pool | Bombs per piece |
|---|---|---|
| EASY | 16 entries: 1/2/3/4-block + 5-straight | `1 … min(2, blocks)` |
| NORMAL | 23 entries: EASY + 5-shape + 6-block; 40 % of draws come from the 17-entry bomb pool (`NORMAL_BOMBS`) | `0 … 1` |
| HARD | 92 weighted entries / 23 shapes: 2-block ×1, 3 ×2, 4 ×3, 5-straight ×4, 5-shape ×6, 6 ×8, 9 ×6 | `0 … 1` |
| CUSTOM | uniform over the selected shapes | 0 / 0–1 / 1–2 |

Custom options: bombs per piece `OFF | 1 | 2`, all-bomb interval `OFF | 3 | 5 | 7 | 10`. An empty
selection falls back to a bomb dot so the run cannot soft-lock.

## 7. Game over

After the refill, if **no** offered piece fits anywhere **in its generated orientation**, the run ends.
The check is exhaustive over rows × cols but no longer over rotations (v3.2.0) — the rotation the
reference used to escape game over is gone, so the end state arrives sooner by design.

## 8. Controls (TSP canon)

Abstract actions only: `confirm / back / rotate / pause / mute / cycleLeft / cycleRight / nav(dr,dc)`.

| Action | TSP pad (Nintendo position) | Keyboard | Touch |
|---|---|---|---|
| pick / place | **A** = SDL 1 (east) | Enter / Space | tap piece, then tap board |
| cancel / back | **B** = SDL 0 (south) | Esc | CANCEL button |
| — (rotation removed) | **X** is unused | — | — |
| pause | **Start** = SDL 7 | P | CANCEL when idle |
| mute | **Y** = SDL 2 (west) | M | — (panel chip shows state) |
| tray cycle | **L / R** = SDL 4 / 5 | Q / E / Tab | tap slot |
| navigate | D-pad / left stick | arrows / WASD | tap cell, drag ghost |

- D-pad and stick are edge-triggered for menus; while dragging, a held direction repeats every
  **180 ms**.
- SDL hat Y is inverted on the TSP (`HAT_Y_INVERT`), which is why the handheld reads up as up; the
  standard Gamepad API reports it correctly, so the browser does not invert.
- Wave animation is **550 ms** per wave.
- Rendering is mode-aware (`touch` / `pad` / `key`): a touch device never shows `A/B/X/Y` or `ENTER`.

## 9. Cross-platform invariants

1. Same core, same seeds, same results on every target — the parity gate is run against the Python
   reference on every `npm run verify`.
2. The logical canvas is always 1280 × 720; the host letterboxes. No layout forks.
3. Everything renders live; there are no image assets besides brand icons (single-file build = one
   HTML file, 288 KB, zero network requests).
4. Offline by construction: the Electron shell cancels every `http(s)` request, and the PWA is proven
   by going offline and reloading.

## 10. Presentation and feel (v3.1.0)

These are **not** rules — the core in `src/core/` is unchanged and still parity-locked. They are the
numbers a UI change has to respect, measured in `05-shots/bombliss-feel/`.

| Thing | Value | Why |
|---|---|---|
| Wave dwell | 340 / 250 / 210 / 190 / 170 / 160 / 150 / 140 / 130 / 120 ms (min 120) | flat 550 ms locked the player out 83.6 % of a bot session |
| Wave skip | `confirm` after 90 ms of a wave | keeps input live; a 12-wave turn floors at 1.08 s |
| Input buffer | 220 ms | a press during the tail of a chain picks the next piece instead of being dropped |
| Cursor repeat | 180 ms | reference value |
| Placement pop | 160 ms, 1.0 → 1.09 → 1.0 | registers the landing |
| Clear afterimage | 220 ms, scale 1.0 → 1.16, white core | the cell reads as "popped", not "smudged" |
| Score roll | 260 ms | no teleporting numbers |
| Wave flash | peripheral vignette + board border, never a full-board white wash | the reference's 0.4 alpha white hid the cells being cleared |
| Chain label hold | 380 ms after the last wave | readable, then gone |
| Shake | amplitude ∝ blast cells (max 9 px, large bomb ×1.5), quadratic decay | size should be felt |
| Haptics | 8 ms place, 14–28 ms blast | touch only |
| Reduced motion | `prefers-reduced-motion: reduce` disables shake, particles and haptics | accessibility |
| Onboarding | 3 chips shown while `turnCount < 2` and the difficulty has no best score; copy follows the input mode | teaches by doing, then gets out of the way |
| Minimum contrast | 3 : 1 for non-text cues, 4.5 : 1 for small text | `probe_contrast.ts` enforces it by arithmetic |

## 10b. Parity table vs the original

`reference/pygame/` is a byte-identical copy of the TSP edition's logic; `scripts/parity_ref.py`
imports it unmodified and serialises snapshots. All values below come from `npm run test:parity`.

| Area | Original (TSP / pygame) | This build | Status |
|---|---|---|---|
| Blast offset tables (total 0…6) + large offsets | reference | same arrays, same order | identical |
| Piece table (24 shapes) + all 4 rotations | reference | same | identical |
| Pools & weights (easy/normal/normal-bombs/hard) | reference | same entry counts (16/23/17/92) | identical |
| RNG stream | `random.Random` | `mulberry32`, injected into both sides | identical 25-draw streams × 4 seeds |
| `resolve()` over 1500 generated boards (945 multi-wave) | reference | wave count, bomb sets, blast sets, board after, large-bomb rolls | 0 mismatches |
| Full-game traces: 4 difficulties × 400 random actions | reference | every snapshot after every action | 0 mismatches |
| Bot runs: 4 difficulties × up to 160 turns | reference | score, chain, counters, grid, tray | 0 mismatches |
| Scoring / counter / game-over rules | reference | same formulas | identical |
| Canvas / layout numbers | 1280×720, cell 66, tray 133×152 | same | identical |
| Controls | A/B/X/Y + Start + L/R | same actions, plus keyboard and touch mapping | extended, not changed |
| Keyboard events | arrive asynchronously | drained per frame (v3.0.0 cleared them before reading — keyboard was dead) | **fixed** (gate `behaviour`, real key events) |
| Ghost preview readability | 2.17 : 1 valid / 1.26 : 1 invalid | 13.03 : 1 / 6.53 : 1 + non-colour slash cue | **fixed** |
| Cursor over a block | 2.30 : 1 | dark halo + gold ring, 6.36 : 1 separation | **fixed** |
| Blast on blocks | 1.02 : 1 (invisible) | darken 42 % + warm rim 4.87 : 1 | **fixed** |
| Full-board white flash | hid the cells being cleared | peripheral vignette + border glow | **changed** |
| Wave pacing | flat 550 ms | curve 340→120 ms + skip + 220 ms buffer | **changed** |
| Score / bomb HUD | teleporting number, bare counter | 260 ms roll, ring gauge with `READY` | **changed** |
| Rotation | free 90° rotation while dragging | **removed** — pieces are placed as generated | **rule change** |
| 2×2 bomb merge | only inside the resolver, rolled back if nothing exploded | merged immediately after every placement and kept | **rule change** (blast results unchanged) |
| Game-over check | tries all four rotations | spawn orientation only | **rule change** (follows from rotation) |
| Custom-config screen rhythm | START/BACK drawn on top of the interval row; chips 8 px past the panel edge | rows re-spaced so nothing overlaps | **fixed** (gate `geometry`) |
| Mute feedback | audio only | panel chip `SOUND` / `MUTED` | **added** (gate `behaviour`) |
| Hint copy | always `A/B/X` | `touch` / `pad` / `key` wording | **added** (gate `behaviour`) |
| Small panel labels | 15 px | 16 px | adjusted for the readability gate |
| Modal card height | 330 px base + 26/line + 64/button | 210 px base | **adjusted** — the reference card left a large empty middle |
| Custom screen backdrop | 0.71 alpha | 0.88 alpha | **adjusted** — the title menu showed through and read as part of the screen |

Anything not listed as *fixed / added / adjusted / rule change* is behaviour-identical to the reference.

### How the parity gate handles the rule changes

`scripts/parity_ref.py` still imports the untouched reference, then subclasses its `Game` as
`VariantGame` with exactly the three deltas above (no rotation, no rotation in the fit check, merge
after placement). Every other decision — pools, RNG, blast tables, scoring, counters, refill order —
still comes from reference code, so any *unintended* drift still fails the gate. The variant is
declared in one place and must be updated in the same change as this table.

---

# v1.1 delta — more piece shapes for the three base difficulties (3D web release)

**This section supersedes §6 difficulty pools for the 3D web release (Bombliss-3D v1.1.0).**
Everything else in this file is unchanged: board, blast shapes, chain, scoring, bomb economy,
2×2 merge, no rotation, game over, counter quirk.

## New shape groups (18 new shapes, total 42 in 11 groups)

All coordinates are `[row, col]`, normalized so the minimum row and column are 0.
Canon shape names never change; the new names below are part of the spec.

| Group (label in CUSTOM) | Names | Blocks |
|---|---|---|
| `4-block more` (`P4_MORE`, 8) | `T4l` `[0,0][1,0][1,1][2,0]` · `T4d` `[0,1][1,0][1,1][1,2]` · `T4r` `[0,1][1,0][1,1][2,1]` · `J4` `[0,1][1,1][2,1][2,0]` · `J4r` `[0,0][0,1][1,1][2,1]` · `S4v` `[0,0][1,0][1,1][2,1]` · `Z4v` `[0,1][1,0][1,1][2,0]` · `J4d` `[0,0][1,0][1,1][1,2]` | 4 |
| `5-shape more` (`P5_MORE`, 7) | `V5` `[0,0][1,0][2,0][2,1][2,2]` · `T5` `[0,0][0,1][0,2][1,1][2,1]` · `P5` `[0,0][0,1][1,0][1,1][2,0]` · `F5` `[0,1][0,2][1,0][1,1][2,1]` · `N5` `[0,0][1,0][1,1][2,1][3,1]` · `Y5` `[0,0][1,0][2,0][3,0][1,1]` · `Z5` `[0,0][0,1][1,1][2,1][2,2]` | 5 |
| `6-block more` (`P6_MORE`, 3) | `h6` `[0,0][0,1][0,2][0,3][0,4][0,5]` · `v6` `[0,0][1,0][2,0][3,0][4,0][5,0]` · `L6` `[0,0][1,0][2,0][3,0][4,0][4,1]` | 6 |

`PIECE_GROUPS` (CUSTOM screen chip order):
`1-block(1) 2-block(2) 3-block(3) 4-block(8) 4-block more(8) 5-straight(2) 5-shape(5) 5-shape more(7) 6-block(2) 6-block more(3) 9-block 3x3(1)`.

## New pools (entry counts)

| Difficulty | Pool | Entries |
|---|---|---|
| EASY | `EASY_POOL` = P1 + P2 + P3 + P4 + P5_LINE + P4_MORE | **24** (was 16) |
| NORMAL | `NORMAL_POOL` = EASY + P5_OTHER + P6 + P5_MORE | **38** (was 23) |
| NORMAL bomb pool | `NORMAL_BOMBS` = P1 + P2 + P3 + sq + L4 + L4r + T4 + P5_LINE + P5_OTHER + P4_MORE + P5_MORE | **32** (was 17) |
| HARD | weighted: P2×1 · P3×2 · P4×3 · P4_MORE×2 · P5_LINE×4 · P5_OTHER×6 · P5_MORE×6 · P6×8 · P6_MORE×5 · P9×6 | **165** entries over 41 shapes (was 92 / 23) |

Unchanged mechanics: NORMAL still draws 40 % of pieces from the bomb pool; EASY bombs `1 … min(2, blocks)`;
NORMAL/HARD bombs `0 … 1`; `defaultCustomConfig().selectedPieces` = the 38 `NORMAL_POOL` names;
`bombInterval` default 5; `DetRng` mulberry32 unchanged.

`pack/core/pieces.ts` in this pack is the authoritative v1.1 implementation.

---

# v1.2 delta — CASUAL / NORMAL / EXPERT, casual late 5-shapes, longer all-bomb interval

**Supersedes the difficulty names and pools in v1.1 delta / §6. Everything else is unchanged.**

## Difficulty names

Internal keys (APIs, snapshots, storage): `casual`, `normal`, `expert`, `custom` (in that order in the menu).
Display names are localised (休閒 / 普通 / 專家 / 自訂 …).

| Key | Shapes | Bombs per piece | Notes |
|---|---|---|---|
| `casual` | **24** entries while `turnCount < 20`; **29** entries from `turnCount >= 20` (the 24 casual shapes + the 7 `P5_OTHER` 5-shapes) | `1 … min(2, blocks)` — unchanged | The 5-shapes start appearing on the refill after the 20th placement (`CASUAL_LATE_TURN = 20`) |
| `normal` | 38 (`NORMAL_POOL`), 40 % of draws from `NORMAL_BOMBS` (32) | `0 … 1` | unchanged |
| `expert` | weighted **165** entries / 41 shapes | `0 … 1` | unchanged (was `hard`) |
| `custom` | user-selected shapes | per setting | options for all-bomb interval: OFF / 5 / 8 / 10 / 12, default **8** |

`CASUAL_POOL` = P1 P2 P3 P4 P4_MORE P5_LINE (24). `CASUAL_LATE_POOL` = CASUAL_POOL + P5_OTHER (29).
`EASY_POOL` stays as an alias of `CASUAL_POOL` for scripts.

## All-bomb piece interval

`ALL_BOMB_INTERVAL = 8` for `casual`, `normal` and `expert` (was 5). The counter still starts at the interval,
decrements per normal piece placed, is NOT consumed when the all-bomb piece is generated, and resets to the
interval when an all-bomb piece is placed. `CUSTOM` default `bombPieceInterval = 8`,
`CUSTOM_BOMB_INTERVAL_OPTIONS = [0, 5, 8, 10, 12]` (0 = OFF).

## Difficulty switch & storage

- Best scores are per difficulty: `{casual, normal, expert, custom}`.
- Storage key becomes **`bombliss3d.settings.v3`**: `{bestScores:{casual,normal,expert,custom}, muted, bgm, lang}`.
  On first load, migrate `bombliss3d.settings.v2` (if present) as: `casual←easy`, `normal←normal`, `expert←hard`, `custom←custom`, `muted←muted`, `bgm=true`, `lang` = auto-detected.
- `bombliss3d.perf.v1` is unchanged.

`pack-v12/core/*.ts` is the authoritative v1.2 implementation.
