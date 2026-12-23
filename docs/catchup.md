# Creamy Chronicles — catch-up (2026-10-17, 23:10 CDT)

Read-only pass. No game files edited. Only new files: this note plus `catchup_camp.png`, `catchup_tactics.png`, `catchup_shots.png` in /workspace/project2/.

## 1. What changed since Oct 11
- `find -newer` (reference 2026-10-11 01:00) lists **every file** in /workspace/project2 (589 files, 0 older). They were all written on **Oct 17, 17:20–17:24 CDT**: 22 at 17:20, 178 at 17:21, 56 at 17:23 and 333 at 17:24. File birth times match.
  The box was restarted about 22:27 CDT (uptime 43 min at 23:10) and /tmp was wiped. So this looks like a **bulk restore/copy of the project**, not edits. File times can't show content changes anymore.
- Content spot-checks: what's restored is the Oct 11 state.
  - `js/app.js` (37,934 B) still has the Oct 10 playtest fixes: defeat/victory overlay, `frameTactics`, log dedupe, `debugSetHp`.
  - `assets/char/char_valerie_all.glb` (17,940,292 B, md5 d266a356…) is different from `mixamo/char_valerie_all_pre_bible2.glb` (18,546,528 B). It has the painted-mark textures (`*_bm`), the nude textures and 5 clips (aim, fire, idle, run, walk). It's consistent with the last (bible-2) build.
  - Backups `.bak3`, `build_all_v*.py` and `valerie_all_v*.blend` are all present.
- Files I didn't create in my sessions. They may be older work by other agents that came back with the restore:
  - `source/READ_ME_FIRST.txt`, `Creamy_Chronicles/start.py`, `start.bat`, `Play_Creamy_Chronicles.html` (redirect), `HOW_TO_PLAY.txt`, `design/forest_ridge.json` (matches tactics.js), `vendor/` (local three.js + addons, wired via importmap), `camp-preview.png`, `ridge-preview.png`.
  - `/workspace/project2/Creamy_Chronicles_Play.zip` (9.4 MB), `camp.png`, `forest_ridge_act.png`, `forest_ridge_turn2.png`, `drive/` (the two rifle reference videos).
  - `wcd_proof/` (`jess_fix1.png`, `jess_nude_vs_base.png`, `work/` with 174 Blender files and scripts, `FINAL_PARAMS.txt`). This looks like **another project or agent ("Jess")**; it isn't referenced by the game.
- Stale or out-of-sync items (not fixed, read-only):
  - `HOW_TO_PLAY.txt` / READ_ME_FIRST describe an older build: "five GLB outfits", "100k remesh nude with Hit Reaction / Draw and Shoot".
  - The "Damaged (bible)" kit button maps to the same `state_damaged` mesh as "Damaged".
  - `Creamy_Chronicles_Play.zip` was probably not rebuilt after the latest GLB/app.js.
  - /tmp helper files were lost in the wipe: the `/tmp/cmp.py` and `/tmp/sheet.py` render scripts, and `/tmp/all.json`, `/tmp/check_all.json`.
  - `mixamo/build_all.py`, `check_all.py` and `qa/rifle_qa.py` still work; they write to /tmp. Blender 4.2.3 and its scipy are still in /workspace/tools. project_memory mentions Blender 4.5.12, which isn't present.
- project_memory.md: its last entry is dated 2026-10-03. It points to `artifacts/...` paths and `char_valerie_states.glb` and doesn't mention the Oct 4–11 work (Mixamo rig, `char_valerie_all.glb`, rifle QA, nude fixes, playtest fixes). It's out of date.

## 2. Serve / load check
- `python3 -m http.server 8792` (free port; 8765 is in use), headless Chrome (swiftshader), 1280×800.
- Loads with **0 console errors and 0 HTTP errors**. Status "Intact ready."; log "Camp online … Rifle is on RightHand."
- Deploy works: tactics mode, 30 green move tiles on turn 1.
- Screenshots: `catchup_camp.png`, `catchup_tactics.png`, `catchup_shots.png`.
- The server was stopped after the check.

## 3. GDD vs current build
GDD: `lore/Creamy_Chronicles_GDD.docx` ("Vertical Slice + Systems Skeleton").

| Area | GDD expects (slice) | Current build | Status |
|---|---|---|---|
| Platform | Browser + three.js + GLB, hub and grid in one scene graph | Yes; three.js vendored, one page with hub/tactics modes | Done |
| Camp hub | 3D camp/cabin, orbit, click-select characters/hotspots, time-of-day lighting swaps on action commit | Camp with tent, log, crate, trees; orbit camera; buttons only (no click hotspots); fixed "Evening" lighting | Partial |
| Calendar | Morning/Evening/Night slots, days, Operation Deadline, EN + Stress, Rest/Train | None ("Evening — camp" is a static label) | Missing |
| Social verbs | Talk / Observe / Assign / Gift / Date / Confess / Rest / Train / Research gene | Talk only (+1 Loyalty, uncapped) | Mostly missing |
| Relationship stats | Per girl: Loyalty 0–5, Trust, Desire, Jealousy; Confess at L2, adult at L3 + Desire | One Loyalty number (Valerie only, no cap); also +1 on victory | Partial |
| Tokens / Bond Cards | Attribute Tokens from Assign; 6 Bond Cards (Cover Pair, Seed Calm, Overwatch Net, Trap Jinx …), visible on deploy screen | None. "Cover partner flag ON at Loyalty 2" is only a log line with no combat effect | Missing |
| Bonds change the board (pillar 1) | Social flags alter combat | Not wired | Missing |
| Grid tactics core | Square grid, Move then Act / Act then Move, % hit falling with range, cover | 10×8 grid; Move then Act; hit% = 85 − 8/tile beyond 1, −25 if target in cover, +12 if attacker in cover; green move / red range overlays | Partial (no Act-then-Move, no initiative by Speed) |
| Cover trio | Cover Move, Cover Ambush (painted cone), Cover Attack chain | Cover Ambush only (single trigger tile, fires once) | Partial |
| Other grid verbs | Skill, Item, Overwatch Hold, Extract; Max Brace / Vent / Link | Attack, Ambush, Wait/End, Reset, Back to camp; "Extract unlocked" text on win only | Missing |
| Gene Pressure | 0–100 meter, ticks, 80 = accuracy drop + Vent, 100 = eruption hazard; Vent 40 pts cone | None | Missing (a GDD "never cut" item) |
| Win/lose | Max 0 HP / story unit death; slice win = node destroyed + extract + 2 members ≥ L2; restart at checkpoint | Defeat at Valerie 0 HP and Victory when all grunts die, both with overlay; Back to camp restores HP | Partial |
| Squad / cast | Deploy Max + 5 (Valerie, Maya, Bianca, Luna, Amelia); Ben boss on map 2 | Valerie only | Missing |
| Outfits | Intact / Damaged / Camp casual / Underwear / Nude; expressions (6) | Intact, Damaged (+ duplicate "bible" button), Underwear, Nude on one rig; auto-tear to damaged at 40% HP; no camp casual; no expressions | Partial |
| Animation | GLB with in-place Idle/Walk/Run/Attack via AnimationMixer | Mixamo idle/walk/run/aim/fire, rifle on weapon bone, closed grip; QA 20/20 | Done (Valerie) |
| Weapons | Rifle, shotgun, SMG, pistol, Vent; limited ammo restocked at camp | Rifle only; no ammo | Partial |
| Enemies | FWO Grunt (rifle), Drone, Officer; Ben + device node | 2 FWO Grunts (box/cylinder placeholders), wait-in-cover AI | Partial (1 of 3 types, placeholder art) |
| Maps | Forest Ridge + Cave node (16×16 waves mentioned); env_cabin_clearing, env_camp_hub, env_cave_chamber | Forest Ridge 10×8 greybox only | Partial (cave missing) |
| Camera (tactics) | High iso, 90° rotate snaps, 2 zoom steps, never underground | Free orbit (min/max distance, polar clamp), auto-framed to the free screen area | Partial |
| Story | Insert, days 1–3, Map 1 teaches Ambush, Map 2 Ben, ambush fork at Loyalty sum < 8, extract chopper | None (no dialogue; GDD budget is 80 camp + 40 battle lines) | Missing |
| Adult scene / Safe build | 1 optional adult scene + Tactics-Safe fade-to-black alternative; content flag | None (nude outfit only) | Missing |
| Save | localStorage at camp | localStorage key `creamy_chronicles_slice_v1` (loyalty, kit, talks) | Done (minimal) |
| Audio | Hub dusk, tactics pulse, scene low | None | Missing |
| Accessibility | Colorblind hit pips, VFX density toggle, skip, hold-to-advance | Hit % popup only | Missing |
| Mobile | Mouse/touch first | Tap to move/fire, start.py serves on 0.0.0.0 for phones | Done (basic) |

### GDD vertical-slice checklist (section 18)
- [~] Camp hub loads — yes; time-of-day lighting swap — no
- [ ] Talk to Valerie **and Maya**, Loyalty ticks, **one Bond Card unlocks** — Valerie Talk only, no cards
- [ ] Deploy 5 + Max on Forest Ridge, win via a Cover Ambush **chain** — solo Valerie, single ambush
- [ ] Pressure meter, Vent, eruption — none
- [ ] Cave map + Ben retreat — none
- [x] Save/load at camp via localStorage — minimal
- [ ] AO scene or Safe Bond Talk resolves Pressure — none

### Biggest gaps, in GDD priority order
1. **Gene Pressure + Vent.** "Never cut", and it's a pillar.
2. **Calendar (3 slots/day) and social verbs:** Observe, Assign, Gift, Confess, Rest.
3. **Bond Cards and Attribute Tokens**, and wiring bonds to combat (Cover partner etc.). "Never cut: calendar affecting Cover flags."
4. **Cover Move / Cover Attack** chains.
5. **Squad:** Max + Maya/Bianca/Luna/Amelia models and units; initiative.
6. **Enemy variety:** Drone, Officer, Ben; real enemy models.
7. **Second map** (Cave node) and the story spine, dialogue, extract.
8. Adult scene + Tactics-Safe flag; audio; accessibility; iso camera snaps.

Smaller housekeeping found:
- HOW_TO_PLAY / READ_ME_FIRST are stale.
- The "Damaged (bible)" button duplicates "Damaged".
- The play zip may predate the latest build.
- project_memory.md stops at Oct 3.
- Loyalty is uncapped (the GDD says 0–5).
