/** Forest Ridge grid: Move then Act, Cover trio, wait-in-cover grunts. */

export const CELL = 1.2;
export const COLS = 10;
export const ROWS = 8;

export const TILE = {
  OPEN: 0,
  COVER: 1,
  BLOCK: 2,
};

export function makeBoard() {
  const cells = Array.from({ length: COLS * ROWS }, () => TILE.OPEN);
  const cover = [
    [3, 2], [3, 3], [4, 5], [5, 5], [6, 2], [7, 4],
  ];
  const blocked = [
    [0, 0], [0, 7], [9, 0], [9, 7],
  ];
  for (const [x, y] of cover) cells[idx(x, y)] = TILE.COVER;
  for (const [x, y] of blocked) cells[idx(x, y)] = TILE.BLOCK;
  return cells;
}

export function idx(x, y) {
  return y * COLS + x;
}

export function inBounds(x, y) {
  return x >= 0 && y >= 0 && x < COLS && y < ROWS;
}

export function worldOf(x, y) {
  return {
    x: (x - (COLS - 1) / 2) * CELL,
    z: (y - (ROWS - 1) / 2) * CELL,
  };
}

export function tileOf(wx, wz) {
  const x = Math.round(wx / CELL + (COLS - 1) / 2);
  const y = Math.round(wz / CELL + (ROWS - 1) / 2);
  return { x, y };
}

export function manhattan(a, b) {
  return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
}

export function neighbors4(x, y) {
  return [
    [x + 1, y],
    [x - 1, y],
    [x, y + 1],
    [x, y - 1],
  ].filter(([nx, ny]) => inBounds(nx, ny));
}

export function occupiedSet(units) {
  const s = new Set();
  for (const u of units) {
    if (u.hp > 0) s.add(idx(u.x, u.y));
  }
  return s;
}

export function moveFlood(board, units, start, range, solidCover = false) {
  const occ = occupiedSet(units);
  occ.delete(idx(start.x, start.y));
  const dist = new Map();
  const q = [[start.x, start.y, 0]];
  dist.set(idx(start.x, start.y), 0);
  while (q.length) {
    const [x, y, d] = q.shift();
    if (d >= range) continue;
    for (const [nx, ny] of neighbors4(x, y)) {
      const i = idx(nx, ny);
      if (board[i] === TILE.BLOCK) continue;
      if (solidCover && board[i] === TILE.COVER) continue; // Oct 18: Valerie can't walk into crates (grunt AI unchanged)
      if (occ.has(i)) continue;
      if (dist.has(i)) continue;
      dist.set(i, d + 1);
      q.push([nx, ny, d + 1]);
    }
  }
  return dist;
}

export function behindCover(board, unit) {
  return neighbors4(unit.x, unit.y).some(([nx, ny]) => board[idx(nx, ny)] === TILE.COVER);
}

/**
 * Directional cover (Oct 18). A crate on one of the target's 4 neighbouring tiles covers it only
 * against a shooter on that side: the shot direction (target -> shooter) must point into the
 * crate's 90-degree cone, i.e. the step toward the crate is at least as large as the sideways step.
 * A shooter exactly on a diagonal is blocked by either crate on that corner. Same rule for every unit.
 * Returns { adjacent, covered, crate } (crate = the blocking crate tile, or the nearest one that faces away).
 */
export function coverAgainst(board, target, shooter) {
  const dx = shooter.x - target.x;
  const dy = shooter.y - target.y;
  let adjacent = false;
  for (const [nx, ny] of neighbors4(target.x, target.y)) {
    if (board[idx(nx, ny)] !== TILE.COVER) continue;
    adjacent = adjacent || { x: nx, y: ny };
    const cx = nx - target.x;
    const cy = ny - target.y;
    const toward = cx * dx + cy * dy;          // shot component along the crate direction
    const side = Math.abs(cx !== 0 ? dy : dx); // sideways component
    if (toward > 0 && toward >= side) return { adjacent: true, covered: true, crate: { x: nx, y: ny } };
  }
  return { adjacent: Boolean(adjacent), covered: false, crate: adjacent || null };
}

export function hitChance({ attacker, target, board, rangeTiles }) {
  let pct = 85 - Math.max(0, rangeTiles - 1) * 8;
  if (coverAgainst(board, target, attacker).covered) pct -= 25; // was: any adjacent crate (behindCover)
  if (behindCover(board, attacker)) pct += 12;
  return Math.max(15, Math.min(95, pct));
}

export function defaultUnits() {
  return [
    {
      id: "valerie",
      name: "Capt. Valerie",
      side: "player",
      x: 1,
      y: 4,
      hp: 100,
      maxHp: 100,
      move: 4,
      atkRange: 3,
      dmg: 34,
    },
    {
      id: "grunt_a",
      name: "FWO Grunt A",
      side: "enemy",
      x: 8,
      y: 2,
      hp: 80,
      maxHp: 80,
      move: 3,
      atkRange: 3,
      dmg: 18,
    },
    {
      id: "grunt_b",
      name: "FWO Grunt B",
      side: "enemy",
      x: 8,
      y: 6,
      hp: 80,
      maxHp: 80,
      move: 3,
      atkRange: 3,
      dmg: 18,
    },
  ];
}

export function living(units, side) {
  return units.filter((u) => u.side === side && u.hp > 0);
}

export function enemyTurnPlan(board, units, enemy) {
  const players = living(units, "player");
  if (!players.length) return { type: "wait" };
  const target = players[0];
  const range = manhattan(enemy, target);
  if (range <= enemy.atkRange) {
    return { type: "attack", target };
  }
  const flood = moveFlood(board, units, enemy, enemy.move);
  let best = null;
  let bestScore = 1e9;
  for (const [i, d] of flood) {
    const x = i % COLS;
    const y = Math.floor(i / COLS);
    const dist = Math.abs(x - target.x) + Math.abs(y - target.y);
    const coverBonus = board[i] === TILE.COVER || neighbors4(x, y).some(([nx, ny]) => board[idx(nx, ny)] === TILE.COVER) ? -0.4 : 0;
    const score = dist + d * 0.05 + coverBonus;
    if (score < bestScore) {
      bestScore = score;
      best = { x, y };
    }
  }
  if (!best || (best.x === enemy.x && best.y === enemy.y)) return { type: "wait" };
  return { type: "move", tile: best, thenAttack: manhattan(best, target) <= enemy.atkRange, target };
}
