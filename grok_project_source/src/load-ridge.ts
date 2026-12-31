import type { RidgeCtor } from "@/game-ridge";

// The game is a self-contained ESM file in public/. A literal import() gets
// rewritten by Vite and rejected by tsc, so load it as a real browser import.
//
// Tenth playtest fix: a flaky first fetch (or a deploy flipping under the
// page) used to dead-end on "Game failed to start" with no way back but a
// manual reload. Retry the chunk up to 3 times with backoff, a per-attempt
// timeout, and a cache-busting retry parameter; report each retry so the
// HUD can say what is happening instead of sitting on the brief text.
const RIDGE_URL = "/game/ridge.js?v=20261231-f10fd4d6";
const ATTEMPTS = 3;
const ATTEMPT_TIMEOUT_MS = 20000;

export async function loadRidge(
  onRetry?: (attempt: number, attempts: number) => void,
): Promise<{ RidgeGame: RidgeCtor }> {
  let lastError: unknown = null;
  for (let attempt = 1; attempt <= ATTEMPTS; attempt++) {
    if (attempt > 1) {
      onRetry?.(attempt, ATTEMPTS);
      await new Promise((resolve) => setTimeout(resolve, attempt === 2 ? 1000 : 2500));
    }
    const url = attempt === 1 ? RIDGE_URL : `${RIDGE_URL}&retry=${attempt}`;
    try {
      const mod = await Promise.race([
        new Function(`return import(${JSON.stringify(url)})`)() as Promise<{
          RidgeGame: RidgeCtor;
        }>,
        new Promise<never>((_, reject) =>
          setTimeout(() => reject(new Error("ridge chunk timed out")), ATTEMPT_TIMEOUT_MS),
        ),
      ]);
      // Round 18: a deploy flipping mid-load can serve a module
      // without RidgeGame; that used to throw in the caller with no
      // retry. Validate here so it counts as a failed attempt.
      if (!mod || typeof mod.RidgeGame !== "function") {
        throw new Error("ridge chunk missing RidgeGame");
      }
      return mod;
    } catch (err) {
      lastError = err;
    }
  }
  throw lastError instanceof Error ? lastError : new Error("Game failed to start.");
}
