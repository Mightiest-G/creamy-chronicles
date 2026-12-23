# Bianca nude repair progress (copies only; originals untouched)
Work dir: /workspace/project2/bianca_repair. Source: /workspace/bianca/ex/Bianca-Martinez-Retopo-Final.glb (md5 in work/src_md5.txt). No install, no API keys.
Clips: Valerie's own clip sources are /workspace/project2/mixamo/anims/rifle_{idle,walk,run,aim,fire}.fbx (ri-mixamo/clips has no rifle aim/fire); retarget by world rotation copy.
## B0 start (2026-11-15 ~06:20 CST)
- B1 inspect: source 305,204 tris / 152,568 welded verts, 159 tiny boundary loops (max 7 edges), 174 nonman, 66-bone Mixamo, Icosphere present. Height 0.9785 -> scale 1.68726 to 1.651 m. (work/b1_inspect.json)
- B2: work/b2_src_scaled.blend = Icosphere removed, transforms applied (Z-up, front -Y, her right = -X), scaled to 1.651 m, bind error 2e-6. Used as bake/weight source.
- B3/B4: clay closeups of source (work/prev/src_*). Voxel remesh 1.6 mm (work/b4_remesh_16.blend): 1.04M faces, bound 0, nonman 0, 1 island (+3x8-vert specks). Closes nose/mouth/pinholes, BUT pubis still has a hanging flap + a 2 cm slit cavity (z~0.75-0.82), right shoulder X-ridge remains, forearm disc blobs remain, hands are blobby mittens -> plan: own numpy SDF pipeline (occupancy->narrow-band SDF->local opening/closing/blur + carved vulva/anus/eye sockets->marching cubes), MH CC0 hands via boolean union.
- B6 vox1.py: occupancy grid 385x281x1052 @1.6 mm from remesh (vol 0.07376 m3 = remesh), 0 odd columns. grid.json.
- B7 vox2.py first pass (EDT SDF + edits + MC) -> b7_hi.blend: watertight 2.0M tris, but binary-EDT terracing everywhere, pubic lump survives, wrist plane cut sliced a plate into the thigh.
- B8 (lost in a box restore ~06:45, redone): exact narrow-band distance via BVH to remesh (vox2a/exact/labels/vox2b), hand cut by source-weight label. Arrays now in work/cache (not /tmp).
- Finding: the "see-through hole" region = a pendulous mons/labia lump at z~0.79 with deep slots each side (x=+-0.03) that run back into the thigh gap; plus the 2 cm slit cavity. Plan: rebuild the crotch as a designed implicit (mons + labia majora + closed cleft + perineum + anus) blended into the thighs.
- B8 prep done (cache/b_s0, band, bandD, srcP/L). vox2b v2 (crotch open14/close10, thigh-disc zones) running.
- B8 v2 result: opening r=14 in crotch removed the whole mons (front surface pulled back 5 cm, belly overhang) -> rejected; v3 = closing r=10 + blur only (keeps mons/proportions).
- B8 v3 done (cache/b_sdf3). Original midline already has the belly overhanging a recessed mons (y -0.12 at z .88 -> -0.06 at .83): kept. B9 vox3 carve params in work/carve_params.json.
- B9 (found done on resume Nov 22): vox3 carve -> cache/b_sdf4, b9_hi.blend (1.98M tris, watertight). Eye lens openings OK; crotch lump on her right (x<0) still present. B9b: mirror clean x>0 crotch half onto x<0 (vox4_mirror.py -> b_sdf5, b9b_hi.blend).
- B9c: vox5_vulva.py fills the oval vestibule dip so the labia majora meet, re-cuts a closed midline cleft z .722-.806 -> cache/b_sdf6, b9c_hi.blend (1.98M tris, bound 0, nonman 0). Workbench views prev/w9c_sheet.jpg: lump+hole gone, symmetric closed vulva. Accepted as hi-res master.
- B10/B11 first try: decimate OK (52.5k tris, watertight), MH hands union OK topologically, BUT lower forearms were missing in sdf3+ (wiped from t=-0.07 to wrist by v3 wrist/thigh smoothing zone) -> hands floated. B9d vox6_forearm.py restores forearms from exact SDF (sdf7), redo b10/b11.

## B11b (Nov 22) hands v2
- run_b9d done: vox6 forearm restore DID work (count print was a view bug); probe: L forearm t max -0.0048, R +0.046 (flare/remnant). b10_lo 52,500 f watertight.
- b11b_hands.py: stub ray-cast from axis outward (fixes spikes), stub hugs forearm 1.004r / 1.01r, EXACT cylinder DIFFERENCE trims forearm end beyond t=-0.022 (removes the cuff fin + right remnant), smooth shading.
- Result b11b_hands.blend: 59,886 tris, bound 0, nonman 0, vol 0.07261. Preview prev/w11e_sheet.jpg — hands attached, no fin; faint cuff seam + decimation shading streaks on forearm; left thumb pose a bit odd.

## B12 (Nov 22) rig + weights
- b12_rig.py on b11b_hands -> b12_rig.blend: transfer weights + heat hands, strip-gated by distance to hand segments (not radius), eyeballs joined (BiancaEye), weapon_r bone. 30,907 v / 61,806 tris, bound 0 nonman 0.
- First clip test (prev/p14_sheet.jpg): left arm dragged a big sheet from the hip (source hand-hip fusion weights).
- b12b_weightfix.py: arm region = flood from hand, gated by distance to arm segments (<0.075 and <0.75x torso/leg distance); outside region drop ForeArm/Hand weights, drop Arm/Shoulder >0.10 from shoulder or within 0.10 of nipple. Sheet gone.
- b14_clips.py retarget fix: swing-align target rest bone Y to source rest bone Y before applying world deltas (A-pose vs T-pose) — arms now hold the rifle poses properly (prev/p14d_sheet.jpg).
- b12c_split.py (arg ZC=0.3): feet were fused at inner edges (sheet between feet when walking). Deleted 41 faces bridging L/R leg labels, split bowties, fan-filled. bound 0 nonman 0 (prev/r17_sheet.jpg). Above 0.06 no leg fusion (crotch midline mixed faces are natural, untouched).
- Lateral hip flats where the source hands pressed (right hip worst): tried Taubin (b12d), mirror-push (b12e: made left lumpy), width-match bulge (b12f: body not centred, wrong). All REJECTED; keeping b12c. Logged as remaining defect.

## B12g-h / B13 / B14 / B15 (Nov 22) — rig fixes, bake, clips, export, tests
- b12g_sanity: leg weights only below hip line +0.10, no cross-leg weights below z 0.50, drop bones >dmin+0.12 m away. b12h_blend: Hips blend across crotch midline, braid Head->Neck->Spine2 gradient, weight smoothing at armpits/crotch/braid roots. Max edge growth fell from 172-493 mm to 36-99 mm.
- b13_bake: smart-project UVs (skin in u<0.94), planar eye UVs; Cycles 2K bakes: basecolor (EMIT from source texture), position (npy), hand mask, tangent normal from b9d_hi. b13_paint: inpainted source-black texels (old nose/mouth holes, hip hand contact), dark-brown hair (scalp + both braids), brows, lash line, lip tint, vulva/anus tones, hand fill; 512 eye texture (iris + pupil). Normal: hands + blotches flattened.
- b14_clips: 5 Valerie rifle clips (idle/walk/run/aim/fire), world-delta retarget with rest swing-align, scaled Hips, in-place walk/run, run arm abduction 14 deg (cuts run self-collision ~5x). NLA tracks, export ACTIONS.
- b15_prep: removed 3-vert stray shell, dropped soles 5 mm to the ground. Export out/char_bianca_nude_repaired.glb (NOT installed).
- Tests in tests/: gv 0 errors / 2 warnings (generated tangent space, skinned mesh not root); body shell + 2 eyeballs closed (0 boundary, 0 non-manifold); 61,800 tris; height 1.6504 m; finger fusion edges 0; selfcol and deform numbers in tests/*.json.
- Evidence in evidence/: clay_/tex_ front/side/back + 12 close-ups each, sheets, walk_sheet.jpg, sheet_clip_poses.jpg.
- Self-review / remaining defects: (1) flattened lateral right hip (+ milder left) where source hands pressed — 3 fixes tried and rejected; (2) arm-torso self-collision in every clip frame (arms/forearms into breasts/flank/belly; max 26-61 mm; Valerie's rifle clips on a much wider body, no rifle); walk right hand reaches 142 mm inside the hip/belly at frame 22; (3) perineum stretch up to 99 mm in run; (4) faint wrist cuff seam + decimation shading streaks on forearms, left thumb pose a bit odd; (5) smart-project UVs fragmented (many tiny islands); (6) lips are a tint only (no modelled mouth line), source speckles on face kept; (7) height 1.6504 m (soles linearly dropped); (8) validator warnings: generated tangents, skinned mesh non-root (same as Maya).

## B16 (Nov 24, America/Chicago) — hips, face, perineum, arm offsets
- Found leftovers of an unlogged earlier B16 try (tex/b16_basecolor_2k.png, b16_normal_2k.png, b16_eye_512.png, b16_patch_pts.npy, Nov 22 ~10:45). Not used; new files are named bianca16_*.
- Rifle: Bianca-Sniper-Rifle-Game.glb is NOT on the box (find /), not in Drive search, not in the bot inbox; both user machines offline. Rifle not attached. weapon_r bone exists; grip preserved by left-hand IK (see b16e).
- B16a b16a_hip.py (EXC 46) -> b16a_hip.blend: per-1cm slice contours, per side polar quadratic r(theta) fitted to flank arcs (|theta| 46-80 deg, 3 slices), patch = lateral verts >1.5 mm inside the fit (220 verts: R 196, L 24), +1 ring subdivided once (820 new verts), pushed onto the profile with sector/z falloff, Taubin 24 its. bound 0 nonman 0, 63,440 tris. vertex attr 'hipfix'. prev/h16b_sheet.jpg: right flat mostly gone, faint shelf left near the resting hand; hip now slightly overlaps the resting hand at rest pose.
- B16b b16b_face.py -> b16b_face.blend: eyeballs back 0.8 mm, upper lid rim down 1.0 mm, lower up 0.4 mm (kept >=0.5 mm in front of the eyeball). prev/f18_sheet.jpg.
- B16c: b16_bake.py (KEEPUV=1, UVs kept) baked pos/handw/hipm; b16_paint.py: speckle cleanup (2,775 small dark blobs, 24k texels inpainted) + same paint; normal = previous map with hip-fix region flattened (206k texels). b16_mat.py -> b16c_tex.blend (bianca16_basecolor_2k / normal_2k / eye_512).
- B16d b16d_perineum.py (R 0.08, 30 smooth its, Hips<=0.85 at midline) -> b16d_peri.blend: run max edge growth 99 -> 77 mm, walk 49 -> 41 mm.
- Rifle correction: Bianca-Sniper-Rifle-Game.glb DOES exist at /workspace/bianca/ex/ (md5 bd592ba7..., same as Drive Creamy-Weapons/weapons/); earlier search missed it.
- B16e b16e_clips.py: per-clip additive upper-arm abduction/flexion (Spine2 frame) + left-hand IK keeping the right->left grip relation (pole blend pk, slide sl along the rifle axis), per-frame grid + Viterbi. v2 (all clips), v3/v4 walk-only (v4: slide 0.15 -> walk 36 hit vert-frames, max 77 mm single armpit vert), v5 = v4 walk + run/aim/fire re-searched with slide -> b16e_clips_v5.blend. Full selfcol step 1 (tests/b16_selfcol.json): idle 3.9 mm, walk 77 mm (1 vert @26; 26-29 mm right nipple into right forearm f30-32; else <=8 mm), run 16.6, aim 7.7, fire 6.9 mm. Run grip IK miss 5.6 mm.
- B16f b16b_rifle.py (added yaw arg) on v5 -> b16f_rifle.blend: rifle bone-parented to weapon_r, scale 0.85 (0.84 m), tilt 13, yaw 7, rx 0.02, rz 0.015 (grid searched with new work/t_rifle.py, ray-parity inside test). tests/b16_rifle.json: aim/fire right palm 13 mm, left palm 6-8 mm from rifle surface (both hands on it); rifle stock into right shoulder/chest 11.8 mm (aim/fire), idle 29 mm, run 26 mm.
- t_mesh.py: hand-inside now confirmed by ray parity (old normal-sign test gave false -200 mm). tests/b16_mesh_test.json: hands inside body 0 in all clips; rest pose 64 hand verts up to 10 mm inside the rebuilt right hip (bind pose only).
- Export (provisional) out/char_bianca_nude_repaired_b16.glb + .blend (gv 0 errors / 3 warnings; three.js loads, 5 clips, 0 unbound tracks, rifle node child of weapon_r).
- Review found: (a) right outer glute crumples into a vertical flap in idle/aim (also in B15): outer glute up to z 0.95 is 0.96 RightUpLeg / 0.03 Hips; (b) black triangle specks on the face texture remain. B16g fixing these.
- B16g hip slot: the "flap" seen in idle/aim is the carved hand slot on the RIGHT outer hip (visible whenever the hand leaves the hip; hidden at rest). Tried: weight smoothing / UpLeg height cap (b16g_wsmooth.py, b16g_hipw.py) - no effect (rejected); bi-Laplacian / harmonic fill (b16g_dump/solve/apply) - 50-150 mm drift on the uneven mesh (rejected); per-slice profile (b16g_profile.py) - slot rim survives because each slice fits the dented arcs (rejected). Accepted: b16g_imprint.py with SURF=1: one bicubic r(theta,z) surface per side fitted to the ring 85-145 mm around the rest hand (rms 5 mm), slot verts (within 45 mm of the rest hand/forearm, 741 verts) moved radially onto it with a 40 mm smoothstep falloff, weighted Taubin 40 -> work/b16g_hip.blend (vertex attr hipfix2). Max move 38 mm. Faint thin line left at the slot's lower edge and a short vertical line (clay close-ups).
- B16g textures: face specks were (a) tiny UV islands (5.8k faces < 0.5 px UV area) that never got baked = black, plus (b) black background bleeding in through mip-maps; also the B16c images were PACKED in the blend, so the B16c speckle-cleaned files never reached the blend. b16g_tex.py: 178 all-black faces repainted from 3D neighbours, 3.4k black texels inpainted, full push-pull edge padding of the background (basecolor + normal), normal flattened under hipfix2 (feathered, 168k texels) -> tex/bianca16g_basecolor_2k.png, tex/bianca16g_normal_2k.png. b16g_mat.py loads + packs them -> work/b16g_tex.blend. Face specks gone (textured close-ups).
- B16g de-arm of flank verts (b16g_dearm.py -> b16g_dearm_rejected.blend): REJECTED, max edge growth rose to 94-196 mm (the small arm weights are the armpit/flank gradient). Final work blend = work/b16g_final.blend (copy of b16g_tex.blend).
- B16 FINAL (Nov 24 ~10:35 CST): work/b16g_final.blend -> out/char_bianca_nude_repaired_b16.glb (md5 f8dd9f9843389b7510803eabe9f1f91a) + out/char_bianca_nude_repaired_b16.blend (md5 c07999656bfd26da1abb36a43d905f0f). NOT installed. B15 files untouched.
- Tests (tests/b16_*): gv 0 errors / 3 warnings (2x generated tangent space, skinned mesh non-root); three.js loads, 5 clips, 201 tracks each, 0 unbound, rifle node child of weapon_r. 3 shells closed (0 boundary, 0 non-manifold), 63,440 tris, height 1.6504 m, finger fusion 0. Hands inside body: 0 in all clips (ray-parity confirmed); rest pose 66 hand verts up to 9 mm inside the right hip. Selfcol max: idle 3.9, walk 77 (one armpit vert, f26; 26-29 mm nipple/forearm f30-32), run 16.6, aim 7.7, fire 6.9 mm. Rifle: aim/fire right palm 13 mm, left palm 6-8 mm from the rifle; stock 12 mm into the shoulder (aim/fire), 29 mm idle, 26 mm run; run left hand 33 mm off the rifle. Deform max edge growth idle 41.5 / walk 49.7 / run 86.6 / aim 65.9 / fire 64.0 mm (left flank z~1.05); perineum growth run 76.8 mm, walk 41 mm.
- Evidence evidence/b16/: b16_clip_poses_sheet, b16_hands_rifle_sheet, b16_textured_views, b16_clay_views, b16_face_closeups, b16_hips_armsup_rest, b16_hips_posed, b16_walk_sheet, b16_perineum_run13 (+ per-view pngs).
- Self-review: hip slot mostly filled but a faint line remains at its lower edge and a vertical seam shows on the right hip in aim; a jagged crease runs down the back of the right thigh in idle/run (not fixed). Arm-into-torso is under 5 mm only in idle; aim/fire 7-8 mm, run 17 mm, walk has a few deep single-vertex hits. Perineum still stretches into a sharp sheet in run (77 mm). Rifle stock overlaps the shoulder 12-29 mm; right fingers do not wrap the grip (source hand pose). Left-flank stretch rises with the bigger arm offsets (aim 55 -> 66 mm). Eyes narrowed in B16b, no bulge visible; face specks fixed.

## B17 (Nov 24, America/Chicago) — stock contact, arm overlap, crotch bridge, right hip, grip
- NOTE 11:09 CST: the box was restored from an ~10:53 snapshot mid-B17; B17 steps 1-3 (done 10:55-11:05) were lost and are being redone from the scripts kept in the conversation. Same numbers reproduced.
- B17 step 1 (stock) DONE -> work/b17a_stock.blend (md5 recorded at export). b17_stockdump.py + b17_stocksearch.py (meshenv, rigid yaw/pitch about the right palm + slide + lateral in the weapon_r frame) for fire/aim/run; b17_idlesearch.py (exact ray parity, forearm counted as body) for idle; walk unchanged (stock 11 cm clear). Constant weapon_r keys per action (b17_stockapply.py). Offsets: tests/b17_stock_offsets.json (also work/b17_state/).
  - New test work/t_rifle2.py splits rifle-inside into hand (the grip inside the fist, ~10-11 mm, expected), forearm and torso, plus the signed stock->torso gap.
  - tests/b17a_rifle2.json (every 6th frame): aim torso depth 2.6 mm, stock gap -3.5..+3.9 mm over the clip (chest moves with breathing; one constant offset can't hold 0-3 every frame); fire gap +0.8..+1.1 mm, torso 0; run torso 0 (was 49 mm by the new test), stock 12-14 mm clear (low carry), left palm 33 -> 12.8 mm; idle torso 0 (was 23 mm), stock 5 mm into the right forearm surface; palms R 7-17 / L 8-17 mm.
- B17 step 2 (arm-torso overlap) DONE -> work/b17b_clear.blend. t_selfcol.py now confirms each hit by ray parity. The B16 "77 mm walk armpit vertex" and the 26-29 mm walk f30-32 nipple/forearm hits were false positives of the old heuristic (parity: not inside). True B16-state values: idle 3.9 / walk 8.1 / run 16.6 / aim 3.7 / fire 6.5 mm (tests/b17a_selfcol_parity.json).
  - Tried and rejected: ROTATION_DIFF-driven push key (Blender's driver angle didn't match my fit; LeftArm-vs-Spine2 can't tell idle from run); rest-normal push (pushed verts into the arm interior: aim 3.7 -> 10.4); single key shared by aim+fire (fire got worse).
  - Kept: b17_clear.py — posed-space clamp per frame (each torso vert inside the arm moved to the nearest arm surface + 1.5-2 mm (run, aim) or out along its -normal (walk, fire); 20 mm smooth spread; pulled back to rest via inverse skinning). 4 sparse shape keys: corr_clear_run (48 verts, 18.8 mm max), corr_clear_aim (22, 11.2), corr_clear_walk (24, 21.0), corr_clear_fire (22, 10.9). Each is driven by a SINGLE_PROP driver on a keyed custom property pose.bones["weapon_r"]["corr_clear_*"] (per-frame weight keyed only in its own clip, 0 elsewhere), so glTF bakes them as morph weights. No new bone offsets.
  - Result (tests/b17b_selfcol.json): idle 3.9, walk 2.1, run 4.7, aim 3.0, fire 2.3 mm. Deform max edge growth unchanged (flank). Walk f31: the right fingers rest on the underside of the right breast (contact, parity 0).
- B17 step 3 (run "perineum" sheet) DONE -> work/b17c_bridge.blend. Finding: the sharp sheet is not the perineum. It is the fused inner-thigh/knee bridge at z 0.52-0.61 (the thighs touch down to the knees; knee joint z 0.50). Its midline verts were skinned to the shins (LeftLeg/RightLeg up to 0.55) plus Hips (B16d), so knee flex in run dragged one row back (76.8 mm growth on a 12.5 mm edge).
  - Tried and rejected: B16d-style smoothing (60.9 mm); ROTATION_DIFF corrective key (71.2); two-key L/R corrective (73; even the per-frame posed-Laplacian ideal was 72, because the stretch came from the weights, not the surface).
  - Kept: b17_bridgew.py (params 0.18,0.3,0.20,160 from a sweep). Inside an ellipsoid around the bridge: a smooth L/R gradient across x (±18 cm) between UpLeg L/R, a shin share only near the knee, and a Hips share ≤0.3 at the midline, blended into the old weights with falloff plus 160 weight-Laplacian steps. No shape key (adding the L/R corrective on top made it worse: run 39.4, walk 31.7).
  - Result (tests/b17c_deform.json): crotch-zone max edge growth run 76.8 -> 37.9 mm, walk 41.1 -> 22.4, idle 14.5, aim/fire 18.5. Global max (left flank) unchanged.
- B17 step 4 (right hip seams + back-of-thigh crease) DONE -> work/b17d_hip.blend. Finding: the thin "seam lines" were fold-over fins (93 body verts whose faces meet at 90-180 degrees, left by the B16a/B16g patch work) along the old patch outlines, plus a jagged crease on the back of the thigh.
  - b17d_hipsmooth.py: (a) fins: a full-weight Laplacian relax of the fin verts + 2 rings, up to 4 rounds (93 -> 4 fin verts; max single-vert move 41 mm = the fins being pulled back flat); (b) Taubin (non-shrinking) 30 its over a band around the regtag/hipfix/hipfix2 patch boundaries + rough verts, feathered (1213 verts, mean move 5.5 mm). The same delta goes to all shape keys. Roughness p99 0.418 -> 0.14.
  - Rejected: a stronger pass (FOLDDEG 35/8 rounds: over-smoothed, lost the gluteal fold); a normal-direction groove fill (made new fins); a valley Laplacian pass (no visible gain).
  - b17d_tex.py: base color low-frequency feather across the zone (vertex-sampled, surface-smoothed, barycentric delta) + high-pass clamp (0.025) for thin baked lines; normal map high-pass clamp only (0.08; no cross-island averaging, since tangent space differs per UV island). New packed images bianca17_basecolor_2k / bianca17_normal_2k (work/tex/).
  - Result: clay views show the rectangular patch outline and the back-thigh crease gone; a soft curved step at the rear/lateral edge of the old patch and a short soft vertical groove on the lateral hip (visible in aim) remain (evidence/b17/b17_hip_before_after_clay.jpg). Deform and selfcol unchanged.
- 11:23 CST resume (interrupt). State on disk intact: b17a..b17d + work/b17_final.blend (= b17d_hip) and a first out/char_bianca_nude_repaired_b17.glb (11:22, before step 5; will be replaced).
- B17 step 5 attempt 1 (b17e_grip.py, angle search either sign/axis scored by signed nearest distance) REJECTED: the sign from the nearest rifle face is unreliable on the scope/rail geometry and it picked backward bends (-50 deg) in some clips.
- B17 step 5 (right-finger wrap) DONE -> work/b17e_grip.blend (work/b17e_grip_grip.json). b17e_grip.py v2: per clip and finger (Middle/Ring/Pinky; the index stays on the trigger, the thumb is unchanged), the flexion axis is the local axis whose +10 deg rotation brings the fingertip toward the wrist. The finger then closes in 3 deg steps until any bone-line sample is 9 mm from the rifle surface (≈ skin contact). Constant delta on every key. Closed: idle M18/R24/P75, walk P48, aim P57 deg; the others were already within 5-11 mm of the grip (0 deg). Gaps after: 6-11 mm (bone line). evidence/b17/b17_grip_before_after.jpg.
- B17 wrap-up: the walk/run corr_clear weights got a 0.5 step on each side of their active span (no one-frame pop). work/b17_final.blend = b17e_grip + ramp.
- B17 FINAL (Nov 24 ~11:35 CST): out/char_bianca_nude_repaired_b17.glb md5 2b23f84a35c6153513894ee194c3861f; out/char_bianca_nude_repaired_b17.blend (= work/b17_final.blend) md5 57a4a1c5ff733f0aa4d67c87b8c824be. Not installed.
  - GLB: 4 morph targets (corr_clear_run/aim/walk/fire), and each clip has a weights channel (run 6+2 ramp frames, walk 14+2, aim all, fire all, idle none).
  - Tests: tests/b17_gv.json 0 errors / 3 warnings (same as B16); tests/b17_three_load.txt (5 clips, 203 tracks each, 0 unbound); tests/b17_mesh.json (63,440 tris, 1.6504 m, 3 closed shells, fusion 0, hands inside body 0 in clips, rest 19 verts ≤4 mm, was 66 ≤9.4); tests/b17_selfcol.json; tests/b17_rifle2.json; tests/b17_deform.json; tests/b17_fold.json.
  - Evidence evidence/b17/: clip_poses_textured, clip_poses_clay, clip_backs, game_distance, hip_before_after_clay, knee_bridge_b16_vs_b17, grip_before_after (+ png/).

## B18 (Nov 24, America/Chicago) — VM review of B17: FAIL. Keep the rifle, arm clearance, face, B17 knee weights, hip fin removal and silhouette.
- Base work/b17_final.blend (md5 57a4a1c5ff733f0aa4d67c87b8c824be). Items: (1) left glute/back thigh rebuild by mirroring the right; (2) open the fused inner thighs (mid-thigh to knee) + inner-knee lump; (3) groin texture repaint; (4) dark specks on the front right hip and upper glute; (5) idle stock 6-8 mm off the forearm; (7) left flank in run.
- Analysis: the bad glute (viewer's left in back views) is her LEFT (+x). The body's symmetry plane is x = -0.0195 (midpoint of the hip joints), not 0. Rest-pose L/R surface deviation is up to 44-74 mm, so the scan is not symmetric. The left glute is coarse (303 verts vs 1053 on the re-meshed right).
- B18 step 1 trial (b18a_glute.py) — mirror-projection of the left glute onto the mirrored right surface, then a low-passed displacement (DSM 60) plus mirrored weights -> work/b18_state/g2.blend. The rest shape is rounder (moves: median 14 mm, max 21 mm). The raw projection (g1) made a ledge and was rejected. Finding: the "tube fin" down the inner back of the left thigh in idle is the fused inner-thigh web hanging off the left thigh when the right leg moves, so it is fixed by step 2 (the thigh split), not by the glute.
- B18 step 1 DONE -> work/b18a_glute.blend. This is g2 (mirrored, low-passed left-glute shape plus mirrored weights) followed by b18_wsmooth.py: a weight Laplacian over the left glute, cleft and back-thigh box (x -0.012..0.22, y 0..0.25, z 0.56..0.98; 40 iterations; 327 verts changed; max dw 0.22). In the idle back view the vertical ridge along the left cleft is gone.
- B18 step 2 DONE -> work/b18b_thighs.blend (from b18a). The legs were topologically joined by a web from z 0.59 to 0.69 and touched below that.
  - b18b_split.py (Blender): faces are labelled L/R (by x above z 0.60, by geodesic distance from each lower thigh below that), with spike cleanup. The mesh is split along the L/R boundary (a 9-edge open path), and the path ends are welded.
  - Each side gets its own cap: a constrained-Delaunay patch at 6 mm spacing plus a shared, subdivided roof edge, which forms the apex of the gap under the vulva. Cap x is harmonic. Result is manifold (0 non-manifold edges); verts 31724 -> 32173.
  - A soft clamp keeps each inner thigh at least h(z,y) = 10 mm + 1.5*(y-0.005)^2 from the plane x=-0.0195. It tapers to 0 at the apex (z 0.69) and below the knee (z 0.47), with softness 15 mm and 40 Taubin+reclamp rounds.
  - Cap UVs come from the nearest same-side loop. Cap and roof weights are harmonic from the rim, with a 0.5 own-side leg-weight shift near the cut. Shape-key deltas were re-applied by original index, and the drivers were rebuilt.
  - Then b18_wsmooth.py on the inner thighs (x -0.09..0.05, y -0.12..0.14, z 0.48..0.72; 40 iterations).
  - Result: the rest/walk/run front and back views show a real gap. Idle still has a small tongue at the apex of the left wall and a flat facet on the right wall.
- B18 step 3 DONE -> work/b18c_groin.blend (from b18b), using b18c_tex.py with GZ=0.045,0.715,0.885,0.03 and XC=0.
  - The dark smear sat at z 0.80-0.87, x -0.02..0.02, y about -0.1 (mons/top of the vulva); vertex luminance there was as low as 0.20 against skin at 0.427.
  - Fix: harmonic fill of the per-vertex colour from the skin ring (8952 tris), written back per texel with the high-pass clamped to +-0.012. The normal map in the zone was blended 85% to its low-pass.
  - New packed images bianca18_basecolor_2k / bianca18_normal_2k (also in work/tex/). Median vertex luminance per z band is now 0.419-0.427.
  - The texel speck search (SPK 0.06) found 0 texture specks.
- B18 step 4 DONE -> work/b18d_specks.blend, using b18d_specks.py. The "specks" were geometric: 4 flipped faces in the zone (front left hip (0.136,-0.106,0.807), right hip side (-0.222,-0.053,0.889), back left upper thigh (0.047,0.129,0.672), groin) plus 96 small dents of more than 1.4 mm.
  - Fix: seeds plus 2 rings, Taubin-relaxed (632 verts, max 16.9 mm at the thigh-gap rims); deltas were added to all keys.
  - 0 flipped faces remain. The front hip mark is gone in the clay renders.
- B18 step 5 DONE -> work/b18e_idle.blend. b18e_idlesearch.py is b17_idlesearch with a signed forearm clearance metric (parity inside test, forearm faces only) and a cost that targets a 6.5-8.5 mm gap.
  - Chosen idle offset: yaw -14, pitch 0, slide 0, lateral -0.0415. Forearm clearance on the dense sample is +6.9 mm (B17: -1.1 mm, i.e. inside); other-body depth 0; right palm->rifle 23.1 mm (B17: 14.4); left palm 10.7 mm (B17: 8.6).
  - Keyed with b18e_apply.py, which replaces only loc/rot/scale on idle and keeps the corr_clear property curves. Aim is unchanged per VM: up to 3.6 mm in is fine.
- B18 step 6 (left flank in run): checked visually (run f8/f20, side views from +x). The flank is smooth; nothing new was found. The deep crease under the left glute in run is unchanged from B17.
- B18 FINAL -> work/b18_final.blend (= b18e_idle) and out/char_bianca_nude_repaired_b18.blend (md5 35be90ae6322ef5b8884f60e75e06d6d); out/char_bianca_nude_repaired_b18.glb (md5 19590bc1a2335ee9255be82f8cb210a2). Not installed.
  - Tests:
    - tests/b18_gv.json: 0 errors, 3 warnings (same as B17).
    - tests/b18_three_load.txt: 5 clips, 203 tracks, 0 unbound. The compare crash is the known harmless one.
    - tests/b18_mesh.json: 3 closed shells, 0 non-manifold, 64,338 tris (+898 for the caps), 1.6504 m, volume 69.95 l (B17 72.85).
    - tests/b18_selfcol.json: run at step 3, not 1, so the run 0 / fire 1.7 numbers are not comparable to B17's step-1 numbers.
    - tests/b18_rifle2.json: idle has 0 forearm or body penetration (B17: 5.1 mm into the forearm); right palm max 27.2 mm (B17 16.8). Other clips unchanged.
    - tests/b18_deform.json: perineum growth idle 15.6 / walk 34.1 / run 62.9 mm (B17 14.5 / 22.4 / 37.9). This is the new roof/apex edge stretching.
    - tests/b18_fold.json: idle 238 / walk 403 / run 625 / aim 405 / fire 411 (B17 237/316/448/341/349). The regression clusters at x~0, z~0.6, i.e. the new gap walls and rims.
    - tests/b18_stock_offsets.json.
  - Evidence in evidence/b18/:
    - sheet_back_{clay,tex}.jpg: idle/walk/run at glute height, B17 on top, B18 below.
    - sheet_front_{clay,tex}.jpg and sheet_groin_rest.jpg.
    - three_sheet.jpg plus b17/b18_*.png: three.js r-vendor with the game lights from app.js (hemisphere 1.05 + sun 1.35, ACES), via work/three_shot/view.html.

## B19 (from b18_final lineage), started 12:00 CST
- Goals: (1) rework the gap: no idle flap or flat wall, convex inner-thigh walls, smooth rims in walk/run, a tighter rest gap (valley at the top, narrowing toward the knee), walk/run folds at or below B17, run crotch stretch ≤45 mm; (2) remove the lump below the left glute in idle; (3) idle right palm 15-17 mm with the stock ≥5 mm off the forearm (move the hand, not the rifle); (4) selfcol on every frame.
- Plan: rebuild the gap from work/b18a_glute.blend (pre-split) with a reworked split script (b19a_gap.py), then re-apply the B18 groin texture, speck fix and idle stock scripts unchanged, so the result carries every B18 fix. Then the wrist/hand change for idle.
- B19 step 1 DONE -> work/b19a_gap.blend (md5 3cd635a2d8fb7dd049718c1e43921d96). Chain from work/b18a_glute.blend (the pre-split B18 base):
  - work/b19_subdiv.py (LMAX 0.014) -> b19_state/sub14.blend: the inner-thigh "flat face" was the original low-poly triangles (up to 6.4 cm²), now subdivided (31,724 -> 33,427 verts; about +7.8k tris).
  - work/b19a_gap.py MODE=push (HPLANE 0.009 CURV 3 CMAX 0.012 YC 0.003 HTOP 0.0015 HMID 0.008 HLOW 0.005 ZLO 0.50 CAPBUL 0.008 ZT 0.665 ZWEB 0.58 OWN 0.5 PUSHIT 60 PEL 0.85 PZ 0.07 RIMIT 40 RIMR 3 ROOFSM 1 FINALSM 12 FSLAP 1), then the two b18_wsmooth passes -> b19_state/s14d.blend (= b19a0_s14d). Cut 34 edges at z 0.576-0.664, manifold.
  - work/b19_fin.py TH=0.006 DIL=2 -> b19_state/b19a1_fin.blend: 200 verts of a thin back-to-back fin left inside the rest gap, harmonically zipped (max 12.5 mm).
  - work/b19_tips.py MD=0 RING=5 -> b19_state/b19a2_tips.blend: the two ends of the cut's lower edge were clusters of near-coincident verts that showed as two hanging spikes behind the gap in idle; harmonic position+weight relax (311 verts, max 34.8 mm). No merge (the merge variant left 16 non-manifold edges and was dropped).
  - work/b19_tips.py CS=-0.007,0.039,0.58 SR=0.012 RING=4 -> b19a_gap.blend: the bulb at the back/bottom end of her left gap wall (the lump below the left glute in idle), harmonic relax (356 verts, max 6.9 mm). A small residual bump remains.
  - Sharp (>70 deg dihedral) edges in the gap box: idle 41 -> 18, walk 81 -> 77, run 128 -> 104 (s14d -> b19a_gap).
- B19 step 2 DONE -> work/b19b_groin.blend (ed49e11e...), b18c_tex.py GZ=0.045,0.715,0.885,0.03 XC=0 (same as B18; ring lum 0.427, core 0.423).
- B19 step 3 DONE -> work/b19c_specks.blend (32597c47...), work/b19_specks.py (= b18d_specks plus a GAPX exclusion of the rebuilt gap box) ITERS=24 RINGS=3: 44 seeds (38 dents), 529 verts relaxed, 0 flipped faces after (with the B18 defaults ITERS 12 RINGS 2, one flip at the right hip side stayed).
- B19 step 4 DONE (grip) -> work/b19d_idle.blend (a6afb2ba...). Wrist-rotation search (work/b19c_grip.py, ±20° on 3 axes) could not lower palm->rifle (best 23.8 mm vs 23.2 base): the palm centroid sits near the wrist pivot. So the idle weapon_r offset search was extended (work/b19c_stocksearch.py = b18e_idlesearch + vertical offset vt and barrel roll; cost targets palmR 15-17 mm with forearm gap ≥5.5 mm). Chosen: yaw -14, pitch 0, slide -0.015, lateral -0.03, vt -0.009, roll -7 -> search metric forearm clearance 5.7 mm, body depth 0, palmR 17.0, palmL 8.1 (b19_state/idle19.json). Keyed with b18e_apply.py (corr_clear curves kept). NOTE: this re-seats the rifle in the hand (weapon_r offset), not a hand/finger pose change.
- B19 step 4 REVISED (12:40): with the first offset (idle19.json) t_rifle2 gave idle palmR 20.0 mm (the search metric reads about 3 mm lower than t_rifle2) and palmL 15.9. Re-searched with env PT (palm target) and LT (left palm limit) added to b19c_stocksearch.py: PT=0.0135 LT=0.006 -> yaw -14, pitch 0, slide -0.015, lateral -0.0275, vt -0.003, roll -21 (b19_state/idle19_final.json). Search metric forearm clearance 9.9 mm. t_rifle2 (idle, step 3): palmR 16.6-16.7 mm, palmL 8.4, in_forearm 0, in_body 0, in-hand depth 9.8 (B17 11.3). The scope is visibly rolled about 21° compared with B18. Previous step-4 blend kept as b19_state/b19d_idle_v1.blend. work/b19d_idle.blend md5 4507ac643409fd539fe20e8bddcfcbf9 = work/b19_final.blend.
- Tried and dropped: b19_apex.py (weight/position relax at the apex; no visible effect) and b19_apexw.py (per-side leg weight transfer; it opened a horizontal web across the gap).
- B19 FINAL (12:50) -> work/b19_final.blend = out/char_bianca_nude_repaired_b19.blend (md5 4507ac643409fd539fe20e8bddcfcbf9); out/char_bianca_nude_repaired_b19.glb (md5 9014be90fa58b847918ded14b12f9b84). Not installed. Tests via work/b19_final_tests.sh:
  - gv 0 errors / 3 warnings (same as B17/B18). three_load: 5 clips, 203 tracks each, 0 unbound.
  - mesh: 3 closed shells, 0 non-manifold, 67,658 tris (B18 64,338: +3,320 net from the inner-thigh subdivision), 1.6504 m, 72.49 l.
  - selfcol at STEP 1 (every frame, comparable with B17): idle 3.9/86f, walk 2.1/40f, run 4.7/23f, aim 3.0/94f, fire 2.3/9f (identical to B17).
  - fold: idle 240 / walk 223 / run 348 / aim 329 / fire 338 (B17 237/316/448/341/349).
  - perineum stretch: idle 8.4 / walk 11.7 / run 19.2 / aim 9.8 / fire 9.7 mm (B17 14.5/22.4/37.9/18.6/18.4).
  - rifle2: idle palmR 16.7, palmL 8.4, in_forearm 0, in_body 0. Other clips are unchanged except the forearm depth: walk 6.0 (B17 7.5), aim 1.3 (B17 2.8).
  - tests/b19_rifle2_idle_step1.json (every idle frame, 86): palmR 16.6-16.7, palmL 8.5, forearm 0, body 0. tests/b19_stock_offsets.json = b19_state/idle19_final.json.
- B19 evidence (13:20) in evidence/b19/, from work/b19_evidence.sh and work/b19_three.sh:
  - sheet_back_{clay,tex}.jpg: idle f40 / walk f10 / run f8, back at glute height plus a closer gap view. Rows B17/B18/B19.
  - sheet_front_{clay,tex}.jpg: rest front, rest back gap, idle/walk/run front. Rows B17/B18/B19.
  - sheet_groin_rest.jpg. Raw renders are in png/.
  - three_sheet.jpg plus three_{b17,b18,b19}_*.png: three.js with the game lights. The new cam "back2" in three_shot/view.html is Hips -0.22 m, 1.35 m back, i.e. glute height.
- B19 residuals: small notch/bump where the gap closes at the back in idle (left wall bottom); small glute-fold crease on her left (also in B17/B18); idle fold count 240 vs B17 237; rifle rolled ~21° about the barrel in idle; +3,320 tris.

## B20 (from b19_final lineage), started 13:15 CST
- VM FAILED B19. Keep the groin texture, the glute-lump fix, the idle-only 21° rifle roll (aim/fire scope upright, i.e. unchanged), and the non-blocking crease and fold count.
- Blocking items:
  1. Thighs read fused at rest, idle and walk: open a B18-like gap from mid-thigh to the knee, with B19's smooth convex walls, a rounded top and no cut edges.
  2. The back-of-thigh ridge/notch (idle) and dark groove (walk back) left by the fin.
  3. The rippled inner-thigh flap in the idle front 3/4 view.
- Plan: rebuild the gap from b19_state/sub14.blend with work/b20a_gap.py (= b19a_gap + a rounded h(z) profile HPROF=round and a wider HMID/HLOW), then the wsmooth passes, the fin/tips cleanup, groin tex, specks, and the idle offset b19_state/idle19_final.json.

- Box replacement (Dec 1, 15:38 CST): bianca_repair/out/ was wiped (as expected for a folder named out). work/ blends survived, including b19_final.blend (md5 4507ac643409fd539fe20e8bddcfcbf9, unchanged). Exports now go to bianca_repair/exports/.
- B19 re-exported from work/b19_final.blend -> exports/char_bianca_nude_repaired_b19.glb. The GLB md5 is still 9014be90fa58b847918ded14b12f9b84 (matches the Nov 24 report). Blend copy in exports/ is 4507ac643409fd539fe20e8bddcfcbf9.

- B20 candidates already on disk (b20_state/g1..g4w) were reviewed after the restore (progress.md had only the plan, no step log):
  - Rest mid-thigh gap: B19 17 mm, g1 27 mm, g2 33 mm, g3/g4 ~55-65 mm, B18 130 mm.
  - g3/g4 are clearly open but the apex jumps from 0.6 mm at z 0.66 to 62 mm at z 0.64 (a flat "doorway" roof / cut edge).
  - Fold/stretch: g2 stays near B19 (idle 252/8.4, walk 228/11.8, run 379/19.2). g4s (round+sidew on the wide gap) is at the B17 ceiling (run fold 444 / stretch 36.7; aim/fire folds 418/429 above B17). g4w stretch is fine (run 18.6) but the idle flap and back tab remain.
  - All candidates still show the hanging back tab (mixed Hips/L/R weights at the cut ends) and a rippled idle-front flap. g4s side weights helped the flap only a little.
- Next: rebuild as g5 from b19_state/sub14.blend with HPROF=round, a longer ZR (0.10) so the top is an arch not a lintel, HMID 0.016 (g2-width, visible gap with fold budget), HLOW 0.012 (open toward the knee), then fin/tips, wall, sidew (plus a Hips-to-own-leg transfer below the roof), groin tex, specks, idle19_final.json.
- B20 step 1 DONE -> work/b20a_gap.blend (md5 30fe2a9c89596c3a9b18b4c4da7257c3). From b19_state/sub14.blend:
  - b20a_gap.py MODE=push HPROF=round HTOP=0.003 HMID=0.016 HLOW=0.012 ZR=0.10 ZT=0.675 ZLO=0.48 HPLANE=0.014 CURV=3 CMAX=0.012 YC=0.003 CAPBUL=0.008 ZWEB=0.58 OWN=0.5 PUSHIT=60 PEL=0.85 PZ=0.07 RIMIT=40 RIMR=3 ROOFSM=1 FINALSM=12 FSLAP=1, then the two b18_wsmooth passes -> b20_state/g5.blend. Cut 36 edges at z 0.576-0.672, manifold. Rest mid-thigh gap ~32 mm (B19 17, B18 130), widening gradually (z 0.66: 5 mm, z 0.64: 27 mm) rather than the g3/g4 0.6-to-62 mm doorway. Raw g5 folds/stretch: idle 265/8.4, walk 251/11.8, run 402/19.2, aim 338/9.8, fire 348/9.7.
  - b19_fin.py TH=0.006 DIL=2 then b19_tips.py MD=0 RING=5 on the cut-end clusters at (-0.001,0.031,0.585) and (-0.001,-0.027,0.590) -> b20_state/g5t.blend. Stretch unchanged; folds slightly better (walk 237, run 400, aim 332, fire 342).
  - One-sided weight pinning (HIPS 0.55-0.85 or STR=1) removed the idle flap but blew run crotch stretch to 45-129 mm. A light other-leg transfer (work/b20_sidew.py STR=0.40 HIPS=0 ZHI=0.62) shrinks the flap while keeping run stretch at 26.7 mm (walk 16.9). Chosen: b20_state/g5t_s40.blend = b20a_gap.blend.
- B20 step 2 DONE -> work/b20b_groin.blend (3605f8a2...), b18c_tex.py GZ=0.045,0.715,0.885,0.03 XC=0 (ring lum 0.427, core 0.423).
- B20 step 3 DONE -> work/b20c_specks.blend (3015af62...), b19_specks.py ITERS=24 RINGS=3 GAPX on: 44 seeds, 529 verts, 0 flipped faces.
- B20 step 4 DONE -> work/b20d_idle.blend = work/b20_final.blend (f44bcbf56f57a57c1628f3ba1e0cc0f9). Idle weapon_r offset from b19_state/idle19_final.json (the 21° roll); corr_clear curves kept. Aim/fire unchanged.
- B20 FINAL (Dec 1, 16:10 CST) -> work/b20_final.blend = exports/char_bianca_nude_repaired_b20.blend (md5 f44bcbf56f57a57c1628f3ba1e0cc0f9); exports/char_bianca_nude_repaired_b20.glb (md5 f7036da1ab011a5fb5d3d9d44edefe5e). Not installed. Tests via work/b20_final_tests.sh (exports/ instead of out/):
  - gv 0 errors / 3 warnings (same as B17-B19). three_load: 5 clips, 203 tracks each, 0 unbound.
  - mesh: 3 closed shells, 0 non-manifold, 67,758 tris (B19 67,658: +100 from a slightly higher cap at ZT 0.675), 1.6504 m, 72.21 l.
  - selfcol STEP 1 (every frame): idle 3.9/86f, walk 2.1/40f, run 4.7/23f, aim 3.0/94f, fire 2.3/9f (identical to B17/B19).
  - fold: idle 261 / walk 226 / run 392 / aim 330 / fire 339 (B17 237/316/448/341/349; B19 240/223/348/329/338). Walk/run/aim/fire at or below B17; idle +24 (non-blocking per the brief).
  - perineum stretch: idle 9.2 / walk 16.9 / run 26.7 / aim 13.8 / fire 13.8 mm (B17 14.5/22.4/37.9/18.6/18.4; B19 8.4/11.7/19.2/9.8/9.7). Run 26.7 is under the 45 mm cap.
  - rifle2: idle palmR 16.7, palmL 8.4, in_forearm 0, in_body 0 (same as B19; idle step-1 86 frames: palmR 16.6-16.7). Other clips unchanged.
  - tests/b20_stock_offsets.json = b19_state/idle19_final.json (idle-only 21° roll kept).
- B20 evidence in evidence/b20/, from work/b20_evidence.sh and work/b20_three.sh:
  - sheet_back_{clay,tex}.jpg and sheet_front_{clay,tex}.jpg: B19/B20 rows, rest/idle/walk/run.
  - sheet_groin_rest.jpg. Raw renders in png/.
  - three_sheet.jpg: three.js game lights, B19/B20 rows, idle/walk/run front and back at the game-distance cams (front dist 1.1, back dist 1.25). three_sheet_full.jpg adds back2 (glute height) and full-body for walk/run. Individual three_{b19,b20}_*.png.
- B20 residuals: a small soft remnant/shelf at the back end of the gap in idle (the hanging flap is mostly gone; a full one-sided weight pin removed it but pushed run stretch over 45 mm, so STR=0.40 was the compromise). The original game back cam still frames a bit high (same as B18/B19); use back2 for a glute-height look. Idle fold 261 vs B17 237.

## B21 (from b20_final), started 16:08 CST
- VM FAILED B20. One blocker: idle front inner thigh and groin (three_b20_idle_front looks almost like B19). Lumpy/cratered left inner thigh, rounded bulge beside the groin (the flap), and dark jagged speckles in the inner-thigh crease. Must read as smooth skin at game distance.
- Frozen (do not touch): the ~32 mm rounded thigh gap, the back ridge fix, the idle back shelf and crease, the groin texture (aside from recolouring the crease speckles, albedo only), the idle rifle roll, run stretch and self-collision.
- Do not redo the gap and do not pin weights. Plan: (a) an idle-only corrective shape key that flattens the lumps and the bulge (morph target, weight 1 on the idle clip, 0 on the others), plus an albedo-only recolour of the crease speckles from neighbouring skin.

- B21 step 1 DONE -> work/b21a_corr.blend (ab351518..., = final geo). Idle-only shape key `corr_idle_front`, same driver pattern as corr_clear_* (weapon_r custom prop, SUM/SINGLE_PROP, fcurves 1 on every idle frame and 0 on walk/run/aim/fire). Inverse-skinned from a posed same-side Laplacian. corr1 (IT=25 ALPHA=1, 34.8 mm / 4645 verts) over-flattened the mons and left a falloff crease; rejected. corr2 (IT=14 ALPHA=0.55 THR=0.002 WID=0.005, 11.34 mm / 371 verts) reduced the flap with the mons and gap intact but left a small groin-side bulge and some inner-thigh dimples. Chosen: corr3 from b20_final (IT=18 ALPHA=0.70 THR=0.0012 WID=0.004 FZ0=0.52 FZ1=0.72 FY=0.03, vulva/roof weakened, inward motion clamped at 2.5 mm): max rest move 14.33 mm, 844 verts, 39 inward-clamped. Driver value 1.0 at idle f40. Rest mid-thigh gap unchanged (~32 mm; z 0.66/0.64/0.60/0.58/0.56 = 4.5/26.8/33.5/32.5/31.6 mm). Weights were not pinned.
- B21 step 2 DONE -> albedo-only crease recolour, work/b21_speck.py, packed as bianca21_basecolor_2k (normal map untouched; groin fill not redone). Rasterized 8168 inner-front/crease tris, dilated 3 px, recoloured 9583 dark outlier texels (lum 0.07 atlas-bleed / lum < 0.36) from neighbouring skin (donor lum median 0.427). All 9583 went lighter; no other charts were smeared. Disk copy: work/tex/bianca21_basecolor_2k.png.
- B21 FINAL (Dec 1, 16:31 CST) -> work/b21_final.blend = exports/char_bianca_nude_repaired_b21.blend (md5 ab351518fef7c17c3ef14aa16e42fb63); exports/char_bianca_nude_repaired_b21.glb (md5 5f6186530fab4c10a1cae81d7e8bba1d). Not installed. Tests via work/b21_final_tests.sh:
  - gv 0 errors / 3 warnings (same as B17-B20). three_load: 5 clips, 203 tracks each, 0 unbound (same pre-existing val16c TypeError after the summary as B20).
  - mesh: 3 closed shells, 0 non-manifold, 67,758 tris, 33,883 verts, 1.6504 m, 72.21 l (identical to B20).
  - selfcol STEP 1 (every frame): idle 3.9/86f, walk 2.1/40f, run 4.7/23f, aim 3.0/94f, fire 2.3/9f (identical to B17/B19/B20).
  - fold: idle 261 / walk 226 / run 392 / aim 330 / fire 339 (identical to B20).
  - perineum stretch: idle 9.0 / walk 16.9 / run 26.7 / aim 13.8 / fire 13.8 mm (B20 idle 9.2; walk/run/aim/fire unchanged). Run 26.7 stays under the 45 mm cap.
  - rifle2: idle palmR 16.7, palmL 8.4, in_forearm 0, in_body 0 (same as B20; idle step-1 86 frames: palmR 16.6-16.7, forearm 0). Other clips unchanged.
  - tests/b21_stock_offsets.json = b19_state/idle19_final.json (idle 21° roll kept).
- GLB morph: 5 targets (corr_clear_{run,aim,walk,fire}, corr_idle_front). Idle clip weights channel is uniquely (0,0,0,0,1); walk/run/aim/fire keep corr_idle_front at 0 and drive their own corr_clear_* as before. Default bind weights are still (0,0,0,1,0) for fire, the same b16_export NLA quirk as B20; clips override it. three.js view.html mixer.clipAction plays the morph; confirmed in evidence/b21/three_b21_idle_front.png vs three_b20_idle_front.png.
- B21 evidence in evidence/b21/, from work/b21_evidence.sh and three.js shots (front34 cam added to work/three_shot/view.html: hips + b2t(0,0,-0.16), dir b2t(0.45,-1.0,0.12), dist 1.15):
  - three_b20_idle_front.png vs three_b21_idle_front.png, three_b20_idle_front34.png vs three_b21_idle_front34.png, contact three_idle_front_b20_b21.jpg, at game distance.
  - sheet_front_{clay,tex}.jpg: B20/B21 rows, rest/idle/walk/run (sheet_front_tex as requested). sheet_back_{clay,tex}.jpg. sheet_idle_front34.jpg. Raw renders in png/.
- B21 residuals: a soft remnant of the groin-side bulge and some low-frequency inner-thigh unevenness remain if you zoom the idle front; at game distance the flap is clearly reduced, the jagged crease speckles are gone, and the surface reads much closer to smooth skin. Walk/run front rippling is unchanged (morph weight 0) and still non-blocking. The frozen gap, back ridge, idle back shelf, groin fill, idle rifle roll, run stretch and self-collision were not edited.

## B22 (from b21_final), started 16:33 CST
- VM FAILED B21. One small new regression: in three_b21_idle_front and idle_front34, 2-3 pale horizontal stripes with hard polygon edges just below the inner-thigh crease, a pale sliver along the crease lip, and remaining dark specks around them. VM zoom: evidence/b21/vm_crease_b20_b21.png.
- Keep corr_idle_front (accepted). Frozen: the gap, stretch, collision, and walk/run behaviour. Do not pin weights, do not redo the gap, do not install.
- Plan: diagnose first with idle-front clay (morph on) vs textured. (a) If texture: redo the recolour with a donor matched to the surrounding mid-tone (not lighter), a soft feathered edge, no flat blocks, and cover the remaining dark specks in the same patch. (b) If faceting in clay: export morph normals for corr_idle_front (glTF morph NORMAL attributes; confirm three.js uses them) or recompute smooth normals. Fix whichever applies, or both.
- B22 diagnosis (clay + textured, Blender and three.js, morph on): the pale horizontal stripes with hard polygon edges appear in clay as well as textured, in both Blender workbench and three.js (evidence draft /tmp/b22/three_diag_zoom.jpg, /tmp/b22/diag_c_crease.png). They are faceting, not a light paint smear. Cause: 931 skin faces are shade-flat (use_smooth=False / sharp_face). 860 of them sit in the inner-thigh/crease box; 638 at z 0.55-0.65 and 274 at 0.65-0.75, x tightly on the gap walls (-0.039..0.006). B19 already had 831; B20/B21 have 931 (the +100 cap tris from the B20 gap likely inherited flat). No custom normals, 0 sharp edges. After B21 flattened the lumps and cleaned the darkest atlas bleed, these flat faces read as pale polygon bands. Morph NORMAL attributes are already in the B21 GLB (sparse, 11081 entries) and three.js enables morphNormals; the hard edges are the flat faces themselves. Dark specks around the bands, and any too-light sliver from the B21 recolour (flat donor lum 0.427 into a darker crease), are a texture residual to fix in the same patch with a mid-tone local donor and a feathered edge.
- B22 step 1 DONE -> work/b22a_smooth.blend. Shaded smooth all 931 flat skin faces (now_flat 0). Verts, shape keys (including corr_idle_front), weights and UVs untouched. Rest mid-thigh gap, stretch and selfcol unchanged.
- B22 step 2 DONE -> work/b22b_tex.blend = work/b22_final.blend, work/b22_speck.py. Redid the crease recolour from bianca18: only true dark outliers (lum < 0.28 on used texels, lum < 0.20 in a 2 px island dilate), local mid-tone donor (window p25-p75, not global 0.427), feathered blend. Packed bianca22_basecolor_2k. Normal map and groin fill untouched.
- B22 FINAL (Dec 1, 16:58 CST) -> work/b22_final.blend = exports/char_bianca_nude_repaired_b22.blend (md5 08ff6b090bd5f4ab54c856830db829fe); exports/char_bianca_nude_repaired_b22.glb (md5 99a1475fe8d45b158ef986b57811d635). Not installed. Tests via work/b22_final_tests.sh:
  - gv 0 errors / 3 warnings (same as B17-B21). three_load: 5 clips, 203 tracks each, 0 unbound.
  - mesh: 3 closed shells, 0 non-manifold, 67,758 tris, 33,883 verts, 1.6504 m, 72.21 l (identical to B21).
  - selfcol STEP 1 (every frame): idle 3.9/86f, walk 2.1/40f, run 4.7/23f, aim 3.0/94f, fire 2.3/9f (identical to B17-B21).
  - fold: idle 261 / walk 226 / run 392 / aim 330 / fire 339 (identical to B21).
  - perineum stretch: idle 9.0 / walk 16.9 / run 26.7 / aim 13.8 / fire 13.8 mm (identical to B21). Run 26.7 held.
  - rifle2: idle palmR 16.7, palmL 8.4, in_forearm 0, in_body 0; idle step-1 86 frames palmR 16.6-16.7, forearm 0. All clips match B21.
  - tests/b22_stock_offsets.json = b19_state/idle19_final.json.
- corr_idle_front kept (weight 1 on idle, 0 on walk/run/aim/fire). GLB still has 5 morph targets with POSITION+NORMAL. three.js clay=1 and textured shots confirm the pale polygon bands are gone at game distance and zoomed.
- B22 evidence in evidence/b22/:
  - three.js game-distance: three_b21_idle_front.png vs three_b22_idle_front.png, three_b21_idle_front34.png vs three_b22_idle_front34.png, plus clay counterparts three_{b21,b22}_{tex,clay}_{front,front34}.png. Contacts: three_idle_game_b21_b22.jpg, three_idle_zoom_b21_b22.jpg.
  - Blender sheets: sheet_idle_game.jpg and sheet_idle_zoom.jpg (B21/B22 rows, front and 3/4, clay and tex, plus crease/lip zooms). Raws in png/.
- B22 residuals: none of the pale polygon stripes or the pale crease-lip sliver remain at game distance or in the zoomed three.js/Blender crops. A little natural pore/texture variation and the gap shadow are still there, as they should be. Frozen gap, stretch, collision, walk/run behaviour, and the accepted idle morph were not edited (only face-smooth flags and the crease albedo).

## B22 INSTALL (Dec 1, 18:07 CST) — approved by Gabriel ("Yes, install Bianca B22"); VM had already PASSed B22.
- There was no prior live Bianca nude in `source/Creamy_Chronicles_private/adult/` (only Valerie r22 `char_valerie_nude.glb` md5 `bf53329f459ee264a95a33210284f8c8`, left untouched, plus her `.bak_r9_2026-11-24`). The game loader also had no Bianca route: `start.py` ADULT_FILES and `app.js` NUDE_URL only named `/adult/char_valerie_nude.glb`. The path the Valerie r22 recipe implies, and that the gate now serves, is `Creamy_Chronicles_private/adult/char_bianca_nude.glb` via GET `/adult/char_bianca_nude.glb` (same token as Valerie, after `/adult/unlock` with confirm18).
- Installed (private, outside the web root): `source/Creamy_Chronicles_private/adult/char_bianca_nude.glb` = `bianca_repair/exports/char_bianca_nude_repaired_b22.glb`, md5 `99a1475fe8d45b158ef986b57811d635` (18,252,084 B), verified after copy. No previous Bianca file to back up. Loader backups before the hook: `Creamy_Chronicles_private/backup/{start.py,app.js,index.html}.bak_pre_b22_install`.
- Loader hook (so the file can actually be played): ADULT_FILES gained `/adult/char_bianca_nude.glb`; camp UI gained a gated "Bianca (nude)" button (hidden until 18+ is on, same as Valerie's Nude); `app.js` loads that URL with `X-Adult-Token`, leaves `prop_bianca_rifle` on `weapon_r`, and does not use Valerie's `state_*` mesh convention. Public `assets/char/` still only has `char_valerie_all.glb`. Nothing was placed in a publicly served folder. No publish, push, or message; API keys not touched.
- Gate on start.py PORT=8080, CC_ADULT=1:
  - GET `/assets/char/char_bianca_nude.glb`, `/assets/char/char_valerie_nude.glb`, `/char_bianca_nude.glb` → 404
  - GET `/adult/char_bianca_nude.glb` and `/adult/char_valerie_nude.glb` without token → 403
  - POST `/adult/unlock` without confirm18 → 403; with confirm18 → 200 + token
  - GET `/adult/char_bianca_nude.glb` with `X-Adult-Token` → 200, md5 `99a1475fe8d45b158ef986b57811d635`
  - Valerie gated file still 200 / `bf53329f…`. Bad token → 403.
- In-game Playwright playtest (camp camera 1.6, 1.45, 3.0): Bianca loads from the gated route, 18+ ON, clips aim/fire/idle/run/walk, rifle `prop_bianca_rifle` present, 0 console/page errors. Shots: `bianca_repair/evidence/b22_install/bianca_idle.png`, `bianca_aim.png`, log `install_playtest.json` (all checks PASS).

## B23 (from b22_final), started 18:09 CST
- VM reviewed the B22 in-game install shots. Install itself is fine; they want a polish pass. Do NOT replace the live `Creamy_Chronicles_private/adult/char_bianca_nude.glb` (waits on VM pass + Gabriel's OK). Load B23 only through a temporary/test route.
- Blocking:
  1. Left inner thigh just below the groin: a dark smudged blotch at camp-light scale, reads as dirt or a hole. Lift the crease notch walls and those texels toward the surrounding skin mid-tone with a local-donor feathered recolour. Albedo or vertex colour only; leave geometry and `corr_idle_front` alone.
  2. Right shoulder / armpit in aim: a pale grey-lavender triangle behind the right breast. Inspect an aim close-up in clay and textured. If stretching: a corrective weight fix or an aim-only corrective morph. If a texture gap or back face: fill from neighbouring skin.
- Optional, non-blocking: dark jagged fringe on the hair edge at the back of the head, clean if cheap.
- Full tests, export `exports/char_bianca_nude_repaired_b23.glb`, proofs in `evidence/b23/` (camp-light in-game idle/aim before/after + zoom crops of the inner thigh and right armpit). One Blender at a time (Maya is often using it).

- Diagnosis (Blender occupied by Maya at start; ran when free). Start file `work/b22_final.blend` md5 `08ff6b090bd5f4ab54c856830db829fe`. Live install left untouched (`adult/char_bianca_nude.glb` still `99a1475fe8d45b158ef986b57811d635`).
- Item 1 (left inner thigh blotch): pack-extracted B22 albedo + UV raster. Remaining mid-dark texels sit on her anatomical left inner thigh / crease (a 157–281 px soft disc around atlas 863,1802, lum 0.353–0.381). The deep “hole” also visible in clay is a geometric crease notch (already mid-tone 0.427 on her right inner thigh); brief forbids changing geometry or `corr_idle_front`, so only albedo is lifted. A separate messy dark island in the atlas maps to the lower abdomen (height ~0.83 m) and was left alone.
- Item 2 (aim right armpit): clay and textured both show a stretched sail / spike behind the right breast and a collapsed pit. Stretch edges up to 5.1× (8 mm rest → 40.7 mm posed), face area up to 7.4×. Armpit albedo is mid-tone skin (lum p10–max 0.427, min 0.319) — not a texture gap. Fix: aim-only morph, not a texture fill.
- Item 3 (hair fringe): visible at the back of the hair cap (faceted edge, some skin-colored leaks). Hair UVs are messy to isolate cheaply; left as optional / non-blocking, not attempted in this pass.
- Step 1 albedo (`work/b23_tex.py` → `work/b23a_tex.blend`, packed `bianca23_basecolor_2k`, also `work/tex/bianca23_basecolor_2k.png`): local-donor feathered lift of the left-inner-thigh disc toward neighbouring mid-tone (p25–p75 of lum≥0.415). 281 texels changed; lum of the disc 0.353–0.381 → 0.417–0.423. Geometry and `corr_idle_front` untouched.

- Step 2 aim morph (`work/b23_aimcorr.py` → `work/b23b_aim.blend` = `work/b23_final.blend`): new shape key `corr_aim_armpit`, driver on `weapon_r["corr_aim_armpit"]` = 1 on aim only, 0 on idle/walk/run/fire. `corr_idle_front` untouched (1 on idle, 0 on aim). 227 pit/sail verts, interior-pull toward the right chest (posed cap 20 mm, rest max 28.7 mm). Diagnosis: clay+textured both show a stretched sail (edges up to 5.1×, face area up to 7.4×); armpit albedo is mid-tone skin (not a texture gap). Earlier broader Laplacian/unskin-arm retunes either barely moved the sail or melted breast volume; this tighter pull was kept. Residual: the pale grey-lavender triangle and the downward spike are still visible in camp-light aim proofs. Aim self-collision did improve (max 3.0→2.6 mm, bad frames 90/94→40/94).
- Item 3 hair fringe: visible (faceted cap edge, some skin-colored leaks) but hair UVs are messy to isolate; left alone (optional, non-blocking).
- Export: `exports/char_bianca_nude_repaired_b23.glb` md5 `a8f114214152a9b35ade4670e1ccb88f` (18,387,092 B). Matching blend `exports/char_bianca_nude_repaired_b23.blend` = `work/b23_final.blend` md5 `103e2241dc9354a730b3ecc7ec26eaa3`.
- Tests (`tests/b23_*`):
  - gv: 0 errors / 3 warnings (same as B22)
  - three.js load: 5 clips (aim 3.13 / fire 0.30 / idle 2.87 / run 0.77 / walk 1.33), 203 tracks, 0 unbound; same pre-existing val16c TypeError after the summary
  - mesh: 67,758 tris, 33,883 verts, 1.6504 m, 72.21 L, 3 closed shells, 0 non-manifold (unchanged)
  - selfcol STEP 1: idle 3.9 / walk 2.1 / run 4.7 / aim 2.6 / fire 2.3 (idle/walk/run/fire frozen; aim improved from 3.0)
  - perineum stretch: idle 9.0 / walk 16.9 / run 26.7 / aim 13.8 / fire 13.8 (frozen; run under 45 mm)
  - fold: idle 261 / walk 226 / run 392 / aim 346 / fire 339 (idle/walk/run/fire frozen; aim 330→346)
  - rifle: idle palmR 16.7 mm, forearm 0; all clips match B22
- Live install NOT replaced: `Creamy_Chronicles_private/adult/char_bianca_nude.glb` still md5 `99a1475fe8d45b158ef986b57811d635`. Valerie untouched.
- Temporary test route only: `adult/char_bianca_nude_b23.glb` (md5 `a8f11421…`) added to start.py ADULT_FILES; `app.js` loads it only with `index.html?bianca=b23` (default Bianca button still serves live B22). app.js cache bump `?v=37`. Gate: public paths 404, /adult/* without token 403, live+token 200 / `99a1475f…`, b23+token 200 / `a8f11421…`, Valerie still 200 / `bf53329f…`.
- In-game Playwright playtest of the test route, camp camera (1.6, 1.45, 3.0): all checks PASS, 0 console/page errors. Evidence in `evidence/b23/`: `before_idle.png`/`before_aim.png` (B22 install), `after_idle.png`/`after_aim.png` (also `bianca_idle.png`/`bianca_aim.png`), `sheet_idle_before_after.jpg`, `sheet_aim_before_after.jpg`, `zoom_inner_thigh.jpg`, `zoom_inner_thigh_tight.jpg`, `zoom_right_armpit.jpg`, `zoom_right_armpit_tight.jpg`, `install_playtest.json`.
- Residuals (honest): the camp-scale inner-thigh “hole” is largely a geometric crease notch (visible in clay; those walls were already mid-tone 0.427). Albedo-only lifted the leftover mid-dark disc on her anatomical left inner thigh (281 texels, lum 0.353–0.381 → 0.417–0.423) but cannot close the geometric cavity. The aim pale triangle is reduced only slightly; it remains visible in the after aim crops. Hair fringe not cleaned.
- Frozen items held (gap, back ridge, idle shelf, run stretch/selfcol except the aim selfcol improvement above, idle rifle roll). No install to live. No publish/push/message. API keys not touched.

## B24 (from b23_final), started 18:37 CST
- B23 is not ready for VM: own zooms still show both issues. Do not replace live `char_bianca_nude.glb` (md5 `99a1475fe8d45b158ef986b57811d635`). Test route only (`?bianca=b24`).
- Start `work/b23_final.blend` md5 `103e2241dc9354a730b3ecc7ec26eaa3`.
- Item 1: inner-thigh pit in `evidence/b23/zoom_inner_thigh.jpg` is a literal geometric hole with a dark interior (visible in clay). Bounded geometry fix only: fill/close the cavity or push notch walls out and smooth flush. Keep vertex count stable if possible. Leave crotch/thigh separation, the ~32 mm gap, and `corr_idle_front` intact (update morph deltas on touched verts consistently if needed). Gabriel will tell VM this is geometric.
- Item 2: flat lavender-grey triangles above the right breast toward the shoulder, and similar patches on the left top edge; also a hard seam across the right breast. They show in rest/aim and may be a texture gap (UVs in padding, wrong material, backfaces, zero-alpha) rather than stretch. Diagnose by sampling those faces' UVs, material, and normals, then re-UV into skin or paint skin into those texels; flip inverted normals.
- Full tests vs B23. Evidence in `evidence/b24/` (camp-light before/after idle+aim, tight thigh and armpit zooms). One Blender at a time.


## B24 completed 18:59 CST Dec 1, 2026 (from work/b23_final.blend)

Source: `work/b23_final.blend` md5 `103e2241dc9354a730b3ecc7ec26eaa3`. Live B22 was not replaced (still `99a1475fe8d45b158ef986b57811d635`).

### 1. Inner thigh pit (geometry)
The camp zoom hole is a see-through cave under the groin overhang on the closer (anatomical right) inner thigh in idle, not a Laplacian "pitness" dent and not an albedo issue. Basis / rest gap / vertex count left alone (rest gap still 5.8/26.5/33.9/32.3/31.5 mm). Closed in posed idle by an additive inverse-skinned delta on `corr_idle_front` only: crease-camera rays through the black slit, lips eased together, back wall pushed toward the lip plane, slit/gap-roof chain 33465–33481 frozen, same-side / inward-x clamp so the 32 mm thigh gap cannot shut. Pass 1 (up to 12 mm posed, 278 verts) cut crease-render lum<40 in the slit bbox from 305 to 81 and removed the literal black hole in the game zoom. A second tighter pass pinched the junction and was discarded; kept `work/b24a_pit.blend` (md5 `5dbe443a975f8d5f3e3c8e64a0408480`). Residual in tight Blender crease: a thin leftover slit and a small pale pinch, not obvious at camp game scale. Crotch/thigh separation remains as a shallow crease.

### 2. Lavender armpit/shoulder patches
Diagnosis: all candidate tris are BiancaSkin (mat 0); winding 0 flipped / 67,758; 0 sharp edges; alpha all 1.0; opaque; normal-map length ~1. 1029 body chest/shoulder/breast loops sampled dark hair/padding (lum 0.07) — real UV errors. Re-UVed into neighbouring skin (lum ≥ 0.41); 29 leftover loops on 5 verts sit on the left-shoulder tattoo edge and were left alone. Painted 100 darker smudge texels in a skin island (UV ~0.337,0.865, lum 0.319) up to mid-tone skin; packed as `work/tex/bianca24_basecolor_2k.png`. Right-breast UV-seams with gap>0.02 on short edges: 0. The prominent aim lavender triangles already sampled mid-tone 0.427 skin — they are not an atlas hole. No inverted normals to flip.

In-game: idle pale triangles on the upper breast are visibly reduced/gone. Aim lavender-grey triangles above the right breast toward the shoulder (and the left top edge) remain, essentially unchanged — lighting on thin/stretched or glancing doubleSided faces against the purple night sky. The hard seam line on the right breast is still visible; it is not a large UV-island gap.

### Export and tests
- `exports/char_bianca_nude_repaired_b24.glb` md5 `a0cec4a23e3febbd0ba697c8e153db0d` (18,376,076 B)
- `exports/char_bianca_nude_repaired_b24.blend` = `work/b24_final.blend` = `work/b24b_uv.blend` md5 `31d8b79574a381dffa7fb94b63d14f73`
- Mesh: 67,758 tris, 33,883 verts, 1.6504 m, 72.21 L, 3 closed shells, 0 non-manifold — matches B23
- Rest mid-thigh gap: 5.8/26.5/33.9/32.3/31.5 mm — frozen
- Selfcol STEP 1: idle 3.9 / walk 2.1 / run 4.7 / aim 2.6 / fire 2.3, bad frames identical to B23 (86/86, 8/40, 2/23, 40/94, 6/9)
- Perineum: idle 9.0 / walk 16.9 / run 26.7 / aim 13.8 / fire 13.8 (run under 45 mm) — matches B23. Idle perineum ratio 4.06 (was 5.57)
- Fold: idle 267 (B23 261, +6 from the pit morph); walk 226 / run 392 / aim 346 / fire 339 unchanged
- Rifle: idle palmR 16.6–16.7 mm, forearm 0; all clips match B23
- gv: 0 errors / 3 warnings; three_load: 5 clips, 203 tracks, 0 unbound, same pre-existing val16c TypeError after the summary

### Test route (not live)
`?bianca=b24` → `adult/char_bianca_nude_b24.glb` (same md5 as export). Default Bianca button still live B22. `app.js?v=38`. Gate: public 404, no token 403, live+token 200/`99a1475f…`, b23+token 200/`a8f11421…`, b24+token 200/`a0cec4a2…`, Valerie 200/`bf53329f…`. Playtest all PASS, 0 console/page errors.

### Evidence
`evidence/b24/`: before_idle/aim (B23 afters), after_idle/aim, sheets, zoom_inner_thigh(+tight), zoom_right_armpit(+tight), plus zoom_right_armpit_aim.jpg. Blender crease proofs in `/tmp/b24/verify/` and `/tmp/b24/diag/`.

### Honest judgement
The inner-thigh pit is visibly fixed at game scale (the black hole is closed; a shallow crease remains). The lavender patches are only a partial fix: better in idle, still obvious in aim, and the breast seam remains. I would not send this to Visual Mastery as a complete close of both brief items; the pit is ready to show, the aim triangles need a different approach (bounded geo/normal or a non-texture lighting/backface fix) if VM still flags them.

## B25 (from b24_final), started 19:01 CST Dec 1, 2026
Aim lavender triangles / see-through breast edges. Hypothesis: 3 closed shells, breasts or breast/upper-chest a separate shell pulled apart in aim. Verify shells (counts, bboxes, color render) and overlap at breast/chest/armpit before any weight or weld work. Keep pit, gap, crotch, frozen metrics. Test route ?bianca=b25 only; do not replace live B22.

### B25 diagnosis (19:01–19:11 CST) — shell hypothesis REJECTED

Source: `work/b24_final.blend` md5 `31d8b79574a381dffa7fb94b63d14f73`. Live B22 left untouched (`99a1475fe8d45b158ef986b57811d635`). Interrupted mid-fix around 19:51 CST; resume 19:52 CST. No stale Bianca Blender; Maya not holding the binary at resume.

The 3 closed shells are not a breast/torso overlap:

| shell | verts | faces | material | bbox / notes |
|-------|------:|------:|----------|----------------|
| 0 khaki | 32,919 | 65,838 | BiancaSkin | full body |
| 1 red | 482 | 960 | BiancaEye | right eyeball, ~25 mm, z 1.494–1.519, centroid [-0.004, -0.075, 1.507] |
| 2 blue | 482 | 960 | BiancaEye | left eyeball, ~25 mm, z 1.496–1.521, centroid [0.073, -0.044, 1.509] |

CHEST_BOX 1,346 verts are 100% on shell 0. 0 non-local close pairs ≤8 mm in the chest; no cross-shell interpenetration at breast/chest/armpit. Colour renders: `evidence/b25/rest_shell_*.png`, `aim_shell_*.png`, legend `evidence/b25/SHELL_LEGEND.txt`. Eyes are the red/blue spots in `rest_shell_head.png`. There is no inner breast shell to weld, delete, or tuck.

DoubleSided: workbench DS vs SS pixel-diff ~0.10% (mean abs 0.024) on rest/idle/aim/fire. Aim chestR rays 7919 front / 7 back / 2074 miss; the 5 unique backfaces are tiny finger slivers, not the lavender triangles. Single-sided does not hide the triangles and would not be justified (could open holes elsewhere). BiancaSkin left doubleSided.

Actual cause: a posed tear in the single body shell at the upper/outer breast edge (worst on her left, +X). Arm-vs-spine weight fights stretch connecting faces (aim max ~13×, e.g. face 49810 verts 28335/28112/28336; long edge 27388–27781 rest 3.4 mm → posed 44.8 mm, ratio 13.34). The "seam" is the flap outline. In game the purple sky shows through as lavender triangles. Fire has the same hole. Smoking-gun Blender views: `/tmp/b25/stretch/aim_tex_game34.png`, `fire_tex_game34.png`, `aim_stretch_game34.png`. The user's instinct that differing weights pull the area apart is right; the "separate shell" part is not.

### B25 fix attempts (all started from b24_final; none shipped)

Do not start a later pass from these blends.

- `work/b25a_aim.blend` (`b25_aimclose.py`): posed morph into `corr_aim_armpit` on aim+fire. Hole-px metric counted the legitimate raised-arm silhouette (~333 px, 333→335). Visual hole unchanged; stretch slightly worse 13.03→13.75. Discarded.
- `work/b25a_wts.blend` (`b25_weights.py`): blended 171 sail verts toward high-torso donors (mean L1 0.057, max 0.374). First writeback had crashed on `VertexGroup.add(numpy.int64)` and was rerun with `int(i)`. Aim area max 17.85→29.76; the hole visibly widened (lagging breast-edge verts were given *more* torso weight and lagged further). Discarded. md5 `bba0bb4fd561099449c74df4a914330b`.
- `work/b25b_wts.blend` (`b25_weights2.py`): reversed the blend — 58 front-chest long-edge lips, lagging verts inherit leading (arm) weights. Aim area max 13.03→8.22, edge max 13.34→5.02. Visual hole still clearly open in game34 and campR. Idle looked intact but was not shipped alone because the tear remained.
- `work/b25c_lip.blend` (`b25_lipmorph.py`): additive inverse-skin lip close, driver on aim+fire, weights untouched. Pre-skin edge max 13.34→9.7; after apply still 9.85. Zoom showed remaining upper hole plus a lower-outer slit. Too weak; discarded as a ship candidate.
- `work/b25d_lip.blend` (`b25_lipmorph2.py`): more aggressive close + camera zipper. Edge max fell to 3.87 and >4× went to 0, but the "breast-hull hole" counter was noisy (L 67→62, R 121 unchanged) and posed moves hit 86 mm (capped 35 mm rest). Zooms showed jagged new cracks and a long side slit. Too violent; discarded.
- `work/b25e_zoom.blend` (`b25_zoomclose.py`): tried to close only interior alpha-0 blobs in a transparent render. Metric was wrong: "interior" px on zoomL was 10,926 — those magenta blobs are the legitimate gaps between the rifle and the arm/body, not the breast tear. The real tear often connects to the raised-arm silhouette, so a border flood-fill treats it as exterior. After apply, zoomL interior px rose 10926→12920. Discarded. This was the last step before the stall.

Resume plan: one more bounded posed spring close from `work/b24_final.blend` only, targeting short-rest front-chest sail edges (not the rifle/armpit silhouette), cap ~15 mm, bake from aim, drive aim+fire on existing `corr_aim_armpit`, leave bind weights / Basis / `corr_idle_front` / vert count alone. Ship only if the game34/zoom hole is visibly closed without new cracks. Then full tests vs B24, `?bianca=b25` only, evidence camp shots + zooms (shell set already in `evidence/b25/`).


### B25 spring close (19:53 CST) — insufficient, not shipped
`work/b25f_spring.blend` from b24_final (`b25_spring.py`). 44 short-rest sail-edge springs, 15 mm posed cap, 20 damped iters, bake from aim only, additive into `corr_aim_armpit`, aim+fire driven, weights untouched. Aim sail-edge max 13.34→4.68 (pre-skin and after-apply match; inverse-skin is faithful). 173 verts, rest cap 20 mm on 5 verts. Idle driver 0 (baseline edge max 8.36 unchanged). Visual: the upper/outer left breast tear and the lower-outer slit are still clearly open in `/tmp/b25/spring/aim_tex_zoomL.png` and fire zoom; campR still shows a dark slit on the far (left) breast. 15 mm is not enough to close a 3.4→44.8 mm edge. Not shipped.

Next: combine the milder weights2 lag→lead transfer (which cut edge max 13.34→5.02 without opening new cracks) with a 15–18 mm spring close of whatever sail remains, still from b24_final. Ship only if the hole is visibly closed and idle/walk/run do not melt.


### B25 combo (19:55 CST) — tear still open, not shipped
`work/b25g_combo.blend` from b24_final (`b25_combo.py`). Lag→lead weights on 48 verts (mean L1 0.083, max 0.222) cut aim sail-edge max 13.34→5.46, then an 18 mm spring close on the remaining 25 springs. After apply, aim max was 7.05 (the spring slightly worsened a leftover edge). Idle driver 0; idle sail-edge max 3.64 (weights only). Walk/run not obviously torn in game34, but aim/fire zooms still show a clear upper-outer flap and a lower-outer slit (`/tmp/b25/combo/aim_tex_zoomL.png`, `fire_tex_zoomL.png`). Not shipped.

### B25 completed 19:56 CST Dec 1, 2026 — diagnosis only, no shipped fix

Source `work/b24_final.blend` md5 `31d8b79574a381dffa7fb94b63d14f73` left intact. Live B22 left intact (`/workspace/project2/source/Creamy_Chronicles_private/adult/char_bianca_nude.glb` md5 `99a1475fe8d45b158ef986b57811d635`). No `exports/char_bianca_nude_repaired_b25.glb`, no `adult/char_bianca_nude_b25.glb`, no `?bianca=b25` route, `app.js` still v=38. Full B24 test suite was not re-run on a new mesh because there is no new mesh; frozen metrics on b24_final were never rewritten.

Evidence `evidence/b25/`: shell-colour set + SHELL_LEGEND.txt; DIAGNOSIS.txt; before_idle/before_aim (B24 afters); zoom_right_armpit_aim.jpg; Blender smoking-gun aim/fire game34 + stretch + zoomL; DS vs SS camp pair and diff. No after-fix camp shots.

### Honest judgement
The shell hypothesis is false: the three closed shells are the body and two eyeballs. There is no overlapping breast shell to re-weight, weld, or tuck. DoubleSided is not what is lighting the lavender triangles, and the material was not made single-sided. The triangles are a real see-through tear in the single body shell, opened in aim/fire by arm-vs-spine weight fights (faces up to ~13x, a 3.4 mm edge pulled to 45 mm). That part of the brief is confirmed in spirit.

I could not close that tear in this pass without either leaving it visible or introducing new cracks. Modest weight transfer and 15–18 mm morphs are not enough to zip a 45 mm sail; larger or less-targeted moves artifacted. I would not send a B25 mesh to Visual Mastery. A later pass should probably retarget only the two lips of the visible flap (a handful of verts around edges such as 27388–27781 and the lower-outer slit) with a larger along-edge close, judged in the zoom camera, and keep bind-weight changes off idle/walk/run unless a very tight group is proven safe. The pit, gap, crotch, and frozen b24 metrics remain as in B24.


## B26 (from b24_final), started 19:57 CST Dec 1, 2026
Source `work/b24_final.blend` md5 `31d8b79574a381dffa7fb94b63d14f73`. Live B22 not to be replaced (`99a1475fe8d45b158ef986b57811d635`). Test route `?bianca=b26` only.

1. Check whether the aim tear is a real hole in the exported GLB (glTF split verts at UV/normal/seam boundaries with differing skin weights) or a folded/stretched sail on the welded Blender shell. Compare exported vertex positions in aim around edge 27388–27781 the way three.js skins it. If the hole exists only in the GLB, fix exporter or make split duplicates carry identical weights.
2. If it is a sail, bake Corrective Smooth (rest-source Original Coordinates, Length Weighted, tight feathered vertex group on upper/outer breast + armpit + chest) at aim and fire, inverse-skin into `corr_aim_breast` / `corr_fire_breast` (or one shared key), driven at 1 only on aim/fire, 0 on idle/walk/run. Leave bind weights alone.
3. Full tests vs B24, export B26, evidence in `evidence/b26/`. One Blender at a time, shared with Maya.

Maya is holding blender (`m14_f3w_recon.py`) at start; step 1 can inspect the existing B24 GLB without Blender.


### B26 step 1 (19:58 CST) — GLB split-weight hole REJECTED; it is a stretched sail

Inspected `exports/char_bianca_nude_repaired_b24.glb` with three.js (same loader path as the game), script `work/b26_glbhole.mjs`, log `/tmp/b26/glbhole.json`. No Blender used (Maya held `m14_f3w_recon.py`).

- Body mesh `char_bianca_nude_1`: 40,945 gl verts (Blender 33,883) / 65,838 tris, 6 morphs including `corr_aim_armpit`. 6,661 rest-position clusters have 2–6 UV/seam copies. Weight-agree 6,659 / disagree **2**, and **0** of those disagreements are in the front-chest tear band.
- Edge 27388–27781: v27388 has 2 gl copies, v27781 has 3; all copies of each vert carry **identical** weights (LeftArm 0.7175 vs 0.8911). 2 triangles still span the two clusters (the edge is not deleted by the export split). Split copies do not separate under three.js skinning (`split_sep` 0.0 mm at every aim/fire time).
- Bind/rest edge length 3.36 mm. At aim t=1.133 s (frame 34 at 30 fps, `corr_aim_armpit`=1) the skinned edge is **44.78 mm** — matches the Blender posed 44.8 mm. Fire is ~45–46 mm (`corr_aim_armpit` is 0 on fire in B24).

So the in-game hole is the same folded/stretched sail as in Blender, not a glTF split-weight tear. No exporter or duplicate-weight fix. Next: Corrective Smooth bake once Maya releases Blender, starting from `b24_final.blend`, bind weights left alone.


### B26 step 2a (20:04 CST) — first Corrective Smooth bake, insufficient
`work/b26_csmooth.py` from b24_final → `work/b26a_cs.blend`. Vertex group `b26_cs_breast`: 236 core / 313 feathered (22 mm) verts. CS after Armature, ORCO, Length Weighted, factor 1, pin_boundary on. Sweep 5–60 iters: smoking-gun edge 13.34 / 44.8 mm only fell to 11.06 / 37.1 mm at 60 iters (p90 2.56→1.64, >4x 7→3). Breast-front landmarks unmoved (they were outside the mask). Live CS-60 already reduced the hanging upper flap in `/tmp/b26/cs/sweep_aim_it60_zoomL.png`, but the see-through upper triangle and the lower-outer slit remain. Bake inverse-skinned two keys (`corr_aim_breast`, `corr_fire_breast`; aim vs fire rest-delta max 23 mm so not shared) and capped 115 verts at 30 mm rest, which slightly undid the live CS (after aim edge 12.51 / 42.0 mm). Not shippable. Next: same mask region, `use_only_smooth=True`, pin_boundary off, higher rest cap, slightly wider falloff — still no bind-weight changes, still from b24_final.


### B26 step 2b/2c (20:05–20:07 CST) — CS retunes, still not shippable
- v2 (`b26_csmooth2.py` → `work/b26b_cs.blend`): `use_only_smooth=True`, pin off, 30 mm falloff, 120 iters. Live CS made the gun edge slightly worse (13.34→13.66). Discarded.
- v3 (`b26_csmooth3.py` → `work/b26c_cs.blend`): corrective (only_smooth False), pin off, 30 mm falloff, 80 iters, 80 mm rest cap (only 3–4 verts clipped). Bake matches live CS: aim gun 11.60 / 38.9 mm, p90 2.41→1.66, >4x 7→3. Visual (`/tmp/b26/cs3/after_aim_zoomL.png`): hanging flap and lower-outer slit largely gone; a see-through upper notch under the arm remains and is still obvious in game34. Fire similar. Idle keys 0. Best CS bake, still not shippable. Bind weights untouched. Do not start a later pass from these blends unless someone wants the partial flap/slit reduction as a base.

### B26 completed 20:07 CST Dec 1, 2026 — diagnosis + CS attempt, no shipped mesh

Source `work/b24_final.blend` md5 `31d8b79574a381dffa7fb94b63d14f73` left intact. Live B22 left intact (`99a1475fe8d45b158ef986b57811d635`). No `exports/char_bianca_nude_repaired_b26.glb`, no `adult/char_bianca_nude_b26.glb`, no `?bianca=b26` route, `app.js` still v=38. Full test suite not re-run: there is no new shipped mesh; frozen B24 metrics were never rewritten.

Evidence `evidence/b26/`: DIAGNOSIS.txt, glbhole.json/log, camp-light before_idle/aim (B24 afters), zoom_right_armpit_aim.jpg, Blender before zooms (`diag_before_*`), best CS bake zooms (`cs3_*`). No after-fix camp-light playtest shots.

### Honest judgement
The hole is a folded/stretched sail in both Blender and the exported GLB, not a glTF split-weight tear. Split copies around 27388–27781 carry identical weights and do not separate under three.js skinning; the skinned aim edge is 44.78 mm, same as Blender. Corrective Smooth (ORCO, Length Weighted, tight feathered group, inverse-skinned into aim/fire-only keys, bind weights left alone) was tried in three settings. It reliably cuts moderate stretch (p90 ~2.4→1.7) and mostly removes the hanging flap and the lower-outer slit, but it plateaus at ~11x / 39 mm on the smoking-gun edge and leaves a see-through notch at the upper/outer left breast that is still obvious at game scale. I would not send a B26 mesh to Visual Mastery. A later pass should close that remaining upper lip directly (a handful of verts in the zoom-camera notch), on top of or instead of CS, still without touching bind weights on idle/walk/run. The B24 pit, gap, crotch, and frozen metrics remain as in B24.


## B27 (from b24_final), started 20:08 CST Dec 1, 2026
Source `work/b24_final.blend` md5 `31d8b79574a381dffa7fb94b63d14f73`. Live B22 not to be replaced (`99a1475fe8d45b158ef986b57811d635`). Test route `?bianca=b27` only.

Plan: region mask (upper/outer breast + armpit + chest-side, both sides, 15–25 mm healthy ring, disc topology) → constrained ARAP (libigl in `maya_repair/work/m14/f3t_venv`) at aim f34 and fire, boundary fixed at skinned positions, rest mesh as reference, target max edge ratio ≲2.5× and no self-intersections → inverse-skin into `corr_aim_breast` / `corr_fire_breast`, drive 1 only on aim/fire, bind weights untouched → three.js edge check on all aim/fire frames, zoom + in-game camp shots, full tests vs B24, export to the test route only.

Blender is free at start; Maya may reclaim it. Dump rest/posed meshes first, then ARAP without Blender.


### B27 step 0 (20:10 CST) — mesh dump
`work/b27_dump.py` from `b24_final.blend` → `/tmp/b27/dump.npz`. 33,883 verts, 67,758 faces, 30 fps. aim 1–94 (hold f34; `corr_aim_armpit`=1 on sampled frames), fire 1–9 (`corr_clear_fire`=1, no armpit corr). Rest edge 27388–27781 = 3.36 mm.


### B27 step 1 (20:xx CST) — region mask
Geodesic 15–25 mm from a tight sail seed is only 1 long edge on this mesh (many rest edges 15–30 mm), so the 13× edge stayed on the boundary and ARAP could not move it. Face-ring dilation from a local sail seed (r≥2.3 edges within 40 mm of the gun, 15 verts L / 6 R) plus 6 rings gives a single **disc** on each side: L V=380 F=659 euler=1 cc=1 one 99-vert loop; R V=309 F=538 euler=1 one 78-vert loop. A 7th ring wraps onto the arm and becomes an annulus; peeling the arm loop drops the sail verts. Unused verts are compacted (that was why the first `arap_precomputation` failed). Masks are anatomical (aim-derived) and reused for fire.

### B27 step 2 (20:xx CST) — constrained ARAP
libigl `ARAP_ENERGY_TYPE_SPOKES_AND_RIMS`, rest = reference, boundary pinned at skinned positions, init = skinned. No patch self-intersections on any candidate.
- **A** (all interior free): aim gun 13.34→**2.61×** (44.8→8.8 mm), L maxr 2.61 (only the gun still >2.5), R maxr 2.27. Moves up to 103/86 mm, 54/36 faces flip vs skinned (no tri-tri hits). Fire f5 (worst, 13.72×) → 2.69×; all 9 fire frames 2.61–2.69. Just above the 2.5× ask.
- **B** (3 free rings, outer rings pinned as soft handles): aim gun **3.20×**, maxr 3.51 on a pinned edge; fewer flips (16/7) and a smaller mean move (9.1/7.4 mm) but still ~99 mm peak on L. Fire ~3.2–3.3×.
Fire posed-delta vs the f5 pick is 16–20 mm on frames 1,2,6–9 (frames 3–4 match f5 within 2 mm). One key from f5 will be verified on every fire frame after inverse-skin. Candidates baked next; visual judgement decides which (if either) ships. Bind weights untouched.


### B27 step 3 (20:24 CST) — bake and drivers
Inverse-skinned both candidates into `corr_aim_breast` / `corr_fire_breast` (driven 1 only on aim / fire, 0 on idle/walk/run, same `weapon_r` SINGLE_PROP pattern as `corr_aim_armpit`, which was left in place). Bind weights unchanged. `corr_idle_front` still idle-only. Fire key is the f5 pick; rest-delta vs that pick is up to ~30 mm on other fire frames.
  A after: aim f34 gun 2.61, aim f1/94 4.27, fire f3–f5 2.43–2.69, fire f1/2/6–9 ~4.4–4.7. Idle/walk/run keys 0 (idle gun 8.36 is pre-existing b24).
  B after: aim f34 3.20, aim f1/94 ~4.9, fire f5 3.28, other fire ~3.0–4.7.
Blends: `work/b27a_arap.blend` `75f5b75b2160e66f9e30fbe24d1dbb23`, `work/b27b_arap.blend` `43c26417fea67260fe2b5d8c600f0ada`. Renders in `/tmp/b27/rend/` and `evidence/b27/{before,A,B}/`.

### B27 step 4–5 (20:25 CST) — visual judgement, no ship
A closes the long side slit at aim hold but introduces sharp back/shoulder cracks and still leaves an underarm cavity; fire is worse (open hole + spikes). B is cleaner on the back and reduces the side tear, but a see-through upper-outer/underarm notch remains in aim and fire, obvious at zoom and still visible at game34. Neither meets “closed hole, no new artifacts.” No three.js export check, no full B24 suite, no `?bianca=b27`, live B22 and `b24_final` intact (`99a1475f…`, `31d8b795…`). See `evidence/b27/DIAGNOSIS.txt`.


## B24 motion proofs + B28 (2026-12-01 ~20:27 CST)
VM conditional PASS on B24 (`a0cec4a2`) as an interim swap; nothing installed (needs Gabriel's OK). Live B22 stays `99a1475f`. Part 1 first: in-game camp-light walk/run proofs on `?bianca=b24` vs B22, into `evidence/b24_motion/`. Part 2: B28 aim notch from `b24_final` (re-UV / normals / albedo, then a small pose-gated morph, clip tweak only if needed). Test route `?bianca=b28` only if accepted.

### B24 motion step 0 — integrity
`b24_final.blend` `31d8b79574a381dffa7fb94b63d14f73`. Export and gated `adult/char_bianca_nude_b24.glb` both `a0cec4a23e3febbd0ba697c8e153db0d`. Live B22 `99a1475fe8d45b158ef986b57811d635`. Server already on :8080. Blender free at start. ADULT_FILES has b23/b24 only (no b28 yet).


### B24 motion (20:27–20:36 CST) — done
In-game camp hub, `?bianca=b24` vs live B22, mid-stride walk f12/f32 and run f8/f19, front and 3/4, plus tight inner-thigh and chest crops (HUD off, fov 26–28). Sheets in `evidence/b24_motion/`. `corr_idle_front` is 1 on idle and 0 on walk/run (no leak). No re-UV seam or lavender chest patch in motion. Gate: `/adult/char_bianca_nude_b24.glb` without token = 403; public paths = 404; no nude glb in the web root. Live B22 and the B24 test file unchanged (`99a1475f…`, `a0cec4a2…`). Notes: `evidence/b24_motion/MOTION.txt`, `gate.json`, `motion_playtest.json`.

### B28 start — from `b24_final` only
VM order: (1) re-UV / normals / albedo on the aim-fire sail faces, and explain why they read lavender if they already sample ~0.427 skin; (2) small pose-gated `corr_aim_underarm` / `corr_fire_underarm`; (3) clip tweak only if 1–2 fail. Accept: no pale/lavender underarm at camp or tight crop, no back cracks, walk/run unaffected. Test route `?bianca=b28` only, evidence `evidence/b28/`. Do not start from discarded B25–B27 blends. Do not replace live B22.


## B28 start 2026-12-01 20:40:07 CST
- Source work/b24_final.blend. Maya blender freed. Step 1 (UV/albedo/normals) + Step 2 (local zip morph) in one Blender session.

### B28 step 1 (20:40 CST, logged 22:25 CST) — UV / albedo / normals
Source `work/b24_final.blend` `31d8b795…`. Albedo `bianca23_basecolor_2k` 2048². 118 sail faces (moved-aim neighborhood + gun-edge) all sample lum **0.4107** mid-tone skin, all smooth, all mat0. The two gun-edge faces (48677, 48797) already sit in skin UVs — they even live on two different islands (`(0.78, 0.62)` and `(0.15, 0.07)`) but both read 0.4107. `has_custom_normals` is False. Recalculating consistent normals / from-faces produced a pixel-identical aim render (meanΔ 0.00). A ray fan from the posed gun-edge mid missed 27/60 times at 0.25 m.

**Why it reads lavender:** it is not an atlas hole and not a pale texel. The 13.3× posed sail (rest 3.36 mm → 44.8 mm) is a see-through tear: camp/sky (or the workbench grey) shows through the opening around the thin stretched flap. Re-UVing those faces the way the 1,029 idle chest loops were handled is a no-op. A darker local albedo or tangent tweak can only change flap shading; it cannot fill the hole. Step 1 is documented; the hole has to be closed geometrically in steps 2–3. Evidence: `evidence/b28/diag.json`, `evidence/b28/before/aim34_*_after_normals.png`. Live B22 and `b24_final` untouched.


### B28 step 2 (20:40 CST) — first local zip, not visually enough
Two-pass iterative edge zip (short edges first, then all, then one-sided leftover; core cap 24 mm on l0≤8 mm verts, 18 mm otherwise; allow = r≥2.4 seed + 1 ring, rest y≤0.07, no scapula). Inverse-skinned into `corr_aim_underarm` / `corr_fire_underarm`, driven 1 only on aim / fire, 0 on idle/walk/run. Bind weights and `corr_aim_armpit` / `corr_idle_front` left alone.

Numeric: aim f34 gun 13.34× → **2.20×** (7.4 mm), n=57–61, rest-delta max 29 mm, scapula 0. Fire f5 13.72× → 2.20×; other fire frames with a single f5 key land at 1.94–3.51×. Aim start/end (f1/f94) 4.7× with the f34 key. Idle/walk/run keys stay 0 (idle gun 8.36 pre-existing). Walk/run pixel-identical to before (maxΔ 0).

Visual: the zip rotated/collapsed the short sail *in the middle of the posed arm–breast gap*. Tight-crop meanΔ vs before was only 0.12; the grey through-hole, lateral flap and downward spike remain at game34 and zoom. Long leftover edges (18–25 mm rest at 3–4× ≈ 60–100 mm) still span the gap. Stronger “pull toward torso” translations (40–80 mm) or higher caps closed the gun further on paper but lengthened the 23404–26256 back-transition edge (2.49× → 4.36×) or other pin-boundary edges — same class of crack that sank B27 A. A 3.4 mm rest edge cannot fill an ~80–150 mm posed gap; parking it in the gap just leaves a hole.

Blend kept as `work/b28a_underarm.blend` `3c96ea63db77e3831c77afd7e984a207`. Renders moved to `evidence/b28/attempt_zip/`. Step 3 (less clavicle/shoulder lift on aim/fire only) is now warranted. Rifle must stay on `weapon_r` / right hand, stock at the shoulder. Morph will be *rebaked* on the tweaked pose, starting again from `b24_final`, not stacked on B27 blends.


### B28 step 3 (22:25–22:31 CST) — clip tweak tried, not enough; B28 does not ship
Because the step-2 zip left the hole visible, a clavicle/shoulder lift reduction was measured on `b24_final` (no save). Shoulders-only k=0.12: gun 13.34→12.74×, right hand +28 mm, tear unchanged. Shoulders+arms k=0.20: gun 11.10× but the right hand moves 90 mm and the stock starts to walk off the shoulder. k=0.40 reaches only 8.52× (29 mm) with a 188 mm hand drift — that would unseat the rifle. Left-only k=0.25 would take the support hand off the handguard. No clip tweak was written into any action. Sweeps in `/tmp/b28/clip_sweep.json`; renders in `evidence/b28/clip_preview/`; sheet `evidence/b28/sheet_b28_attempts.jpg`. Write-up: `evidence/b28/DIAGNOSIS.txt`.

**Judgement:** B28 does not meet acceptance. No `?bianca=b28`, no B28 export, no full ship suite, no install. `b28a_underarm.blend` is a record of the step-2 morph only.

### Live-file incident and restore (22:29–22:30 CST)
A checksum after the clip preview showed live `adult/char_bianca_nude.glb` had become `a0cec4a2` (B24), mtime 22:29:20 CST. This B28 session did not write that path. The live file was restored from `exports/char_bianca_nude_repaired_b22.glb`. Rechecked at 22:30 CST: live B22 `99a1475fe8d45b158ef986b57811d635`, gated B24 `a0cec4a23e3febbd0ba697c8e153db0d`, `b24_final` `31d8b79574a381dffa7fb94b63d14f73`, Valerie `bf53329f459ee264a95a33210284f8c8`. app.js / start.py still treat B22 as live and b24 as a test route only.

