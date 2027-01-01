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

## Fifth–sixth playtest fixes (2026-12-29, recorded round 10)

- SW cache name carries the ridge.js content hash; every match is
  exact including the query string, so a `?v=` bump can never be
  answered by the previous ridge. Activation prunes older generations.
- Hidden-tab auto-pause with announcement; one aria-live region;
  inert focus-trapped overlays; lint ignores the minified bundle.
- Kit label only claims arrival after kits land; touch instructions
  shown on coarse pointers.

## Eighth–ninth playtest fixes (2026-12-29, recorded round 10)

- Kit partial arrival carries its direction (campKitTarget) and the
  HUD label follows it: "Field kit (0/3)", "Cancel field kit (n/3)",
  count-based `aria-pressed` (true / mixed / false); second press
  cancels truthfully.
- Retry-success model caching (cache write after parse, any attempt),
  corrupt cache entries evicted, no-Cache-API guard; cache
  open/match/put and body reads all time out instead of hanging.
- Paused repaint on emit/orbit; paused loop idles on a 500 ms poll
  off rAF; HUD bottom padding reserves the fixed audio row; the audio
  row stays usable while paused/ended and joins the focus trap.

## Tenth playtest fix (2026-12-29)

- SW flaky-prune guard: the critical shell (document, ridge, meshopt,
  hashed bundles + route chunks, 10 s fetch timeouts) must precache
  completely or install fails and the previous worker keeps serving —
  a partial precache can no longer activate and prune the good shell.
  Icons/manifest stay optional. Audio runtime is stable across
  deploys (`creamy-runtime-v1`, capped, current-version audio never
  pruned); the newest old runtime is kept one generation so
  pre-versioning audio migrates instead of re-downloading.
- All models and all audio are versioned (`?v=20261229`): camp bodies,
  weapons, both field kits, SFX preload/clone, BGM and ambience.
  Pre-versioning cache entries migrate under the versioned key —
  except Maya's, whose unversioned entry may be the old head.
- Ridge chunk retry: `load-ridge.ts` retries the dynamic import 3
  times (20 s timeout, 1 s/2.5 s backoff, `&retry=n` cache-bust) and
  the HUD reports each retry; final failure says to reload.
- Model chunk reads: a stalled read aborts the fetch and cancels the
  reader before retrying; progress is monotonic across retries and
  moves by MB when there is no content-length; the meshopt decoder
  import times out and re-imports on the next attempt.
- Focus-visible ring on every button/canvas (including ridge.js DOM
  buttons) plus reduced-motion CSS; overlay pointer clicks no longer
  blur focus into the inert canvas.
- Lows: each field-kit arrival is announced to the SR log (not only
  visual status); kit button label names the next action; battle log
  is keyboard-scrollable and labelled newest-first; HUD hp/loyalty/
  pct are clamped against tampered or edge state; save and audio
  prefs reject arrays; the loading bar is a real progressbar and the
  big % is visual-only.
- Maya mouth notch / face sculpt / hair color still NOT changed —
  needs Gabriel's eye verdict (see second playtest note).

## Eleventh playtest fix (2026-12-29)

- Pause width: the Pause/Resume button is `shrink-0` so the status
  pill squeezing the header row can no longer shrink it below its
  44px width; the title block is `min-w-0`. The Paused dialog is
  bounded to `min(24rem, 100vw-2rem)` wide and `100dvh-2rem` tall
  with internal scroll, so it fits narrow/short-landscape screens.
- AbortError handling: the service worker answers 503 (offline copy)
  instead of rejecting `respondWith` with a bare AbortError when a
  navigation/asset/range fetch aborts with nothing cached; precache
  timeouts are named (`precache …: timed out`) and still fail the
  install closed. In ridge.js a model fetch abort from the stall
  timer is normalized to `download stalled`, and a load failing
  after dispose no longer logs, flags error, or announces. Audio
  `play()` interruptions remain caught. creamy-v11.

## Twelfth playtest fix (2026-12-29)

- Kit stalled/failed delivery recovery: a field kit that never arrived
  used to stay missing forever and swapKit kept saying "still loading".
  `loadFieldKits` now loads only the missing kits (re-entry guarded,
  progress re-based, counts out of 6), and pressing Field kit in camp —
  or Deploy — after a failed delivery tries delivery again, with
  truthful wording ("did not arrive, delivery is being tried again").
- First-load gating: the deploy loading gate's 12 s cap only counts
  once the camp models have settled (`heroDone`), so a slow first load
  can no longer release into battle before kit delivery even started;
  Talk/Kit/Deploy keys no longer act behind the inert deploy-loading
  overlay (`_deploying` guards in talk/swapKit and the hub key branch).
- Focus BODY loss: the loading dialog is focusable and takes focus
  (title button removal used to drop focus to `<body>` for the whole
  load), hiding it hands focus to the canvas, and the React HUD
  returns body focus to the canvas when a keyboard-activated button
  disables/unmounts itself (Hold, Deploy) outside brief/overlays.
- Ambush wording: pressing Cover ambush / B while choosing a tile now
  cancels (button reads "Cancel ambush", `aria-pressed` truthful), and
  pressing it after acting says the ambush stays set on its tile
  instead of the false "ambush not set".
- Maya head versioned URLs kept: camp/intact/damaged still load as
  `maya*.glb?v=20261229` and the cache migration still excludes Maya's
  unversioned entry. creamy-v12.

## Thirteenth playtest fix (2026-12-30)

- Esc handling: Esc during deploy loading now cancels the deploy back
  to camp (it used to pause behind the loading dialog, where the
  Resume button was unreachable); Esc in brief/ended/title/loading no
  longer toggles pause at all.
- Deploy flow: deploy is refused after the game has ended, a deploy
  whose kits/hero stall past 30 s aborts back to camp with a truthful
  retry message instead of loading forever, and the deploy timer
  holds while the tab is hidden so battle never starts unseen.
- Pause behavior: pausing suspends music and ambience and announces
  itself; resuming restarts them (only if Music is on) and flushes
  held actions; returning to a visible tab no longer restarts audio
  while still paused.
- Audio tab toggles: Music / Sound effects text and `aria-pressed`
  are re-synced from actual state (`_syncAudioBtns`) on creation,
  pause/resume and tab return; turning Music on restarts the current
  track/ambience immediately; the React HUD only frees the audio row
  from inert for the pause/ended overlay, not behind title/loading.
- Maya head versioned URLs kept (`maya*.glb?v=20261229`). creamy-v13.

## Fourteenth playtest fix (2026-12-30)

- Esc/pause while deploying: Esc during "Loading combat kits…" is now
  ignored with an announcement (round 13 cancelled the deploy, which
  read as an invisible/unreachable pause); the React Pause button is
  disabled while `hud.deploying`, and `togglePause` keeps its guard.
  Hiding the tab during deploy/loading/title no longer sets a false
  auto-pause (the "paused while hidden" note only fires when a pause
  actually happened and resumed).
- Audio row no longer leaks into Tab behind the pause/ended modal: it
  goes inert while the modal is open (title/loading already did), the
  trap cycles dialog buttons only, and the row is freed on close
  unless title/loading still owns inert. Audio buttons created while
  paused/ended start inert.
- Toggle double-state removed: Pause, Music, Sound effects, Cover
  ambush, Reset, Camp and Field kit keep stable labels; `aria-pressed`
  (mixed for partial kit) carries the state, status notes announce
  queued/cancelled/on/off.
- Music paths verified live on R2 (bgm tracks + ambience under
  `audio/sfx/`, all 200); `_setTrack`/unlock no longer (re)start
  music or ambience while paused or hidden.
- Touch cancel: pointerId-tracked tap, `pointercancel` clears it, a
  second pointer (pinch) cancels the tap, hiding the tab clears it.
- Focus BODY during loading: Tab is trapped on the loading dialog and
  the React HUD no longer tries to focus the canvas inside inert
  `<main>` while deploying.
- Decoder/loyalty: a failed meshopt decoder clears its cached import
  and retries instead of parsing without a decoder; GLB parse is
  bounded at 20 s so a stalled kit delivery settles and the Field
  kit/Deploy retry keeps working; ridge-clear loyalty crossing to 2
  announces the cover-partner unlock. Maya head versioned URLs
  (`maya*.glb?v=20261229`) kept. creamy-v14.

## Fifteenth playtest fix (2026-12-30)

- Right/middle click no longer taps a tile (button guard on down/up;
  touch exempt), a press held over 800 ms is not a tap, and the canvas
  context menu clears any pending tap so the next tap is not swallowed.
- Ctrl/Cmd/Alt chords no longer fire game keys (Ctrl+T talk, Ctrl+R
  reset behind the browser shortcut).
- Kit button label names direction and next action (field kit on n/3,
  press to swap back to camp clothes / press to put the field kit on);
  help line is mode-specific (camp vs battle keys) and the touch line
  includes reset/pause.
- Save validator rejects a present-but-wrong version (`v !== 1`);
  audio prefs must be real booleans. Loyalty clamp 0–9999 kept.
- SW: navigation fetch is time-bounded so the offline fallback is
  reachable; chunk scan follows only quoted `/assets/…` references and
  `import("./routes-…js")`, so a bare `assets/…` string cannot 404 and
  fail every install closed. Fail-closed precache kept. creamy-v15.
- Pause suspends active SFX too (resume restarts unfinished ones);
  identical consecutive announcements toggle a zero-width suffix so
  screen readers re-announce them. Esc during deploy, hidden-tab
  no-false-pause and Maya versioned URLs (`maya*.glb?v=20261229`) kept.

## Round 16 — Gabriel better routes (2026-12-30)

- Decoder bundled: the meshopt decoder is vendored INTO `ridge.js`
  (license header kept, `public/game/meshopt_decoder.module.js`
  deleted, SW precache entry removed — precaching ridge.js precaches
  the decoder). `loadGltf` sets it synchronously; the old dynamic
  import, 15 s stall race, null-retry and "model decoder failed" path
  are gone. Wasm instantiation starts at module evaluation and
  GLTFLoader awaits `decoder.ready` at parse time, so model downloads
  never wait on the decoder.
- Kits preload/stream: `loadFieldKits` starts in the constructor in
  parallel with the camp models (was: only after all 6 camp/weapon
  models settled). Intact (combat) kits stream first at high fetch
  priority, damaged kits follow at low priority so they never steal
  bandwidth from deploy. Each arrival records `_kitAt` ms (snapshot /
  `?debug` hook), re-emits so the kit aria-label count is truthful,
  and updates the deploy loading label `Loading combat kits… n/3`.
- Deploy gates on intact kits only: 3/3 intact deploys immediately
  even while damaged kits still stream. Otherwise it waits bounded
  (12 s once camp models settled, 30 s ceiling, held while hidden),
  then deploys naming the truth ("Deploying with field kit n of 3 —
  camp clothes stay on the rest until their kits arrive"); kits that
  land mid-battle are worn via `wearSquadKits`. The old 30 s
  stall-abort-to-camp path is removed. Failed delivery still retries
  on Field kit / Deploy.
- Pointer events unified: canvas tiles keep pointerdown/up/cancel +
  context-menu clear, now with `setPointerCapture`. Every button
  (React HUD/Pause via `useTapGate`, ridge audio/title via
  `_gateTap`) shares the tile rule: mouse/touch/pen through Pointer
  Events, activation once on click (no touch+mouse double-fire),
  right/middle ignored, press held over 800 ms is not a tap, sliding
  off / pointercancel / context menu clears the pending tap.
  Keyboard/SR activation (detail 0) always passes.
- Stable labels, aria only: Pause icon/label, Field kit, Cover
  ambush, Reset, Camp, Music and Sound effects keep fixed visible
  text; state rides `aria-pressed` (mixed for partial kit) and the
  kit direction + n/3 count rides its `aria-label`. No label-swap +
  pressed double-state for screen readers.
- Maya versioned URLs (`maya*.glb?v=20261229`) kept; sculpt/mouth/
  hair untouched. creamy-v16.

## Round 17 (2026-12-30, Gabriel loop better routes)
- Pressed styling sighted: HudButton aria-pressed ring/underline, Pause pressed fill, ridge Music/SFX sync visual state.
- Deploy cancel wired: Esc during deploy + Cancel deploy (Esc) tap button on loading overlay (gate-tap rule, focus on show) + HUD Cancel deploy while deploying. Kits keep loading in camp.
- SR fallback: HUD live region moved outside <main> (inert under title/loading/deploy); loading label role=status aria-live=polite.
- Revive: clearEnd restores ally visibility, upright rotation, full HP bars, hides ally ring (reset/camp/beginBattle).
- Decoder fallback: meshopt/wasm failure fails fast once with truthful stand-in note; no 3x retry stall per model. Maya versioned URLs kept. creamy-v17-3ed3e4b2.

## Round 17b (2026-12-30, Gabriel loop audit)
- Tap gate: keyboard/SR activation (detail 0) bypasses the 1 s
  suppress window — a cancelled pointer press no longer swallows an
  SR click landing right after it. Pointer timeout/slide-off/cancel
  rules and stable labels unchanged.
- Focus: HudButton pointer-click focus checks `<main>` inert (canvas
  alone reads non-inert inside an inert main, dropping focus to
  body); BODY-loss rescue now also runs while deploying when main is
  not inert, so a self-disabling Deploy button cannot strand focus
  for the whole kit wait. Hidden-tab deploy hold + cancel tap/Esc
  from round 17 kept. creamy-v17b (ridge hash unchanged).

## Round 18 (2026-12-30, Gabriel loop, three-part process)
- SW timeout: per-class bounds (nav 4 s, precache 10 s, runtime 30 s);
  runtime/range fetches were unbounded and hung forever on a stalled
  network. Navigation with no cached shell retries once untimed
  instead of serving the 503 page to a merely slow first visit.
- SW retry: precache retries one transient failure (network/timeout/
  5xx) per file; 4xx still fails fast, install stays fail-closed.
  loadRidge validates the module shape so a deploy-flip chunk without
  RidgeGame counts as a failed attempt and retries.
- SW cache: &retry=N variants are never stored (duplicate ridge copies
  polluted the shell); runtime cache prunes on put, not only on
  activation; chunk scan follows two levels (route-chunk-only assets).
- HUD: max/pct sanitized at display (NaN/0 max showed NaN and an
  invalid progressbar). Maya versioned URLs, bundled decoder, stable
  labels/aria-pressed, kit preload/stream truthful labels kept.
  creamy-v18-3ed3e4b2 (ridge hash unchanged).

## Round 19 (2026-12-30, Gabriel loop, three-part process)
- Nav: 5xx serves cached shell (deploy flip no longer shows error
  page over a good shell); no-cache retry bounded 12 s (round 18
  untimed retry hung dead networks forever); only HTML documents
  cached as shell (portal/login redirect cannot overwrite "/").
- Audio stall: runtime/range fetches use a 12 s stall deadline
  (no bytes = dead) instead of a 30 s total-download deadline that
  aborted slow-but-progressing BGM/SFX mid-file and 503'd the track.
- Prune: cap 96 -> 160 (full ~115-file soundtrack + fonts) and now
  binds — stale first, then oldest current-version (round 18 exempted
  current audio, cache grew past cap forever); prune-on-put coalesced
  (one keys() scan at a time + one rerun). Shell stores only canonical
  query URLs (versioned ridge), other variants served not stored.
- Precache: chunk scan reads the copies just precached (no cache:
  reload refetch double-download / refetch-5xx failing a complete
  shell), follows to frontier-empty bounded 4 levels, wider asset
  extensions; failed install deletes its partial shell; optional
  icons/manifest one short attempt instead of 2 x 10 s retry.
- Maya versioned URLs, bundled decoder, kits preload/stream kept;
  ridge.js unchanged. creamy-v19-3ed3e4b2.

## Round 20 (2026-12-31, Gabriel loop, three-part process)
- Precache stall: critical precache uses the stall deadline (no bytes
  12 s = dead) instead of the 10 s total-download deadline that
  failed install closed forever on slow links. CSS url() frontier
  followed, wider asset extensions, depth cap 8 and hitting it with
  frontier left fails closed instead of activating an incomplete
  shell over the good predecessor.
- Nav: only the unredirected root document may become the cached
  "/" shell (/?install=1 / redirect landing HTML overwrote it).
- Prune: unversioned entries (Google Fonts) no longer classed stale
  and evicted first; range-path &retry= variants not stored.
- Dist: public/_headers adds /sw.js no-cache + ridge max-age,
  merged with Nitro's /assets immutable rule (build-verified).
- Maya versioned URLs, bundled decoder, kits kept; ridge unchanged.
  creamy-v20-3ed3e4b2.

## Round 21 (2026-12-31, Gabriel: put Luna in)
- Pvt. Luna Rodriguez wired as fourth squad member (AI squad like
  Maya/Bianca): hp70 move4 range2 dmg20 SMG, spawn flank (1,6),
  acts after Bianca. Camp body models-v2/luna-underwear.glb,
  field kits luna-intact/luna-damaged (built-in SMG, muzzle node
  on field kits, prop fallback in camp), seatLuna IK aim/ready,
  damaged kit at <=40%, drop/revive/camp-return, HUD Luna HP,
  kit counts/messages 3 -> 4 everywhere. loadTotal 12 -> 15.
- luna-nude.glb verified on R2 but NOT loaded: canon says nude is
  adult-build-only and the live build has no adult gate.
- CRITICAL fix: round-17 `// revive ... places them` comment had
  no newline; it commented out clock/ensureBlood/beginFall/
  beginBattle/poseBattle/enterCampVisual/highlights/paint/
  handleTile header, so ridge.js did not parse at all. Converted
  to /* */. creamy-v21-b827fff8.

## Round 22 heights (2026-12-31, Gabriel: proper character heights)
- Canon story heights enforced camp + battle via fitHeight()
  bbox normalization at install/prepField: Valerie 1.753 m (5'9"),
  Maya 1.702 (5'7"), Bianca 1.651 (5'5"), Luna 1.626 (5'4").
  Was camp/battle: Valerie 1.90/1.90, Maya 1.99/1.71,
  Bianca 1.80/1.76, Luna 1.72/1.63. HP bar re-seated per root
  scale in wearField. Max (6'2" = 1.880) patch is Slack-only
  (max_round22.patch), not in repo, not applied here.
  creamy-v21-f10fd4d6.

## Round 21 loop (2026-12-31, Gabriel six-game, three-part per issue)
- Precache completeness: HTML scan was double-quoted src/href only;
  now single-quoted attrs, srcset entries and query-versioned
  /assets refs are precached (exact-match cache keys).
- CSS frontier: round 20 followed url(/assets/...) only; relative
  url(./font.woff2), url(../assets/img.png), @import "./x.css" and
  import("./x.css") now resolve against /assets/ via
  resolveAssetRef (allowlisted ext, data:/external rejected,
  frontier filter query-safe).
- Font eviction: Google Fonts css + woff2 subsets precache into
  runtime at install (best-effort); prune evicts fonts LAST
  (round 20 left them oldest in "current", first overflow took
  every font before any audio).
- Max check: no Max unit/model/canonH entry in ridge.js — 6'2"
  Max patch remains Slack-only, not applied, not claimed.
  Luna title/status copy regression fixed (title omitted Luna,
  status omitted Maya). Maya versioned URLs, bundled decoder,
  canon heights kept. creamy-v21-a176c59a. Tests 386 (327+59).

## Round 22 loop (2026-12-31, Gabriel six-game, three-part per issue)
- Eye artifacts, code-side: fitHeight bbox included hair/braids and
  built-in weapons, shrinking bodies below canon heights; now
  measures visible body meshes only (hair/braid/weapon/rifle/smg/
  gun/held/muzzle/prop excluded, whole-model fallback). Dead
  bodyScale (defined, never called; pre-canon heights) removed.
  Model URLs all versioned ?v=20261229 (4 sites); no same-URL
  re-upload evidence, so no 49 MB cache-busting bump. Maya head
  sculpt flaws (mouth/chin notch, hair colour) and Luna look/SMG
  seat are Gabriel's eye verdict — not claimed fixed. Max 6'2"
  still absent (no unit/model in repo; Slack patch not applied).
- Precache/SW: quoted font url("...") now precached; one font
  stylesheet failing no longer aborts the rest; chunk.js#hash refs
  resolve; unquoted HTML src/href=/assets/... scanned; runtime cap
  160 -> 192 (~115 audio + ~60 font subsets overflowed 160, so
  evict-last still lost fonts); canonical ridge URL derived from
  PRECACHE instead of a second hardcoded copy. Depth cap 8
  fail-closed, CSS frontier, font evict-last kept. creamy-v22-afa740ce.

## Round 23 loop (2026-12-31, Gabriel six-game, three-part per issue)
- Live check first: creamy-v22-afa740ce was already live on
  creamy-chronicles.pages.dev, so no duplicate v22 deploy; this
  round ships as v23.
- fitHeight: ancestor-invisible meshes counted (only mesh.visible
  checked), expandByObject pulled in excluded/invisible children,
  and shotgun/sniper/pistol/blade/knife/hat/cap/helmet/boot/
  ponytail/bun/wig/nude/areola were not excluded — bodies could
  shrink below canon. Now own-geometry corners, ancestor walk,
  transparent-opacity-0 skip, wider exclusion list.
- prepField never hid nude/areola (install* did) and never
  selected the matching state_* mesh or reset position/rotation;
  a field GLB carrying all states would show them overlapped.
  Now hides nude/areola, shows only state_<kind>, resets transform.
- bodyMesh returned Valerie's bakedBody for ANY figure with no
  visible state mesh, so plantFeet could ground Maya/Bianca/Luna
  field kits by Valerie's bbox. Baked body is Valerie-only now;
  plantFeet guards empty/NaN bbox; wearField resets bar x/z.
- Precache: font href &amp; never matched the browser request,
  self-closing unquoted src captured a trailing slash (precache
  404, install fail-closed), /game/ chunk refs dropped, chunk
  names with @%+ missed, versioned font URLs classed stale-first
  defeating font evict-last. All fixed. Maya head sculpt and
  Luna look/SMG seat still Gabriel's eye verdict; Max 6'2" still
  absent/Slack-only. creamy-v23-7a668d9d. Tests 395 (336+59).

## Round 24 loop (2026-12-31, Gabriel six-game, three-part per issue)
- Dist/GLB mesh names: field-kit GLBs ship UNNAMED mesh nodes
  (intact kits verified: node name absent; materials
  luna_intact_mat / luna_rifle_mat / tripo_material_<uuid>), so
  fitHeight exclusions, nude/areola hide, state_* selection and
  bodyMesh all silently missed field kits — Luna's rifle mesh
  counted toward her height bbox and plantFeet grounded field
  kits by the whole root (HP bar + rifle). Fix: unnamed meshes
  are named from their material at load (loadGltf), fitHeight
  exclusions and the 5 nude/areola hides also test material
  names, bodyMesh falls back to the largest visible skinned
  non-weapon mesh instead of root, Luna muzzle falls back to
  RightHand (rifle mesh origin is at her feet). Single-mesh
  kits still cannot separate baked hair/weapon from body —
  Gabriel eye verdict (Maya head, Luna look) unchanged. Max
  6'2" still absent/Slack-only; luna-nude 0 refs.
  creamy-v24-4c4b6a37 (includes round 23, which was not live).

## Round 25 loop (2027-01-01, Gabriel six-game, three-part per issue)
- Body manifest: verified all 15 live models-v2 GLBs — every mesh
  node unnamed, identity = material + skinned flag (Valerie one
  9-material mesh incl Hair_strand; Maya MayaRemakeRetopo+
  MayaAreola primitives in ONE mesh; Luna luna_r6_nude_mat /
  luna_rifle_mat / luna_uw_fabric; field kits single skinned
  tripo_* body; standalone weapons unskinned tripo_*). Round24
  any-material matching HID Maya's whole body and EXCLUDED
  Valerie's body from fitHeight. Now explicit bodyManifest +
  bodyRole: hide/trim only when EVERY material is that role, any
  body material = body, unknown skinned = body, unknown
  unskinned = trim. Wired into fitHeight, 5 nude hides,
  bodyMesh; prepField tags largest body mesh state_<kind> so
  state selection works on unnamed kits. Luna sole-nude mesh
  still hidden, luna-nude 0 refs, canon heights kept, Max 6'2"
  still absent/Slack-only, Maya head/Luna look Gabriel eye
  verdict. creamy-v25-f0d4f156.
