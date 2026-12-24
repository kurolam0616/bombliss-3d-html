// v1.1 expected action trace from pack-v11 core (authoritative for Bombliss-3D 1.1.0)
import { Game, snapshot } from '/workspace/02-projects/bombliss-3d-html/pack-v12/core/game.ts';
import { DetRng } from '/workspace/02-projects/bombliss-3d-html/pack-v12/core/rng.ts';
import { ALL_PIECES, PIECE_GROUPS, CASUAL_POOL, CASUAL_LATE_POOL, NORMAL_POOL, NORMAL_BOMBS, getPool, defaultCustomConfig } from '/workspace/02-projects/bombliss-3d-html/pack-v12/core/pieces.ts';
import { ALL_BOMB_INTERVAL, CASUAL_LATE_TURN, CUSTOM_BOMB_INTERVAL_OPTIONS } from '/workspace/02-projects/bombliss-3d-html/pack-v12/core/constants.ts';

function lcg(seed) {
  let s = seed >>> 0;
  return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
}

function buildTrace(difficulty, seed) {
  const g = new Game(difficulty, null, new DetRng(seed));
  const rnd = lcg(seed * 7919 + 13);
  const actions = [];
  const snaps = [];
  const push = (a) => { actions.push(a); snaps.push(snapshot(g)); };
  snaps.push(snapshot(g));
  let guard = 0;
  while (g.state !== 'game_over' && g.turnCount < 80 && guard++ < 6000) {
    let played = false;
    const n = g.pieces.length;
    const start = Math.floor(rnd() * n);
    for (let k = 0; k < n && !played; k++) {
      const idx = (start + k) % n;
      const piece = g.pieces[idx];
      const spots = [];
      for (let r = 0; r < 10; r++) for (let c = 0; c < 10; c++) {
        if (g.grid.canPlace(piece.blocks, r, c)) spots.push([r, c]);
      }
      if (spots.length === 0) continue;
      const [r, c] = spots[Math.floor(rnd() * spots.length)];
      actions.push(['pick', idx]); g.selectPiece(idx); snaps.push(snapshot(g));
      actions.push(['moveTo', r, c]); g.setCursor(r, c); snaps.push(snapshot(g));
      actions.push(['place']); g.placePiece(); snaps.push(snapshot(g));
      guard++;
      while (g.state === 'exploding' && guard++ < 6000) {
        actions.push(['wave']); g.advanceWave(); snaps.push(snapshot(g));
      }
      played = true;
    }
    if (!played) break;
  }
  return { difficulty, seed, actions, snaps };
}

const rng = new DetRng(1);
const out = {
  version: '1.2',
  meta: {
    shapes: Object.keys(ALL_PIECES).length,
    groups: PIECE_GROUPS.map((g) => [g.label, g.pieces.length]),
    casual: CASUAL_POOL.length, casualLate: CASUAL_LATE_POOL.length, casualLateTurn: CASUAL_LATE_TURN,
    normal: NORMAL_POOL.length, normalBombs: NORMAL_BOMBS.length,
    expert: getPool('expert').length,
    expertShapes: new Set(getPool('expert').map((d) => d.name)).size,
    allBombInterval: ALL_BOMB_INTERVAL, customIntervals: CUSTOM_BOMB_INTERVAL_OPTIONS,
    customDefault: defaultCustomConfig().selectedPieces.length,
  },
  rng5: [rng.next(), rng.next(), rng.next(), rng.next(), rng.next()],
  traces: [
    buildTrace('casual', 1), buildTrace('casual', 7),
    buildTrace('normal', 1), buildTrace('normal', 42),
    buildTrace('expert', 1), buildTrace('expert', 99),
    buildTrace('custom', 5),
  ],
};
process.stdout.write(JSON.stringify(out));
