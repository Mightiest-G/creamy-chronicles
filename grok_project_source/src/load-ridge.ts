import type { RidgeCtor } from "@/game-ridge";

// The game is a self-contained ESM file in public/. A literal import() gets
// rewritten by Vite and rejected by tsc, so load it as a real browser import.
export function loadRidge(): Promise<{ RidgeGame: RidgeCtor }> {
  return new Function('return import("/game/ridge.js?v=20261228c-playtest3")')() as Promise<{ RidgeGame: RidgeCtor }>;
}
