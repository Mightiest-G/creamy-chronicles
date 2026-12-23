# Creamy Chronicles, code only (Dec 23, 2026)

The code, config, scene data, scripts and docs from Creamy_Chronicles_FULL_SOURCE_20261223, without the large files.

| Folder | What it is |
|---|---|
| `editable_source/` | The readable, editable three.js game. No build step. |
| `older_editable_version_Creamy_Chronicles_Detailed/` | An older readable version of the same game. |
| `grok_project_source/` | The web app around the game in the Grok project. Readable, except `public/game/ridge.js`, which is the compiled game bundle, kept because it is the game file the app hosts. |
| `blender/` | Blender pipeline scripts only. |
| `docs/`, `github_repo_creamy-chronicles/` | Design docs, notes and the GitHub docs. |

## Left out
All 3D models (.glb), Blender scenes (.blend), the compiled Cloudflare and Forest Ridge builds, the Grok project's built output, attachments and screenshots. They are in the 14-part full export.

## Run the editable game
The models are needed to see characters. Copy the .glb files from the same paths in the full export into this folder first, then:

    cd editable_source
    python3 Creamy_Chronicles/start.py
    # open http://127.0.0.1:8080/index.html

## Build the Grok project web app

    cd grok_project_source
    npm ci
    npm run build

Grok's shared preview sign-in secret in `src/lib/auth/preview.ts` is replaced by REDACTED_IN_EXPORT.
The readable source behind `ridge.js` (the live Forest Ridge game) was not found in any reachable location.
`README_BUILD_FULL_EXPORT.md` describes the full export, so some folders it lists are not in this ZIP.
