# ridge.js patches (2026-12-28 playtest fix)

`public/game/ridge.js` is a minified bundle (Three.js + game). The
2026-12-28 fixes were applied as anchored replacements to the game
section; if the bundle is ever regenerated from source, re-apply:

- Models load from R2 `models-v2/` (meshopt + WebP, brotli on the wire,
  ~49 MB total vs ~195 MB uncompressed) with the bundled
  `public/game/meshopt_decoder.module.js` (no CDN).
- Loader: all 6 camp models and all 6 field kits load in parallel with
  per-model isolation (one failure keeps its stand-in, never blocks the
  rest), max 3 attempts with 1s/2.5s backoff, Cache API
  (`creamy-models-v2`) instead of `cache: reload`, 12s loading-screen cap.
- Keyboard play: arrows/WASD tile cursor (highlighted + described via
  aria-live), Enter/Space confirm, B ambush, H hold, T talk, K kit,
  G deploy, C camp, R reset, Esc pause. HUD status/log are aria-live.
- Music and sound effects have separate toggles; SFX are preloaded and
  the R2 files were trimmed (leading silence removed; ui-click
  7.55s/855KB -> 0.46s/13KB). Originals backed up outside the repo.
- Talk loyalty diminishes: +1 for the first two talks (unlocks cover
  partner at 2), then +1 every third talk.
- `window.__ridge` debug hooks only exist with `?debug` in the URL.
- Dead nude-kit branch removed from swapKit (camp clothes / field kit).
- PWA: manifest name "Creamy Chronicles" on non-grok.me hosts, icons
  180/192/512 in `public/__grok/`; in-game branding stays Forest Ridge.

Maya's head fix (2026-12-28) lives in the R2 models
(`models/maya.glb` and `models-v2/maya.glb`); do not overwrite those
keys with older exports.
