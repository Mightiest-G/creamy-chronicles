# Creamy Chronicles — full source export (Dec 23, 2026)

This ZIP gathers every copy of Creamy Chronicles that could be reached on Dec 23, 2026.
Nothing here was published, deployed, deleted or changed in the original locations; everything is a copy.

**Adult content (18+).** Several folders contain nude character models
(`editable_source/Creamy_Chronicles_private/adult/`, `live_cloudflare_build/models*/`, `original_forest_ridge/`, `blender/`).

## 1. What is in this ZIP

| Folder | What it is | Readable source? |
|---|---|---|
| `editable_source/` | The editable three.js game from the bot workspace (`/workspace/project2/source/`): `Creamy_Chronicles/`, `Creamy_Chronicles_private/`, `READ_ME_FIRST.txt`. Plain HTML/CSS/JS, no build step. | **Readable** |
| `older_editable_version_Creamy_Chronicles_Detailed/` | `Creamy_Chronicles_Detailed.zip` from Google Drive (Oct 21, 2026), extracted. Older version of the same editable layout (Valerie + Tripo rifle). | **Readable** |
| `grok_project_source/` | Workspace of the Grok project "Creamy chronicles" (TanStack Start / Vite web app that hosts the game). The game itself is inside it only as the bundled `public/game/ridge.js`. | App shell readable; **game code compiled** |
| `live_cloudflare_build/` | All 37 objects of the Cloudflare R2 bucket `creamy-chronicles-assets`, which serves the live game at https://pub-e208c36477dd446183726fe3a28527f5.r2.dev/index.html (uploaded Dec 13, 2026). | **Compiled** (minified JS, no source maps) |
| `github_repo_creamy-chronicles/` | Private GitHub repo `Mightiest-G/creamy-chronicles`, last (and only) commit `01afe36` "Initial import: Creamy Chronicles web build and roster docs (assets on Cloudflare R2)", Dec 23, 2026 10:51 AM CST. Only README, .gitignore and docs are included (see Exclusions). | Docs only |
| `original_forest_ridge/` | `Forest_Ridge.zip` (760,153,512 bytes) and `Forest_Ridge-Fixed.zip` (251,890,854 bytes) from Google Drive (Nov 11–12, 2026), extracted. | **Compiled** built web bundles + models; no readable game source inside (no .ts/.tsx/src folders, no node_modules) |
| `blender/` | Final editable .blend files per finished character plus pipeline scripts. | Blender files |
| `docs/` | GDD (.docx), lore, look bible, design notes, progress notes. | Text |
| `FILE_LIST.txt` | Every file with its size, plus folder totals. | |

## 2. Running the editable game (`editable_source/`)

Requirements: Python 3 (standard library only). No npm install, no build.

    cd editable_source
    python3 Creamy_Chronicles/start.py          # Mac/Linux
    Creamy_Chronicles\start.bat                 # Windows

Then open http://127.0.0.1:8080/index.html (port can be changed with `PORT=...`).
Keep the layout: `start.py` looks for the 18+ models in `../Creamy_Chronicles_private/adult/`, next to `Creamy_Chronicles/`.

**18+ gate.** Nude models are outside the served folder. The game asks "I am 18+, enable"; on confirmation the page
POSTs `/adult/unlock` with `{"confirm18": true}` and gets a per-run token, then loads `/adult/<file>.glb` with the
`X-Adult-Token` header. Without the token those paths return 403. `CC_ADULT=0` disables adult content entirely.

**Routes / test parameters** (from `js/app.js` and `start.py`):
- `?bianca=b23`, `?bianca=b24` — Bianca nude test versions (live Bianca nude = B24, `char_bianca_nude.glb`).
- `?maya=f3y|f4a|m12|f4c|f4d|f4e|f4f|f4g|f4h|g1..g6` — Maya nude test versions (live Maya nude = G6, `char_maya_nude.glb`).
- `?luna=intact|damaged` — Luna test models in `Creamy_Chronicles/assets/char/test/` (r4, passed visual review).
- `?luna=underwear|nude` — Luna test models in `Creamy_Chronicles_private/adult/` (18+ gated). **Work in progress**: another job is still editing these; the copies here are whatever was installed at export time (see FILE_LIST.txt for md5s).

Where models go: public models in `Creamy_Chronicles/assets/char/` (e.g. `char_valerie_all.glb`); 18+ models in `Creamy_Chronicles_private/adult/`.
three.js is vendored in `Creamy_Chronicles/vendor/`.

Smoke test done on this export (from the extracted ZIP, port 8765): see section 7.

## 3. Building the Grok project app (`grok_project_source/`)

Requirements: Node.js (tested with v24.24.0, npm 11.21.2).

    cd grok_project_source
    npm ci
    npm run build        # = vite build, then db:migrate (skipped when DATABASE_URL is not set)

Output goes to `.vercel/output/` (static files in `.vercel/output/static/`). Dev server: `npm run dev` (port 8080).
The game bundle is `public/game/ridge.js` (736,701 bytes, bundled/minified three.js + game). It loads models from the
R2 bucket (`.../models/`). Do not deploy without Gabriel's OK.
Note: `src/lib/auth/preview.ts` had a Grok preview OAuth client secret; in this export it is replaced by `REDACTED_IN_EXPORT`.
Real sign-in in a Grok preview would need the original value or the `GROK_AUTH_*` environment variables.

## 4. Running the built web versions

`live_cloudflare_build/`, `original_forest_ridge/*/Forest_Ridge/` and the GitHub `web/` folder are static builds.
Serve the folder with any static server, e.g. `python3 -m http.server 8766` (Forest Ridge's own `start.py` uses port 8099),
and open `index.html`. `live_cloudflare_build/` contains both `models/` (older, larger models used by the Grok-hosted copy)
and `models-v2/` (compressed models used by the live Cloudflare build). The live build uses `/models-v2` and defaults to nude;
the Grok project copy uses `/models` and defaults to underwear. `meshopt_decoder.js` is needed for the compressed models.

Note: in R2, the `models-v2/*.glb` objects are stored Brotli-compressed (stored sizes are smaller, e.g. bianca-damaged 3,951,990 stored
vs 4,522,044 bytes as a GLB). This ZIP holds the decompressed GLB files, which is what a browser receives.

## 5. Blender files (`blender/`)

- `maya/maya_repair_candidate_M12.blend` — official Maya M12 (md5 2b0304a3b203f08c9ccfe2c44bce8729).
- `maya/g6_final.blend` — Maya G6 (md5 f964b08ac17728da2e74427a4fa8c144); live `char_maya_nude.glb` is G6 (md5 ad771def…).
- `bianca/char_bianca_nude_repaired_b24.blend` — Bianca B24 (md5 31d8b795…); its export `b24.glb` is byte-identical to live `char_bianca_nude.glb` (md5 a0cec4a2…).
- `luna_r4/luna_{intact,damaged,underwear,nude}_r4.blend` — Luna r4.
- Valerie: the live nude is the Tripo r22 GLB (in `editable_source/Creamy_Chronicles_private/adult/char_valerie_nude.glb`); its .blend (`p22_M.blend` in the notes) was not found on the bot computer, so no Valerie .blend is included.
- `scripts/` — pipeline scripts for Maya (m12, g6), Bianca, Luna, Valerie (Tripo nude) and the older Mixamo/Valerie build scripts.

## 6. How the versions differ / where the code lives

- **Editable source** (readable): `editable_source/` in this ZIP = bot workspace `/workspace/project2/source/`. Older readable copies: `Creamy_Chronicles_Detailed.zip` and several `Creamy_Chronicles_Play*.zip` on Google Drive.
- **Grok project** "Creamy chronicles": https://grok.com/project/8da2e08a-0ec5-406d-baf7-a95bdb4bc440 — hosts the game at https://prism-terra-drift-zippy.grok.me (compiled `game/ridge.js`).
- **Cloudflare R2** `creamy-chronicles-assets`: live compiled build, https://pub-e208c36477dd446183726fe3a28527f5.r2.dev/index.html.
- **GitHub** `Mightiest-G/creamy-chronicles` (private): compiled web build + docs; README says the original source is not there. Its `web/` files have the same names and sizes as the live Cloudflare build.
- **Google Drive**: Forest_Ridge.zip / Forest_Ridge-Fixed.zip (compiled builds with models), older Play/Detailed zips, large PC bundles.

The readable source of the compiled Forest Ridge / Cloudflare / Grok game builds (the unbundled three.js game code behind `ridge.js`) was **not found** in any reachable location.

## 7. Build and smoke-test results

See the export report; results are filled in below.

### Build test (Grok project, separate temp copy, Dec 23, 2026)
- `npm ci`: exit 0, "added 421 packages in 12s" (only deprecation warnings for recharts 2.x and eslint 9).
- `npm run build`: exit 0. Vite/nitro client, SSR and nitro steps each "built"; harmless `[MODULE_LEVEL_DIRECTIVE]` "use client" warnings.
  The `db:migrate` step printed "DATABASE_URL not set — skipping"; no remote database was touched. Nothing was deployed.
- Output matched the staged `.vercel/output` layout; hashed file names differ because the build is not reproducible byte-for-byte.

### Smoke test (editable game, from the extracted ZIP)
- Served with `PORT=8765 python3 Creamy_Chronicles/start.py`.
- index.html, js/app.js, vendor/three.module.js, assets/char/char_valerie_all.glb, Luna intact test GLB: HTTP 200.
- 18+ gate: `/adult/char_maya_nude.glb` without token -> 403; `/adult/unlock` without confirm18 -> 403; after unlock, Maya, Bianca, Valerie, Luna underwear and Luna nude GLBs -> 200.
- Headless Chrome: default page "Intact ready." (Valerie in camp), `?luna=intact` "Luna (intact, test) ready.", `?luna=nude` after the 18+ confirmation "Luna (nude, test) ready." with `/adult/unlock` and `/adult/char_luna_nude_test.glb` both 200. No console errors.

## 8. Exclusions

Left out on purpose:
- `editable_source`: old-version folders `Creamy_Chronicles_private/backup/` (66 files, 166,261,157 bytes), `adult/prev_r1/` (2 files, 7,583,208), `adult/prev_r3/` (2 files, 7,100,688), `adult/prev_r4/` (2 files, 7,082,296, the r4 Luna underwear/nude copies).
- `editable_source`: Luna review folders `Creamy_Chronicles/assets/char/test/review_luna_vm/` (42 files, 5,810,601), `review_luna_r3_vm/` (21 files, 6,605,155), `review_luna_r4_vm/` (37 files, 17,006,445) — review sheets and helper scripts, not needed to run the game.
- `/workspace/project2/grok_sync/raw/` (API keys) and any cookies.txt: excluded. None were staged.
- Blender intermediates: about 14.3 GB of .blend files (385 files) across maya_repair, bianca_repair, cast300k and mixamo; folder totals maya_repair 5.79 GB, bianca_repair 9.28 GB, cast300k 1.29 GB, tripo_nude 2.50 GB, mixamo 3.94 GB. Only final blends and scripts are included.
- Valerie final .blend (`p22_M.blend` named in the notes): not found on the bot computer.
- GitHub `Mightiest-G/creamy-chronicles` files `web/index.html`, `web/favicon.svg`, `web/meshopt_decoder.js`, `web/assets/index-4IRJKmag.js`, `web/assets/ridge-BSyHiXTG.js`, `web/assets/routes-yqPTIafY.js`, `web/assets/styles-iV5DKJJM.css`: excluded because the approval for saving `web/index.html` did not go through, and the other web files were not fetched to avoid more approval cards. The same compiled build (same file names and sizes) is in `live_cloudflare_build/`.
- GitHub `Mightiest-G/creamy-chronicles-assets` (12 model GLBs + MANIFEST.tsv): not accessible to the connected GitHub account.

In the Grok project but not downloadable from it there (download limit):
- `project/Forest_Ridge.zip` (760,153,512 bytes) — obtained instead from Google Drive and included in `original_forest_ridge/Forest_Ridge_from_Drive/`. Contents inspected: compiled build + models, no readable source.
- `project/Creamy_Chronicles_Detailed.zip` — obtained instead from Google Drive (34,607,016 bytes) and included as `older_editable_version_Creamy_Chronicles_Detailed/`.
- `web/creamy-chronicles/` (js, css, assets, design, vendor, index.html, start.py; same layout as the editable copy) — not included; not inspected.
- `web/valerie-mixer/` — not included; not inspected.
- `creamy_PC_build.zip` — not included (a file named "creamy PC build.zip", 2,758,399,149 bytes, exists on Google Drive; not downloaded).
Also on Drive: `Forest_Ridge-Fixed.zip` (251,890,854 bytes), included in `original_forest_ridge/Forest_Ridge-Fixed_from_Drive/`.

Duplicates: identical large files are kept in more than one folder so each version stays complete and runnable. Examples: the Forest Ridge model GLBs repeat inside Forest_Ridge.zip (HighPoly/Underwear alias names) and match `live_cloudflare_build/models/`; `grok_project_source/public/game/ridge.js` = `.vercel/output/static/game/ridge.js`; `char_bianca_nude.glb` = `char_bianca_nude_b24.glb`.
