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
  180/192/512 in `public/__grok/`.

Maya's head fix (2026-12-28) lives in the R2 models
(`models/maya.glb` and `models-v2/maya.glb`); do not overwrite those
keys with older exports.

## Second playtest fix (2026-12-28)

- Field kits announce a truthful count: "Field kits are in (6 of 6)",
  "Field kits: X of 6 in, Y failed — camp kits stay on for those", or
  "Field kits failed (0 of 6) — camp kits stay on" (status + log).
- Ambush status refreshes when set, on squad/enemy turn, when sprung,
  and on the next player turn ("Ambush still set on x,y") — never stale
  "Choose the ambush tile" after the choice.
- R / Reset during an enemy animation queues the reset with an
  announcement ("Reset queued — it runs when this action finishes.
  Press R again to cancel"); HUD button shows "Reset queued". R also
  works after down/clear, and while paused it explains Esc first.
- Load Game: keyboard Enter/Space on the focused title button no longer
  races the brief-mode key handler (which forced the load path);
  beginStart is re-entry-guarded, re-reads the save, and announces
  "Save loaded. Loyalty N."
- Music/SFX toggles verified split (BGM+ambience vs one-shot SFX),
  persisted in localStorage `creamy_audio_v1`, announced, and turning
  SFX off stops already-playing sounds.
- Maya mouth notch / ~30-degree face sculpt / hair color: NOT changed.
  The head fix lives in the R2 models-v2 GLBs; a surgical mesh edit
  risks breaking the head skin and needs Gabriel's eye verdict on
  renders before any re-upload. Documented, awaiting his call.

## Third playtest fix (2026-12-28)

- Identity unified as Creamy Chronicles (document title, HUD, title
  screen, loading header, OG title, manifest description); Forest Ridge
  is the location subtitle ("Forest Ridge · Camp", deploy target).
- Camp kit swap is truthful before kits land ("Field kits are still
  loading — camp clothes stay on…", partial counts), each arriving kit
  is worn in camp when field kit is chosen, completion re-applies and
  announces "Field kit is on all three" (or the partial truth), and
  returning to camp resets campWear so HUD label and bodies match.
  enterCampVisual re-applies campWear to all three bodies.
- Brief Enter/Space with no save starts a new game and says so; it
  never claims "Save loaded". beginStart re-checks the save itself.
- Service worker `public/sw.js` (registered in production from
  index.tsx): precaches shell + ridge.js + meshopt + manifest/icons,
  network-first navigation with offline fallback, cache-first hashed
  assets/game files, cache-first R2 models/audio for offline play.
  Bump the precached ridge `?v=` with `src/load-ridge.ts` (test-enforced).
- Deploy is re-entry guarded (`_deploying`, canHub false while waiting,
  pause-aware wait) — double-click/G cannot start two battles.
- C returns to camp from the pause overlay and the down/clear overlays;
  camp clears busy and invalidates pending battle timers (generation
  guard in `later()`).
- Talk loyalty caps at 5 ("talk has taken it as far as it goes; deploy
  to earn more"); ridge-clear loyalty is uncapped.
- Audio toggle buttons are 44px minimum; dispose clears the music/
  deploy/begin/status/announce timers, removes audio/title/loading
  overlays, and pauses BGM/ambience/active/preloaded SFX.
- Loading % counts per-file download fractions and bumps on settle
  (success or failure), so it moves during downloads and reaches 100
  even when models fail; capped at 99 until all 12 settle.
- Status messages queue (progress messages yield to important ones,
  each shown ~1.4s, queue capped) via a `status` accessor defined in
  the constructor; aria-live announcements queue the same way, with
  tile-cursor descriptions interrupting.

## Fourth playtest fix (2026-12-28)

- Offline after one visit no longer blanks: SW `creamy-v4` install
  fetches the document and precaches the hashed `/assets/*` bundle +
  CSS it references, plus route chunks referenced inside the entry
  bundle (the first visit loads them before the worker controls the
  page, so runtime caching never saw them). Activation deletes only
  old `creamy-vN-shell/runtime` caches — `creamy-models-v2` survives.
  R2 audio range requests are answered 206 from the cached full file.
- Enter confirms the tile: pointer clicks on HUD/audio buttons return
  focus to the canvas, and arrow keys / tactics hotkeys release a
  focused HUD button first. Keyboard activation keeps its focus.
- Screen-reader announcements are immediate: notes batch only within
  a 400 ms moment instead of queueing 1.6 s apart (stale lag).
- Start Game over an existing save arms a confirm ("Loyalty N will
  be erased — press again") instead of destroying it on first press.
- One save validator (`_readSave`) feeds the title display, the
  has-save check and `load()`: loyalty must be a finite number
  0–9999 and is floored, talks likewise or 0 — what the title shows
  is what loads, tampered values included.
- Kit swap button carries `aria-pressed` (field kit on). Talk loyalty
  cap verified and enforced with an explicit `Math.min(5, …)` clamp
  that never cuts ridge-clear loyalty above 5.
- C / Camp during the enemy turn queues the return to camp (button
  shows "Camp queued", `aria-pressed`, press again to cancel) and
  announces it, instead of dropping the press.

## Seventh playtest fix (2026-12-29)

- Maya's head fix was re-uploaded under the same R2 keys, and both caches
  (page `creamy-models-v2`, SW runtime) are cache-first by exact URL, so
  returning players kept the old head forever. Maya's three model URLs
  (camp, intact, damaged) now carry `?v=maya-head-20261228`; other models
  keep stable URLs and their cache. The loader drops the stale
  unversioned Maya entry and its retry separator handles versioned URLs.
- Double storage deduped: the SW no longer caches `.glb` responses (the
  page loader's `creamy-models-v2` is the single model cache; the worker
  caching the same fetch doubled ~49 MB). SW still caches R2 audio and
  answers its range requests. SW bumped to `creamy-v7-<ridge hash>`.
- Safe-area: `viewport-fit=cover`, HUD container and title/loading/audio
  buttons pad by `env(safe-area-inset-*)`.
- Audio toggles truthful: toggling music on while the tab is hidden no
  longer starts playback; the BGM fade interval is owned/cleared so it
  cannot leak or strand volume at 0 when music is off (off sets volume
  0.3 on the paused element, on restores it).
- Kit partial arrival: `campKitShown` is `partial` until all three wear
  the field kit (was: first arrival claimed field kit for the squad);
  HUD button reads "Field kit (partial)" with `aria-pressed="mixed"`,
  and each arrival announces "field kit on N of 3".
- Start-over confirm disarms after 6 s, on blur, and when Load is chosen
  (was: armed forever until pressed again).
- Contrast: title note/disabled text `#777` (4.09:1) -> `#a8a294`
  (>=4.5:1 on the title background).
- rAF: paused loop renders one frame then idles (was full-scene render
  every frame while paused); resize while paused repaints once.
- Maya mouth notch / face sculpt / hair color still NOT changed — needs
  Gabriel's eye verdict (see second playtest note).
