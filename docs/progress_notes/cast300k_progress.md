# Luna r5 Final Checkpoint (Wed Dec 23, 2026, ~11:50 AM CST)

## Final Installed State
- **Underwear** (`/workspace/project2/source/Creamy_Chronicles_private/adult/char_luna_underwear_test.glb`): **r4 restored** from `prev_r4/`, md5 `11d62cdcb9c414e06dc41136012fad98`.
- **Nude** (`/workspace/project2/source/Creamy_Chronicles_private/adult/char_luna_nude_test.glb`): **r5 `luna_nude_rf2`** kept installed, md5 `a549b59766e1fe0e8b3a4eb7b2b7b271`.
  - In-game comparison (`luna/preview/ingame_r4_nude_cmp/` vs `luna/preview/ingame_r5_rf2/`, aim & fire x front/side/ual_tight/uar_tight): right arm is clearly fixed (raised and gripping rifle vs hanging at hip in r4), and left shoulder in `ual_tight` is cleaner than r4 (no dark torn hole).
  - Gates on `luna_nude_rf2`: 5/5 PASS (idle 21.79, walk 42.20, run 56.64, aim 42.94, fire 44.99 mm); rifle clipping 0/0/0 across all 5 clips.
- **Protected models**: intact `45dff333...`, damaged `2b5f24f8...`, Bianca `a0cec4a2...`, Maya `ad771def...` untouched.
- **Port 8091**: stopped/free. No uploads performed.

## Exported GLB Diagnosis (Why Left Side Opens in Game Although Gates Pass)
- All exported GLB materials have `doubleSided: False` (Three.js renders with single-sided backface culling ON).
- Gates (`luna_post.py`) only check max edge stretch and palm-thigh distance; they do NOT check winding/backface culling or open boundary edges.
- In `fl3` (`raw_char_luna_underwear_fl3_test.glb`), the original shoulder mesh still had folded-inward faces and open boundary edges in the left shoulder pocket; in `fl4` (`char_luna_underwear_test.glb`), the global radial normal-flip pass inverted >100 valid shoulder/back triangles, turning the entire left shoulder blade into culled backfaces so the background shows straight through.
