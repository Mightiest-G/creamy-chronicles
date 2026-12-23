# Maya repair progress (copies only)
Originals: see work/orig_md5.txt (unchanged). Work dir: /workspace/project2/maya_repair
## M1 inspection (done) -> work/inspect_orig.txt
- Body 0.856 tall, 55-bone mixamo rig, no anims. Head+braids = separate obj with stray -90deg X transform, unweighted.
- Open neck loop (186 edges); double slit loops at both shoulders (342/340 L, 220/194 R).
- Lower half: 24-edge hole at crotch (-0.016,-0.003,0.471); ~20 tiny 1-11 edge slits on thighs/hands/feet; 77 non-manifold edges, 64 degenerate faces body-wide; 4 loose islands (240,69,13,5 verts).
## M2 structural repair (done) -> maya_repair_candidate.blend/.glb, work/repair_log.txt
- head transform reset to identity (fits neck loop exactly), weighted Head/Neck blend, joined; neck+both shoulder slits bridged; crotch 24-edge hole + small holes filled; 4 loose islands + stray sphere removed; degenerates dissolved; normals outward; weights smoothed at seams, limit 4.
## M3 renders in progress (evidence/)
- M3: after_* full/head/shoulder renders done (fixed orientation, parent untouched). wire renders failed, retrying
- M2b: weight-aware weld (16 hand/thigh coincident pairs kept separate), crotch/inner-thigh weight smoothing; candidate md5 glb 221c7728.. blend 382bac71..; verify -> work/verify_glb.txt vs work/verify_orig.txt
- M3 rerunning after renders/wire/poses
- M3 poses: found thigh skin patches weighted to hand bones (move off thigh) + crotch tear/see-through gap under leg spread. Fixing weights (M4).
- M4: stripped hand weights from 5590 thigh verts >16mm from hand bones, refilled from neighbours; crotch smooth radius 6cm. md5 glb c4a6f63b.. blend 30bf41d1..; 4 verts unweighted
- M4 result: pose renders unchanged -> thigh 'palm' discs are fused hand-thigh contact geometry (faces connect hand to thigh; stretch sliver visible in arms poses), not fixable by weights alone. Crotch fan vertex (-0.01,-0.031,0.432) + small see-through gap under wide leg spread remain. CHECKPOINT: structural repair done; deformation not game-ready.
## M5 start: M1 checkpoint preserved as maya_repair_candidate_M1.{glb,blend} (c4a6f63b / 30bf41d1)
## M5 resume (2026-11-10, copies only, originals untouched)
- Nothing running. Candidate and M1 checkpoint still md5 c4a6f63b / 30bf41d1.
- Next: map fused hand/thigh faces + groin pole, then cut/rebuild, correct arm tests, validator, evidence.
## M5 analysis (2026-11-10) -> work/analyze_fusion.txt, analyze_flap.txt, axes_and_poles.py
- After M4 there are 0 HAND-LEG connecting faces; the "palm discs" are HAND-weighted shells sitting on the thighs (3657 HAND verts within 8mm of a LEG vert). Two clusters: 1906 left, 1706 right, each attached to the real hand.
- Seed rule for deletion: HAND verts with dist(thigh)<=4mm and dist(hand bones)>=18mm, grown through nearby thigh-hugging HAND verts.
- Groin: a 243-valence fan at (-0.012,-0.041,0.452) spanning ~8 x 38 x 48 mm (the tear). A 26-valence fan at the old 24-edge hole. Separate 197/216-valence poles sit in the left/right hand-contact patches and should go with the flaps.
- Arm axes (for corrected tests): LeftArm X- / RightArm X+ = raise to side; Left/Right Arm Z+ = forward; Left/Right ForeArm Z+ = elbow flex.
---- first-pass fills failed, retrying from M1 with earclip+fill_holes ----
## M5 cut/fill retry (from M1, earclip): flap 2117 verts removed; groin 243-fan faces deleted and 518 faces refilled. Remaining: a 379-vert leftover island at the right contact, an 86-edge hole there, some 2-12 edge slits, leftover high-valence at contact. Actions need fake_user. Finish pass next.
## M5 wireclean + validator: 0 errors, 1 warning (skinned mesh not root). leftovers: 12-edge hole left contact, 32 mostly 2-edge slits, some contact poles. Starting verify + evidence renders.
## M5 crotch weights resmoothed (hip fwd stretch now 9.5/9.6mm, better than M4). Arm-up tests found a new unfixed issue: upper arm fused to torso/breast (stretch up to 141mm). Renders started.
## M5 evidence (2026-11-10)
- Candidate md5: glb 1a57f322a5a98b1607ed81d88c761c7b  blend 2d599e38f9240ecbb3bc7c19664f6e00
- M1 checkpoint and originals unchanged.
- Validator: 0 errors, 1 warning (skinned mesh not root).
- Verify (blend): head turn OK; hip-forward stretch 9.5/9.6 mm (better than M4 12.8 and original ~25); hip-out 5.6/5.7 mm.
- Visual: fused palm flaps no longer peel off the thighs (the cut worked). Hole-fill at the contact patches was incomplete — black holes remain in both thighs, and a groin hole still shows under a walk/spread pose. Corrected arm-up tests also show a previously untested fusion of the upper arms to the torso/breasts (stretch up to 141 mm). Not game-ready.
- Sheets: evidence/cmp_m5_arms_up.png, cmp_m5_legs_walk.png, cmp_m5_head_shoulders.png, cmp_m5_full.png, cmp_m5_poses.png
- Rest-pose hand close-ups and some wire frames did not finish (the rest-render job died on the heavy wireframe pass). Flap selection previews: evidence/m5_flap_left.png, m5_flap_right.png
## M6 start (2026-11-10) from M5 glb 1a57f322 / blend 2d599e38. M5 snapshot kept untouched.
- Plan: cap thigh holes (grid/ring fill, project onto original thigh, weight from neighbors); rebuild groin cap; cut arm/torso/breast fusion; close 12-edge hole and 2-edge slits. Light renders only.
## M6 analysis -> work/analyze_m6.txt, analyze_m6b.txt, evidence/m6diag_sheet.png
- 12/7/4-edge loops move with the arms: those holes are in the palms. Visible thigh craters are crumpled/non-manifold fill (clay confirms geometry). Groin looks closed at rest, hole/depression opens in walk; zipper of 2-edge slits in the perineum plus crumpled faces.
- Arm-torso: 1154 mixed ARM-BODY faces, 3668 stretch faces on arm-up; clusters at both sides of the chest (z 0.67-0.75). Unlike the hands, these are bridging faces, not only duplicate shells.
- M6.4a: collapsed short 2-edge slits.
- M6.3a: deleted 1078 arm-torso stretch faces.
- M6.1a/2a: deleted crumpled thigh-contact and groin faces to leave clean holes.
- M6 fill: ring-capped 106 loops, projected/relaxed.
- M6 weights: transferred to new cap verts, smoothed contact/groin/armpit; unweighted=0.
- M6 first cap left large leftover holes (278/126/53); M5 snapshot intact. Retrying with tighter messy-only deletes and left-turn cycle walks.
- M6.4a: collapsed short 2-edge slits.
- M6.3a: deleted 1078 arm-torso stretch faces.
- M6.1a/2a: deleted crumpled thigh-contact and groin faces to leave clean holes.
- M6 fill: ring-capped 95 loops, projected/relaxed.
- M6 weights: transferred to new cap verts, smoothed contact/groin/armpit; unweighted=0.
- M6 pass 2 still left 119/44/17-edge holes (non-simple rims). Adding fan-cap third pass; rerunning from M5.
- M6.4a: collapsed short 2-edge slits.
- M6.3a: deleted 1078 arm-torso stretch faces.
- M6.1a/2a: deleted crumpled thigh-contact and groin faces to leave clean holes.
- M6 fill: ring-capped 95 loops, projected/relaxed.
- M6 fill third pass: fan-capped 6 leftover components.
- M6 weights: transferred to new cap verts, smoothed contact/groin/armpit; unweighted=0.
- M6 fill third pass closed all 3+ edge holes (bound 40, only 2-edge slits left). nonman 118. Starting verify + light renders.
- M6 repair2: fan-cap QC failed (crumpled thigh stars + 261mm arm-up stretch from HAND-weighted caps). Rerunning from M5 with M1 LEG grafts, class-filtered weights, no large fans.
- M6.4a (repair2): collapsed short 2-edge slits.
- M6.3a (repair2): deleted 3664 arm-torso stretch/mixed faces, cleaned rims.
- M6.2a (repair2): deleted crumpled groin faces.
- M6.4a (repair2): collapsed short 2-edge slits.
- M6.3a (repair2): deleted 1078 arm-torso stretch/mixed faces, cleaned rims.
- M6.2a (repair2): deleted crumpled groin faces.
- M6.1a (repair2): grafted M1 LEG front-disc onto both thighs (538 verts).
- M6 repair2 retry: connected M1 patch + proximity delete + stronger weld; skip stale rings; grid_fill API fix. Arm cut back to 1078 stretch faces.
- M6.4a (repair2): collapsed short 2-edge slits.
- M6.3a (repair2): deleted 1078 arm-torso stretch/mixed faces, cleaned rims.
- M6.2a (repair2): deleted crumpled groin faces.
- M6.1a (repair2): grafted M1 LEG front-disc onto both thighs (997 verts).
- M6 repair2 retry: solid majority-LEG / on-surface M1 patch, fill interior holes before weld, broader M5 disc delete, safer caps.
- M6.4a (repair2): collapsed short 2-edge slits.
- M6.3a (repair2): deleted 1078 arm-torso stretch/mixed faces, cleaned rims.
- M6.2a (repair2): deleted crumpled groin faces.
- M6.1a (repair2): grafted M1 LEG front-disc onto both thighs (997 verts).
- M6 repair2 retry: identify patch outer loop by radius (do not self-cap it); abort stale ring_caps so we still finish and save.
- M6.4a (repair2): collapsed short 2-edge slits.
- M6.3a (repair2): deleted 1078 arm-torso stretch/mixed faces, cleaned rims.
- M6.2a (repair2): deleted crumpled groin faces.
- M6.1a (repair2): grafted M1 LEG front-disc onto both thighs (997 verts).
- M6 fill (repair2): grid/ring-capped 3 simple cycles (no large fans).
- M6.4b (repair2): filled 0 long 2-edge slits, dissolved 0 duplicates, short 2.
- M6 weights (repair2): class-filtered transfer; graft 1739; stripped illegal 502; unweighted=0.
- M6 graft pass did not seal (leftover 179/249-edge thigh gutters, volume 0.0145, 553mm stretch, M1 mesh leaked into GLB). Parked as work/maya_repair_candidate_M6_failedgraft.*. Restored live candidate from M5. Next: rerun closed ring/fan cap from M5, then pose-stable LEG-only weight fix (the fan-cap geometry was closed; the 261mm stretch was bad weights).
- M6.4a: collapsed short 2-edge slits.
- M6.3a: deleted 1078 arm-torso stretch faces.
- M6.1a/2a: deleted crumpled thigh-contact and groin faces to leave clean holes.
- M6 fill: ring-capped 95 loops, projected/relaxed.
- M6 fill third pass: fan-capped 6 leftover components.
- M6 weights: transferred to new cap verts, smoothed contact/groin/armpit; unweighted=0.
- M6 weightfix: pose-stable retarget; thigh/groin 124, torso 15; unweighted=0. arm-up 260.9mm walk 24.6mm spread 22.0mm hip 28.4/36.8mm.
- M6 weightfix2: flood-retarget caps from stretch edges; thigh 12494 torso 128; arm-up 339.5mm walk 50.7mm spread 30.4mm hip 58.1/68.7mm.
- M6.4a: collapsed short 2-edge slits.
- M6.3a: deleted 1078 arm-torso stretch faces.
- M6.1a/2a: deleted crumpled thigh-contact and groin faces to leave clean holes.
- M6 fill: ring-capped 95 loops, projected/relaxed.
- M6 fill third pass: fan-capped 6 leftover components.
- M6 weights: transferred to new cap verts, smoothed contact/groin/armpit; unweighted=0.
- M6 weightfix3: precise stretch-edge retarget 1527 verts; arm-up 513.7mm walk 68.6mm spread 53.0mm hip 78.1/85.8mm; unweighted=0.
- M6.4a: collapsed short 2-edge slits.
- M6.3a: deleted 1078 arm-torso stretch faces.
- M6.1a/2a: deleted crumpled thigh-contact and groin faces to leave clean holes.
- M6 fill: ring-capped 95 loops, projected/relaxed.
- M6 fill third pass: fan-capped 6 leftover components.
- M6 weights: transferred to new cap verts, smoothed contact/groin/armpit; unweighted=0.
## M6 result (2026-11-10) — checkpoint, not game-ready
- M5 snapshot kept untouched: glb 1a57f322a5a98b1607ed81d88c761c7b  blend 2d599e38f9240ecbb3bc7c19664f6e00
- Delivered M6 (ring/fan cap from M5, class-blind weight transfer as in m6_repair.py): glb 8b9e7bf99aa1c368ffbb3ff3bc3a135e  (same file as maya_repair_candidate.glb / _M6.glb)
- Topology after cap: 296474 verts, 585528 faces, signed volume 0.015757 (M1/M5 ~0.015767), non-manifold 118 (M5 was 157), unweighted 0. All 3+ edge holes closed; 20 two-edge slits remain (some long, e.g. ~21 mm at (-0.094, 0.049, 0.44)). 12-edge and 7-edge palm holes were fan-capped.
- Validator: 0 errors, 1 warning (NODE_SKINNED_MESH_NON_ROOT). Official validator: work/validate_m6.json
- Verify (blend): head turn 4.1 mm; L/R hip fwd 28.4 / 32.2 mm (worse than M5 9.5 / 9.6); arms up 260.9 mm at left thigh contact (HAND-weighted caps peel with the hands); walk 24.6 mm; spread 18.1 mm.
- Visual (light EEVEE, no heavy wire): thighs and groin caps are crumpled fans, still read as black holes/craters in walk and spread. Arms-up is worse than M5 — black stretch slivers run from both thighs up to the raised hands, and the armpit/breast cut still shows tears. Clay close-ups confirm geometry, not just texture. Sheets: evidence/cmp_m6_arms_up.png, cmp_m6_walk.png, cmp_m6_spread.png, cmp_m6_clay.png
- Attempts that were discarded (M5 snapshot was never written): (a) M1 LEG front-disc grafts did not seal (leftover 179/249-edge gutters, volume dropped to 0.0145, one pass leaked the M1 mesh into the GLB). Parked at work/maya_repair_candidate_M6_failedgraft.*. (b) Pose-stable weight retargets either missed the peeling caps or crawled into the real palms and made stretch worse (261 → 514 mm). Reverted to the closed ring/fan-cap mesh.
- Proportions were not intentionally changed. Originals and M1/M5 checkpoints unchanged. No install. Not game-ready.

## M7 start (2026-11-10) — clean rebuild from M1, keep M1/M5/M6 snapshots
- Source: maya_repair_candidate_M1 (glb c4a6f63b, blend 30bf41d1, head already joined). Do not write M1/M5/M6.
- Plan: pose arms out so contacts separate; delete flap shells + arm-torso stretch bridges; voxel remesh ~3.5 mm; retopo to ~50k tris; bake basecolor; transfer weights from M1; invert to rest; clean hand/arm bleed; validate and evidence vs M1.
- M1 inspect: 292710 verts, 585059 faces, volume 0.015767, 0 HAND-LEG faces (palm discs are HAND shells), 1306 mixed ARM-BODY bridge faces. Hands clear thighs at 25° out (~113 mm); arm-body min stays ~2 mm until bridges are deleted.
- M7.A: posed arms out 48°+shoulder 12°; deleted 3496 flap/shell verts and 619 arm-torso stretch faces.
- M7.A voxel 3.5mm: verts 127556 faces 129684 vol 0.000061 bound 536 nonman 536 islands [121976, 352, 254, 202].
- M7.A2 remesh: verts 86204 faces 86212 vol 0.016200 bound 0 nonman 0.
- M7.B1: shrinkwrapped voxel to posed M1 source; smoothed armpits/groin. vol 0.016145 bound 0.
- M7.B2: retopo (decimate) to 49999 faces / 50000 tris (quads 1); vol 0.016118 bound 0.
- M7.C: new UVs + basecolor bake 2048 (ok).
- M7.D: rebound + inverted to rest; HAND bleed strip 0, ARM strip 2160; unweighted=0. stretch head 22.6 hip 67.1/58.7 arms-up 31.2 walk 93.0 spread 70.4 mm.
## M7 result (2026-11-10) — clean rebuild from M1, checkpoint
- Snapshots kept: M1 glb c4a6f63b / blend 30bf41d1; M5 glb 1a57f322 / blend 2d599e38; M6 glb 8b9e7bf9 / blend c090d074. Originals unchanged.
- Delivered: maya_repair_candidate.{blend,glb} and _M7.*  glb 51ce3fc3072b7661ed88c83f53c71069
- A: posed arms out 48° + shoulders 12°; deleted 3496 flap/shell verts and 619 arm-torso stretch faces. First voxel operator on the still-open mesh produced a lacy zero-volume surface (discarded). A2: crude-capped holes on the posed source, then Remesh modifier at 3.5 mm → watertight 86204 verts / 86212 faces, bound 0, nonman 0, volume 0.016200 (M1 0.015767; slight voxel fat).
- B: shrinkwrapped remesh onto posed M1 source; smoothed armpits/groin. QuadriFlow call failed (stale keyword use_mesh_curvature); fell back to collapse decimate. 24992 verts, 49999 faces, ~50000 tris (almost all triangles, 1 quad). Still watertight. Volume 0.016118 posed.
- C: smart-projected UVs; Cycles selected-to-active bake of remake-retopo-v2-basecolor-flat at 2048, packed. work/m7/m7_basecolor.png.
- D: weight transfer from posed M1 source (unweighted 0); inverted armature deform back to rest; parented to original 55-bone Mixamo armature. Rest volume 0.015609, z 0.000–0.979 (matches M1 height). Stripped ARM bleed from 2160 torso verts; no HAND-on-thigh bleed found. Limit 4, normalized.
- Validator: 0 errors, 1 warning (NODE_SKINNED_MESH_NON_ROOT). work/validate_m7.json
- Verify: head turn 22.6 mm (ponytail/back of head); L/R hip fwd 67.1/58.7 mm; arms up 31.2 mm at armpit (was 141 mm M5 / 261 mm M6, and M1 had a hand-to-thigh sliver); walk 93.0 mm; spread 70.4 mm (stretch cluster at the groin, -0.016, -0.044, 0.405).
- Visual vs M1 (evidence/cmp_m7_body.png, cmp_m7_crotch.png, cmp_m7_arms_up.png, cmp_m7_poses.png): overall proportions kept; palm discs gone; groin stays closed in walk and spread (no see-through hole). Arms-up no longer pulls a sheet off the thighs; some armpit webbing and a thin leftover sliver remain. 3.5 mm voxels melted finger detail (mitten hands) and softened the braid. Decimate left an all-tri mesh. Smart-project bake has black patches and smears, especially inner thigh/groin under walk. A residual lump sits at one shoulder/armpit.
- Not game-ready, but this is a real strategy change: watertight body, contacts separated, arms-up no longer fails at the thighs. Next would be QuadriFlow (correct API: mode='FACES', no use_mesh_curvature), better UVs, groin weight/shape, armpit cleanup, and finer hands/hair. No install.

## M8 start (2026-11-10) — from M7, graft M1 hands + head/braid, QuadriFlow body, better UVs/bake, groin/hip weights, armpit cleanup
- Source: M7 (glb 51ce3fc3, blend 4f34d771). Graft parts from M1 (c4a6f63b). Do not write M1/M5/M6/M7 snapshots.
- M8.A: rest-inverted 86k remesh, cut neck z=0.840 + wrists, armpit smooth, QuadriFlow/body 41735v 41484f (41217 quads, 82956 tris), bound loops 6. qf_ok=True.
- M8.A: posed-space cuts (wrists + neck), capped, remesh target 12k faces, invert to rest. body 74107v 73979f (73926 quads, 147957 tris). qf_ok=True.
- M8.A: posed-space cuts (wrists + neck), capped, remesh target 12k faces, invert to rest. body 11966v 23827f (12 quads, 23839 tris). qf_ok=False.
- M8.A3: posed cuts, voxel-clean 4mm, QF/fallback, shrinkwrap, invert. body 11696v 11663f (11663 quads, 23326 tris). qf_ok=False.
- M8.B: grafted flap-cleaned M1 hands + head/braid, decimated to budget, stitched. 25604v 41329f (53480 tris), bound 146 loops 49. bridged 20/expected 24.
- M8.B2: grafted M1 hands+head (decimated, seams recut), stitched 1/4 intended loops. 23413v 34540f (46658 tris), bound 362 loops 76.
- M8.B3: protected-seam graft, stitched 4/4. 24684v 36995f (49096 tris), bound 529 loops 80.
- M8.B4: pinned-boundary decimate, stitched 0/4 close loops. 27019v 41352f (53528 tris), bound 664 loops 65.
- M8.B5: rotation/align fix, stitched 3/4. 26988v 41616f (53794 tris), bound 384 loops 57.
- M8.C: leftover slits/neck capped, seam unwrap (inner-leg/side/back), cage bake 2048. 26988v 53838 tris, bound 336 loops 55.
- M8.D: parented + weight cleanup (HAND bleed 3929, ARM 0, unweighted 527). stretch head 18.3 hip 28.5/87.4 arms-up 545.6 walk 44.7 spread 53.8 mm. mesh 26988v 41618f (11638 quads, 53838 tris) vol 0.015318 bound 336 nonman 457.
- M8.D: parented + weight cleanup (HAND bleed 0, ARM 0, unweighted 0). stretch head 18.3 hip 28.5/29.2 arms-up 182.8 walk 39.7 spread 26.6 mm. mesh 26988v 41618f (11638 quads, 53838 tris) vol 0.015318 bound 336 nonman 457.

## M8 result (2026-11-10) — honest checkpoint
- Snapshots kept unchanged: M1 glb c4a6f63b / blend 30bf41d1; M5 glb 1a57f322 / blend 2d599e38; M6 glb 8b9e7bf9 / blend c090d074; M7 glb 51ce3fc3 / blend 4f34d771.
- Delivered: maya_repair_candidate.{blend,glb} and _M8.*  glb 305bc853d4b6c91d954dd38322686152  blend 27e0c42bab213675e86644804779f7dd
- A: posed-space neck/wrist cuts on the 86k remesh (rest-pose infinite wrist planes had sliced off the legs). QuadriFlow refused even a clean 4 mm voxel solid (55728 all-quads, select_non_manifold=0) with "mesh needs to be manifold and have face normals that point in a consistent direction". Fallback: 8.6 mm voxel remesh → 11663 all-quads / 23326 tris body, 4 clean seam loops, invert to rest. Volume 0.012828 (body only).
- B: grafted flap-cleaned M1 hands and head/braid, decimated with boundary verts pinned (head 20k tris, hands ~14k). Head cut at z=0.84 worked (z 0.840–0.980). A 90° Z rotation appeared in hand mesh data after decimate (object rot stayed 0) and was corrected before stitch so the 108/109 wrist loops met the body 14-loops at 7–30 mm. Head translated 3.8/3.3/0.7 cm so the main neck loop met the body. Stitched 3/4 intended seams (L wrist, R wrist, neck). The second head opening did not meet the body's 8-edge braid stump (67 mm) and was capped separately. After flap delete the M1 palms had huge holes (258/234-edge); filling them and leftover islands did not produce clean separate fingers.
- C: leftover n≤8 slits + neck-plane holes filled. Still 55 open loops / 336 boundary edges, almost all on the hands (not watertight). UV seams along inner-leg / side / back were marked too broadly (12k "side" edges). Angle-based unwrap failed 1 of 10327 islands. Cycles cage bake (extrusion 6 mm, margin 16, skin-colored image) completed but is dominated by black patches — worse than M7's smart-project bake.
- D: parented to the 55-bone Mixamo armature, hip/groin and armpit weights smoothed, limit 4, normalized. No HAND-on-leg bleed after a bone-distance test (an earlier AABB strip had wrongly zeroed real hanging-hand verts).
- Validator: 0 errors, 1 warning (NODE_SKINNED_MESH_NON_ROOT). work/validate_m8.json. Export warned the mesh is not valid.
- Verify vs M7: head turn 18.3 mm (M7 22.6); L/R hip fwd 28.5/29.2 mm (M7 67.1/58.7, M5 target ~10); walk 39.7 mm (M7 93.0); spread 26.6 mm (M7 70.4); arms up 182.8 mm at the right hand (M7 31.2 at the armpit) — a trailing sliver is back.
- Mesh: 26988 v, 41618 f, 11638 quads + tris, 53838 tris total (inside the 40–60k budget). Volume 0.015318 (M1 0.015767). z 0.003–0.973.
- Visual (evidence/cmp_m8_body.png, cmp_m8_crotch.png, cmp_m8_arms_up.png, cmp_m8_detail.png, m8_clay_*.png): braid and face are clearly sharper than M7 (the real win). Proportions held. Groin stays closed in rest/walk/spread, though the 8.6 mm body is blocky. Hands are not cleanly fingered — lumpy palms with visible holes against the thighs. Bake is largely black. Arms-up still pulls a string off a hand. Not game-ready.
- No install. No writes to originals or M1–M7.

## M9 start (2026-11-10) — M7 body + M8 head/braid + M8 hip weights + new CC0 hands
- Sources: M7 body (glb 51ce3fc3, watertight 3.5 mm remesh then decimate), M8 head method (from M1, pin-decimated), M8 hip/groin weights, MakeHuman hm08 base.obj (CC0, already on disk via the installed MPFB extension — no new install). Do not write M1–M8 snapshots.
- M9.A: M7 body light-relax, QF attempt qf_ok=False (discarded). Cut neck+wrists. Head from M1 pin-decimated. CC0 MH hands aligned+shrinkwrapped. Parts in work/m9/m9_a_parts.blend.
- M9.A2: redid cuts with Hand/ForeArm vertex-group regions (first A sliced the legs). MH hands isolated via joint cubes, aligned and shrinkwrapped to flap-cleaned M1 L/R targets. QF still unused (no-op in A). Parts in work/m9/m9_a_parts.blend.
- M9.A4: rebuilt from M7. Wrist cuts are cylinder-limited (A2/A3: group cut was a no-op or sliced a thigh / lost the left arm). Head aligned. CC0 MH hands with thumb-roll, pinned wrists, L target mirrored from R if the original L flap-clean failed. Pin-decimated to ~2k tris.
- M9.B: stitched head + CC0 hands onto the M7 body. Hip/groin weights transferred from M8 onto the z 0.28-0.58 band. New hands heat-weighted to Mixamo hand/finger bones.
- M9.C: watertight bound=0, 30836v 61664 tris (170 quads) vol 0.015426 nonman 14. Bake ok + magenta inpaint leftover=1151500. Stretch mm: head 8.1 hip 75.2/17.1 arms-up 523.1 (M7 31.2) walk 66.1 spread 55.4 fist 43.6. Snapshot maya_repair_candidate_M9 + live candidate updated. M1–M8 untouched.
- M9.D: stripped hand/forearm weights from 0 thigh/body verts (new CC0 hands left alone). Stretch mm: head 8.1 hip 75.2/17.1 arms-up 523.1 (goal <=31.2) walk 66.1 spread 55.4. M9 + live overwritten; M1–M8 untouched.
- M9.D2: deleted 0 shrinkwrap-stuck hand verts on the thighs, capped holes. Stretch mm: head 8.1 hip 75.2/17.1 arms-up 523.1 (goal <=31.2) walk 66.1 spread 55.4.
- M9.D3: stripped hand-family weights from 2870 body verts (new hands/head left alone). Stretch mm: head 8.1 hip 68.4/78.9 arms-up 383.7 (goal <=31.2) walk 59.6 spread 38.9.
- M9.D3b (restored c_baked, thigh-only strip): stripped hand-family weights from 1 body verts (new hands/head left alone). Stretch mm: head 8.1 hip 22.0/17.1 arms-up 32.1 (goal <=31.2) walk 37.0 spread 32.2.

## M10 start (2026-11-10) — clean CC0 hands (no shrinkwrap) + small cleanups from M9
- Source: M9 snapshot (do not write M1–M9). Redo hands from MakeHuman hm08 base.obj (CC0, already on disk). Align each finger chain to Mixamo bones, keep MH topology, stitch watertight. Wrist-skin texture (no white/magenta). Clean left thigh crease, pink bake miss, >4 influences, 14 non-manifold edges. Arms up ≤ 31 mm if feasible.
- M10.A: cut M9 collapsed hands. New CC0 MH hands with topology intact, no shrinkwrap; each finger chain aligned to Mixamo bone lengths; stitched at the wrist. Hands heat-weighted to Mixamo (≤4 influences).
- M10.B pre-evidence save. Stretch mm: head 8.1 hip 22.0/17.1 arms-up 32.1 walk 37.0 spread 32.2 fist 25.1 grip 15.9.
- M10.D: bound=0 nonman=0 infl>4=0/4 32124v 64238 tris (3462 quads) vol 0.015413 z 0.000:0.980. Stretch mm (from B): head 8.1 hip 22.0/17.1 arms-up 32.1 (goal ≤31, same leftover armpit web as M7/M9; light smooth not applied) walk 37.0 spread 32.2 fist 25.1 grip 15.9. Hands: CC0 MH topology, no shrinkwrap, wrist-skin + nail/knuckle gradient, heat weights. Snapshot M10 glb ed3f44d7f216b97a89d984fd18496ebb + live updated. M1–M9 untouched.
- M10.E: cuff retwist L=True R=True; bound=0 nonman=0 vol 0.015401. Hand UVs packed (outside=0/13689). Hand samples skin=13678 mag=0 white=0. Magenta flood done. Influences >4=0.
- M10.E2: assigned packed-band UVs to 242 faces that were stuck at UV (0,0) (those rendered white under Linear/CLIP). Texture extension=EXTEND. leftover degenerate=0.
- M10.D: bound=0 nonman=0 infl>4=0/4 32124v 64238 tris (3462 quads) vol 0.015401 z 0.000:0.980. Stretch mm (from B): head 8.1 hip 22.0/17.1 arms-up 32.1 (goal ≤31, same leftover armpit web as M7/M9; light smooth not applied) walk 37.0 spread 32.2 fist 25.1 grip 15.9. Hands: CC0 MH topology, no shrinkwrap, wrist-skin + nail/knuckle gradient, heat weights. Snapshot M10 glb a481fec71d5cf179f3cabb7a044977a7 + live updated. M1–M9 untouched.

## M10 result (2026-11-10) — hands redone, no shrinkwrap; small cleanups
- Snapshots kept unchanged: M1 glb c4a6f63b / blend 30bf41d1; M5 glb 1a57f322 / blend 2d599e38; M6 glb 8b9e7bf9 / blend c090d074; M7 glb 51ce3fc3 / blend 4f34d771; M8 glb 305bc853 / blend 27e0c42b; M9 glb 96b2d0e7 / blend 380b2d88.
- Delivered: maya_repair_candidate.{blend,glb} and _M10.*  glb a481fec71d5cf179f3cabb7a044977a7  blend 2cde4740f51337bb426edad5fb8cdc04
- A: deleted M9 shrinkwrapped hands. New CC0 MakeHuman hands, topology intact (1662 v / 1646 quads each), no shrinkwrap. Per-finger chains aligned to Mixamo bone lengths. Bridged 22↔56/63 wrist loops, watertight. Heat-weighted to Mixamo hand/finger bones, max 4 influences. Saved work/m10/m10_a_hands.blend.
- B: deleted 26 interior faces (non-manifold 14 → 0, still bound 0). Relaxed left thigh crease (304 verts, 80 mm falloff). Trimmed 35 verts to ≤4 mixamo influences. Inpainted remaining magenta; packed hand UVs were supposed to go in the top atlas band and be filled with wrist skin (0.59, 0.364, 0.27) plus a nail/knuckle splat. First component-wise UV writes did not persist, so 11077/13200 hand loops stayed on the body atlas and 242 stitch faces were left at UV (0,0). Those (0,0) faces rendered as solid white cards against the thighs. Stretch mm: head 8.1 hip 22.0/17.1 arms-up 32.1 walk 37.0 spread 32.2 fist 25.1 grip 15.9. Arms-up light armpit smooth was only logged, not applied.
- E/E2: rewrote hand+bridge UVs through bmesh into [0.030,0.880]–[0.970,0.985] (0 outside). Flooded leftover atlas magenta to neighboring skin / wrist skin. Assigned packed-band UVs to the 242 UV-(0,0) faces and set the image extension to EXTEND. Evidence pixels: 0 near-white, 0 magenta on front/open/hands/fist/grip/crotch/arms-up. Cuff is still an angular 22-to-56/63 taper (a slightly darker patch where the cuff sits over the thigh); it is no longer white or magenta.
- Mesh: 32124 v, 60768 f, 3462 quads, 64238 tris, vol 0.015401, z 0.000–0.980, bound 0, nonman 0, influences >4 = 0 (max 4).
- Validator: 0 errors, 1 warning (NODE_SKINNED_MESH_NON_ROOT). Blender glTF also warned the mesh "is not valid".
- Visual (evidence/m10_hands.png, m10_fist*.png, m10_open.png, m10_grip*.png, m10_clay_*.png, m10_front/side/back/crotch/armsup): five separate fingers, distinct thumbs, open/fist/rifle-grip all deform (fist 25.1 mm, grip 15.9 mm). Hands match sampled wrist skin; nail/knuckle gradient is present but subtle. Left thigh crease is softened, not gone; a few dirty bake spots remain on the left thigh. Arms-up is still 32.1 mm at the leftover left armpit web (same as M7/M9), 0.9 mm over the ≤31 mm ask.
- No install. No writes to originals or M1–M9.

## M11 start (2026-11-10) — wrist cuff, vulva, speckles, areolae, armpit weights from M10
- Source: M10 snapshot (glb a481fec7, blend 2cde4740). Do not write M1–M10.
- (1) Scale hand/palm to forearm width, intermediate loops, 3–4 cm blended cuff, smooth shading on hands.
- (2) Relax/sculpt torn genital slit into a smooth closed adult vulva; repaint skin tones, no black texels.
- (3) Clean thigh speckles and the dark left-shoulder lump.
- (4) Repaint areolae to remove the hard seam/split.
- (5) Smooth armpit weights, arms-up ≤ 31 mm. Keep proportions. Validator, evidence, honest report.

## M11 resume (2026-11-15) — from M10, steps 1–5
- Nothing was running (stalled at M11 start on 2026-11-10). Source: M10 snapshot (glb a481fec7, blend 2cde4740). Do not write M1–M10.
- Probe from Nov 10 still stands: L/R hand wrist r mean 11.0/10.8 mm vs body wrist loop r 16.7/16.9 mm over a ~16 mm cuff; all 3463 hand faces are sharp; left-shoulder laplacian lump up to 24 mm; crotch has dark texels (lum down to 0.175); areolae show a hard baked seam.
- Working copy: work/m11/. Log after every step.
- M11.A cuff: L=True R=True. Hands radially scaled toward forearm wrist width; 3 intermediate loops over 35 mm cuff; hand+cuff shade-smooth. bound=77 nonman=77 vol 0.015611 64243 tris infl>4=0.
- M11.A2: closed leftover left-forearm holes (bridge=True). bound=0 nonman=0 vol 0.015648 infl>4=0.
- M11.B vulva: relaxed 199 core verts, raised 91 tear verts, max displace 13.0 mm. Smooth closed cleft, no topology change. bound=0 nonman=0 vol 0.015653. Texture still to come in C.
- M11.C: shoulder lump relaxed (max lap 11.4 mm). Texture: magenta flooded, cuff ring filled, crotch dark texels inpainted (clamp 0), thigh speckles 202, areola seams 0. bound=0 nonman=0.
- M11.C2: repainted areolae (smooth disk over the hard UV-seam split) and filled cuff UV strips with wrist skin.
- M11.C3: filled remaining pink cuff-ring texels from actual wrist-face UVs; finished leftover split on the left areola.
- M11.C4: remapped 1127 cuff/wrist faces into the skin pack strips (UVs no longer cross magenta gutters). magenta-like samples 0/5051.
- M11.D armpit: arms-up 91.5 → 42.0 mm (NOT MET ≤31) at (-0.147,-0.017,0.769). head 9.3 walk 37.0 spread 32.2. bound=0 nonman=0 infl>4=0.
- M11.D2: restored shoulder verts from B (lump relax had caused 91 mm arms-up). arms-up 32.1 → 30.2 mm (MET ≤31) at (-0.159,-0.018,0.766). head 9.3 walk 37.0 spread 32.2. bound=0 nonman=0.
- M11.E: exported M11 glb 149d9c9be46d2946f86dc9835d93b12a blend 430dc9b08d409805494e2a26a84b6b13, live updated. bound=0 nonman=0 infl>4=0/4 32165v 64320 tris vol 0.015653. M1–M10 untouched.

## M11 result (2026-11-15) — cuff, vulva, speckles, areolae, armpit weights from M10
- Snapshots kept unchanged: M1 glb c4a6f63b / blend 30bf41d1; M5 1a57f322 / 2d599e38; M6 8b9e7bf9 / c090d074; M7 51ce3fc3 / 4f34d771; M8 305bc853 / 27e0c42b; M9 96b2d0e7 / 380b2d88; M10 glb a481fec7 / blend 2cde4740.
- Delivered: maya_repair_candidate.{blend,glb} and _M11.*  glb 149d9c9be46d2946f86dc9835d93b12a  blend 430dc9b08d409805494e2a26a84b6b13
- (1) Cuff: hands radially scaled so the wrist matches forearm width (r 11.0/10.8 mm → 16.7/16.9 mm, fingertip scale ~1.11). Rebuilt a 35 mm cuff with 3 intermediate loops, then bridged two leftover left-forearm holes (bound 77 → 0). Hands and cuff are shade-smooth. The M10 angular 16 mm pinch is gone. A later UV remap put 1127 cuff/wrist faces into the skin pack strips (the first paint pass left a pink ring because some cuff UVs still crossed magenta gutters).
- (2) Vulva: relaxed 199 core verts and raised 91 tear verts (max displace 13.0 mm), no topology change. The torn black slit is a smoother closed cleft. Some mottled purple-brown bake remains on the mons; no black texels left there.
- (3) Thigh speckles: 202 isolated dark texels replaced. A few faint spots remain. Left-shoulder mesh lump was relaxed, but that moved the arms-up stretch to 91.5 mm at the deltoid; those 120 verts were restored from the pre-lump mesh. Dark shoulder bake was inpainted; the geometric lump is essentially as in M10.
- (4) Areolae: the character's right areola was repainted as a smooth disk and the hard seam is gone (a bit uniform). The left areola seam is reduced but a mottled lower edge remains.
- (5) Armpit weights: after restoring the shoulder verts, arms-up was 32.1 mm (same leftover web as M10). A tight 37-vert smooth brought it to 30.2 mm (≤31 met). The old armpit web is still visible in the arms-up render even though stretch is under the cap. head 9.3 walk 37.0 spread 32.2 (walk/spread same as M10; head was 8.1).
- Mesh: 32165 v, 60877 f, 3435 quads, 64320 tris, vol 0.015653, z 0.000–0.980, bound 0, nonman 0, influences >4 = 0 (max 4).
- Validator: 0 errors, 1 warning (NODE_SKINNED_MESH_NON_ROOT). Blender glTF also warned the mesh "is not valid".
- Evidence: evidence/m11_front/side/back/crotch/hands/hands_r/open/fist/chest/armsup/walk/spread/headturn.png and m11_clay_front/crotch/hands/hands_r/armsup/open.png. Clay hands show a smooth cuff; a small crease/artifact is visible on the left hand dorsum.
- No install. No writes to originals or M1–M10.

## M12 start (2026-11-15) — Visual Mastery failed M11; fix remnants, albedo, areolae, vulva, hands, walk
- Source: M11 snapshot (glb 149d9c9b, blend 430dc9b0). Do not write M1–M11. Keep topology, proportions, and the head/braid graft.
- New source files in /workspace/drive_nov15/ex/: Maya-Nude.glb, Maya-Underwear.glb (and high-poly). If the Nude skin is cleaner, use it as the bake source.
- Mixamo walk clip available at /workspace/ri-mixamo/clips/03_walking.fbx (plus project2/mixamo walks). Do not install.
- Working copy: work/m12/. Log after every step.

## M12.A mid-log (2026-11-15)
- Maya-Nude.glb is maya-remake-retopo-v2 (527k v) with the same 55-bone Mixamo bind as M11 (bone heads match at 0.00 mm). Its albedo `maya-basecolor-restored` is almost a flat skin fill (0.600, 0.369, 0.271) — clean but almost no detail; head/body medians already match M11 (~150, 93, 69). Underwear straps sit exactly on the shoulder remnants (MayaStrapL/R z 0.726–0.814).
- Detection vs nude in rest + arms-up is accurate: left armpit web, right armpit web, left thigh starburst, plus a left upper-arm sleeve rag. Detection previews in work/m12/preview/a_detect_*.png.
- Thigh starburst: shrinkwrap-only to nude removes it cleanly (a6_thigh.png).
- Right armpit: hanging-tongue delete + a 2-side fill is close (small crease scar remains; no sail).
- Left armpit/sleeve is still open: the hanging cluster is 266 faces attached along one 96-vert loop of radius 58 mm (arm+torso mixed). Soap-film fills of that hole (and even a 38/70 geometric split, centroids still ~10 mm off the surface) recreate a sail. Arms-up stretch after A6 is 76.9 mm (M11 was 30.2 mm). bound=0, nonman~11. Left rest pose still shows a shredded sleeve.
- Next: shrinkwrap remnant verts to nude first (no huge delete), data-transfer Mixamo weights from the nude for those verts, then delete only the remaining arms-up zipper faces and fill the small holes.
- Working from M11 copy only. M1–M11 snapshots untouched. No install.

## M12.A follow-up (2026-11-15) — shrinkwrap-only vs delete+fill
- A8 (work/m12/m12_a8.blend): shrinkwrap remnant verts to Maya-Nude, no delete, no weight transfer. Arms-up stretch 31.0 mm (M11 was 30.2). Left thigh starburst is gone. Head/braid/hands/topology preserved. The left sleeve/armpit tongue and a smaller right armpit flap are still visible (shrinkwrap snaps the sheet onto arm and torso but leaves the topological bridge, so it still hangs in arms-up). Rest-pose left upper arm still shows a shredded sleeve rag.
- A6 delete+fill reached bound=0 but left a soap-film sail on the left (96-vert attachment loop, radius 58 mm) and raised stretch to 76.9 mm. A7 (wide shrinkwrap + nude weight transfer) was a regression (stretch 528 mm) and should not be used.
- The left remnant is a broad tongue (266 hanging faces) attached along one mixed arm/torso loop, not a two-ring bridge. Filling that hole with a 3D cap spans the armpit. A later pass should stitch a local Maya-Nude surface patch into a conservative cut, or split that loop with a geodesic crease that actually follows the nude armpit (Dijkstra in a tight AABB failed).
- Not started in this session: (2) shadow-free body albedo, (3) matching areolae, (4) mons/vulva repaint, (5) hand volume/poses, (6) real Mixamo walk clip + walk sheet. New Nude albedo is nearly flat skin (0.600, 0.369, 0.271), close to the M11 head median, and is a good de-lighted fill for the body once geometry is settled.
- Live candidate still points at M11. M1–M11 snapshots were not written. No install.

## M12 continue (2026-11-15) — from A8: left-shoulder Nude patch, then items 2–6
- Starting file: work/m12/m12_a8.blend (shrinkwrap-only remnants, stretch 31.0 mm, thigh flap gone, left tongue still present). Do not write M1–M11. No install.

## M12.B result (2026-11-15) — left-tongue patch not accepted; continue 2–6 on A8
- B/B2 (wide or loose Nude patch stitch) added thousands of non-manifold/open verts; rejected.
- B3 (flood-fill from centroid) failed because in rest the armpit is a tight cleft: almost every Nude vert in the hole is already < 2 mm from remaining arm or torso, so the flood had no interior (3–7 faces per hole).
- B4 (18 mm conservative cut, short-chord split fill) is watertight (bound=0, nonman=3) but the left sail is still there and arms-up stretch rose to 59.8 mm. Rest-pose left sleeve rag remains. Right armpit close-up is fairly clean.
- The left remnant is a tongue attached along one mixed arm/torso loop in a tight rest-pose cleft. Delete+soap-film and patch-stitch either recreated a sail or broke manifoldness/stretch. A8 remains the best geometry: bound=0, stretch 31.0 mm, thigh starburst gone, topology/head/braid preserved, left tongue and a smaller right flap still visible.
- Continuing items 2–6 from work/m12/m12_a8.blend. Live candidate still M11 until a finished M12 exists. No writes to M1–M11.

## M12 result (2026-11-15, America/Chicago)
Geometry base is A8 (M11 topology + shrinkwrap of remnant verts to Maya-Nude). Left-tongue stitch (B–B4) was not accepted: every conservative cut+fill or Nude patch either recreated a sail or broke stretch/manifoldness. Arms-up stretch on the shipped mesh is 31.0 mm (same as A8; M11 was 30.2). bound=0, nonman=0, 32165 v, 60877 f. Head/braid/proportions kept. Left sleeve rag in rest and left (plus smaller right) arms-up sails remain. Left thigh starburst from M11 is gone.

Items 2–6:
- (2) Body albedo rebuilt from the restored flat skin (0.600, 0.369, 0.271) plus mild pore/noise (std 0.010, matched to the head high-pass ~0.0088). Head UV island kept pixel-identical to M11 (head-pad changed=0). Unused magenta padding filled so EXTEND is safe. Hard bake bands under chest/flanks/forearms/thighs and the hand-on-thigh dark patches are gone. Hands/cuffs tone-match the wrist.
- (3) Matching soft areolae painted in 3D (MayaAreola blended toward skin, ~13 mm core / 24 mm falloff) plus a short UV-seam dilate. They read as a pair. The left disk still has some blotchy UV-island irregularity at the border; the right is cleaner. Upper-chest dark specks are gone.
- (4) Mons/vulva repainted: clean skin, tight 9 mm soft midline shade, no purple-grey blotches. Sculpted closed cleft unchanged.
- (5) Knuckle volume: up to 2.64 mm along dorsal normals at MCP/PIP/DIP (watertight). Left dorsum crease: 93 verts filled up to 1.8 mm. REST is a relaxed curl. FIST/GRIP are improved over M11 but the fist still reads somewhat claw-like — the thumb does not fully wrap over the fingers (Mixamo thumb1 axes; a 12-variant grid was tested). Not claimed as a finished proper fist.
- (6) Real Mixamo clip `/workspace/ri-mixamo/clips/03_walking.fbx` retargeted in-place (48 common bones, local quaternions, no root travel — the first location-copy attempt threw the figure off camera). Walk sheet (contact L f7, passing f4, contact R f23, passing f17) in front and profile: a real walk, not the M11 bow-legged squat. Caveats: in-place so no hip bob or forward travel; planted feet sit a little high (~6–16 cm) because hips location was zeroed; the clip faces along X so front-camera views are a 3/4; the leftover left sleeve flaps during the walk.

Validator on M12.glb: 0 errors, 1 warning (NODE_SKINNED_MESH_NON_ROOT). No install.
Evidence: 74 files under evidence/m12_*.png (M11 views + each hand front/side/back at rest/fist/grip in clay and textured + clay shoulder/armpit close-ups front and arms-up + walk sheet).
Snapshots: maya_repair_candidate_M12.{blend,glb} (blend md5 2b0304a3, glb md5 7d163011). Live candidate updated to the same files. M1–M11 checksums verified intact (M11 blend still 430dc9b0, glb still 149d9c9b).

## M13 start (2026-11-15, America/Chicago) — from M12: isolated-block shoulder remesh, fist wrap, walk hip bob, left areola
- Source: M12 snapshot (blend md5 2b0304a3, glb md5 7d163011). Working copy: work/m13/m13_src.blend. Do not write M1–M12.
- (1) Shoulders: cutting/patching failed in M12. Rebuild both shoulder/armpit regions as an isolated block — generous region (upper arm to clavicle and lat), delete sleeve rag/sail first, voxel-remesh at fine resolution, smooth, decimate to neighbouring density, bridge back with matching loop counts, re-transfer weights from M12 with the armature off the stack. Targets: no sail or flap in rest or arms-up, stretch ≤ 31 mm, watertight.
- (2) Fist: wrap the thumb across the middle phalanges of the index and middle fingers (rotate thumb_01 / thumb_02 beyond Mixamo defaults, check intersections).
- (3) Walk: keep hip vertical motion, zero only horizontal root travel, re-render the sheet.
- (4) Clean the left areola UV-border blotch.
- Full evidence set, honest review. Validator. Do not send to Visual Mastery. No install.

### M13.B / B2 / C — isolated-block shoulder remesh (FAILED; geometry kept at M12)
- Source copy: work/m13/m13_src.blend (M12 snapshot, md5 2b0304a3). Official M12 files were never written.
- B: rag-delete + voxel remesh of a generous upper-arm-to-clavicle/lat block. Voxel remesh of an open surface produced a solid (inner+outer walls). The torso cut loop is tall and non-planar (163 verts, z-span ~0.20 m); cap-plane tests deleted thousands of “cap-like” faces and shredded the shoulders. Bridges then joined 163-vert loops to 3–6-vert junk ~37–40 mm away. Stretch 107.1 mm, boundary 1835. Rejected (work/m13/m13_b.blend).
- B2: 28 mm extruded plugs + Nude-normal skin extract still failed — the torso loop radius made the plug half-space delete ~half the remesh; extract left 235–446 cycles; bridges still 163→3. Stretch 107.7 mm, boundary 8169. Rejected (m13_b2.blend).
- C: delete sail and split the mixed arm/torso hole at the axillary folds. Flood through a 0.5× stretch threshold over-deleted (left 683 faces, right 345). Remaining holes were small all-arm loops (no A/T transitions, cannot split). Stretch fell to 27.3 mm (sail edges gone) but boundary 1179, 114 cycles, swiss-cheese arms; rags still visible. Rejected (m13_c.blend).
- Root causes still in force: rest-pose armpit cleft is 0.09–1.12 mm (finer than a safe voxel); voxel remesh of a surface patch becomes a solid; the generous torso loop is too tall/non-planar for cap/plug extraction; do not merge_by_distance in the rest cleft; do not data-transfer Nude weights on a wide region.
- Shipped M13 geometry is therefore unchanged from M12/A8: 32165 v, 60876 f, 93037 e, boundary=3, non-manifold edges=3 (pre-existing; same as M12), arms-up stretch 31.0 mm. Left sleeve rag and both arms-up armpit sails/flaps remain. Failed blends are not a ship base.

### M13.D — left areola, fist search, walk hip bob (on M12 geometry)
- (4) Left areola: 3D-disk repaint + 2-iter UV crack fill (49 texels) on work/m13/m13_basecolor.png (md5 151b754e, 2,613,185 bytes), packed from the PNG file (not Blender img.save). Head island left untouched.
- (2) Fist: 168-pose left-thumb search beyond Mixamo defaults. Winner Left t1=(20, 50, 50), t2=(60, 15, −10), t3=(42, 6, −4); distances to index/middle mid-phalanges 10.5 / 21.5 mm, scored penetration 0 (score 0.31). Right mirrored with zflip=False. Finger curl (55, 90, 70). Saved in work/m13/m13_hand_poses.json and packed into m13_d.blend.
- (3) Walk: retarget of /workspace/ri-mixamo/clips/03_walking.fbx, quaternion copy, horizontal hips travel zeroed, world-Z bob kept (amp 68.8 mm). First plant pass was a no-op: pose.location was keyed as if it were armature/world space, but Mixamo hips rest-local maps loc Y → world Z (loc X → world −Y, loc Z → world −X). D3 re-keyed from an empirical loc→world matrix and applied a constant world-Z plant of −9.5 mm. After plant: hips world z 0.4859–0.5547, foot z 0.0000–0.0609. Action name M13_Walk. Picks: contact_L f8, passing f4, contact_R f23, passing2 f17.

### M13.E / E2 — evidence, snapshot, walk-action restore
- Full evidence set, same views as M12, 74 files under evidence/m13_*.png including m13_walk_sheet.png (front+profile, four frames, ground plane at z=0 so contact is visible).
- First snapshot save dropped M13_Walk (use_fake_user was false after clearing the pose). E2 restored it from m13_d.blend with fake user, removed leftover FBX actions Layer0.001/.002 from the D3 re-import, and re-exported. Snapshot blend now contains M13_Walk (195 fcurves) + the historical Layer0 action already present in M12.
- Official glTF validator was not run: /workspace/tools/gv/v.js is present but its node_modules/gltf-validator install is missing, and this pass was not allowed to install. A structural parse of the GLB is valid glTF 2 (JSON+BIN, 1 skin, char_maya plus the same hidden helper meshes as M12, animations include M13_Walk).
- Live candidate left at M12 (shoulder gate failed). Not sent to Visual Mastery. No install. M1–M12 checksums verified intact.

## M13 result (2026-11-15, America/Chicago) — partial: walk and areola improved, shoulders and fist not met
Geometry is still M12. Isolated-block remesh did not produce a watertight, sail-free, ≤31 mm shoulder. Fist thumb is rotated past Mixamo defaults and scores closer mid-phalanx distances, but visually the thumb still sits beside the fingers rather than wrapping across the index/middle middle phalanges; some palm crumple remains. Walk now has a 68.8 mm hip bob, zero horizontal root travel, and feet planted on a z=0 ground plane (not the M12 in-place hover). Left areola is a softer disk than M12 but the border is still slightly blotchier/darker and less even than the right.

Snapshots (do not write M1–M12):
- maya_repair_candidate_M13.blend  md5 03c300632b7a5a18541ca4d7d4fe8e20  (99,400,436 bytes)
- maya_repair_candidate_M13.glb    md5 006bcccbbcd759c723e9b85634db1bd0  (34,330,616 bytes)
- work/m13/m13_e.blend             md5 a32f513f6665e624fe84328f828e2291
- work/m13/m13_basecolor.png       md5 151b754e39a53acd1d32bbd04dcd5084
- Live maya_repair_candidate.{blend,glb} still M12 (2b0304a3 / 7d163011).

Remaining defects:
- Shoulders (primary): leftover left sleeve rag/tongue in rest; both armpits still show sail/flap in arms-up (left worse, a torn hanging flap). Stretch stays 31.0 mm only because the M12 mesh was kept. Not watertight in the sense of a clean deltoid/armpit surface; mesh itself has the same 3 non-manifold / 3 boundary edges as M12.
- Fist: not a proper wrap. Thumb abducted beside the fist, not across the middle phalanges. Knuckle volume is the M12 sculpt; some faceting and palm intersection/crumple in close-ups. Hand-back evidence views are partly occluded by the hip at rest.
- Left areola: improved but the UV-border blotch is not fully gone; pair still not perfectly matched.
- Walk: planted and bobbing, but contact is more ball/toe than a flat heel-toe plant (min-z was a toe); source-clip finger poses are still splayed/odd during the walk.
- Official glTF validator not executed this pass (missing module, no install).
- Hidden helper meshes (m1_src, mh_base, etc.) still ride along in the blend/GLB, same as M12.

## M14 start (2026-11-15, America/Chicago) — wrap retopology from CC0 MakeHuman body
- Source: M13 snapshot (blend md5 03c30063, glb md5 006bcccb). Working copy: work/m14/m14_src.blend. Do not write M1–M13.
- Strategy change: local shoulder cut/patch/remesh failed 6+ times. Wrap a clean CC0 MakeHuman hm08 body (same base.obj as the M10 hands; female, closed-manifold) to Maya's rest pose, staged shrinkwrap (nearest surface, project for torso/limbs), excluding rag/sail faces and anything > ~8 mm off a Laplacian-smoothed copy of Maya, so the base's clean shoulders/armpits fill those areas.
- Keep Maya's head/braid, existing hands, and vulva region by bridging at neck, wrists, and groin (matching loop counts), or wrap those too if bridging fails. Proportions within 1 cm of Maya.
- Transfer weights from M13 with the armature off the stack. Bake M13 albedo by closest point. M13_Walk must play.
- Gates: watertight, no sail or rag in rest or arms-up, arms-up stretch ≤ 31 mm, M13_Walk plays.
- Install gltf-validator under /workspace/tools/gv (npm, allowed) and run it. Retry the fist (thumb_01 adduct further, thumb_02/03 flex, thumb crosses in front of index/middle mid-phalanges). Same evidence set, honest review. Do not install the character into the game. Do not send to Visual Mastery.

### M14.A (done before interruption) — MH align
- Source: M13 snapshot copied to work/m14/m14_src.blend. CC0 hm08 base.obj from mpfb, female + maxcup/maxfirmness morphs, body verts 0..13379 kept, scaled by 0.0599 on foot-to-neck span, translated to Maya hips/feet. Closed manifold, 13380 v, 13378 quads.
- A-pose MH faces the same way as Maya but is much wider (arms out, W 587 vs 310 mm) and the bust is shallow (ymax 0.027 vs Maya 0.131). Saved work/m14/m14_a.blend.

### M14.B / B2 / B3 / B4 (done before interruption) — pose + wrap FAILED visually
- B posed by rotating a too-generous arm capsule (4018 verts, 1717 extras from the torso). Shrinkwrap without a prior inflate collapsed the bust (dYmax −73 mm) and produced a crumpled envelope.
- B2 inflated 100 mm then wrapped to a Maya target with rag faces deleted (holes). Numeric proportions came in near the 1 cm gate (bust dYmax −9.8 mm) but the mesh is a faceted bag: arms gone, armpits not a clean MH cleft. The 100 mm inflate also never cleared Maya's bust peak (chest y max 0.126 vs 0.131).
- B3 (subdivide to 53k, skip head, same holed target) and B4 (closed de-ragged Maya target, flatten 11 rag verts onto a Laplacian smooth) look the same: watertight on paper, visually a crumpled sleeve. B–B4 are not a ship base.

### M14.C / C2 / C3 (2026-11-22, America/Chicago) — tighter pose is good; wraps still fail
- C: retightened the pose from m14_a (capsule radius 50 mm, no torso extras: 868 arm verts per side, UA ~32°, FA 58–67°). Legs only 4–7°. mh_posed in work/m14/m14_c.blend is a clean body, watertight, signed volume 0.010, facing the same way as Maya. Hands were sheared into ribbons by the forearm rotate (they will be replaced by Maya hands anyway). This pose is the best M14 intermediate.
- Maya-Nude.glb (maya-remake-retopo-v2, 527144 v) is a same-bind wrap target: all checked bone heads match at 0.00 mm, extents within ~2 mm of M13 Maya, and it has clean shoulders. Used as the wrap target from C onward; not kept in the work blends.
- C wrap (150 mm inflate of the whole body except head, then shrinkwrap to Nude) reported bust/chest/hip deltas ≤ 3 mm but visually is a faceted cape/bag. Cause: the unwrapped MH head (z≥0.82) and sheared hands stayed put while the body moved, stretching neck and wrist faces into a muumuu and a wing. Arms disappeared into the envelope.
- C2: partitioned BVH wrap (torso inflate + 350 mm limit, arms 60 mm, hands skipped). Arms all hit (median would have been fine) but the cape/wing remained; width deltas of +250–310 mm are those stretched wings, not a real torso.
- C3: deleted head (4276) and hands (785) first, then subdiv+inflate+wrap. 3668 torso verts missed a 250 mm Nude nearest (normals at the new holes shot them away). Result is a shredded T-shape with a chest hole and huge side lobes. Rejected. work/m14/m14_c3.blend is not a ship base.

Not started: neck/wrist/groin bridge of Maya head, hands, and vulva; weight transfer from M13; albedo bake; fist retry; M13_Walk check on a new mesh; evidence set; gltf-validator install/run; M14 snapshot. Live candidate left at M12. Do not write M1–M13. Do not send to Visual Mastery. Do not install the character into the game.

## M14 status (2026-11-22, America/Chicago) — wrap retopology not at gates
Best intermediate: work/m14/m14_c.blend object mh_posed (tight pose, clean MH body, sheared hands, shallow bust). All shrinkwrap attempts (B–B4, C, C2, C3) failed visually. Next wrap should start from mh_posed, delete head and hands, keep normals conservative (no 150 mm inflate on hole-adjacent verts), snap the remaining body to Maya-Nude with a tight distance cap, then bridge Maya's head/braid, hands, and vulva, transfer weights, bake albedo, and only then test stretch / walk / fist.

No maya_repair_candidate_M14.{blend,glb}. Live is still M12 (2b0304a3 / 7d163011). M13 snapshot is unchanged (03c30063 / 006bcccb). Gates not met: shoulders still unresolved, no watertight wrapped character, no evidence, no validator.


## M14.D / D2 (2026-11-22, America/Chicago) — two more wraps FAILED (budget exhausted)
User brief: wrap from m14_c.blend mh_posed; delete head/hands first; do not inflate near the holes; snap shoulders/armpits to Maya-Nude with a tight cap; then snap torso/legs/breasts to M13 so Maya's own shape wins; then bridge Maya head/braid, hands, and vulva. If the wrap fails twice more, fall back to cutting M13 at clean rings and replacing that region with remeshed Maya-Nude.

### Facing bug (root cause of D, fixed in D2)
MH imported/aligned with breast volume on −Y (Maya's back). Pre-wrap "bust" metrics that selected p.y>0 were measuring the flat back. A 180° rotation about world Z through Maya hips (−0.0057, −0.0248) puts breasts on +Y. This also swaps L/R (acceptable for a nearly symmetric wrap). Confirmed visually on d2_pre_front/back/side: front shows breasts and a neck hole, back shows buttocks, side agrees. Leftover ribbon-hand stubs remained attached at the wrists.

### D — failure 1 of 2
Deleted head/hands, no inflate on a 2-ring, Nude for shoulders (0 miss), M13 for body. Facing was still −Y, so breasts snapped to Maya's back. 2165/5802 body misses; bust dYmax −52.1 mm; leftover finger islands at |x|≈0.28 caused +277 mm width. Visually crumpled with wings. work/m14/m14_d.blend is not a ship base.

### D2 — failure 2 of 2
Same pipeline after the 180° flip. Pre-wrap facing is correct (d2_pre_*). Post-wrap stats: 8778 v, 8703 f, bound=154, vol=0.0248. Shoulders all hit Nude (1535/1535, p50 9.1 mm, max 40.4 mm). Body → M13 with 60 mm inflate / 100 mm cap: 4243 ok, 61 fallback, 2415 miss (36%). Bust dYmax −0.4 mm on paper, but the mesh is a shredded, faceted cape with arm wings (ribbon stubs + missed inflated verts). Hip dYmax −32.2 mm. Visually not a usable body (d2_mh_front, d2_both_front, d2_armpitL_mh). work/m14/m14_d2.blend is not a ship base. Wrap budget exhausted; went to the M13 Nude-region fallback.

## M14.E (2026-11-22, America/Chicago) — Nude-region fallback, first stitch not at gates
Plan: cut M13 at a clean ring around each upper arm and an armhole on the side chest just below the armpits; replace that sleeve with the matching Maya-Nude region; bake M13 albedo later; then weights, fist, walk, validator, evidence.

### E1 / E2 / E2b — cut placement
A face-predicate "shrug" (E1) covered the right region but produced a sawtooth boundary (8 loops). Planar bisects (E2) with a tilted proximal plane sliced the neck/jaw. E2b used nearly-vertical armhole planes (under-armpit more medial and lower) plus a neck cap at z=0.822 and a 100 mm bone-radius clamp. Rest preview (e2b_*) looks like short sleeves: left rag and right deltoid lump are inside the selection; breasts and head are kept; distal rings sit below the visible sleeve rag. Extra sliver loops remain (breast-side clip, rag intersection). The right side is not a clean 2-hole tube in every variant.

### E3 / E3b — first stitch (work/m14/m14_e3.blend) — NOT at gates, honest visual
Method: same E2b sleeve cut; extract the M13 patches; shrinkwrap unpinned interiors to Maya-Nude (cap 40 mm) with loops pinned; weld; data-transfer weights from a hidden maya_m13_src copy with the armature off the stack.

Results:
- Rest, right deltoid: clearly improved; the outer right sleeve lump is largely gone and the cap looks smooth.
- Rest, left sleeve rag: still present (torn crumpled patch on the mid-upper arm). Rag verts were already within 10 mm of Nude, so the rag-distance delete almost never fired (1 face on the left, 0 on the right). Snapping kept the rag topology and flattened it onto the arm.
- Right body hole was a single 338-vert loop (prox+dist connected), not two rings, so that sleeve was not fully detached.
- After weld: 34479 v, 63179 f, bound=21, nonman=51, loops=1, vol=0.0155. Not watertight (M13 was bound=3, nonman=3).
- All verts have weights (0 zero-weight). Arms-up stretch 86.3 mm (gate ≤ 31 mm) on a long left-shoulder edge.
- Arms-up (e3_au_*): both armpit sails/hanging flaps remain, left still worse. Not a ship.

Do not write M14 snapshot from E3. Live stays M12. M1–M13 untouched (m14_src still md5 03c30063). No VM, no install, no albedo/fist/walk/validator yet — geometry is not at the gates.



## M14.F (2026-11-22, America/Chicago) — two clean rings per side, Nude replace not yet run
User brief: from M13, cut each shoulder with two clean closed rings (mid upper arm + a torso/armpit loop outside the rag/sail zone, picked by geodesic distance rather than planes); confirm exactly two boundary loops per side; delete the region; extract the matching region from Maya-Nude by projecting those rings; remesh to M13 density; resample Nude boundaries to M13 loop counts; bridge; fair a 1–2 cm band; watertight check; weights from M13 with armature off; bake M13 albedo with a feathered edge; then gates (watertight, no sail/rag in rest or arms-up, stretch ≤ 31 mm). If that passes: fist, walk, validator, M14 snapshot, evidence. No install, no VM.

### What worked
- Mid-UA rings are winding-1 shortest loops around the arm shaft in a mid-arm slab (t_frac=0.78, L n=41, R n=44, 0 core-rag verts on the loop, mean radius 25–26 mm). A plane bisect is not used, so hanging rag is not sliced.
- Flood from the wrist, treating cycle verts as an impassable cut (not just cycle edges — chords were leaking). Distal arm+hand: L 2369 verts, R 2434 verts, bbox only on that arm.
- Torso/armpit ring is an iso-contour of geodesic distance grown from the mid-UA ring (sleeve growth). This guarantees a tube: the region has exactly two boundary loops once D is past the rag.
- Core rag/sail (rest vs Nude ≥ 5 mm or arms-up self-stretch ≥ 15 mm, no dilate; never compare posed Maya to rest Nude): L 124 verts, R 26. Growth-d max 118.8 mm (L) / 114.8 mm (R).
- Clean 2-loop winners (all core rag inside, loop itself not on rag, not on breast/neck): L=8 (D=125–160 mm), R=6 (D=135–160 mm). Preview used L D=135 mm (loops 41 + 97) and R D=145 mm (loops 44 + 101). Work: m14_f2b_loops.py, m14_f2b_loops.json, preview/f2b_*.png. M13 source not modified.

### Visual of the F2b preview
Front/back/side: short-sleeve cuts. Mid-UA rings sit below the leftover sleeve rag. The left torn rag is inside the orange region. Right outer deltoid lump is inside the blue region. Breasts, neck, and head stay on M13. Back coverage is a clean posterior deltoid cap. The yellow/cyan outlines are closed rings.

Caveat: the front-axilla cleft (between breast and arm) still looks mostly uncolored in f2b_armpitL/R. The torso loop is on the front of the deltoid / slightly on the side chest, and may not fully include the arms-up sail attachment on the lateral breast. A slightly larger D (still in the winner range) or a medially biased armhole would be safer before the delete. Tightest clean D is L=125 mm, R=135 mm.

### Not done
Nude extract (project M13 rings, remesh, resample to M13 counts, bridge, fair 1–2 cm), weights, albedo bake, gate renders, fist, walk, validator, M14 snapshot. Live stays M12. m14_src still md5 03c30063. No VM, no install.



## M14.F3 (2026-11-22, America/Chicago) — D=160 cut + Nude stitch is watertight at rest; arms-up gate fails

User asked to bias the torso loop medially / pick a larger D still in the winner range so the front armpit and lateral-breast sail attachment fall inside; reconfirm two loops per side; then project, extract, remesh, resample, bridge, fair, watertight, weights (armature off), feathered albedo, gates; only if gates pass: fist, walk, validator, M14 snapshot, evidence. Intermediates after each step. No install, no VM.

### F3a — pick D=160
F3a previews (f3a_D150/155/160_*, plus cleft/up cameras) reconfirmed the same winner ranges as F2b: L 125–160 mm (8), R 135–160 mm (6). F2b's L=135 / R=145 left the front axilla mostly uncolored. D=160 (largest clean winner) puts a medial tab under the left breast so the front axilla and lateral-breast attachment are inside the cut; the right side is as medial as the range allows (y max=0.029). Breast mounds and neck stay outside. Two loops per side: L 41+138, R 44+118. Work: m14_f3a_preview.py, m14_f3a_preview.blend, preview/f3a_D*.png.

### F3b — cut (m14_f3b_holed.blend)
From m14_src (official M13 copy). Hidden maya_m13_src kept (32165 v, weights+albedo source). Deleted 7279 sleeve faces. After delete: exactly 4 holes (138, 118, 44, 41) whose lengths match the loops; bound_e=341=sum of the four; the old M13 n=3 defect was in the deleted sleeve and is gone. 28688 v, 53588 f. Preview f3b_holed_* shows the left hole wrapping under the breast (front axilla included) and mid-UA cuts; breasts intact. Loops in m14_f3b_holes.json.

### F3c / F3c2 — project, extract, remesh, resample, bridge, fair (m14_f3c2_stitched.blend)
Maya-Nude.glb is a split-vertex soup (527144 v, 111554 components, 372k exact dups). A 1e-6 weld in memory yields one main body (~154k v, ~308k f). Do not write that weld back to the Nude file. After weld, corridor Dijkstra (12 mm around each M13 loop) produced simple closed Nude cycles (max projection 1.3–2.4 mm, centroids match). Flood by "component that touches both cycles": L 11405 / R 10104 interior verts, z in the shoulder band. Extracted patches saved in m14_f3c_extracted.blend (Nude purged).

Maya-Nude itself already has shallow shoulder holes (not remesh artifacts): L n=124 (axilla, span 54 mm, plane_rms 5.8 mm, surf offset ~0.1 mm), L n=11, R n=134 (back deltoid, span 49 mm), R n=53. These are missing-skin caps, almost coplanar with the surrounding surface, not deep armhole bowls. They were fan-filled on the dense patches (Laplacian on the new verts failed to tag, so the caps are unsmoothed fans; acceptable given the 0.1 mm offset). Then decimate-to-M13-density with the boundary pinned: L 4496 f, R 3390 f, still exactly 2 loops each. Resampled to M13 counts, snapped (UA rms 3.0/4.6 mm, torso 9.3/7.2 mm), welded 341/341 (miss=0), faired a 20 mm seam band (8 iters).

STITCH: 32172 v, 60905 f, 93079 e — essentially M13 density (M13 was 32165 / 60876). boundary_edges=0, boundary_loops=0, nonmanifold_edges=0, nonmanifold_verts=0, signed_volume=0.01592. **Watertight = True.** Intermediates: m14_f3c_extracted.blend, m14_f3c2_filled.blend, m14_f3c2_remeshed.blend, m14_f3c2_stitched.blend. The earlier m14_f3c_stitched.blend was the same stitch before filling Nude's pre-existing holes (4 leftover loops; not a ship base).

Rest visual (f3c2 / f3d_rest_*): left sleeve rag is gone; both deltoids read as smooth muscle; back and side are clean; the left axilla through-hole is closed (surface present under fill light in f3d_rest_upL). Remaining rest nits: slightly faceted remesh on the arms, a small dark dent at the left front deltoid/chest junction, unsmoothed Nude hole caps, torso snap rms up to 9 mm so the seam may have a mild wrinkle.

### F3d — weights; arms-up gate fails
Body verts on the stitched mesh already had their M13 weights. New patch ~3404 verts needed weights.

- F3d (m14_f3d_weights.blend): DATA_TRANSFER POLYINTERP_NEAREST from full maya_m13_src (includes the old rag sleeve), armature muted, then cap-4 on the whole mesh (11725 verts had >4 influences — do not reuse this file as a body-weight source). Arms-up stretch **142.8 mm** at the left deltoid. AU renders (f3d_au_*): shredded flaps and sails under both arms.
- F3d2 (m14_f3d2_weights.blend): neighbor-flood from the M13 seam rings only (kept body weights untouched, 80 Jacobi iters, cap-4 on the patch). Arms-up stretch **197.4 mm** on a 0.5 mm sliver edge. AU renders (f3d2_au_*): thin string sails from the lateral breast / side chest to the upper arm on both sides. Rest geometry is still clean; the fail is deformation.
- F3d3: attempted DATA_TRANSFER of Maya-Nude's own Mixamo weights onto the patch only (the patch is remeshed Nude surface, same 55-bone bind, 54 name-overlap). After weld, applying DT from 154k Nude stalled under box memory pressure (other agents' r22 Blender jobs; ~0.9 Gi available; our process was still at ~400 Mi RSS after 5+ min). Job was stopped. Not completed.

### Gates (honest)
- Watertight at rest: **PASS** (0 bound, 0 nonmanifold).
- No sail/rag at rest: **largely pass**, with the nits above. No leftover sleeve rag.
- Arms-up stretch ≤ 31 mm: **FAIL** (143–197 mm).
- No sail/rag in arms-up: **FAIL** (breast-to-arm strings / shredded flaps).
- Therefore: no albedo bake completion, no fist, no walk, no validator, **no M14 snapshot**. Live stays M12. m14_src still the official M13 copy. M1–M13 not written. No install, no VM.

### Useful next
The rest stitch is worth keeping (m14_f3c2_stitched.blend). The open problem is skinning the new sleeve so arms-up does not stretch a path from the lateral breast to the arm. Nude's own shoulder weights are the most promising source (same bind, clean shoulders) but the transfer must be from a *shoulder-only* extract, not the full 154k mesh, and must run when the box has more than ~1 Gi free. Alternatively, interpolate weights by parameterized sleeve distance between the two M13 rings (UA ring = arm bone, torso ring = chest/shoulder/spine) rather than a graph flood, and collapse sliver edges (<1 mm) in the remeshed patch first.



## M14.F3e (2026-11-22, America/Chicago) — Nude-shoulder weight source; arms-up still fails

From m14_f3c2_stitched.blend (watertight rest stitch). One Blender at a time; RAM checked first (4–11 Gi available). No full Nude in the weight session.

### Shoulder extract (m14_f3e_nude_shoulder.blend, 3.3 MB)
Welded Maya-Nude in memory (1e-6), kept verts within 50 mm of the D=160 cut zone (loops + arm bones). 33750 v, 66299 f, 54 Mixamo groups, 0 empty weights, no textures. Bbox x=(-0.131,+0.105) y=(-0.137,+0.119) z=(+0.572,+0.851). This is larger than “a few thousand” verts because Nude is dense; it is still ~5× smaller than the welded body and DT from it took 0.12 s.

### Geometry (m14_f3e3_geom.blend) — keep this, not f3e2
- Uncapped shrinkwrap + collapsing 352 sliver edges (<0.4 mm) in F3e2 destroyed watertight (bound=14, nonman=21) and flared the shoulders. Do not use m14_f3e2_*.
- F3e3 restarted from f3c2: light relax (3×0.22, then 2×0.15) and shrinkwrap with an 8 mm move cap (924 then 986 verts moved, mean 4.0 / 1.0 mm; verts >8 mm from Nude were skipped). Still watertight: 32172 v, 60905 f, bound=0, nonman=0. Rest clay (f3e3g_rest_*, f3e5_rest_sh) still shows clean deltoids and no left sleeve rag. The small dark nick at the left front deltoid/clavicle remains. Faceting is only slightly improved.

### Weights
DATA_TRANSFER POLYINTERP_NEAREST from nude_shoulder onto the patch, armature off; blend with M13 over a 20 mm seam; normalize; 3 smooth iters on the patch only.

First transfers missed 80 new seam verts: they sat on the mid-UA loops, were classified as “kept” (nearest M13 vert is a cycle vert, not sleeve interior), and had only the leftover `interior` group — no Mixamo weights. Adjacent distal-arm verts (Arm 0.52 + ForeArm 0.48) flew up in arms-up and stretched those 0.5 mm slivers to **197 mm**.

F3e4 added those 80 verts to the patch and re-transferred. Stretch fell to **102 mm**. Remaining worst edges were mixed (kept/patch) at the mid-UA cut: kept verts correctly Arm+ForeArm, but nearby patch verts had come back from Nude DT with Spine1/Spine2 as high as 0.49 (nearest-hit on the shoulder extract was landing on chest/back). F3e5 copied distal-arm weights onto patch verts within 25 mm of the UA loops and smoothed that band. Stretch **89.8 mm**.

A breast-side “tag by stretch, relax toward Spine2/shoulder” pass was tried; the actual high-stretch verts were at the mid-UA seam (skipped as distal arm), and the tag instead picked mid-back Spine verts. That pass did not move the maximum.

### Gates (honest)
- Watertight at rest: **PASS** (f3e3_geom and later weight blends).
- No sail/rag at rest: **largely pass**; left front deltoid nick remains.
- Arms-up stretch ≤ 31 mm: **FAIL** (89.8 mm, 1197 edges >10 mm).
- No sail/rag in arms-up: **FAIL** (f3e5_au_front: left arm still drawn out, right under-arm web).
- Therefore no albedo, fist, walk, validator, or M14 snapshot. Live stays M12. m14_src still md5 03c300632b7a5a18541ca4d7d4fe8e20. M1–M13 not written. No install, no VM.

### Keep / skip
Keep: m14_f3c2_stitched.blend (rest stitch), m14_f3e_nude_shoulder.blend (small weight source), m14_f3e3_geom.blend (watertight capped shrinkwrap). Best failed AU attempt: m14_f3e5_weights.blend. Skip: m14_f3e2_*.

### Useful next
The rest stitch is still the right geometry. The remaining AU failure is a weight discontinuity in the new sleeve, especially near the mid-UA: Nude POLYINTERP_NEAREST on the 5 cm extract is assigning Spine weights to mid-arm verts. Next should bind the patch by a sleeve parameterization (UA ring = Arm/ForeArm, torso ring = Shoulder/Spine2) or bone heat on the patch only, then smooth across both seams — not another wide DT from the whole shoulder extract.

## M14.F3f–F3i (2026-11-24, America/Chicago) — sleeve parameterization; stretch can pass, sails still fail

Continued from m14_f3e3_geom.blend. One Blender at a time (waited out other box jobs). m14_src untouched.

### Calibration
M13 (maya_m13_src, unparented from the Armature, vertex groups on) has arms-up stretch **30.96 mm**, all of it inside the old sleeve; **0 mm** outside the sleeve. Buckets: 6 edges in 25–31 mm, none above 31. That is the real bar, and it matches the historical 31 mm gate.

Posing the nude_shoulder extract on Maya's armature is **not** a valid Nude calibration. A left-shoulder probe on M13 moves 124 mm in the same pose; the same region on the extract moves 1.9 mm, while a handful of interior edges still report 166–193 mm strings. Those numbers are a bind mismatch (and cut-rim/sliver effects), not Maya-Nude's own shoulder stretch. Do not use them as a gate.

### Binding attempts
- **F3f** (already on disk from the interrupted 2026-11-22 session, not previously logged): harmonic t from torso ring (0) to UA ring (1), 3D kNN of adjacent M13 ring weights, Shoulder peak only on the top of the deltoid, 5-iter seam smooth. Stretch **40.16 mm**. Rest clay clean. Arms-up still has a left under-arm flap and bilateral rear sails. M13 calib in that run was broken (parented mesh, 0 mm reported).
- **F3f2 bone heat** on the patch with rings pinned: **98.4 mm**. Worse. Skip.
- **F3g**: angular ring interpolation plus an aggressive "sleeve factor" (boost lift when close to the arm axis) and a lag-correct that also pulled back toward pinned seam verts. Initial 64 mm; one mid-iter hit 34 mm, then bounced to **53.69 mm** because the pull-back copied Spine/LeftUpLeg onto the patch and fought the lift. Under-arm views are crumpled. Skip as a weight base.
- **F3h** (from f3e3_geom again): angular interpolation, modest body-bone fade, Shoulder peak around the whole sleeve muted at the torso seam, **UpLeg/Hips/Hand/etc. banned on the patch**, rings pinned, 3-iter seam smooth. Initial (and final) stretch **26.97 mm** — under the gate and under M13's 30.96 mm. 0 edges >31 mm; 1 edge in 25–31 mm; 881 edges >5 mm (M13 had 882). Outside the patch: 0 mm. Still watertight (32172 v, 60905 f, bound=0, nonman=0). Rest clay still clean (small left front deltoid/clavicle nick remains; faceting only slightly improved).
- **F3i**: targeted lag-vs-Shoulder/Arm lift on f3h, best-so-far, keep ≤31 mm. Only a handful of low-t chest-adjacent verts were above the lag cutoff. Stretch **26.40 mm**. Silhouette essentially unchanged.

### Gates (honest)
- Watertight at rest: **PASS** (f3e3_geom and f3h/f3i weight blends).
- No sail/rag at rest: **largely pass**; left front deltoid nick remains.
- Arms-up stretch ≤ 31 mm: **PASS on the number** (F3h 26.97 mm, F3i 26.40 mm). Worst F3h/F3i edges are at the mid-UA seam (Arm+ForeArm vs Arm+ForeArm+a little Shoulder), not the hanging sheet.
- No sail/rag in arms-up: **FAIL**. f3h/f3i_au_front and _cleftL still show a left under-arm flap; _au_back still has bilateral rear sails; _au_underL is a crumpled web between breast and arm. The sheet folds rather than stretching any edge past 31 mm, so the stretch gate can pass while the silhouette still fails.
- Therefore no albedo, fist, walk, validator, or M14 snapshot. Live stays M12. m14_src still md5 03c300632b7a5a18541ca4d7d4fe8e20. M1–M13 not written. No install, no VM.

### Paths and md5s
- work/m14/m14_src.blend  03c300632b7a5a18541ca4d7d4fe8e20  (unchanged official M13 copy)
- work/m14/m14_f3e3_geom.blend  558c2b0aeaf7c9c6d808bd40074bf609  (watertight geom base)
- work/m14/m14_f3h_weights.blend  8e048247fc6372d9b90fc05bcb45dd45  (best stretch, 26.97 mm)
- work/m14/m14_f3i_weights.blend  4b4c0698d56e250a09d6b886b63ae7b6  (26.40 mm, same visual failure)
- Previews: work/m14/preview/f3h_*.png and f3i_*.png (also f3f_* from the earlier session)
- Scripts: work/m14_f3f_sleevew.py, m14_f3f2_heatw.py, m14_f3g_sleevew.py, m14_f3h_sleevew.py, m14_f3i_saillift.py

### Keep / skip
Keep: m14_f3c2_stitched.blend, m14_f3e_nude_shoulder.blend, m14_f3e3_geom.blend, m14_f3h_weights.blend (best numeric weights). Skip: m14_f3e2_*, m14_f3f2_weights.blend (heat), m14_f3g_weights.blend (UpLeg bounce).

### Useful next
The rest stitch is still the right geometry, and F3h shows the 31 mm stretch number is achievable. The remaining failure is visual: the long torso loop (especially the "down" sector — Left mean Shoulder only 0.10, rest Spine/Spine1) sits close in geodesic t to the whole axilla collar, so parameterization leaves that collar Spine-heavy. In arms-up it hangs and folds (web/sail) instead of stretching past the gate. Next should lift the axilla-floor and rear-collar of the *patch interior* (not the medial breast, not the pinned torso ring) toward Shoulder/Arm, driven by a silhouette or folding metric, and re-check both the 31 mm cap and the under-arm / rear clay. Do not reintroduce UpLeg/Hips, and do not use another aggressive whole-sleeve u-boost like F3g.

## M14.F3j (2026-11-24, America/Chicago) — fold/sheet lift and taut shape key; sails remain under the 31 mm cap

From m14_f3h_weights.blend (26.97 mm, visual sails). One Blender at a time when possible; other box jobs were waited out between runs. Don'ts respected: no medial-breast lift, torso/UA rings pinned, no UpLeg/Hips on the patch, no F3g whole-sleeve boost. m14_src untouched. No M14 snapshot.

### Nick
A first shrinkwrap of the whole left-deltoid window toward Nude (448 verts, 6 mm cap) was too broad — Maya's deltoid is more muscular than the extract. Discarded (m14_f3j_nick.blend / m14_f3j_weights.blend). Restarted from f3h: tight window, only local pits vs the Maya neighborhood, 3 mm then 2.5 mm cap. 20 + 65 verts, mean ~1.7–1.8 mm, still watertight. Rest shoulder silhouette is preserved. The small dark faceted nick on the left front deltoid is reduced but still visible in f3j3b_rest_upL.png.

### Fold / sheet metrics and weights
In arms-up, high-confidence creases (posed dihedral inverted or much sharper than rest) plus breast-to-arm and cavity rays, restricted to the axilla-floor / rear-collar *patch interior* (1607 allowed verts; medial chest skipped). Baseline: ~317 crease edges, 22 sheet verts, 337 tagged; 120 ray hits.

Lifting those verts toward Shoulder/Arm at k≈0.16–0.28 pushed stretch to **32.13 mm** (2 edges over 31) and was reverted. A milder k≈0.08–0.14 stayed under the cap but increased crease count and was also reverted. Weights alone cannot remove the sail under 31 mm.

### Shape keys
A Laplacian uncrumple of tagged verts (f3j2_corr, drivers on LeftArm/RightArm ROT_X) cut crease edges 317→225 and sheet verts 22→15, stretch still 26.97 mm. The hanging sheet stayed in the cavity (smoothing does not lift a bag).

A taut-sleeve key (lerp of posed torso-ring and UA-ring positions, plus a slight inset toward the shoulder joint) is the better correction. Hang vs that target started at mean 13.7 mm / max 46.1 mm (626 verts >15 mm). At influence 0.65, hang fell to mean 5.9 mm / max 23.8 mm (138 verts >15 mm) with stretch **29.13 mm** (under the cap). Influence 0.80 reached 31.03 mm and was rejected. The 35 mm posed-space clamp is what leaves the remaining 23.8 mm hang. Visual sails are smaller in metric but still obvious.

### Gates (honest)
- Watertight at rest: **PASS**.
- No sail/rag at rest: **largely pass**; left front deltoid nick still visible in the up-close clay.
- Arms-up stretch ≤ 31 mm: **PASS** (F3h/F3j2 26.97 mm; best taut key 29.13 mm).
- No sail/rag in arms-up: **FAIL**. f3j3b_au_front and _cleftL still show a left under-arm flap; _au_back still has bilateral rear sails; _au_underL and _au_underR are still a crumpled web between breast and arm.
- Therefore no albedo, fist, walk, validator, or M14 snapshot. Live stays M12. m14_src still md5 03c300632b7a5a18541ca4d7d4fe8e20. M1–M13 not written. No install, no VM.

The leftover hang (138 verts still >15 mm below the taut target, and any further lift or a 0.80 key) is what would cross the 31 mm cap. The D=160 patch has more axilla-floor area than can rise with the arm without stretching some edges past the gate.

### Paths and md5s
- work/m14/m14_src.blend  03c300632b7a5a18541ca4d7d4fe8e20
- work/m14/m14_f3h_weights.blend  8e048247fc6372d9b90fc05bcb45dd45  (best numeric weights, no shape key)
- work/m14/m14_f3j2_weights.blend  bd393f09f40bcbdd337383ed54b19b25  (conservative nick + F3h weights)
- work/m14/m14_f3j3b_corr.blend  2188fbd2e58d9d97270c84e72fc25af7  (taut shape keys @ 0.65, 29.13 mm; best AU attempt)
- Previews: work/m14/preview/f3j2_*.png (laplacian key) and f3j3b_*.png (taut key). Skip f3j3_* (search picked a weak 0.20 influence) and the over-shrinkwrapped f3j_nick/f3j_weights.

### Keep / skip
Keep: f3c2 stitch, f3e nude-shoulder, f3e3 geom, f3h weights, f3j2_weights, f3j3b_corr. Skip: f3e2_*, f3f2 heat, f3g, f3j_nick, f3j_weights, f3j3_corr (weak alpha).

### Useful next
Reduce *rest* axilla-floor surface area on the patch (a careful inward relax toward the arm axis / rest taut lerp, without pinching the breast or breaking watertight), then a smaller taut key may finish the silhouette under 31 mm. Pulling the remaining 138 hanging verts the rest of the way with the current area is what hits the cap. Do not raise the gate to sneak a 0.80 key through (31.03 mm).


## M14.F3k / F3l — shipped-clip test + rest axilla relax (2026-11-24, America/Chicago)

Work on copies only. No official snapshot. Live stays M12.

### (1) Is full arms-up a pose the game uses?

Elevation here is the world-space angle between the Arm bone (head→tail) and world down (0,0,−1): 0 = hanging, 90 = T-pose, 180 = straight up. Maya's rest is an A-pose (L 19.0°, R 17.3°). The historical AU stress test (LeftArm −80°, RightArm +80°, shoulders ±10°) measures **107° elevation, 89.9° from rest, 29.13 mm stretch** — under 120°, not above it.

**There is no 21-clip rifle/dating gameplay pack for Maya on this box.** Creamy Chronicles currently ships Valerie with five clips (`idle/walk/run/aim/fire` at `project2/mixamo/anims`). Maya's official M12/M13 candidate GLBs pack 21 actions, but they are diagnostic repair poses + `M13_Walk` + a leftover Mixamo `Layer0` (the same walk). No dating-sim FBX pack was found. Drive zips were left alone as requested.

The 21 packed diagnostic actions on `f3j3b_corr` / `m14_src` are **rest-keyed on both frames** (arm euler 0 at frame 1 and 2). They do not actually pose the arms. The intended authoring tables (frame 2) were therefore applied directly.

Clip-by-clip at each clip's max arm-raise frame, on `m14_f3j3b_corr.blend`:

Intended diagnostics (authoring tables):
- diag_arms_up: elev 107.0° (L 105.1 / R 107.0), fromRest 89.9, stretch **29.13 mm, pass 31 mm**. Under/rear clay still show the left flap, bilateral rear sails, and a crumpled under-arm web. Images: `work/m14/preview/clips/I_diag_arms_up_{front,back,underL,underR}.png`
- diag_arms_forward: elev 66.8°, stretch **17.14 mm, pass**. Front/underarm much cleaner than AU. `I_diag_arms_forward_*.png`
- diag_headturn: arms at rest, stretch 9.31 mm (neck), pass
- diag_fist / diag_grip / diag_open: arms at rest, stretch 0, pass (finger poses only in the intended tables)
- diag_legs_walk: arms at rest, stretch **36.99 mm, 3 edges >31 mm, fail** (leg/hip, not the shoulder patch)
- diag_legs_spread: arms at rest, stretch **32.17 mm, 1 edge >31 mm, fail** (same)

Packed official 21:
- All `diag_*` and `diag_*.001/.002`: elev 19° (rest), stretch 0 — the stored actions never leave rest on the arms.
- `M13_Walk` and `Armature.001|mixamo.com|Layer0` (same walk): **max elev 99.0° at frame 18** (L 50.0 / R 99.0), fromRest 82.2, stretch **21.12 mm, pass 31 mm, not past 120**. Front is a believable walk; **the back still shows a rear sail on the raised right arm**. Images: `clips/A_M13_Walk_*.png`

Game rifle clips (local-quaternion retarget, same method as official M13_Walk; Maya is A-pose-skinned, Mixamo FBX is T-pose bind — caveat noted, but the resulting poses are recognizable rifle idle/walk/run/aim/fire). A first world-matrix copy exploded the mesh (`C_rifle_*`); ignore those. Trust `D_rifle_*`:
- rifle_idle: elev 37.7° f=23, stretch **27.85 mm, pass**. Front/back relatively clean. `clips/D_rifle_idle_*.png`
- rifle_walk: elev 88.3° f=4, stretch **32.12 mm, 6 edges, fail**. Front shows an under-arm flap on the raised arm. `clips/D_rifle_walk_*.png`
- rifle_run: elev **110.9°** f=19 (L 71.3 / R 110.9), fromRest 107.4, stretch **40.58 mm, 8 edges, fail**. This is *at or slightly above* the 107° AU stress test. Front and back show a crumpled sail on the high arm. `clips/D_rifle_run_*.png`
- rifle_aim: elev 100.5° f=1, stretch **42.75 mm, 15 edges, fail**. Back and under-L show a hanging faceted bag in the axilla. `clips/D_rifle_aim_*.png`
- rifle_fire: elev 100.6° f=6, stretch **42.77 mm, 15 edges, fail**. Same family as aim. `clips/D_rifle_fire_*.png`

None of these gameplay or walk poses go past 120° elevation. Rifle run (110.9°) and aim/fire (~100.5°) sit in the same band as the historical AU (107°). Those clips are **not visually clean** and **fail the 31 mm cap** (except idle). Therefore AU is **not** demoted to a mere stress test, and this pass does **not** proceed to albedo / fist / walk / validator / M14 snapshot.

JSON: `work/m14/m14_f3k2_clip_results.json` (packed + intended; rifle replay in that file is the broken frame-1 world copy — superseded by `work/m14/m14_f3k4_rifle_results.json`).

### (2) Rest-pose inward relax of the axilla floor + smaller taut key

From `m14_f3j2_weights.blend`: 3 mm-capped inward lerp of 969 floor verts toward the rest torso/UA chord, then taut-key search at alpha 0.25–0.65.

Rest slack was 23.60 mm mean / 58.38 mm max; after the 3 mm cap it was still 23.51 / 55.72 — the bag is far larger than a 3 mm move. Watertight (bound=0, nonman=0).

Best under the cap was still alpha 0.65: stretch 28.50 mm, hang_mean 6.3 mm, hang_max 26.8 mm, n>15 = 199. f3j3b remains better on hang (5.9 / 23.8 / 138) and is only 0.63 mm worse on stretch (29.13). AU clay on f3l is still a crumpled under-arm web and bilateral rear sails, essentially the same silhouette as f3j3b; rest under-arm clay picked up a darker faceted pit from the small inset. **Keep f3j3b_corr.** A much larger rest relax would be needed to actually shorten the floor, and that risks pinching the breast.

Deltoid nick shading (normals + local smooth) was not applied: we did not proceed to a snapshot, and the leftover faceting is still visible on `f3j3b_rest_upL.png`.

### Gates
- Shipped-clip 31 mm + clean underarm/rear at max raise: **FAIL** on rifle walk/run/aim/fire and on M13_Walk (visual rear sail even though walk stretch passes).
- Historical AU past 120° as a non-gate: **not granted** — AU is 107°, and rifle run reaches 110.9°.
- Therefore no albedo, fist, walk evidence, validator, or M14 snapshot. Live stays M12. m14_src unchanged. M1–M13 not written. No install, no VM.

### Paths and md5s
- work/m14/m14_f3j3b_corr.blend  2188fbd2e58d9d97270c84e72fc25af7  (kept)
- work/m14/m14_f3l_relax.blend  21b634692805225c78411a7e07f80291  (relax geom only)
- work/m14/m14_f3l_corr.blend  435b304ef8100c7e9ffaf3b3908672f2  (relax + taut 0.65; not better)
- Previews: work/m14/preview/f3l_*.png and work/m14/preview/clips/{I_,A_,D_}*.png. Ignore C_rifle_* (exploded world-copy).

### Keep / skip
Keep: previous keep list, plus f3l_relax / f3l_corr as a documented attempt, not as the candidate. Candidate stays f3j3b_corr.


## M14.F3m — B14 swing-align rifle compare vs M12/M13/Nude (2026-11-24, America/Chicago)

Work on copies only (`eval_m12.blend`, `eval_m13.blend`). Official M12/M13/live and m14_src were not written. No M14 snapshot.

### Retarget
Valerie's 5 rifle clips retargeted with Bianca `b14_clips.py`: world-delta from source rest, swing-align of target rest bone Y to source rest bone Y (A-pose skin vs T-pose FBX), scaled in-place hips, run arm abduction 14°. Same method and frames on f3j3b_corr, live M12 (identical bytes to official M12), official M13, and Maya-Nude.glb (55-bone Mixamo skin, welded 1e-6: 527144 → 154654 verts). Nude rest elevation matches Maya (L 19.0° / R 17.3°), so it is also A-pose-bound; swing-align is equally required. Hip height ratio on Nude was 0.644.

Max arm-raise elevations were identical on all four subjects (retarget is consistent):
idle 37.8°, walk 32.8°, run 81.5° (L 81.5 / R 38.3), aim 61.4°, fire 61.3°. None past 120°.

### Stretch table (mm) and edges >31 mm

| clip | f3j3b | M12 (live) | M13 | Maya-Nude |
|---|---|---|---|---|
| idle | 71.1 (195) | 101.7 (267) | 101.7 (267) | 296.1 (1276) |
| walk | 75.6 (241) | 105.7 (287) | 105.7 (287) | 296.7 (1493) |
| run  | 76.9 (267) | 104.7 (303) | 104.7 (303) | 318.9 (1309) |
| aim  | 68.4 (219) | 106.1 (333) | 106.1 (333) | 295.0 (1419) |
| fire | 68.7 (219) | 106.3 (334) | 106.3 (334) | 292.8 (1423) |

M12 and M13 are numerically identical. Both fail 31 mm worse than f3j3b on every clip (~30 mm more stretch, more edges). The patch is not the regression; the baseline already fails the old 31 mm gate on shipped clips. Nude's ~300 mm is not a useful bind baseline — the posed mesh spikes and slivers.

### Visual
Close-ups and portrait fronts (70 mm @ ~2.55 m, figure ~60–67% of frame):
- Run/aim/fire: M12/M13 show the old sleeve rag and a hollow under-arm tunnel. f3j3b replaces that with a crumpled patch sheet / rear sail. Different failure, similar or slightly better solidity; **not clearly worse**, **not clean**.
- Idle (the most common pose): both f3j3b and M12 still show a messy dark under-arm at this distance.
- Nude run/aim fronts and under-L explode into sliver sheets at the shoulder. Raw Maya-Nude.glb is not a cleaner drop-in.

Game-distance shots used the game's 45° vertical FOV and a (2.6, 1.9, 4.4) Y-up start-cam mapped into this Z-up file. The figure is only ~20% of frame height (~146 px); armpit quality is not resolvable there. Tactics framing in `app.js` is even farther (board fit, d searched from 4–60). Contrast-stretched copies are in `preview/cmp/contrast/`.

Images: `work/m14/preview/cmp/{f3j3b,m12,m13,nude}_{idle,walk,run,aim,fire,rest}_{front,back,underL,underR,game34,gameBack}.png`

JSON: `work/m14/m14_f3m_compare.json`

### Decision
Proposed gate: "no worse than baseline in shipped clips, and visually clean at game camera distance."
- No worse than M12/M13: **yes** on stretch (better) and close-up visuals (no worse).
- Visually clean at a readable character framing: **no** (idle/aim/run/fire still show under-arm/shoulder mess). Far start/tactics cameras hide it only because the figure is small.
- Therefore **no** albedo / fist / walk / validator / M14 snapshot. Live stays M12. Candidate stays `m14_f3j3b_corr.blend`.
- Cleanest alternative is not raw Maya-Nude (worse). Next work should stay on the patch (a much larger rest-area reduction than the 3 mm F3l cap) or a welded, *re-weighted* Nude torso, not the donor's existing bind.

### Paths
- Official M12 / live `maya_repair_candidate.blend` md5 `2b0304a3b203f08c9ccfe2c44bce8729` (untouched)
- Official M13 / m14_src / f3j3b_corr untouched
- Work copies only: `work/m14/eval_m12.blend`, `work/m14/eval_m13.blend`

## M14.F3n — upper-body Robust Skin Weights Transfer (2026-11-24, America/Chicago)

Work on copies only. Official M12/M13/live and m14_src were not written. No M14 snapshot. Taut shape keys were cleared for this experiment (they were computed from the old LBS). Script: `work/m14_f3n_reweight.py`. One Blender process.

### Method
Abdrashitov-style transfer on f3j3b's upper body (Spine1, Spine2, Neck, Shoulders, Arms, ForeArms): closest-point (BVH + barycentric) with distance and normal gates, Laplacian inpaint of unmatched verts (pinning Head/Hand/leg seam verts), Laplacian smooth, renormalize, cap 6 influences, ban Hips/leg leakage onto the transfer region. Head, hands and legs kept from the f3j3b/M13 bind (classify: keep if dominant or ≥0.55 keep-bone weight; 8195 transfer / 23977 keep / 478 seam pins).

Donors:
- **val** — Valerie r22 (`char_valerie_tripo_nude_r22.glb`, mesh `state_nude_tripo_mesh`, 76770 v). Similarity (Umeyama) on 14 torso/leg/head/shoulder bones: scale 0.5379, RMS 452.1 → 40.1 mm. Valerie rest elev L 38.3° / R 35.8° vs Maya 19.0° / 17.3°; Maya was posed to donor rest for correspondence (weights written back to rest vertex indices). Extra Valerie bones remapped (jaw/HeadTop_End→Head, ForeArmTwist→ForeArm, breast jiggle→Spine2, glute jiggle→Hips, weapon_r→RightHand). Match rate: 4314/8195 (52.6%); dist_reject 645, nrm_reject 3236 at 35 mm / n·n ≥ 0.25.
- **m13d** — official M13 body appended (32165 v, same A-pose bind, no alignment). Match: 5765/8195 (70.3%); dist_reject 0, nrm_reject 2430 at 25 mm / n·n ≥ 0.2.
- **heat** — optional Blender `ARMATURE_AUTO` bone heat on the transfer verts only, then light smooth. (True voxel/geodesic heat is not in vanilla 4.2.)

Rifle eval: B14 swing-align, same 5 clips, same max-elev frames as F3m. Portrait cameras at ~60% frame height (measured 59.5–66.5% on portF/portB). AU stress reported, not a gate. Stretch must be ≤ f3j3b per clip (idle 71.09, walk 75.61, run 76.91, aim 68.36, fire 68.70 mm; 0.50 mm slack).

### Stretch table (mm) vs f3j3b bar

| clip | bar (f3j3b) | val | m13d | heat |
|---|---|---|---|---|
| idle | 71.09 | 85.18 FAIL | 66.48 OK | 436.40 FAIL |
| walk | 75.61 | 77.86 FAIL | 68.73 OK | 422.33 FAIL |
| run  | 76.91 | 106.80 FAIL | 82.92 FAIL | 601.40 FAIL |
| aim  | 68.36 | 96.54 FAIL | 74.82 FAIL | 590.41 FAIL |
| fire | 68.70 | 96.84 FAIL | 75.22 FAIL | 591.82 FAIL |
| AU (report) | — | 52.71 | 45.12 | 239.79 |

Elevations match F3m on every subject (idle 37.8°, walk 32.8°, run 81.5°, aim 61.4°, fire 61.3°, AU 107.0°).

### Visual (portrait ~60% + underarm close-ups)
- **val:** rest is intact. Every rifle pose shatters the shoulder/underarm into spikes and inverted shards; aim back shows an exploded upper back and scooped rear. Transfer is unusable. Cause is not a loose threshold typo: 40 mm residual after a 0.54 uniform scale shows Valerie and Maya do not share proportions, so closest-point maps armpit/shoulder verts to the wrong donor locations; inpainting 3881 unmatched verts from those hits made it worse. Loosening the gates would likely add more bad correspondences, not fix it.
- **m13d:** body stays in one piece. Idle/walk beat f3j3b on stretch, but run/aim/fire miss the bar by 6–7 mm. Visually this is the same family as f3j3b/M13: dark under-arm webs, a crumpled breast–arm sheet, and a rear sail on aim/idle backs. Expected — the M13 donor is the old sleeve-rag bind, copied onto the slightly different patch topology (2430 normal-rejected verts inpainted).
- **heat:** exploded (detached arm, torso sheets, 400–600 mm stretch). Discard.

### Decision
No candidate passes both the stretch bar and a clean underarm/shoulder/back at camp-hub framing. Therefore **no** nick / albedo / fist / walk / validator / M14 snapshot. Live stays M12. Best current work product remains `work/m14/m14_f3j3b_corr.blend`. Closest-point RSWT from Valerie is the wrong tool while the two bodies differ this much in proportion; M13 as a donor only recycles the bind already known to fail.

### Paths
- Base (char_maya + Armature, keys cleared): `work/m14/m14_f3n_base.blend` md5 `216738c6f654687ac35e5369bddcb52a`
- val: `work/m14/m14_f3n_val.blend` md5 `744528f4790ae70edc3040e02cb228b6`
- m13d: `work/m14/m14_f3n_m13d.blend` md5 `117697c5aa3c104740cadd8e3f63d2e8`
- heat: `work/m14/m14_f3n_heat.blend` md5 `33e648c02a53b65fa859e11db72b3c91`
- Images (105): `work/m14/preview/f3n/{val,m13d,heat}_{idle,walk,run,aim,fire,AU,rest}_{portF,portB,portQ,underL,underR}.png`
- JSON: `work/m14/m14_f3n_results.json`
- Official M12 / live md5 `2b0304a3b203f08c9ccfe2c44bce8729` (untouched). Official M13 / m14_src md5 `03c300632b7a5a18541ca4d7d4fe8e20` (untouched). No `maya_repair_candidate_M14`.

## M14.F3p — box restore, upload-FBX diagnosis, fixed pack, M2M eval (2026-12-01)

Box was replaced and work files restored. Official md5s still match: M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, M12/live `maya_repair_candidate.blend` `2b0304a3b203f08c9ccfe2c44bce8729`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`. Original upload FBX `maya_m14_mixamo.fbx` md5 `8167321a879fba1ffafbcc08b3b4898b` intact. `m14_f3o_mixamo_transfer.py` was **not** restored (rewritten only as the M2M eval path below). No official M14. No upload, no install.

### Upload FBX diagnosis
Fresh reimport of `maya_m14_mixamo.fbx`: topology was **not** broken by FBX export (32172 v / 60905 f / 64348 tris, 1 island, bound=0, nonman=0, loose=0, signed volume +0.043627). `normals_make_consistent` flipped 0 faces. README was technically right that the mesh is watertight.

Backface-cull renders of that same FBX show the exact Mixamo/M2M "torn patches": jagged holes through the front hips/crotch/inner thighs and a large hole through the mid-back, plus the already-known white unpainted deltoids. Clearing custom split normals did not close them. An orientation map (`preview/f3p_inspect/diag_orient_{front,back}.png`) shows large inverted-winding regions on the legs, one arm, and mid-back. 537 winding-conflict edges exist, but they do not partition the mesh into separate consistent components, so Blender's `make_consistent` / `bmesh.ops.recalc_face_normals` leave the inversions in place. Mixamo's backward preview is a second, independent bug: FBX `FrontAxisSign` was −1 while the vertices are +Y front.

### Fixed pack
Cleared custom split normals; flipped large connected inward-face groups (multi-ray inside test, groups ≥ 40, 22624 faces); 5-camera visibility correction; neighbor winding smooth. Did **not** run `make_consistent` afterwards (it had been undoing the real inverted regions and collapsing volume). FrontAxisSign patched to +1. Same A-pose, scale, and vertex layout.

Cull views after the fix (`preview/f3p_inspect/fix3_clay_cull_{front,back,left,right}.png` and `fix3_fbx_reimport_cull_{front,back}.png`): the torso/hip/back holes are gone. Leftovers: a handful of speckle holes on the thighs and one forearm; flaked holes on the remeshed rear deltoids (visible from the back and sides); white unpainted shoulder UVs (21951 loops at UV origin — albedo, not a hole). Signed volume rose from 0.043627 to 0.117046. A first "fix" that ran `make_consistent` after the ray-flip was discarded (`maya_m14_mixamo.fbx.badfix1`); the original broken FBX was restored as `maya_m14_mixamo.fbx`.

Use the **fixed** files for any retry:
- `work/m14/mixamo_upload/maya_m14_mixamo_fixed.fbx` 5971628 B  md5 `09084fedc42eb8fdc318639721ad008c`
- `work/m14/mixamo_upload/maya_m14_mixamo_fixed.glb` 6195336 B  md5 `9fd81058578aa1fe4041c4e71e50f63f`
- zips: `maya_m14_mixamo_fixed_fbx.zip` `b6568d6b78727f0f2c0ebd680fac8696`, `maya_m14_mixamo_fixed_obj.zip` `4fea6f3bb0659d44c5bf2f485da1fc96`
- meta: `work/m14/mixamo_upload/upload_meta_fixed.json`
- Operator briefs: `mixamo_upload/OPERATOR_BRIEF_MIXAMO.md`, `m2m_result/OPERATOR_BRIEF_M2M.md`
- Marked screenshots: `preview/f3p_inspect/brief_mixamo_markers_front.png`, `brief_m2m_targets_front.png`

### M2M GLB evaluation
`work/m14/m2m_result/maya_m14_m2m_rigged.glb` 16302596 B  md5 `df6924ac3d161f0d6de60090896215ea`. 66 joints (UE5-style names) + Cheering_Two_Hands. Mesh is a triangle soup (192990 verts / 64330 tris, nearly 3 verts/tri). Height in the file is a 2.0 m box (our pack was 1.90261 m). After AABB align onto `m14_f3n_base` (scale 0.489763):

- Joint residuals vs Maya: N=52, **max 287.89 mm, RMS 218.94 mm, median 236.49 mm**. Hands 240–270 mm off; pelvis 122 mm off (mostly −110 mm in Z); clavicle length 1.74× Maya (99 vs 57 mm at bind scale). Upperarm/forearm *lengths* are actually close (×1.03 / ×0.94) — the "arms too long" look is placement, not bone length. Hands at hip height is the real tight A-pose (~10 cm below the hip joint).
- Closest-point transfer onto Maya: m2m_all only 18503/32172 verts within 30 mm (p50 23.8 mm, p95 82.5 mm). Surfaces do not coincide well enough for a clean transfer.

Rifle-clip gates, B14 swing-align, vs f3j3b bar (mm; 0.50 mm slack). All FAIL. Elevations match the known B14 values, so retarget is not the cause.

| clip | bar | m2m_all | m2m_keep (F3o: keep M13 head/hands/legs) |
|------|-----|---------|------------------------------------------|
| idle | 71.09 | 586.04 FAIL | 412.67 FAIL |
| walk | 75.61 | 554.46 FAIL | 419.97 FAIL |
| run  | 76.91 | 808.99 FAIL | 410.43 FAIL |
| aim  | 68.36 | 740.86 FAIL | 402.88 FAIL |
| fire | 68.70 | 734.59 FAIL | 402.40 FAIL |
| AU (report) | — | 883.46 | 570.72 |

Honest result: the first M2M bind is not a usable weight donor. Failure is the bad joint fit (and the bind was on the holed mesh). A retry needs the fixed mesh **and** joints placed on the numbers / marked screenshot in the M2M brief.

- Eval JSON: `work/m14/preview/f3p_m2m/m2m_eval.json` md5 `5461aef67998732e5027f8f0678018be`
- Blends: `m14_f3p_m2m_all.blend` `1d2aa15df0a9c1dd79bd8956d1bad226`, `m14_f3p_m2m_keep.blend` `576591cbda7a1718eaa6a96e55212119`
- Images: `work/m14/preview/f3p_m2m/` (70 pngs)
- Official files were not written. Live stays M12. No M14 snapshot.

## M14.F3q / F3q2 — Mixamo exhausted, m2m_fixed gate, offline auto-rig (2026-12-01, America/Chicago)

Gabriel: Mixamo retry of `maya_m14_mixamo_fixed.fbx` loaded upside-down and back-facing; after an X-arrow rotate and marker placement, auto-rig returned silently again. Fixed OBJ zip: `ERROR occured on rig: Unknown error while generating motion` plus a spurious "place all markers." Screenshots in `work/m14/mixamo_result/`. Mixamo is exhausted. Mesh2Motion retry of `fixed.glb` (Single Hand Bone, front-view brief, side-view spine/head only, mirrored X) produced `m2m_result/maya_m14_m2m_fixed_rigged.glb` (28 joints). In-app deformation still very bad (hip/thigh skirt flaps, torn feet, hand/forearm skin dragging across the hips, raised-arms clip collapsed). Instruction: own the offline auto-rig on the box; fix remaining holes/flakes first; Option A pose-separate the arms; Option B only if it runs headless with no install; gate the new M2M GLB; rewrite `m14_f3o_mixamo_transfer.py` if needed. No upload, no install, live stays M12, one Blender at a time.

### Mixamo exhausted
`mixamo_result/fbx_failed_markers.png`: character facing camera after the operator rotate; white unpainted deltoids and some dark thigh speckles still visible; markers placed; silent fail back to the marker step. `mixamo_result/obj_failed_error.webp`: all-white preview, "Unknown error while generating motion" and "Oops! Please place all markers on the character!" despite visible markers. FrontAxisSign=+1 was not a complete Mixamo orientation fix. No further Mixamo work.

### m2m_fixed gate (expected fail; confirmed)
`work/m14/m2m_result/maya_m14_m2m_fixed_rigged.glb` 9516148 B  md5 `a24f3e2bfdfd7dbf1a20407a1521fef2`. 28 joints (UE5-style, Single Hand Bone via `middle_01_l/r`). Anims: Cheering_Two_Hands, Walk. Rewrote `work/m14_f3o_mixamo_transfer.py` (md5 `4360c9cb29a342ad137746aad5e8d8c7`). After AABB align onto `m14_f3n_base` (scale 0.5148, donor H 1.9026 → 0.9795): joint residuals N=24, **max 275.89 mm, RMS 176.73 mm, median 146.57 mm**. Hands still ~267–272 mm off in X. Closest-point p50 23.82 mm (18503/32172 within 30 mm). In-app screenshots (`fixed_00_angry_first_bind.png` … `fixed_05_raised_arms_collapsed.png`) already show the bind is unusable even with a visually better front joint fit. B14 elevations match, so retarget is not the cause. All rifle clips FAIL.

| clip | bar (f3j3b) | m2mfix_all | m2mfix_keep |
|------|-------------|------------|-------------|
| idle | 71.09 | 500.43 FAIL | 427.86 FAIL |
| walk | 75.61 | 503.73 FAIL | 420.33 FAIL |
| run  | 76.91 | 789.89 FAIL | 380.88 FAIL |
| aim  | 68.36 | 669.76 FAIL | 380.57 FAIL |
| fire | 68.70 | 670.47 FAIL | 379.10 FAIL |
| AU (report) | — | 883.46 | 570.72 |

- Eval JSON: `work/m14/preview/f3p_m2m_fixed/m2mfix_eval.json` md5 `9a4e6ec061edd36f3125252fc9cd81e0`
- Blends: `m14_f3o_m2mfix_all.blend` `9d0a591e972b70db39d57ef77c6f8e5b`, `m14_f3o_m2mfix_keep.blend` `9b2aa7cad5da68af933bf8cf3a78d82c`
- Images: `work/m14/preview/f3p_m2m_fixed/`

### F3q — geometric T-pose donor (heat failed; geodesic failed the gate)
Script: `work/m14_f3q_autorig.py`. Hole-close on a copy of `m14_f3n_base` (winding flip + vis correction): volume 0.006061 → 0.015676. Front cull is almost solid (`preview/f3q/fix_cull_front.png`); **rear-deltoid / upper-back flake sheets remain** (`fix_cull_back.png`) — overlapping remesh geometry, not a winding problem a flip can close. Thigh speckles also remain.

VG arm isolation was clean (Left 2817 / Right 2811, one component, arm/leg overlap 0). A-pose clearance L=0.9 / R=0.3 mm. Geometric T-pose (same topology) reached clearance L=152.9 / R=155.6 mm, but shredded the armpits (`tpose_front.png`, `tpose_back.png`). Blender `ARMATURE_AUTO` then failed: `Bone Heat Weighting: failed to find solution for one or more bones` (empty=32172/32172). `heat_all` stretch 0.00 mm on every clip is a **false pass** — the mesh never deformed (`heat_all_idle_portF.png` is identical to the A-pose rest). `heat_keep` stretch matches f3j3b to <0.2 mm because empty donor weights left the original bind in place; not a new candidate.

Geodesic Dijkstra on the T-pose assigned every vert, then failed the rifle gate and looks collapsed (`geo_all_idle_portF.png`, `geo_all_run_portF.png`, `geo_all_idle_underL.png`).

| clip | bar | heat_all (invalid) | heat_keep (orig bind) | geo_all | geo_keep |
|------|-----|--------------------|-----------------------|---------|----------|
| idle | 71.09 | 0.00 * | 70.91 PASS | 92.24 FAIL | 103.92 FAIL |
| walk | 75.61 | 0.00 * | 75.57 PASS | 83.10 FAIL | 102.06 FAIL |
| run  | 76.91 | 0.00 * | 76.91 PASS | 120.26 FAIL | 120.67 FAIL |
| aim  | 68.36 | 0.00 * | 68.36 PASS | 86.55 FAIL | 94.89 FAIL |
| fire | 68.70 | 0.00 * | 68.70 PASS | 86.99 FAIL | 95.57 FAIL |
| AU (report) | — | 0.00 * | 26.97 | 49.93 | 72.72 |

\* empty weights, mesh static — do not treat as a pass.

- JSON: `work/m14/preview/f3q/f3q_results.json` md5 `6edbd695342b0dc13ac9bd27ec413473`
- Blends: `m14_f3q_heat_all.blend` `5ccbe594bf130a8b5b178614df39b4ed`, `heat_keep` `bd76a07601e29885d3fd8ac73dabfa28`, `geo_all` `6e59db606d796cce6445d3ff656fe234`, `geo_keep` `046f6a26cf3a9d9b9cb0192ed60809c3`
- Images: `work/m14/preview/f3q/`
- Option B (RigNet / UniRig) not attempted (Don't install).

### F3q2 — LBS wide-A donor + voxel-remesh cage heat
Script: `work/m14_f3q2_autorig.py` md5 `0d5666369660b27e1c599ba566a3cfa4`. Rest verts left as `f3n_base` (no hole-close bake, fair stretch vs f3j3b). Used the current f3j3b bind **only** to LBS-pose a wider A (58° elev, slight +Y forward), then applied that as a temporary donor mesh rest. LBS donor stretch was only 13.81 mm (n>31=0) — the existing bind handles this modest abduction. Wide-A clearance L=44.3 / R=56.3 mm (`preview/f3q2/wideA_{front,back,left,right}.png`). Direct bone-heat on that donor still failed (flakes still on the bind mesh, empty=32172).

Built a Blender built-in voxel-remesh cage (voxel 0.0045 m, 51266 v, no pip install) and bone-heated that: empty=0/51266. POLYINTERP_NEAREST transfer back onto the original topology: empty=0/32172. Leak-ban touched 211 verts. Weights copied onto the tight A-pose verts and the original mixamorig rest. Direct-heat variants skipped.

| clip | bar (f3j3b) | cage_all | cage_keep |
|------|-------------|----------|-----------|
| idle | 71.09 | **22.85 PASS** | 64.22 PASS |
| walk | 75.61 | **32.02 PASS** | 60.31 PASS |
| run  | 76.91 | **33.33 PASS** | 73.18 PASS |
| aim  | 68.36 | **31.36 PASS** | 67.74 PASS |
| fire | 68.70 | **31.80 PASS** | 67.71 PASS |
| AU (report) | — | 20.90 | 21.54 |

B14 elevations unchanged (idle 37.8, walk 32.8, run 81.5, aim 61.4, fire 61.3).

**Visual (the other half of the gate):** cage_all actually deforms — front portraits of idle/run/AU are far cleaner than M2M or F3q geodesic, with no hip skirt-flaps and no collapsed raised-arm clip (`cage_all_idle_portF.png`, `cage_all_run_portF.png`, `cage_all_AU_portF.png`). Underarm close-ups are better than f3j3b's crumpled sheets (`cage_all_idle_underL.png` vs `preview/f3q/heat_keep_idle_underL.png`) but still show holes and stretched faces at the clavicle/chest. The **back is not clean at ~60% framing**: the unfixed rear-deltoid / upper-back flake sheets hang as torn flaps in idle and run (`cage_all_idle_portB.png`, `cage_all_run_portB.png`, already obvious on the donor in `wideA_back.png`). Thighs have no weight skirt, but leftover cull/speckle holes are still visible (`cage_all_rest_thighL.png`, `cage_all_run_portQ.png`). cage_keep passes stretch closer to the old bar and does not look cleaner at the underarm.

Honest verdict: cage_all is the first new bind that **beats the f3j3b stretch bar on all five rifle clips** (by a wide margin) and is visually usable from the front, but it does **not** meet the "clean underarm, shoulder and back in portrait views" bar while the remesh flake sheets remain. No official M14 snapshot. Next work, if continued, should actually delete or remesh those overlapping rear-deltoid/upper-back sheets (winding flips will not do it), then re-heat the cage.

- JSON: `work/m14/preview/f3q2/f3q2_results.json` md5 `e075214cc09b10e8b02d1a71555a6382`
- Blends: `m14_f3q2_cage_all.blend` `90b66c714c6e95bcdc56305f501eb4ba`, `m14_f3q2_cage_keep.blend` `6376cfa58d6f6bbf84d2f5f4e380152e`
- Images: `work/m14/preview/f3q2/` (86 pngs)
- Official md5s unchanged: M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`. Live stays M12. No M14 snapshot.

## M14.F3r / F3r2 — flake-sheet repair + voxel-cage rebind (2026-12-01, America/Chicago)

Goal: remove the overlapping rear-deltoid / upper-back flake sheets, close clavicle/chest and thigh speckles, cheap-fix the white deltoid UV caps, re-run the F3q2 voxel-cage heat bind on the cleaned rest, and judge whether underarms, shoulders and back are clean in portrait views. No install, no official snapshot unless the visual bar is clearly met. Live stays M12.

### Mesh diagnosis
Raw `m14_f3n_base` is watertight (32172 v, 60905 f, bound=0, nonman=0, 1 island) but has large inverted-winding regions under backface cull (almost the whole back, front thighs, left arm). Volume 0.006061 is consistent with inverted faces subtracting volume; after the F3q-style winding close, volume is 0.015676 — a more plausible body volume. That close fixes the big back/leg inversions (`preview/f3r/rest1_wound_back.png`); the remaining rear-deltoid / scapular torn sheets are extra remesh flaps, often with no under-surface (you look through them into the chest cavity). Thigh “holes” are mostly those inversions plus a few leftover speckles. UV-origin faces=7317 / 21951 loops. The texel at UV (0,0) is already skin (153, 94, 69), but it sits on the image CLIP border and renders **white** (`preview/f3r/rest4_clean_textured_front.png`).

### F3r — sandwich-layer delete (under-selected)
Script: `work/m14_f3r_clean_bind.py` md5 `44cce8448c6767d5331964b44b055509`. Winding close, then same-part sandwich pairs in the shoulder/back/clavicle (inter-limb contacts filtered). Deleted 835 faces in 217 small groups (largest 76) — only nicks at flap *edges* (`preview/f3r/rest2_marked_back.png`). Fill left bound=32, nonman=84, 3 islands. A second winding pass did not remove the torn sheets (`preview/f3r/rest4_clean_shoulder_back.png` still shows both scapular flaps). Front and thighs are mostly clean; a small left-thigh speckle and some right-side chest/armpit flakes remain. White UV caps were noted, not packed in this pass.

Voxel-cage heat (0.0045 m) transferred onto this partially cleaned mesh. All five rifle clips PASS vs f3j3b, but AU jumped to 127.29 mm (n>31=9) — leftover flap rims. Visual back and underarm are **not** clean (`cage_all_idle_portB.png`, `cage_all_idle_underL.png`).

| clip | bar (f3j3b) | F3r cage_all | F3r cage_keep |
|------|-------------|--------------|---------------|
| idle | 71.09 | 31.22 PASS | 63.33 PASS |
| walk | 75.61 | 32.02 PASS | 59.58 PASS |
| run  | 76.91 | 49.21 PASS | 71.70 PASS |
| aim  | 68.36 | 40.13 PASS | 66.52 PASS |
| fire | 68.70 | 40.38 PASS | 66.48 PASS |
| AU (report) | — | 127.29 | 119.42 |

- Clean work copy: `m14_f3r_clean.blend` `6812b23bf24cb104da6be2e342b2b71e` (not watertight; do not prefer this over f3n_base)
- Blends: `m14_f3r_cage_all.blend` `68e2210eca4f294287773afbc68da702`, `m14_f3r_cage_keep.blend` `cc079a53edc05d57e06eea38ee520ecb`
- JSON: `preview/f3r/f3r_results.json` `8a4741c727212139418c1d6e29dde40b`
- Images: `work/m14/preview/f3r/` (132 pngs)

### F3r2 — hole-aware flap select (over-grew; UV caps fixed)
Script: `work/m14_f3r2_flapfix.py` md5 `875cc66b37ba2f515828a3993c9fc304`. Started again from `m14_f3n_base` + winding close (avoiding F3r’s non-manifold leftover). Back-facing ray grid found 23 HOLE rays / 1157 seeds, but flood growth swallowed the upper torso (13691 faces, 1 group) and was aborted — no flap delete. Mesh remains the winding-closed 32172 v / 60905 f watertight surface, still with the scapular sheets.

Cheap UV fix: smart-project of 7317 origin faces, packed into an interior atlas box [0.04, 0.14]² (away from the CLIP border). Textured rest no longer has white deltoid caps (`preview/f3r2/rest4_clean_textured_front.png`, `..._back.png`). It is a splotchy stamp, not a feathered albedo.

Voxel-cage heat again (0.0045 m) on this winding-closed + UV-packed mesh. Stretch still PASS, close to F3q2 (AU back down to 28.72 mm because topology was not broken). Back and underarm portraits are still not clean.

| clip | bar (f3j3b) | F3r2 cage_all | F3r2 cage_keep |
|------|-------------|---------------|----------------|
| idle | 71.09 | 29.12 PASS | 64.22 PASS |
| walk | 75.61 | 32.02 PASS | 60.31 PASS |
| run  | 76.91 | 46.15 PASS | 73.18 PASS |
| aim  | 68.36 | 37.49 PASS | 67.74 PASS |
| fire | 68.70 | 37.72 PASS | 67.71 PASS |
| AU (report) | — | 28.72 | 21.54 |

- Clean work copy: `m14_f3r2_clean.blend` `9c09e6d5fcd5d8e6e71396bc36d73dee` (winding-closed + UV pack, flaps remain)
- Blends: `m14_f3r2_cage_all.blend` `9d2775b06f0fd9bb6369233f3f8dd9af`, `m14_f3r2_cage_keep.blend` `d363450ef2f8a7d5eb0a745265b35176`
- JSON: `preview/f3r2/f3r2_results.json` `243d39dfa1c9ba7d8ff4483f80e2cfda`
- Images: `work/m14/preview/f3r2/`

### Verdict
The cage_all bind still beats the f3j3b stretch bar on all five rifle clips. The visual target is **not** met: rear-deltoid / upper-back flake sheets are still obvious in rest and in idle/run portrait backs, and underarm close-ups still show clavicle/chest holes. White deltoid UV caps are fixed cheaply (splotchy, not feathered). Automatic flap isolation is the remaining blocker — sandwich tests under-select (no under-surface in the holes), unconstrained flood over-selects the whole upper torso. A later pass needs a tighter scapular cap remesh (delete the torn sheets inside a bounded left/right scapula mask, keep the spine corridor, fill a smooth cap). **Not ready for VM or an official M14 snapshot.** Official md5s unchanged: M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`. Live stays M12.

## M14.F3s / F3s2 — bounded L/R scapular cap remesh (2026-12-01, America/Chicago)

Started from `m14_f3r2_clean.blend` (`9c09e6d5fcd5d8e6e71396bc36d73dee`). Bone-relative L/R scapula masks + spine-corridor exclusion, visualized before delete. No official snapshot, no install, one Blender at a time. Official albedo was copied to a work PNG and never overwritten.

### Masks (visualized before delete)
Refined bounds: CORR=0.018, Z0≈0.650, YMAX=0.004, n.y<0.22 (back only). First mask preview leaked onto the front deltoids; the refined `mask2_*` / `mask3_*` views stay on the back. L=1404, R=1532, corridor=3653, L∩R=L∩corridor=0. The masks cover the torn scapular sheets well, with the green spine corridor protecting the braid/spine. Clav/armpit vis-hole+sandwich kept 338 (still a bit broad on the front deltoids). The left-thigh slit was missed in F3s (size-1 components dropped in the first preview; F3s kept 30 faces on the wrong lower/back thigh). A later F3s2 “through” test over-selected 2707 thigh faces and was aborted; the final F3s2 run kept thigh=0 rather than carve the legs.

### F3s — holes_fill without new verts (17:32–17:36 CST)
Script: `work/m14_f3s_scap_caps.py` `af65c8d0f2837fedf515e68832aedd9d`.

Deleted 3304/60905 faces (union L+R+clav+thigh). `holes_fill` / `edgeloop_fill` capped the 740-edge holes with giant spanning triangles and added **0 new verts**, so the planned shrinkwrap onto the 0.0055 voxel shell never ran (`snapped 0/0`). Clean mesh: 30872 v / 58425 f, bound=14, nonman=363, islands=1, vol=0.01819 (up from 0.01567). **Not watertight.** Cap UV project=0 (empty `f3s_cap` group). The earlier deltoid stamp box [0.03,0.155]² was flattened to sampled skin on a work albedo copy.

Visual: `preview/f3s/rest_clean_back.png` and `rest_clean_shoulder_back.png` show transparent slashed planes through the upper back; textured back has large white holes. Front deltoid/clav nicks from the clav mask. Left-thigh slit remains.

Wide-A clearance L=74.1 / R=79.9 mm. Cage heat accepted voxel=0.0045. Stretch **passed** the f3j3b bar on both binds (mesh is still mostly the F3r2 surface plus bad caps):

| clip | f3j3b bar | F3s cage_all | F3s cage_keep |
|------|-----------|--------------|---------------|
| idle | 71.09 | 39.80 PASS | 57.76 PASS |
| walk | 75.61 | 32.95 PASS | 52.53 PASS |
| run  | 76.91 | 47.61 PASS | 61.94 PASS |
| aim  | 68.36 | 38.75 PASS | 57.98 PASS |
| fire | 68.70 | 38.99 PASS | 58.03 PASS |
| AU (not a gate) | — | 105.91 | 109.71 |

Paths / md5s:
- `work/m14/m14_f3s_clean.blend` `4b11331f7bb4a4bacada8ffcbc10ef69` (17:33 CST)
- `work/m14/m14_f3s_cage_all.blend` `636861f0d52cb7b1f17690aa3cf9bae8`
- `work/m14/m14_f3s_cage_keep.blend` `95519d44986278fd4dc13404d1ed110f`
- `work/m14/m14_f3s_basecolor.png` `c0bf29d7d74910da6e435ff0c58c5600` (work copy only)
- JSON: `preview/f3s/f3s_results.json` `4baa4fc0f1ae238005ea567434063ff8`
- Images: `work/m14/preview/f3s/` (mask2_*, rest_clean_*, cage_{all,keep}_* portraits, underarms, thighs, shoulder_back)

### F3s2 — shell-patch fill attempt (17:40–17:50 CST)
Script: `work/m14_f3s2_scap_caps.py` `61bb6aa2f0fa2e7ee69f051d1221bab5`.

First tries at “subdivide the cap, then ray-snap to the shell” failed: `holes_fill` still added no interior verts, and subdividing shared boundary edges flooded into the body (verts 70k–98k) or crashed Blender at cuts=14. Those runs were stopped; no official files were touched. Thigh over-select of 2707 was also aborted before a usable save.

Final F3s2 run extracted a patch from the 0.0055 voxel shell of the original (keep=2259/33338 faces near the holes, 1520/2580 lip verts snapped) and joined it to the holed body. Join + `remove_doubles(0.0018)` did **not** close the seam: after patch, bound=1177 / nonman=1472; after leftover fill + winding close, **29005 v / 52820 f, bound=770, nonman=1311, vol=0.016997**. Still not watertight. 4741 cap faces were projected into UV box [0.16,0.28]×[0.04,0.16] and the deltoid stamp was flattened + feathered on `m14_f3s2_basecolor.png`.

Visual: `preview/f3s2/rest_clean_shoulder_back.png` shows the start of an anatomical scapular shape (the shell curvature is the right idea) but the back is still cracked and see-through at the seam, with blocky voxel facets. Front deltoid/armpit holes remain (clav mask). Side view still opens into the chest cavity. Thigh slit untreated (kept 0).

A-pose clearance jumped to L=31.2 / R=36.8 mm (was 0.9 / 0.3 on F3r2) and LBS donor stretch was already 252.79 mm — the unwelded patch flaps under the bind. Cage heat still accepted voxel=0.0045, but the rifle gate **failed** badly:

| clip | f3j3b bar | F3s2 cage_all | F3s2 cage_keep |
|------|-----------|---------------|----------------|
| idle | 71.09 | 365.88 FAIL | 366.12 FAIL |
| walk | 75.61 | 330.90 FAIL | 331.14 FAIL |
| run  | 76.91 | 595.91 FAIL | 596.33 FAIL |
| aim  | 68.36 | 545.30 FAIL | 545.43 FAIL |
| fire | 68.70 | 543.11 FAIL | 543.26 FAIL |
| AU (not a gate) | — | 511.84 | 511.84 |

Paths / md5s:
- `work/m14/m14_f3s2_clean.blend` `8f49d224b85c78cb5dd59ac69feb582b` (17:47 CST)
- `work/m14/m14_f3s2_cage_all.blend` `22a849d4877edf23d9bc5950dc1b63c4`
- `work/m14/m14_f3s2_cage_keep.blend` `d5a92a1dc5a090225f0524d9cf50498c`
- `work/m14/m14_f3s2_basecolor.png` `cf6a85331c5302fcb448ad2d6b93a5df` (work copy only)
- JSON: `preview/f3s2/f3s2_results.json` `9024fb557a9dffef58d32ff655c294fc`
- Images: `work/m14/preview/f3s2/` (mask3_*, rest_clean_*, cage_{all,keep}_*)

### Verdict
**Not ready for VM or an official M14 snapshot.** The F3s masks are the right isolation, and the voxel-shell patch in F3s2 is the right fill *shape*, but neither pass is watertight or visually clean at ~60% portrait framing. Prefer the earlier passing work product: `m14_f3r2_clean.blend` / `m14_f3r2_cage_all.blend` (stretch still beats f3j3b; back flaps remain). Do not prefer F3s (giant unsapped caps, bound=14) or F3s2 (unwelded patch, stretch fails by hundreds of mm).

Next: keep the F3s2 shell-patch idea, but actually close the seam — larger/more targeted lip weld or edge-bridge of the remaining hole loops, then a bounded voxel remesh of only the shoulder/back cap, and a tighter clav mask so the front deltoids are not punched. Then redo cage heat and the rifle gate. Official md5s unchanged: M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`, official albedo `work/m13/m13_basecolor.png` `151b754e39a53acd1d32bbd04dcd5084`. Live stays M12.

## M14.F3t / F3t2 — global winding-number reconstruction (2026-12-01, America/Chicago)

libigl 2.6.3 + scikit-image 0.26.0 were installed in an isolated venv (`work/m14/f3t_venv`, system Python 3.13). Blender's bundled 3.11 site-packages were not modified (confirmed: no `igl`/`libigl` there). Source mesh: `m14_f3r2_clean.blend`. No official snapshot, no project install.

### Fast winding number + marching cubes
`work/m14_f3t_export.py` dumped a triangulated rest mesh (32172 v / 64348 tris, signed vol 0.015669, height 0.9795 m). `work/m14_f3t_winding_mc.py` (`da57de5e3685f6e94312bfeb53a723dd`) built a 2.0 mm grid (shape 172×144×506, 12.5M queries, ~100 MB field) and `igl.FastWindingNumberBVH`. Probes were clean: hips/chest/head interior W≈1.00, exterior W≈0.00. Field: min=-0.999, max=2.015, frac>0.5=0.156, frac>1.2≈0. Marching cubes at 0.5, faces flipped outward: **252151 v / 504474 f, bound=0, nonman=0, 1 island, vol=0.015595, height=0.9800 (dh=+0.46 mm)**. Raw MC already closed the underarms, thigh slit, and most back holes; the braid survived; 2 mm terracing was strong; a leftover left-scapula "shelf" remained where a flap pocket had W>0.5.

### F3t first recon (aborted) — over-snap + blocked decimate
`work/m14_f3t_recon.py`. A 1 mm "agree" snap pulled most verts onto the original, including flaps; decimate with an over-broad protect group only reached 343k faces and then produced giant shredded triangles (`preview/f3t/rest_clean_*.png`). Run was killed before a useful bind. Do **not** prefer `m14_f3t_clean.blend`.

### F3t2 — terrace-smooth, conservative project, real decimate (17:56–18:14 CST)
`work/m14_f3t2_recon.py` `dd2fc7aab04c7d08b44955a0725da2b2`. Same MC. Laplacian smooth (10+6) removed most terraces (height dh=-1.44 mm, still watertight). Projected **only** face, hands, feet, groin, nipples, and hair onto the original (no 1 mm agree). Decimate collapse hit **exactly 65000 tris / 32414 verts, bound=0, nonman=0, islands=1, vol=0.015543, height=0.9784 (dh=-1.15 mm)**. Official albedo was copied to a work file; UVs transferred POLYINTERP_NEAREST and a Cycles selected-to-active EMIT bake wrote `m14_f3t2_basecolor.png`. There is no separate official normal map (only `m13_basecolor.png`).

Rest visual (clay): front, underarms, chest, thighs and groin are the cleanest they have been — no through-holes, proportions kept, braid intact, face recognisable (slightly softened). The left scapula still has a smooth leftover shelf/divot from the flap pocket; the right posterior deltoid has a milder bump. Textured rest: face is too flat/undersaturated (eyes/brows weak), groin and back show UV seam lines, a dark blotch on the left breast and a shin streak. Geometry is usable; the bake is not yet at ship quality.

### Bind — rifle gate failed
Cage heat at voxel=0.0045 was accepted (empty=0). But `mesh_flood_arm` on nearest-transferred VGs marked **Right arm seed=31929 / 32414 verts** (almost the whole mesh); arm/leg overlap L=2638 R=2544. A-pose "clearance" read 31.4 / 37.3 mm (not a real gap — the arm set is wrong). LBS donor stretch was already 256.75 mm, and wide-A views show rubber-band sheets from the hands to the thighs. Both cage_all and cage_keep fail the f3j3b bar badly; posed idle/run are visually shredded.

| clip | f3j3b bar | F3t2 cage_all | F3t2 cage_keep |
|------|-----------|---------------|----------------|
| idle | 71.09 | 365.34 FAIL | 365.98 FAIL |
| walk | 75.61 | 330.58 FAIL | 331.83 FAIL |
| run  | 76.91 | 595.56 FAIL | 597.02 FAIL |
| aim  | 68.36 | 543.60 FAIL | 545.96 FAIL |
| fire | 68.70 | 541.40 FAIL | 543.44 FAIL |
| AU (not a gate) | — | 513.87 | (keep similar) |

Paths / md5s:
- `work/m14/m14_f3t2_clean.blend` `612e6a6f71218cb0b89a12b7bda55e0e` (18:09 CST) — **best rest geometry so far**
- `work/m14/m14_f3t2_cage_all.blend` `0ae0ae71b94060f90afdb558b7a79e50`
- `work/m14/m14_f3t2_cage_keep.blend` `e56ac5714e05ec847240702203fd454f`
- work albedo `m14_f3t2_basecolor.png` `eea70ae92fbfe5c03e80bb1e5f775ab3`
- JSON `preview/f3t2/f3t2_results.json` `11df5c74df4f398281751c530a010692`
- MC data `work/m14/f3t_data/{V,F,mc_V,mc_F}.npy`, `mc_raw.ply`
- Images: `work/m14/preview/f3t/` (raw MC) and `work/m14/preview/f3t2/` (smoothed / clean / textured / gates)

### Verdict
**Not ready for VM or an official M14 snapshot.** F3t2 rest is the first watertight, proportion-true, mostly single-layer Maya we've had (front/underarms/thighs/groin clearly better than F3r2), but (1) a left-scapula shelf remains, (2) the albedo bake is not clean on the face or groin, and (3) the rifle bind fails because arm isolation on the remesh was wrong — that is a rebind bug, not a reason to throw away the rest mesh.

Prefer `m14_f3t2_clean.blend` for geometry; prefer `m14_f3r2_cage_all.blend` for a passing stretch bind until F3t is rebound. Official md5s unchanged: M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`, official albedo `151b754e39a53acd1d32bbd04dcd5084`. Live stays M12.

## M14.F3u — fusion check + attempted local cut of F3t2, rebind not reached (2026-12-01, America/Chicago)

Option 1 as requested: rebind `m14_f3t2_clean` only, without a global rebuild. First check (and, if needed, locally cut) MC hand/thigh and arm/torso fusion, then rebind with geodesic/bone-distance seeds (a) and/or robust transfer from F3r2_cage_all (b). One Blender at a time; waited for Bianca / other 4.2 and 5.0 jobs. No install, no official snapshot, no writes to official blends.

### Fusion check (18:16–18:19 CST) — CONFIRMED bilateral palm–thigh weld
Script: `work/m14_f3u_fusion_check.py` `0c537c31f949e0f9e486bd4d44660076`. Source: `m14_f3t2_clean.blend` (32414 v / 65000 f, watertight, vol 0.015543, height 0.9784). At 0.98 m, a 2 mm marching-cubes grid can merge anything closer than ~2–4 mm; F3r2 tight-A arm–hip contact was already 0.3–0.9 mm, so this was expected.

Nearest-bone labels + illegal mixed edges + short paths, painted in `preview/f3u/parts_*.png` (magenta = illegal bridge verts). Front and palm close-ups show a continuous magenta contact ring where both palms/fingers meet the front-lateral thighs. Underarm L/R clay and part colors show a normal axilla (blue arm / grey torso with a visible gap), not a mid-shaft glue. The 379 "shaft/forearm–torso" edges from bone-nearest labels are treated as false positives (breasts near LeftArm, etc.) and were **not** cut.

Numbers on `char_maya`:
- handL–thighL min=0.0 mm, n<6 mm=175, 160 illegal edges
- handR–thighR min=0.0 mm, n<6 mm=178, 169 illegal edges
- 345 faces spanning hand+thigh or hand+torso
- 1534 direct hand→thigh short paths (1-hop examples 3.2–13.5 mm)
- armL/R–torso min 2.0 / 1.28 mm (legal axilla)
- JSON: `preview/f3u/fusion_check.json` `a21f48de768cea41aa45d5aa415aaf40`

The 0.0 mm mins with the same vert on both sides are from a 10 cm Hand-joint refine that overlapped sets; the magenta rings and 1-hop paths are still real welds.

### Cut attempts — no acceptable local cap yet
All cuts started from `m14_f3t2_clean.blend`. Failed outputs were archived; there is **no** preferred `m14_f3u_clean.blend`. Official files were never written.

The underlying difficulty: the MC weld is a topological hop whose verts sit on (or within <0.3 mm of) one of the two original surfaces, not a mid-gap sheet. Bone-Voronoi and "close to both orig surfaces" also light up (a) the inner-hip almost-touch under the thumbs and (b) the wrist, where closest-orig-H meets everything else labeled T (T was used as a catch-all).

| attempt | what it selected | result | archive |
|---------|------------------|--------|---------|
| cut1 (`m14_f3u_cut_caps.py`) | short paths through a huge 8417-vert band | C-gouge around the inner hip; palm weld left intact; bound=344 | `m14_f3u_cut_overdelete.blend` |
| cut2 | tight 50/70 mm box around Hand bone mid | only 2 mixed edges (bone Voronoi is not at the weld); aborted | — |
| cut3 | orig-transferred mixed labels in a palm zone | 71 faces, 3 loops filled, watertight, but caps were slightly medial and a simple fan re-bridged; palms still fused in clay | overwritten |
| cut4–cut5 | corridor / gap-with-normals | dst=0 or in_gap=0 (thigh-under-palm verts fail an 8 mm clearance; weld is not mid-gap) | — |
| cut6 | hop faces in a contact box | 211 faces, but mixed-label hops followed the inner-hip Voronoi; gouge; palms still fused | overwritten |
| cut7 | 29 verts within 2.5 mm of **both** orig surfaces | those verts are the tight-A almost-touch on the **inner** thigh (dpalm 58–80 mm), not the ulnar/pinky weld; inner-hip holes | `m14_f3u_cut7_innerhip.blend` |
| cut8 first | fingertip geodesic, then H–T frontier | flood entered the thigh through H-labeled weld verts and painted a hip ring (497 faces, 3 islands) | `m14_f3u_cut8_overflood.blend` |
| cut8 ulnar filter | same frontier, box z 0.495–0.560, \|x\| 0.09–0.16, y −0.005–0.055 | 155 faces — almost entirely a **wrist** ring (H/T switch at the forearm), not the palm–thigh contact; bound=90 | `m14_f3u_cut8_wrist.blend` |

Clay proof that the weld is still there after every cut: `preview/f3u/before_gapL.png` vs `cut7_gapL.png` / `cut8_gapL.png` — pinky/ring/ulnar palm still merged into the thigh with the same dark contact.

Scripts (work only): `m14_f3u_cut_caps.py` `56d94cfde58c093b4ead0a00a2afc2d3` … through `m14_f3u_cut_caps8.py` `6eddc93d3f84672147ca5b0e2edb9cb4`. Images: `work/m14/preview/f3u/` (`parts_*`, `before_*`, `cut{3,6,7,8}_sel_*`, `cut{3,6,7,8}_*`).

### Rebind, gates, step 2 — not started
No geodesic-mask cage heat (a) and no robust transfer from F3r2_cage_all (b). No rifle-gate numbers on an F3u bind. No bounded scapula/deltoid fix, no albedo/UV work, no idle/run/aim portrait set. Those wait on a watertight local cut (or an explicit decision to rebind the still-fused F3t2 mesh, which will keep hand–thigh sheets).

### Next cut that is actually aimed at the weld
Reuse the fusion-check illegal edges (the magenta ring in `parts_handL_thigh.png` / `parts_handR_thigh.png` **does** trace the palm contact), but keep an edge only if **both** endpoints are on the visual palm — e.g. within ~40–50 mm of finger/palm verts and \|x\| ≳ 0.07 — so the inner-hip Voronoi and the 10 cm Hand-refine overlap are dropped. Delete those faces only, split-cap each palm hole and each thigh hole against `maya_f3r2_orig` (never fill a mixed loop as one cap). Then rebind with (a) and (b) as originally planned.

### Verdict
**Not ready for VM or an official M14 snapshot.** Fusion is confirmed and is why the F3t2 bind shredded (hand–thigh sheets in wide-A / idle / run). The rest mesh is still the best geometry we have, but it is not safe to bind until the palms are cut and capped. Prefer `m14_f3t2_clean.blend` for rest geometry and `m14_f3r2_cage_all.blend` for the stretch-passing bind. Do **not** prefer any `m14_f3u_cut*` archive.

Official md5s unchanged (verified 18:46 CST): M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`, official albedo `151b754e39a53acd1d32bbd04dcd5084`. Live stays M12. F3t2_clean still `612e6a6f71218cb0b89a12b7bda55e0e`, F3r2_clean `9c09e6d5fcd5d8e6e71396bc36d73dee`, F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`.


---

## M14.F3v — prevent fusion at the source (started 18:47 CST, bind complete 19:15 CST)

Goal: stop cutting the F3t2 palm–thigh weld after the fact. Pose F3r2_cage_all arms out, reconstruct at that posed rest, bind, gate vs f3j3b. One Blender at a time, shared with Bianca. No official snapshot, no install. Official md5s rechecked 19:37 CST, unchanged.

### 1. Pose + apply as rest — done (19:01 CST)

Source: `work/m14/m14_f3r2_cage_all.blend` md5 `9d2775b06f0fd9bb6369233f3f8dd9af`. Only `mixamorig:LeftArm` / `RightArm` posed (+18° abduction; +12° and +15° did not clear 10 mm on the left palm). Leak-ban of arm↔leg weights first so LBS did not tear the thighs. Mesh verts baked, then `pose.armature_apply()` (pose was not cleared first).

Output: `work/m14/m14_f3v_posed_src.blend` md5 `32bd4f3a72aec8b7c939a450e1cdf804`. 32172 v / 60905 f, watertight, vol 0.016091, height 0.9795 m, 69 VGs preserved.

| measure | tight A (source) | new rest (+18°) |
|---------|------------------|-----------------|
| arm elev L / R | 19.05° / 17.25° | 37.72° / 35.37° |
| palm–thigh L / R | 2.84 / 3.48 mm | **66.83 / 72.89 mm** |
| forearm–hip | 3.78 mm | **69.49 mm** |

`clearance_ok=true`. arm_torso_ex_axilla still 0.12 mm at (−0.0375, −0.0467, 0.84) — upper-back / shoulder junction, not mid-arm glue. Residual thigh fans and underarm flaps are pre-existing F3r2 scars, not new pose stretch. Images: `preview/f3v/{before,posed,applied}_*.png`. Stats: `preview/f3v/pose_stats.json`.

### 2. F3t2 pipeline on the posed source — done (19:06 CST), fusion 0

Export to `work/m14/f3v_data/` (did not overwrite `f3t_data`). WN+MC in isolated `f3t_venv` at **1.5 mm** (45.7M queries, 13.3 s, probes interior ~1 / exterior ~0). MC 456615 v / 913450 f after island filter, vol 0.015858, height 0.9780 (dh −1.54 mm). Terrace smooth (10+6), project only face/hands/feet/groin/nipples/hair (no 1 mm agree), decimate to **exactly 65000** tris.

Output: `work/m14/m14_f3v_clean.blend` md5 `bc47b927cfba22dc59dae8d07634aca1`. 32390 v / 65000 f, bound=0, nonman=0, islands=1, vol 0.015823, height 0.9782 (dh −1.32 mm).

Note: a first save parented `char_maya` to the Mixamo armature *without* keep_transform and rotated the mesh 90° in world space. That was unparented and `matrix_world` reset to identity before fusion_check and bind. AABB after fix: x −0.250..0.246, y −0.124..0.131, z 0.000..0.979.

**fusion_check (tight hand labels, 40 mm wrist reclassify only): 0 illegal edges, 0 hand–thigh faces, 0 short hand→thigh paths.**

| pair | min (mm) | n < 6 mm |
|------|----------|----------|
| handL–thighL | 66.84 | 0 |
| handR–thighR | 73.31 | 0 |
| hand–torso | 122 / 127 | 0 |
| arm–thigh | 48.4 / 57.2 | 0 |
| forearm–torso edges | 0 | — |

forearm–torso=0. 295 low-upper-arm–torso edges at z 0.65–0.75 are the legal axilla / side-chest junction. Parts images: `preview/f3v/parts_*.png`. Clay: `preview/f3v/rest_clean_*.png`. Remaining rest defects (not fusion): left scapula shelf, right posterior deltoid bump, left-thigh crater from the old F3r2 hole.

### 3. Bind — done (19:15 CST). Prefer (b).

**(b) robust transfer** from `maya_f3v_posed_orig` (same pose as the new rest): closest-face + normal/distance gate (12 mm, nrm 0.15) + Laplacian inpaint + 4 influences, normalize, geodesic leak-ban (0 verts touched). 31049/32390 matched, 1341 inpainted, 0 empty.

`work/m14/m14_f3v_xfer.blend` md5 `0a2cef2e33cc5b5cfaea1e3116d06f86`.

**(a) geodesic-seeded voxel-cage heat** at rest (already 66 mm clearance; no extra LBS wide-A). Voxel 4.5 mm, geodesic arm/leg sets overlap=0, leak-ban 423 verts, 4 influences.

`work/m14/m14_f3v_cage.blend` md5 `f4bd3363bd96a385edf50d6ac643e07e`.

B14 swing-align retarget onto the new (~36°) rest; rifle gates vs f3j3b (slack 0.50 mm):

| clip | bar (mm) | (b) xfer | (a) cage |
|------|----------|----------|----------|
| idle | 71.09 | **23.42** n>31=0 OK elev 37.8° | 41.13 n>31=56 OK |
| walk | 75.61 | **23.45** n>31=0 OK elev 32.8° | 35.52 n>31=24 OK |
| run  | 76.91 | **29.44** n>31=0 OK elev 81.5° | 61.53 n>31=60 OK |
| aim  | 68.36 | **25.27** n>31=0 OK elev 61.4° | 48.70 n>31=63 OK |
| fire | 68.70 | **25.30** n>31=0 OK elev 61.3° | 48.84 n>31=63 OK |
| AU (report only) | — | 21.14 n>31=0 elev 125.2° | 34.81 n>31=15 |

Both pass all five gates. **Pick (b)** — much lower stretch, zero edges over 31 mm. Preferred file: `work/m14/m14_f3v_bind.blend`, identical to xfer, same md5 `0a2cef2e33cc5b5cfaea1e3116d06f86`.

Sheet checks on xfer (no hand–thigh sheets):

| pose | palm–thigh (mm) | n < 6 mm | suspect |
|------|-----------------|----------|---------|
| AU | 387.64 | 0 | no |
| idle | 53.75 | 0 | no |
| run | 235.23 | 0 | no |
| wide-A (58°) | 167.64 | 0 | no |

Clay portraits: `preview/f3v/xfer_{rest,idle,walk,run,aim,fire,AU,wideA}_*.png`.

### 4. Step 5 (scapula / deltoid / texture) — not finished (interrupted 19:19–19:37 CST)

Two bounded geometry attempts on a *copy*, **not** written over bind/xfer:

1. Shrinkwrap mask verts onto a globally smoothed copy of the same mesh: only 199 verts moved, max 6.8 mm — the shelf is still there because the target still contained the flap. Images from that pass (`preview/f3v/fix_rest_back.png` from the first attempt, later overwritten) still showed the left shelf and right deltoid bump.
2. Delete 5164 mask faces on the *reference*, fill, then pull 2495 verts up to 83.5 mm onto that holey target. **Melted / collapsed both shoulders.** dvol −0.00068. That geometry was **not** saved as a preferred blend (`m14_f3v_fix.blend` does not exist). The hung Python mask-rasterizer was killed; it was our step-5 Blender only.

Texture pass on the *unfixed* bind started, then crashed on a bake-image name clash (`StructRNA of type Image has been removed`). Work file `m14_f3v_basecolor.png` (828590 B, md5 `0ffda486255bfa3012e2a53ec7a2f362`) is **not** a finished albedo; official M13 albedo is still `151b754e39a53acd1d32bbd04dcd5084`. No `m14_f3v_tex.blend` yet.

### Still to do (resume here)

- Do **not** reuse the melted-shoulder recipe. Preferred geometry+weights stay `m14_f3v_bind.blend`.
- Texture that bind: transfer UVs from `maya_f3v_posed_orig`, keep M13 on projected good regions, bake only rebuilt regions (or a full selected-to-active bake if the keep-mask composite is too heavy). Work albedo only, never overwrite official.
- Portrait set, clay and textured, rest / idle / run / aim, underarms, thighs, back close-ups.
- A *tighter* left-scapula lip / right-deltoid bump fix is still wanted if it can be done without melting the shoulders; otherwise leave the shelf and report it honestly.

### Interim verdict (19:37 CST)

**Stretch and fusion: pass. Visual bar: not yet.** Not ready for VM or an official M14 snapshot. Live stays M12. Prefer `m14_f3v_bind.blend` / `m14_f3v_xfer.blend` as the F3v bind (gates pass, 0 hand–thigh contact). Prefer `m14_f3v_clean.blend` as the posed-rest reconstruction. Do not prefer cage, the melted step-5 attempt, or any F3u cut archive.

Official md5s (19:37 CST): M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`, official albedo `151b754e39a53acd1d32bbd04dcd5084`, F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`, F3t2_clean `612e6a6f71218cb0b89a12b7bda55e0e`.


### Texture pass (19:40 CST) — ran on the unfixed bind

`m14_f3v_tex.py` UV-transferred from `maya_f3v_posed_orig` (POLYINTERP_NEAREST) and selected-to-active EMIT-baked M13 onto a work albedo (the keep-mask composite was skipped; a Python per-pixel rasterizer had hung for 16+ min earlier).

- Work albedo: `work/m14/m14_f3v_basecolor.png` md5 `0ffda486255bfa3012e2a53ec7a2f362` (828590 B). Official M13 is untouched: `151b754e39a53acd1d32bbd04dcd5084`.
- Textured blend: `work/m14/m14_f3v_tex.blend` md5 `32fc8f3faad129ddf823d265866b9de5` (same geometry and xfer weights as bind; UVs + material added). Bind/xfer md5 unchanged `0a2cef2e33cc5b5cfaea1e3116d06f86`.
- Portraits: `preview/f3v/tex_{rest,idle,run,aim}_*.png` and clay from the earlier xfer/rest_clean sets.

**Texture quality is not good enough.** The baked map is nearly a single skin-color field — face makeup, hair color, and groin detail from M13 did not come through. Visible UV seam lines, a right-breast blotch, and the left-thigh crater are untextured. A follow-up test assigning official M13 directly through the transferred UVs (`preview/f3v/uvtest_rest_*.png`) is also flat on the face and worse on the breasts (bilateral blotches). So the transferred UVs do not land on M13's face/groin islands; a nearest-point UV copy from a different topology is the problem, not only the bake.

Left scapula shelf and right deltoid bump are unchanged (no successful geometry fix). Idle/run/aim poses still show no hand–thigh sheets.

### Verdict (19:42 CST, America/Chicago)

**Not ready for VM or an official M14 snapshot.** Stretch and fusion pass; the visual bar does not (scapula shelf, deltoid bump, thigh crater, flat/seamy albedo). Live stays M12. Prefer `m14_f3v_bind.blend` (identical to `m14_f3v_xfer.blend`) as the F3v bind, and `m14_f3v_clean.blend` as the posed-rest reconstruction. `m14_f3v_tex.blend` is a work textured copy of the same bind, not a visual pass. Do not prefer cage, any melted shoulder attempt, or F3u cut archives.

Official and baseline md5s (19:42 CST): M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`, official albedo `151b754e39a53acd1d32bbd04dcd5084`, F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`, F3t2_clean `612e6a6f71218cb0b89a12b7bda55e0e`.


---

## M14.F3w — field-level fix of shelf, bump, crater (started 19:43 CST)

Keep the F3v pipeline (posed rest, WN+MC, conservative project, 65k, robust transfer (b), B14 gates vs f3j3b). Fix the left scapula shelf, right deltoid bump, and left thigh crater **on the posed-source WN grid**, not by shrinkwrap. Texture later with a real selected-to-active bake or face/groin splice, not nearest-point UVs.

Work goes in `work/m14/f3w_data/` and `preview/f3w/`. Do not overwrite `f3v_data`, official snapshots, or the passing F3v bind. One Blender, shared with Bianca. No install, no official snapshot.

Official and F3v baseline md5s at start (19:43 CST): F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`, F3t2_clean `612e6a6f71218cb0b89a12b7bda55e0e`, M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src` `03c300632b7a5a18541ca4d7d4fe8e20`, official albedo `151b754e39a53acd1d32bbd04dcd5084`, F3v posed_src `32bd4f3a72aec8b7c939a450e1cdf804`, F3v clean `bc47b927cfba22dc59dae8d07634aca1`, F3v bind/xfer `0a2cef2e33cc5b5cfaea1e3116d06f86`. `f3v_data/W_grid.memmap` still present (350 MB, 1.5 mm, shape 353×192×675).

### 1. WN morphology + MC (19:45–19:55 CST)

Pass 1 (`m14_f3w_morph_mc.py`) auto-refined mask centers onto the mid-coronal surface crust (scapula center y=−0.021). Opening then barely touched the hanging shelf (grey_r8, vol 0.015856 vs F3v 0.015858). That field was discarded as a visual fix.

Pass 2 (`m14_f3w_morph_mc2.py`) used visually confirmed boxes from annotated WN slices and posed-source thigh-fan hubs:

- left scapula shelf (opening): box x[−0.125, −0.035], y[−0.090, −0.048], z[0.715, 0.805]
- right posterior deltoid (opening): box x[0.055, 0.155], y[−0.095, −0.045], z[0.745, 0.855]
- left thigh fan/crater (closing): box x[−0.150, −0.070], y[0.000, 0.055], z[0.455, 0.530] — source fan hub (−0.1147, 0.0379, 0.4782), 60 faces, W@hub=0.0015 (true deficit)
- right thigh fan closed too (same F3r2 tear class): box x[0.075, 0.150], y[−0.040, 0.030], z[0.450, 0.525]

Best variant by snout-removal vs core-preservation: **grey_s8_d6_t10** (grey opening r=8/6 vx = 12/9 mm on shelf/deltoid, grey closing r=10/8 vx = 15/12 mm on L/R thighs). Snout occupancy 9499→9003 (−496), core 50488→50484 (−4), left-thigh score box +6 (close wrote 66 voxels on), right-thigh close wrote 1610 on. Slices: hanging snout at y=−0.070/−0.075 is clearly shortened; isolated posterior scrap at y=−0.080 is gone; left-thigh notch at y=0.038 is filled. A short residual stub of the tongue remains at y=−0.075.

MC @ 0.5, island filter: 454803 v / 909738 f, vol=0.015861 (F3v 0.015858), height=0.9780 (dh=−1.54 mm vs posed src 0.9795). Data in `work/m14/f3w_data/` (`W_grid.memmap`, `mc_V.npy`, `mc_F.npy`, `mc_meta.json`, `morph.json`). Slices in `preview/f3w/p2_*`.

### 2. Recon (19:56–20:00 CST)

Same F3v recipe on the pass-2 MC, donor `m14_f3v_posed_src.blend`. Watertight after every stage (bound=0, nonman=0, islands=1).

- MC import: 454803 v / 909738 f, vol 0.015861, height 0.9780, dh=−1.54 mm
- after smooth (10+6): vol 0.015800, height 0.9777, dh=−1.88 mm
- project (hair=25556, good=132458, keep_MC=296789): vol 0.015834
- decimate 65k + re-project: **32434 v / 65000 f**, vol **0.015825**, height **0.9782**, dh=**−1.32 mm**

`m14_f3w_clean.blend` md5 `7e6ca07604e8923985deb5373958d491`. Clay in `preview/f3w/rest_clean_*.png`.

Visual vs F3v clean: the left-thigh punch-through crater is gone; a shallow scar/dimple remains on the upper-outer left thigh, and a crease on the right. The left scapula shelf is only partly reduced — the hanging plate and lateral drip are still clearly visible in `rest_clean_shoulder_back` and the left profile. Right deltoid is slightly cleaner but the mid-scapular recess remains. Not a visual pass on the shelf.

Official and F3v md5s unchanged after recon: M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src` `03c300632b7a5a18541ca4d7d4fe8e20`, albedo `151b754e39a53acd1d32bbd04dcd5084`, F3v clean `bc47b927cfba22dc59dae8d07634aca1`, F3v bind `0a2cef2e33cc5b5cfaea1e3116d06f86`, F3v posed_src `32bd4f3a72aec8b7c939a450e1cdf804`.

### 3. Fusion check (20:02 CST)

`m14_f3w_fusion_check.py` on `m14_f3w_clean.blend` (40 mm wrist-only hand refine, identity world matrix, prefer `char_maya`). **illegal bridge edges = 0**. Palm–thigh 66.84 / 73.21 mm, n<6mm=0. Forearm–torso = 0. Arm–torso mins 2.39 / 1.66 mm are armpit contact, not a weld. Short hand→thigh paths = 0. Watertight confirmed. Fusion **PASS**.

### 4. Bind (b) + B14 gates (20:02–20:03 CST)

Robust transfer from `maya_f3w_posed_orig`: closest-face ok=31332 / 32434, nrm_reject=530, miss=572, inpaint 1102, empty=0, leak-ban 0 verts. All **5 rifle gates PASS**, n>31=0, almost identical to F3v:

| clip | F3w mm | F3v mm | f3j3b bar |
|------|--------|--------|-----------|
| idle | 23.44  | 23.42  | 71.09     |
| walk | 23.48  | 23.45  | 75.61     |
| run  | 29.47  | 29.44  | 76.91     |
| aim  | 25.30  | 25.27  | 68.36     |
| fire | 25.33  | 25.30  | 68.70     |

AU 20.93 mm (not a gate). Elevations classic (idle 37.8, walk 32.8, run 81.5, aim 61.4, fire 61.3). Sheets: AU 387.64, idle 53.60, run 235.24, wide-A 167.64 mm, n<6mm=0, no suspect sheets.

`m14_f3w_xfer.blend` md5 `8acd7b996ac2507f989150be45a5bf06`, preferred `m14_f3w_bind.blend` md5 `1989845b38817c3760fd042a620fe6bd` (same contents as xfer plus pick). Official and F3v md5s unchanged, including F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`.

Note: `evaluate_candidate` / exec'd f3n helpers rebound `JSONP` to `work/m14/m14_f3n_results.json` (same path F3v already used). A copy of this run is at `preview/f3w/f3w_bind.json`. No official file was written.

### 5. Texture (20:06–20:10 CST)

Selected-to-active bake from `maya_f3w_posed_orig` (UVs present: `UVMap`, 186158 loops). Source material forced to Emission sampling official `m13_basecolor.png` (image `m10_basecolor` already pointed at that path). New target map `UV_F3W`: smart_project angle 66° + pack, island margin 8 px at 2048, bake margin 16 px EXTEND, cage extrusion 4 mm, max ray 12 mm. EMIT bake succeeded in ~4 s.

`m14_f3w_basecolor.png` (2048², 1 418 728 B) md5 `c4fb557b37e46524afa0f30a8b0d1f19`. Stats: mean (0.386, 0.235, 0.169), std=0.2268, min=0, max=0.643, uniq~350 — **not a flat field** (F3v nearest-point bake was). Official M13 albedo **unchanged** `151b754e39a53acd1d32bbd04dcd5084`.

Visual check of `preview/f3w/tex_rest_{face,chest,groin,front,back,thighs,underL}.png`:
- Face: eyes, brows, lips, and hair-bun colour come through. Softer and grainier than M12 (`m12_face.png`). A dark neck-seam collar remains.
- Nipples/areolae are present; a dark smear/blotch still sits beside both, worse on the character's left breast.
- Groin/pubic colour comes through.
- Hair/braid is slightly darker than skin (colour transferred, not a flat fill).
- Torso has residual grain and some island-edge seams. Breast blotch not fully cleaned.

`m14_f3w_tex.blend` md5 `a0a47589130940159615163ad0128bd7` (re-saved at rest after posing). Textured portraits: rest, idle (peak f=39), run (f=2), aim (f=62) — front/back/3-4/left/right, underarms, thighs, scap/shoulder-back, face, chest, groin. Clay already in `rest_clean_*` and bind `xfer_*`. M12 face/front rendered read-only from the live candidate; M12 file was not saved.

Splicing original face/groin patches (option b) was not required for a first populated bake and was not run; it remains available if seams on the face stay unacceptable.

### Verdict (20:10 CST, America/Chicago)

**Not ready for VM or an official M14 snapshot.** Stretch, fusion, watertight, height/volume, and sheet checks all pass at F3v quality (gates 23–29 mm). Visual bar is not met: the left scapula shelf is only partly reduced (hanging plate and lateral drip still obvious in `rest_clean_shoulder_back`), the left thigh punch-through hole is closed but a scar/dimple remains, and the new albedo still has a neck seam plus breast blotches. Live stays M12. Prefer `m14_f3v_bind.blend` for the passing bind until a later pass clearly beats F3v visually; `m14_f3w_bind.blend` is a valid stretch-passing sibling with a better (but still imperfect) thigh and a real (not flat) albedo on `m14_f3w_tex.blend`.

Official and baseline md5s (20:10 CST): M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src.blend` `03c300632b7a5a18541ca4d7d4fe8e20`, `m14_f3n_base.blend` `216738c6f654687ac35e5369bddcb52a`, official albedo `151b754e39a53acd1d32bbd04dcd5084`, F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`, F3t2_clean `612e6a6f71218cb0b89a12b7bda55e0e`, F3v posed_src `32bd4f3a72aec8b7c939a450e1cdf804`, F3v clean `bc47b927cfba22dc59dae8d07634aca1`, F3v bind/xfer `0a2cef2e33cc5b5cfaea1e3116d06f86`. No official M14 snapshot was written.

---

## M14.F3x — sagittal-mirror the remaining scapula plate and thigh scars (started 20:11 CST)

F3w bind, fusion, and albedo all pass, but `preview/f3w/rest_clean_back.png` still shows a large left scapula plate (~80 mm wide); a 12 mm opening cannot remove it. The right scapula is much cleaner. F3x replaces the bad posterior WN with a feathered mirror of the clean side, then re-runs the F3w/F3v pipeline and the F3w EMIT bake (plus neck-seam and breast-blotch fixes).

Work goes in `work/m14/f3x_data/` and `preview/f3x/`. Do not overwrite `f3w_data`, F3w/F3v preferred binds, official snapshots, or the official albedo. One Blender, shared with Bianca. No install, no official snapshot unless both stretch and visual bars are clearly met.

Official and F3w baseline md5s at start (20:11 CST): M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, M13/`m14_src` `03c300632b7a5a18541ca4d7d4fe8e20`, f3n_base `216738c6f654687ac35e5369bddcb52a`, official albedo `151b754e39a53acd1d32bbd04dcd5084`, F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`, F3t2_clean `612e6a6f71218cb0b89a12b7bda55e0e`, F3v posed_src `32bd4f3a72aec8b7c939a450e1cdf804`, F3v clean `bc47b927cfba22dc59dae8d07634aca1`, F3v bind `0a2cef2e33cc5b5cfaea1e3116d06f86`, F3w clean `7e6ca07604e8923985deb5373958d491`, F3w bind `1989845b38817c3760fd042a620fe6bd`.

### 1. Midline + feathered WN mirror (20:14–20:17 CST)

Pass 1 used a glute-contaminated midline (x=+0.0087, pulled by the more-posterior right cheek) and punched a medial braid exclude, leaving a spine-shoulder gap and a misfit blob. That field was discarded.

Pass 2 midline from the mid-scapular groove only (z 0.70–0.84): **x_mid = −0.00351 m**, std 2.29 mm. Hips midpoint was +0.00250. ICP of the mirrored right back onto the left ring wanted a 16° / 38 mm move and was rejected (pure mirror used).

Mask (posterior, off-arm / off-deltoid cap), feather 15 mm cosine:
- core box x[−0.120, −0.018], y[−0.092, −0.034], z[0.698, 0.822]
- Snout/plate at y=−0.070 is gone; left scapular mass now roughly mirrors the clean right. A shallow spinal saddle remains at the medial-superior edge. Volume 0.016109 (F3w MC 0.015861, posed src 0.016091) — close to the posed source; the +248 ml vs F3w is consistent with replacing a thin shelf with scapular flesh.

Thigh mirrors were **skipped**: both anterolateral sides show similar residual dents on the front envelope (L max 20.9 mm, R 22.7 mm), so a sagittal copy would transfer a crease onto a scar. F3w deltoid opening is left untouched (source field is F3w W_grid).

MC @ 0.5, island filter: 460185 v / 920510 f, height 0.9780 (dh=−1.54 mm), watertight recipe next. Data in `work/m14/f3x_data/`. Slices `preview/f3x/{base,mir}_scY*.png`.

Pass 3 (more medial AABB x to −0.018, still 15 mm box feather) closed the y=−0.070 spine gap in the slices and produced a watertight recon (32429 v / 64998 f, height 0.9782, vol 0.016071, dh=−1.32 mm, `m14_f3x_clean.blend` md5 `84140e349303ef980ce8fcf1dda9ccfe`). Clay, however, shows a **rectangular stamp**: hard inferior shelf, medial cavity next to the braid, leftover lower-lateral drip outside the box, and a chopped upper-left trap. Raw MC already has the stamp, so this is the field, not the smooth. Archived at `preview/f3x/pass3_box/`. **Not accepted.** Pass 4 remorph: ellipsoid core, 22 mm feather, braid-voxel protect, ring Gaussian, cover the drip.

### 2. Further remorphs (20:23–20:33 CST) — no accepted field

Diagnosis after pass 3's clay fail: the "80 mm plate" is *wide*, not 80 mm *deep*. Mid-plate posterior depth vs the mirrored right is a systematic **≈21 mm** (left y≈−0.069, right y≈−0.089 in the mid-scapula window). That offset is likely torso yaw / pose-depth asymmetry plus thinning from the F3w opening. The deep 30–44 mm mismatches are almost all at the nape (z 0.82–0.86, x≈−0.02) and are braid/neck anatomy, not the plate. ICP of a rigid mirrored back consistently wanted ~16° / 38 mm and was rejected every pass (pure mirror / surface map only).

| Pass | Method | Visual | Vol vs F3w MC / vs posed src |
|------|--------|--------|------------------------------|
| 1 | Glute-contaminated midline x=+0.0087 + medial braid slab | Spine/neck gap, misfit blob | discarded |
| 2–3 | Mid-scap midline x=−0.00351, AABB + 15 mm feather, full volume replace | **Rectangular stamp**, inferior shelf, medial cavity, leftover lateral drip. Recon was run anyway (see below) and rejected. | 0.016109 / 0.016071 clean |
| 4 | Large ellipsoid, 22 mm feather, 12 mm braid protect (reached the back skin), ring Gaussian | Detached inflated left "shoulder pad", huge medial cavity | 0.016119 |
| 5 | Posterior-envelope trim only | Almost no change (the plate is not a depth protrusion at mid-scap; off=0) | = F3w |
| 6 | Safe surface-band replace + hole/halo guards | Tiny occupancy change; no plate removal | 0.015896 |
| 7 | Full column surface-shift, 12 mm clamp, **no** y-taper | Interior sheets/holes (band-edge discontinuity); clamp saturated (p50=−12 mm) | 0.016019 |
| 8 | High-pass only (45 mm bias subtracted, ±8 mm), tapered | No clear improvement over F3w; some added gouges | 0.015870 |
| 9 | Full 21 mm depth transfer, tapered, clamp 25 mm, BAND 40 mm | Over-inflated scapular pad, drip remains, slight medial gap. Vol 0.016107 almost matches posed src, but it looks like a pad, not a clean scapula. | +246 ml / +16 ml |
| 10 | 55% of the raw depth, tapered, clamp 14 mm (p50=−8.8 mm) | Puffier than F3w but still a blotchy mass with the lateral drip | 0.015997 |

Thigh mirrors stayed skipped: both anterolateral sides show similar residual dents on the front envelope (L max 20.9 mm, R 22.7 mm). Copying one would transfer a crease onto a scar. The F3w deltoid opening was left untouched (every pass started from F3w `W_grid`).

**Rejected recon (pass 3 only):** `work/m14/m14_f3x_clean.blend` md5 `84140e349303ef980ce8fcf1dda9ccfe`, 32429 v / 64998 f, watertight, height 0.9782 (dh=−1.32 mm), vol 0.016071. Clay `preview/f3x/pass3_box/rest_clean_{back,shoulder_back}.png` shows the rectangular stamp. Do **not** treat this file as an F3x candidate. Current `f3x_data/` holds the last (pass 10) field, also not accepted.

### 3–4. Fusion, bind, texture, portraits — not run

No field was visually cleaner than F3w's left scapula without introducing a stamp, a pad, a hole, or a leftover drip. Running the rest of the pipeline on a rejected field would not produce a VM-ready candidate. F3w bind / albedo and F3v bind are unchanged.

### Verdict (20:33 CST, America/Chicago)

**Not VM-ready.** F3x did not beat F3w visually on the left scapula plate. Prefer F3v_bind (and F3w as the stretch-passing sibling with a real albedo). Live stays M12. No official snapshot.

Preferred still:
- F3v bind `work/m14/m14_f3v_bind.blend` md5 `0a2cef2e33cc5b5cfaea1e3116d06f86`
- F3w bind `work/m14/m14_f3w_bind.blend` md5 `1989845b38817c3760fd042a620fe6bd`
- F3w albedo `work/m14/m14_f3w_basecolor.png` md5 `c4fb557b37e46524afa0f30a8b0d1f19`
- F3w back (the remaining plate): `work/m14/preview/f3w/rest_clean_back.png` and `rest_clean_shoulder_back.png`

Official md5s unchanged at 20:33 CST: M13/m14_src `03c300632b7a5a18541ca4d7d4fe8e20`, M12/live `2b0304a3b203f08c9ccfe2c44bce8729`, f3n_base `216738c6f654687ac35e5369bddcb52a`, official albedo `151b754e39a53acd1d32bbd04dcd5084`, F3r2_cage_all `9d2775b06f0fd9bb6369233f3f8dd9af`.

If F3x is retried: the plate is a wide, ~21 mm-shallow left mid-back (plus a lower-lateral drip), not a volume you can stamp. World-Y sagittal copy fights a pose-depth bias; a pose-aligned frame or a mesh-space sculpt symmetry (high-pass in a frame that removes torso yaw) is more promising than another WN AABB/ellipsoid replace. Keep the nape/braid (z≳0.82, |x|≲0.03) out of the mask.

## M14.F3x closed — F3y starts from F3w bind/tex (20:34 CST, America/Chicago)

F3x field-mirror is rejected. F3y is based on:
- bind `work/m14/m14_f3w_bind.blend` md5 `1989845b38817c3760fd042a620fe6bd`
- tex `work/m14/m14_f3w_tex.blend` md5 `a0a47589130940159615163ad0128bd7`

User review: `tex_rest_front` is close to M12, but idle front/back show a twisted torso, en-pointe feet, and a crumpled left clavicle/chest flap. Priority: (1) retarget sanity vs M12, (2) idle flap, (3) mesh-space scapula plate, (4) texture (nipples, hair, thigh scratch, neck seam). Then gates, fusion, sheets, M12 side-by-side portraits. No official snapshot, no install, one Blender.

### 1. Retarget sanity — done 20:40 CST

M12 was opened read-only (md5 still `2b0304a3b203f08c9ccfe2c44bce8729`) and never saved. F3w bind md5 still `1989845b38817c3760fd042a620fe6bd`. Side-by-sides in `preview/f3y/sbs_{idle,walk,run,aim,fire,rest}_front.png` (idle also back). Same world-front camera, hips XY-aligned, feet on z=0. Canonical frames: idle 39, walk 13, run 2, aim 62, fire 7.

M12 has no packed rifle actions (only diagnostic poses + leftover Mixamo `Layer0`). Two methods were applied in memory:

| clip | B14 M12/F3w yaw, elev, footL/R | local-quat M12 elev, footL/R | local-quat F3w elev |
|------|--------------------------------|------------------------------|---------------------|
| idle | −45.2, 35.2/37.8, −37.4/−37.6 | 36.8/37.2, **−5.9/−18.8** | 43.5/47.7 (feet match M12) |
| walk | −86.7, 17.7/32.8, −31.9/−73.1 | 63.8/87.3, −33.5/−32.7 | 47.3/105.0 |
| run  | −76.8, 81.5/38.3, −61.1/−38.9 | 81.3/107.2, 13.4/−17.2 | 90.1/113.1 |
| aim  | −50.2, 61.4/51.6, −37.4/−37.6 | 99.2/95.1, 1.0/−35.4 | 91.7/100.8 |
| fire | −50.9, 61.3/50.7, −37.4/−37.6 | 100.6/95.2, 1.5/−35.9 | 93.2/100.1 |

- **B14 on F3w already matches B14 on M12.** Wrapped world-rotation mean 2.2–2.8°, max 7.8–10.1° (thumbs / RightForeArm). Hip yaw, arm elev, and foot pitch are identical. The +18° rest is *not* the source of the twisted idle — B14 itself produces that pose on official M12.
- **The en-pointe idle is B14's foot pitch (−37°)** vs local-quat (−5.9/−18.8). Walk B14 right foot is −73°. `m12_local_idle_front.png` is the recognizable rifle idle (D_rifle / M13_Walk method): flatter feet, natural rifle hold. `m12_b14_idle_front.png` is the same profile / pointed-toe pose as F3w's `tex_idle_front.png`.
- **Local-quat copied onto F3w keeps feet/hips but misses the arm world pose by ~18°** (LeftArm/ForeArm 19.4°), as expected from the new rest. Body-mean without hands is 3.3°; the arm chain carries the rest offset.
- Hip yaw is the same under both methods (−45° on idle vs −90° at rest, i.e. a 45° turn). The “front” portraits look sideways because the clip turns the hips, plus B14's more pointed feet. Official-style local-quat still reads as a rifle idle.

Conclusion: use **M12's clip setup (local-quat / M13_Walk) baked through the old rest** so F3w's world pose matches M12 local-quat, including the arms. Do not keep B14 as the playback retarget. Next: bake into an F3y bind copy (do not overwrite F3w).

Note: the compare exec of f3n helpers rebound `JSONP` and briefly overwrote `work/m14/m14_f3n_results.json`. That file was restored from `preview/f3w/f3w_bind.json` (the F3w bind already used this path). F3y summary lives at `preview/f3y/f3y_retarget.json`.

### 2. Bake clips through M12 rest — resumed 22:26 CST

Official/F3w md5s confirmed intact at 22:25 CST: F3w bind `1989845b38817c3760fd042a620fe6bd`, F3w tex `a0a47589130940159615163ad0128bd7`, M12/live `2b0304a3b203f08c9ccfe2c44bce8729`. No Blender running (shared with Bianca).

A first bake at 20:42 saved `rifle_*` actions with **0 F-curves** (`keyframe_insert` is unreliable in `blender -b`). Gates run at 20:45 on that file was invalid (stretch 0.00 mm, mesh stayed in rest). A 20:46 rebake wrote 226 F-curves/clip, but **playback** at the canonical frames did not match the live bake (walk left foot **+33.4°**, yaw −6.8°; aim elev +1.2°). Live world-rot error during keying was 0.000°. Likely cause: the action was assigned while keying, so later `frame_set` / bezier interpolation could fight the pose, and handles were default BEZIER. Recopying F3w bind onto `m14_f3y_bind.blend` and rebaking with the action detached, LINEAR/VECTOR keys, and quaternion hemisphere continuity.

**Bake accepted (22:27 CST).** `m14_f3y_bind.blend` md5 `a74ca1ec23f17ae5fae7da31331da9e3`. All five clips: 226 F-curves, playback world-rot error **0.000°** on every frame, canonical-frame elev/foot/yaw error **0.000** vs M12 local-quat. F3w bind and M12 md5s unchanged. B14 copies kept as `rifle_*_b14`. Next: gates, sheets, portraits, flap diagnosis.

The 22:28 CST gates/portraits on that bake are **invalid**. Playback rotation matched M12, but `local_quat_copy` copied raw Mixamo `pose.location` (centimetres in the FBX bone basis; Mixamo armature object scale is 0.01). Hips landed at world ≈ (4.31, −0.63, −0.95), stretch read 336–3078 mm of leftover/root-travel artefact, and camera-align on the unparented F3y mesh exploded the portraits (stretched legs). Official M13_Walk does **not** copy raw location: it copies quats, pins hips XY at dest rest, follows Mixamo *world*-Z bob, and plants feet. Recopying F3w bind and rebaking with that hips treatment.

### 3. Rebake with M13_Walk hips (world-Z bob + plant) — 22:34 CST

**Bake accepted.** `m14_f3y_bind.blend` md5 `66bda3f31c381317c5f1ba16c5bc5830`. All five clips: 226 F-curves, live/playback world-rot error **0.000°**, world-position error **0.000 mm**, canonical elev/foot/yaw error **0.000**. Hips stay near dest rest (idle world (0.0515, −0.0248, 0.5596)); plant dZ idle −58 mm, walk −17 mm, run −47 mm, aim −100 mm, fire −103 mm. F3w bind and M12 md5s unchanged. B14 copies kept as `rifle_*_b14`.

### 4. Gates, sheets, portraits, flap diagnosis — 22:36 CST

Rifle gates vs f3j3b on the accepted M13_Walk bake, all 5 **PASS**, n>31=0:

| clip | stretch mm | bar | palm–thigh mm |
| idle | 18.16 | 71.09 | 181.28 |
| walk | 17.19 | 75.61 | 197.33 |
| run  | 21.17 | 76.91 | 337.53 |
| aim  | 22.91 | 68.36 | 290.67 |
| fire | 23.28 | 68.70 | 287.27 |

Sheet AU palm–thigh 387.64 mm, n<6mm=0, not suspect. These are *better* than F3w's B14 gates (23–29 mm). Portraits: `preview/f3y/f3y_{idle,walk,run,aim,fire,rest,au}_{front,back,q,left,chest,underL,scap}.png`. Idle is a recognizable rifle stance (feet not en pointe, torso not twisted). `underL` framing missed the armpit after the −45° yaw — will retarget close-ups later. Tight flap region: of the 25 most-displaced left-chest verts, **0** have chest+arm in the top-3 weights (they are almost pure LeftArm motion from A-pose). The B14 crumpled clavicle/chest flap was largely a retarget artifact. Next: a tighter clavicle-band weight/geometry check, then mesh-space scapula relax.

### 5. Clavicle check + mesh-space scapula relax — 22:43 CST

Tight left clavicle band (z 0.74–0.84, front): 511 verts, 457 have mixed arm+chest/shoulder weights, but posed laplacian p95 is **lower** on the left (3.35 mm) than the right (4.10 mm). No weight edit — the B14 crumpled flap was a retarget artifact and is gone in the M13_Walk idle.

First Taubin+right-HP pass was too conservative (mean move 0.96 mm, max 3.6 mm); the 80 mm plate remained. Second pass: left is the flatter side (mean lap 0.85 vs 1.47 mm right). Transferred the right’s low-frequency **shape** after removing the mean depth offset (−3.51 mm), plus 40% mirrored high-pass, feather 15 mm, cap 12 mm (54 verts capped). Move mean 4.61 / p95 11.02 / max 12.0 mm. Volume 0.015825 → 0.015827, height still 0.97822 m. Mid-plate L−R dy 13.0 → 11.1 mm (bias not copied). Fusion still 0 direct hand–thigh edges, min hand–thigh 66.84 mm, watertight. Nape/braid protected. After images: `preview/f3y/f3y_rest_after2_{back,shoulder_back,scap,front}.png`. The left plate now has a plausible fossa; a small lower-lateral drip remains. Bind md5 `eea89952d664d8cc7c63b2a9449868fb`. F3w/M12 unchanged.

### 6. Texture fixes — 22:48–22:50 CST

Copied F3w tex → `m14_f3y_tex.blend` and albedo → `m14_f3y_basecolor.png` (F3w originals untouched). Transferred F3y bind mesh coords. Albedo edits (do not overwrite M13 `151b754e…` or F3w `c4fb557b…`): areolae darkened toward M13 donor (mean 111/62/48, core 90/48/35); hair shifted slightly toward torso skin (already near-skin, like M12); neck band blurred; 36 px left-thigh scratch inpainted. A second pass pulled hair 70% toward slightly darker skin and rebuilt the neck band (3075 dark px). Albedo md5 `819e7939f0614639405849e1a594a2d4`. Areolae are more visible; the neck seam is reduced but still visible; an underarm bake artifact remains. Official M12 hair is also skin-toned — F3w’s “pale hair” was partly lighting.

### 7. Gates, fusion, M12 side-by-sides — 23:02 CST

First action transfer into the tex file **corrupted quaternion component order** (LeftArm / feet did not match the bind). Textured idles looked melted; those portraits are invalid. Actions were deleted and re-appended from the bind; verification matches bind idle (Hips `(0.9244, -0.00588, -0.38091, 0.019)`, LeftArm `(0.91189, 0.29185, 0.12328, 0.26092)`). Tex md5 after the fix: `707b0d7c1b2933881617aeb165f69755`.

Re-measured gates on the corrected tex (same mesh/actions as the bind, post-scapula):

| clip | stretch mm | bar | result |
| idle | 18.16 | 71.09 | PASS, n>31=0 |
| walk | 17.19 | 75.61 | PASS, n>31=0 |
| run  | 21.17 | 76.91 | PASS, n>31=0 |
| aim  | 22.91 | 68.36 | PASS, n>31=0 |
| fire | 23.28 | 68.70 | PASS, n>31=0 |

Fusion: 0 direct hand–thigh edges, rest palm–thigh 66.84 mm, watertight, height 0.97822 m, volume 0.015827. Corrected portraits + M12 side-by-sides (M12 left, F3y right): `preview/f3y/sbs_{rest,idle,walk,run,aim,fire}_{front,back,chest,scap}.png` plus `sbs_{rest,idle}_face.png`. Individual F3y: `preview/f3y/f3y_tex_{clip}_{view}.png`. Clay bind/gates set from 22:36 (pre-scapula idle) and `f3y_rest_after2_*` (post-scapula rest). M12 SBS still shows a leftover non-body mesh on official M12’s left side (hide gap). F3w bind/tex and official M12/M13 md5s unchanged throughout.

# F3z — restore M12 silhouette (started 23:06 CST)

F3y is accepted as the pose/gate base but is visually much slimmer than M12 in `preview/f3y/sbs_idle_front.png` (smaller breasts, narrower hips/thighs/butt, leaner torso). Gabriel’s brief: keep Maya’s proportions. F3z is a **new copy** of F3y bind `eea89952d664d8cc7c63b2a9449868fb` / tex `707b0d7c1b2933881617aeb165f69755`. Will not write official/M12/live, F3w, or F3y outputs. No snapshot, no install.

### 1. Girth survey M12 vs F3y at rest — started 23:06 CST



### 1. Girth survey M12 vs F3y — results 23:12 CST

Official M12 `2b0304a3…` and F3y bind `eea89952…` were not written (reconfirmed after both runs). First stitched-ring pass is discarded (loops wound twice: e.g. bust 1177 mm). Trusted numbers use convex-hull perimeters and a torso-only (no-arm) slice.

**Whole-mesh rest (arms included in torso hulls; F3y’s +18° rest opens the arms, so bust/waist/hip hulls are not comparable):**
height M12 979.5 vs F3y 978.2 mm (−0.14%); mesh volume +0.87% (0.015690 vs 0.015827). Mid-thigh L +0.35% / R −0.11%; upper arm L −1.98% / R −1.27%. Breast proj L +0.94% (65.5 vs 66.1 mm), R +1.08% (37.1 vs 37.5 mm) — both characters are L≫R asymmetric. Breast vol L +10.8%, R +3.6%.

**Torso-only rest hulls (arm verts excluded):**

| site | M12 girth mm | F3y girth mm | d% | M12 w×d mm | F3y w×d mm |
| bust | 590.7 | 633.7 | +7.28 | 129×225 | 148×228 |
| underbust | 380.8 | 385.6 | +1.28 | 129×107 | 135×105 |
| waist | 335.4 | 344.2 | +2.61 | 50×145 | 42×149 |
| hip | 622.3 | 682.1 | +9.61 | 233×155 | 252×163 |

Waist width (~50 mm, only 30 segs at z=0.520) is a bad slice (too low / incomplete) and should not be trusted as a waist tape. The other torso-only rest girths say **F3y is not slimmer at rest** — slightly fuller at bust and hip, volume slightly up.

**Visuals vs numbers:** `preview/f3y/sbs_rest_front.png` / `sbs_rest_chest.png` are reasonably close (F3y a bit more athletic). `sbs_idle_front.png` / `sbs_idle_chest.png` show the real problem: in rifle idle, F3y’s breasts, hips, thighs and torso deflate and she also reads slightly more in profile. A first idle pass accidentally measured the rest mesh (`obj.data`), so idle girths were identical to rest — useless. Next step measures the **evaluated** idle mesh and restores the posed silhouette by projecting F3y toward posed M12, then inverting LBS back to rest (no arm shrinkwrap onto M12’s tight A-pose; keep fossa / watertight / no fusion). Writes only new `m14_f3z_*` files.

Logs: `preview/f3z/f3z_girths.log`, `f3z_girths.json`, `f3z_girths2.log`, `f3z_girths2.json`.

### 2. Posed silhouette restore (idle shrinkwrap → rest) — started 23:13 CST


### 2. Posed silhouette restore — results 23:32 CST

Official M12 `2b0304a3…`, F3y bind `eea89952…` / tex `707b0d7c…`, and F3w `1989845b…` were not written.

**Key finding:** F3y is **not slimmer at rest**. Mesh volume +0.87% vs M12, height −1.3 mm. Torso-only rest hulls: bust +7.3%, underbust +1.3%, waist (z 0.56–0.64) +1.3%, hip +9.6% (some arm contamination possible). Mid-thigh and upper-arm tapes from the convex-hull survey are within ~2%. Breast projection at rest is essentially equal (L 65.5 vs 66.1 mm, R 37.1 vs 37.5 mm). `sbs_rest_front` already looks close.

The slimming Gabriel flagged is in **rifle idle**. Bone worlds (including Head, Spine, Arms, Legs) match M12 at **0.000° / 0.00 mm** — the bake is correct. Evaluated idle volume is −1.97% vs M12. Camera-X silhouette (torso band, |x|≤0.16): bust 204 vs 216 mm (−5.2%), waist 166 vs 178 mm (−6.5%), hip and mid-thigh outer width ≈ 0%. F3y’s chest average normal points more downward (z −0.26 vs −0.02). Combined with a slightly shinier material and official’s leftover side mesh, this reads as “much slimmer” in `preview/f3y/sbs_idle_front.png`.

**Morph attempts** (all on new `m14_f3z_*` copies; F3y never overwritten):

1. Cylindrical (s,θ) envelope — slimmed F3y (torso mean dr −2.3 mm). **Not saved.**
2. Inflate-only nearest wrap — too weak (rest-move mean 0.86 mm). Temporary bind `7cec7a8d…` discarded. SBS cameras were on the wrong side (+Y is front).
3. Full nearest wrap including arms/head — **rejected**: 31 hand–thigh edges, palm–thigh 5.61 mm. Bind discarded, reset from F3y.
4. **sil4 (kept):** torso/breast/hip/thigh only, no arms/head, smoothed nearest, cap 25 mm, strength 0.75. Fusion 0, boundary 0, palm–thigh 64.55 mm, watertight, height 0.97822, volume 0.015896. Idle waist silX now 172.5 vs 177.8 mm (−3.0%). **Idle bust silX unchanged at 204.2 mm (−5.2%).** Chest normal only slightly improved. This does **not** restore the idle breast/bust silhouette.

F3z bind md5 `cacf9688335840f348d737141b4bbbd8`. Weights are the F3y groups on the same topology (not re-projected). Rifle gates, texture (neck seam, underarm hole, even areolae, less-shiny official-like material), and scapula drip are **not done**. sil4 SBS frames are over-exposed and idle M12 is contaminated by leftover/framing issues — do not treat `preview/f3z/sbs_idle_*.png` as a fair visual. Prefer the F3y SBS set for the proportion problem.

### 3. Next (not started in this turn)
Re-run 5 rifle gates + fusion/sheets on the sil4 bind if we keep it; otherwise prefer F3y/F3w. Then neck/underarm/areolae/scapula-drip/material. Fair SBS with the F3y camera path (per-character shots, hide leftover M12 meshes, 50–85 mm, lower energy).


### 3. Rifle gates on sil4 bind — 23:33 CST

F3z bind `cacf9688335840f348d737141b4bbbd8` (not overwritten after the run). F3y/F3w/M12 md5s unchanged.

| clip | stretch mm | bar | n>31 | result | palm–thigh mm |
| idle | 18.84 | 71.09 | 0 | PASS | 179.97 |
| walk | 17.71 | 75.61 | 0 | PASS | 196.57 |
| run  | 20.67 | 76.91 | 0 | PASS | 334.09 |
| aim  | 22.47 | 68.36 | 0 | PASS | 287.35 |
| fire | 22.86 | 68.70 | 0 | PASS | 284.01 |

AU sheet palm–thigh 387.76 mm, n<6mm=0, not suspect. Fusion at rest: 0 direct hand–thigh edges, palm–thigh 64.55 mm, watertight. Gates are in the same band as F3y (18–23 mm). Texture / neck / areolae / material / scapula drip not started. Fair idle SBS not delivered (sil4 frames are over-exposed and idle M12 is contaminated). **VM-ready: no.** Prefer F3v_bind / F3w / F3y until a later pass clearly restores the idle silhouette and still passes gates. Live stays M12. No snapshot, no install.


### 4. Weight verify + F3z rest girths + fair SBS — 23:36 CST

Weights on the sil4 bind: 55 groups, all names match deform bones, every vertex weight-sum is exactly 1.0000 (zero=0, |sum-1|>0.02=0). Same topology as F3y; groups were kept, not re-projected from M12. Bind was not saved (already `cacf9688…`).

F3z rest girths (torso-only hulls; limbs with bone-axis rmax 0.10/0.08), vs M12 measured in the same session:

| site | M12 mm | F3z mm | d% |
| bust | 590.7 | 634.7 | +7.4 |
| underbust | 380.8 | 388.7 | +2.1 |
| waist | 380.8 | 388.9 | +2.1 |
| hip | 622.3 | 683.8 | +9.9 |
| mid-thigh L/R | 357.1 / 355.7 | 395.3 / 398.6 | +10.7 / +12.1 |
| upper arm L/R | 331.2 / 328.5 | 346.0 / 348.6 | +4.5 / +6.1 |
| breast proj L/R | 70.9 / 42.4 | 69.8 / 47.0 | −1.5 / +10.7 |
| height / vol | 979.5 mm / 0.015690 | 978.2 mm / 0.015896 | −0.14 / +1.3 |

Limb tapes with rmax are lower than the earlier unfiltered hulls (those were polluted). At rest F3z is still not slimmer than M12.

Fair clay SBS (F3y camera path, Standard view, exposure −0.15, per-character align, leftover M12 meshes hidden from render except the known official arm scrap): `preview/f3z/sbs_{rest,idle}_{front,side,back,chest}.png` (M12 left, F3z right). Singles: `f3z_clay_*` and `m12_clay_*`. Earlier over-exposed frames are in `bad_sil4_sbs/`. Visually: rest is close (side profile especially). Idle still shows F3z slimmer in breasts, hips, thighs and butt — sil4 did not restore the posed silhouette. Texture / neck / areolae / material / scapula drip not started. **VM-ready: no.**


# F4a — fix idle skinning from F3y bind (started 23:38 CST)

F3z SBS confirmed rest shapes are nearly identical (`preview/f3z/sbs_rest_side.png`) while idle looks like a different body. Idle bone worlds match at 0.000°, so this is a **skinning** problem. F4a starts from F3y bind `eea89952d664d8cc7c63b2a9449868fb` (rest shape kept; sil4 morph dropped). Writes only new `m14_f4a_*` files. Will not write official/M12/live, F3w, F3y, or F3z.

### 1. Diagnose skinning — started 23:38 CST


**Diagnosis (23:40 CST), blend not saved (F4a still equals F3y `eea89952…`).**

Armature modifiers are already the same: `use_deform_preserve_volume` / dual-quaternion **False** on both, vertex groups on, envelopes off. No breast, chest, twist, or helper deform bones on either rig. Both have the same 55 Mixamo deform bones (plus `neutral_bone`). M12 has 8 extra *mask* vgroups (`_hipband`, `_part_body`, `_part_cuff`, `_part_handL/R`, `_part_head`, `m12_shrink`, `wrap_body`) that are not deform bones. F3y mesh is unparented; M12 mesh is parented to its armature. Idle bone *rotations* still match at 0.000°; a uniform ~1.31 mm world translation was seen before plant-align (not a rotation mismatch).

Idle posed error via rest-space correspondence (F3y vert → closest M12 rest triangle, barycentric, then M12 posed image), 0–40 mm heatmaps at `preview/f4a/heat_idle_{front,side,back,chest,q}.png`:

| region | n | mean mm | p50 | p95 | max |
| breast | 1081 | 10.17 | 9.78 | 23.78 | 26.17 |
| torso | 3788 | 6.36 | 4.20 | 19.05 | 29.46 |
| hip | 563 | 3.21 | 2.22 | 7.58 | 21.66 |
| thigh | 5813 | 9.07 | 1.77 | 37.81 | 347.91 |
| combined | 11245 | 7.97 | 2.92 | 25.30 | 347.91 |

Nearest-to-posed-M12 surface (same verts) is smaller (breast p95 10.1, thigh p95 11.2); the thigh max 347 mm is a bad correspondence (inner-thigh/crotch), visible as red blobs on the heatmap. Breast/torso error of ~10–24 mm is the real skinning gap (yellow/green on the chest). SBS cameras are the F3y set (front/side/back/chest/q, lens 70, Standard, exposure −0.15, `align_arm_only`). Next: transfer M12 weights onto F4a over torso/breast/hip/thigh with a feather into the arms.

### 2. Weight transfer — started 23:41 CST


**Weight transfer + idle shape + gates (23:44–23:46 CST).**

Both meshes already used top-4 influences (F3y mean 2.55, M12 mean 2.00, max 4). Transferred M12 deform weights (barycentric from the closest rest triangle, top-4, normalized) onto 13381 F4a verts over torso/breast/hip/thigh, feathered into shoulders/armpits/knees; hands, arms, feet, head kept F3y weights. Rest-dist > 22 mm skipped. Weight sums: |sum-1|>0.02 = 0, zero = 0. Armature modifier matched (preserve_volume still False). Rest fusion 0, palm–thigh 66.84 mm, watertight.

Idle rest-corr error after weights only: breast p95 12.0 mm (was 23.8). Residual still above the threshold, so an idle-only shape key `f4a_idle_corr` was added (10548 verts, cap 25 mm). With the shape on, idle breast rest-corr is mean 0.05 / p95 0.00 / max 3.06 mm. Combined idle p95 9.39 mm (thigh max still ~324 mm from bad crotch correspondence). A driver was attached so the shape is 1 when the armature action is `rifle_idle`, but it did **not** evaluate in Blender 4.2 background (value stayed 0); the published idle SBS were rendered with the shape **forced on**. The game may not run Blender drivers. Saved default is 0.

Gates (all PASS vs f3j3b) but stretch is worse than F3y and n>31 is no longer 0:

| clip | stretch mm | bar | n>31 | result | palm–thigh mm |
| idle | 37.89 | 71.09 | 4 | PASS | 187.44 |
| walk | 31.67 | 75.61 | 2 | PASS | 197.33 |
| run  | 45.03 | 76.91 | 31 | PASS | 337.85 |
| aim  | 39.75 | 68.36 | 29 | PASS | 290.67 |
| fire | 41.03 | 68.70 | 31 | PASS | 287.27 |

Walk/run rest-corr means (~21 / ~82 mm) look like a plant/align offset in the measurement (nearly uniform); judge those clips visually. F4a bind md5 `7d771fac5e67ebf358a8d7d6dd7f2433`. F3y/F3z/F3w/M12 unchanged.

Fair SBS (same F3y cameras, M12 left, F4a right): `preview/f4a/sbs_{idle,walk,aim}_{front,side,q}.png`. **Idle does not fully match M12's silhouette** — the chest is improved vs F3y but F4a still reads slimmer in hips/thighs and slightly more in profile. Heatmaps: `preview/f4a/heat_idle_{front,side,back,chest,q}.png`.

### 3. Verdict
Not a clear visual match. Prefer F3y / F3w until a later pass clearly wins on idle silhouette without relying on a manually forced shape key. Live stays M12. No snapshot, no install.

## F4b — in-game ground truth (Dec 1–2 2026, America/Chicago)

### M12 modifier stack vs official live GLB
Opened only a work copy of official M12 (`m14_f4b_m12_src.blend`, md5 `2b0304a3` = official blend). Official files were never written.

- `char_maya` modifier stack is **Armature only**. `use_deform_preserve_volume` is False. There is **no** shrinkwrap, corrective smooth, or surface deform after (or before) the armature.
- Vertex groups `m12_shrink` and `wrap_body` exist on the mesh (plus `_part_*` masks) but they are unused leftover groups; nothing in the stack references them.
- Rest: raw mesh = armature-only eval = full eval, max 0.000 mm.
- Idle (F4a idle bones applied): armature-only vs full eval, max 0.000 mm.
- Official live GLB `maya_repair_candidate.glb` (`7d163011`, same bytes as `_M12.glb`) imported and compared by surface (glTF splits 32165 verts to 47422): rest blend↔GLB max **0.000 mm** both ways; idle blend↔GLB max **0.015 / 0.013 mm**. **The M12 blend posed shape equals the live official GLB as LBS/three.js will draw it.** There is no hidden post-armature deform that Blender would show and the game would not.
- The official live GLB does **not** contain game clips `idle/walk/run/aim/fire`. It has diagnostic actions plus `M12_Walk` and leftover Mixamo Layer0, plus hidden helper meshes. So the game cannot play official M12 in rifle idle/walk/aim without a new export.

### Test GLBs (gated only; no live Maya install)
Never wrote `char_maya_nude.glb`. Never wrote official/M12/live, F3y/F4a binds, Bianca, or API keys. Bianca live remains `a0cec4a2`.

| file | md5 | notes |
|---|---|---|
| `Creamy_Chronicles_private/adult/char_maya_nude_f4a.glb` | `691b9bcb49ab43f36dcc5f882675c2c0` | clips idle/walk/run/aim/fire, mesh parented to Armature, morph `f4a_idle_corr` (max 25.0 mm, 10548 verts), weight tracks 1 on idle / 0 otherwise |
| `Creamy_Chronicles_private/adult/char_maya_nude_f3y.glb` | `7b777d41c72a9aad783bced4a023cff7` | same 5 clips, no morph |
| `Creamy_Chronicles_private/adult/char_maya_nude_m12.glb` | `bf8a812542d1482e5375a738d345d1d7` | **reference snapshot only**: official M12 body + texture `m12_c_basecolor` / MayaM10, plus rifle clips appended from the F3y bind (read-only). Not a live install. |

F4a/F3y binds were saved earlier with clay preview materials (`clay_f3w_orig`, `clay_f3n`). The test GLBs therefore have **no skin texture**. In-game they read as clay; M12 ref is textured. Copies also in `work/m14/preview/f4b/`. Export work blends: `m14_f4b_{f4a,f3y,m12}_export.blend`. Original binds unchanged: F4a `7d771fac`, F3y `eea89952`.

### Game hookup
Backups (2026-12-01 23:58 CST): `Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_f4b_20261201_2358`.

- `start.py`: gated ADULT_FILES for the three test GLBs only. No `char_maya_nude.glb` route.
- `index.html`: hidden `Maya (test)` button; cache `app.js?v=40`.
- `app.js`: `?maya=f4a|f3y|m12` loads the gated file through the same 18+ token path as Bianca. `gateMayaIdleCorr` eases `f4a_idle_corr` to 1 on idle (running or paused, weight > 0.5) and 0 otherwise, ~0.15 s, matching Bianca's clip-weight + mixer fade pattern. Auto-loads after 18+ confirm when the query is set. Kit is not persisted.

### Gate checks (PORT 8080, new start.py)
All passed: public `/{file}` and `/assets/char/{file}` → 404; `/adult/{file}` with no token or a bad token → 403; after `/adult/unlock` with `confirm18: true`, `X-Adult-Token` GET → 200 for f4a, f3y, and m12.

### Playtest
Playwright on 8080, camp, live M12 ref vs f4a vs f3y, idle/walk/aim, front and 3/4. Zero console or page errors on all three routes. `f4a_idle_corr` is 1.0 in idle and ~0 in walk/aim (after ease). Fallback rifle was hidden in the stills so the oversized `held_rifle` would not hide the body. Final stills use a shoulder-derived facing camera (a raw copy of Bianca's world-space camp camera looked at M12's front and F4a's profile, because the same rifle clip does not leave official M12 and F4a at the same yaw). Earlier back-facing or yaw-mismatched stills kept under `preview/f4b/back_cam_v1/`, `yaw_mismatch_v2/`, `back_from_shoulders_v3/`.

SBS (M12 left, F4a mid, F3y right):
- `work/m14/preview/f4b/sbs_{idle,walk,aim}_{front,threequarter}.png`

### Honest verdict
**The Blender idle SBS was misleading, but F4a/F3y still do not fully match official M12 in-game, and they are not VM-ready as a live Maya install.**

1. M12 in-game does **not** differ from its blend: no post-armature modifiers, official GLB surface matches the blend to ~0.01 mm. The "game shows a different M12" hypothesis is false.
2. Official M12 has no rifle gameplay clips. The playtest "live M12" is a gated reference export of the official body with F3y's rifle actions applied. Those actions do **not** pose official M12 the same way they pose F4a/F3y (idle yaw differs; walk on M12 barely strides in the mid frame where F4a has a clear step). Treat pose-to-pose stills as same-clip, not same-pose.
3. In the game, F4a and F3y are **not** the flat, different body the Blender idle front SBS suggested. Idle/walk/aim fronts and 3/4s show a clearly curvy, full-breasted, wide-hip figure. Walk and aim 3/4 in particular read as a heavy bust and hips, in the same family as M12.
4. They still miss M12 in some reads: M12's idle front is fuller and softer in the bust and hips; F4a/F3y read a bit more athletic/muscular. F4a vs F3y are nearly identical in-game; `f4a_idle_corr` is a modest idle correction, not a silhouette rewrite.
5. F4a/F3y test GLBs are clay (bind leftover preview mats), so color/spec/areolae are not comparable to official. Texture, neck seam, underarm, scapula, and material work are still outstanding. Do not install over a live Maya file (none exists). Leave official M12 as the live candidate.

## F4c — textured F4a candidate (Dec 2 2026, America/Chicago / CST)

Worked only on F4c copies. Official M12, F4a bind, F3y tex/albedo, earlier F4a/F3y/M12 test GLBs, and Bianca live were not written. No live `char_maya_nude.glb`. No uploads.

### Sources and outputs

| file | md5 (prefix) | notes |
|---|---|---|
| F4a bind `m14_f4a_bind.blend` | `7d771fac` | base, unchanged |
| F3y tex `m14_f3y_tex.blend` | `707b0d7c` | UV donor, unchanged |
| F3y albedo `m14_f3y_basecolor.png` | `819e7939` | albedo donor, unchanged |
| M12 albedo `m12_c_basecolor.png` | `151b754e` | tone/areola color only, unchanged |
| official blend / GLB | `2b0304a3` / `7d163011` | unchanged |
| Bianca live | `a0cec4a2` | unchanged |
| F4a/F3y/M12 test GLBs | `691b9bcb` / `7b777d41` / `bf8a8125` | unchanged |
| `m14_f4c_tex.blend` | `e32cbf74` | F4a copy + UV_F3W + MayaF4c + scapula smooth |
| `m14_f4c_basecolor.png` | `cdf3cfb7` | F3y albedo, tone-scaled, neck/underarm/areola fixes |
| `m14_f4c_export.blend` | `fccc9db6` | parented export copy |
| adult `char_maya_nude_f4c.glb` | `1b3ba463` | textured, morph tracks, 6,049,772 bytes |

F4a/F4c bind had **no UV layers** (dropped in the bind). Loop order matches F3y tex exactly (195000 loops, identical `corner_vert`), so `UV_F3W` was copied 1:1 onto the F4c copy only. M12 albedo UVs do **not** match UV_F3W (used for color only).

### Material

MayaF4c: roughness 0.50, metallic 0, Specular IOR Level 0.35 (less shiny than F3y’s 0.45 + default specular). GLB `pbrMetallicRoughness`: `metallicFactor` 0, `roughnessFactor` 0.5, packed `m14_f4c_basecolor`. Mid-tone scale toward M12 skin: `[0.971, 1.004, 0.986]`. In camp lighting F4c still reads a bit glossier and a slightly darker brown than the M12 ref (honest leftover look mismatch).

### Texture / mesh fixes (F4c copies only)

- **Neck:** blended across UV-seam verts (2007 color-matched) and inpainted the collar band (1239 dark + 733 residual). In Blender rest and in-game, the hard F3y dark collar is largely gone. A natural hollow remains, similar in kind to M12, maybe a faint residual tone change.
- **Areolae:** first UV-space 21px disks left leftover F3y blotch crescents (UV distortion). Replaced with even **mesh-space** disks, r=12.32 mm, same 3D radius both sides, M12 tone mean `[100.43, 55.84, 40.69]` / core `[90.39, 49.13, 35.80]`. In-game they read even, compact, and close to M12’s tone; M12’s are a bit softer/larger.
- **Underarm:** 383 dirty texels lifted. No remaining obvious black bake hole. A geometric pit/crease is still there (mesh, not just albedo). M12 has its own side-breast/arm junction tears.
- **Scapula:** local convex Laplacian, 125 verts, mean 0.32 mm, max 1.83 mm, fossa protected (46 verts). The inherited character-right (viewer-left in back views) lumpy/melted lat-scapula from F3y is **not** fixed — that is far beyond a small drip smooth. M12’s back is much smoother. Fossa on the cleaner side is kept.
- **Optional `f4a_idle_corr` strength:** not changed (left at 1.0). Gates already PASS at authored strength; playtest still shows F4c a bit more athletic than M12’s softer idle.

### Gates (vs f3j3b, GATE_EPS 0.50; shape on for idle only)

Identical to F4a (scapula move was tiny). First gate run reported stretch 0 because the file was saved with `pose_position=REST` and a stale armature modifier; a rebuild in-session (no blend save) made deform work.

| clip | stretch mm | n>31 | bar | result | palm-thigh mm | fusion ht |
|---|---|---|---|---|---|---|
| idle | 37.89 | 4 | 71.09 | PASS | 187.44 | 0 |
| walk | 31.67 | 2 | 75.61 | PASS | 197.33 | 0 |
| run | 45.03 | 31 | 76.91 | PASS | 337.85 | 0 |
| aim | 39.75 | 29 | 68.36 | PASS | 290.67 | 0 |
| fire | 41.03 | 31 | 68.70 | PASS | 287.27 | 0 |

REST fusion ht=0, palm-thigh 66.84 mm (≥50), non-manifold/boundary 0. Weight sums: all 32434 verts sum=1.000, zero=0, no vert with >4 influences >0.01.

### Hookup

Backups: `work/m14/bak_pre_f4c_20261202_0032/{app.js,start.py,index.html}`. `?maya=f4c` added to `MAYA_NUDE_URLS` and `start.py` ADULT_FILES. `index.html` `app.js?v=41`. `gateMayaIdleCorr` already keys `f4a_idle_corr`. No live Maya install. 404 public (`/char_maya_nude_f4c.glb`, `/assets/char/...`); 403 with no token or a bad token; 200 + matching md5 with unlock token.

### Playtest (Playwright, port 8080, vs textured `?maya=m12`)

Zero console/page errors on both routes. F4c loads textured, clips idle/walk/run/aim/fire present, `f4a_idle_corr` = 1 on paused idle and eases off on aim. Two harness checks “failed” (walk corr still 0.37 after a short wait; aim used `m or 1` when m was already 0) — not product bugs.

Sheets in `work/m14/preview/f4c/`:

- Wide: `sbs_{idle,walk,aim}_{front,threequarter}.png`
- Tight (HUD-cropped): `sbs_{idle,aim}_{neck,chest,underarm,back}_tight.png`
- Also uncropped crop cameras and Blender rest previews (`f4c_rest_{front,neck,chest,underL,underR,back,scap}.png`)

Same-clip is not same-pose (known from F4b): M12’s rifle-clip retarget barely leaves the rest-like stance; F4c shows a clear rifle idle, a walk step, and an aim.

### Verdict — not VM-ready

F4c is a legitimate textured F4a test candidate in M12’s body family: even M12-toned areolae, much cleaner neck than F3y, packed albedo, roughness 0.5, gates 5/5, gated `?maya=f4c` route with no console errors. It is **not** ready to replace official M12.

Remaining, honestly: the inherited character-right back/scapula collapse is still obvious in-game vs M12’s smooth back; underarm is still a geometric cavity; idle is still a bit more athletic/less soft than M12; camp lighting makes F4c slightly shinier and darker; same rifle clip still does not pose M12 and F4c alike. Leave official M12 (`2b0304a3` / `7d163011`) as the live candidate. Do not install `char_maya_nude.glb`.

## F4d — back projection, hand cleanup, walking M12 ref (Dec 2 2026, America/Chicago / CST)

Worked only on F4d copies, a new M12 *ref copy*, and new test GLBs. Official M12 blend/GLB, F4a bind, F3y tex/albedo, F4c tex/albedo/GLB, earlier F4a/F3y/M12 test GLBs, and Bianca live were not written. No live `char_maya_nude.glb`. No uploads. One Blender at a time.

### Diagnosis (clay vs textured, before the mesh fix)

Clumps on F4c’s back are **geometry**, not a hair/island bake: clay and textured rest backs match; one watertight island (non-manifold 0, boundary 0, wire 0); the hip “flap” is fused, not a loose shell. Median rest distance to official M12 is still close (all p50 0.21 mm, back p50 0.67 mm) but local outliers are large (back max 72 mm, scap max 55 mm). Braid already matches well (p50 0, max 13 mm) — left unprojected. F4d rest **hands sit 86–94 mm outward of M12** (ForeArm ~46–48 mm; shoulder/Arm bones match at 0.00 mm). World-snapping hands or hanging arms onto M12’s closer-in rest tears the mesh into sheets; hand cleanup has to be a bone-aligned *shape* transfer.

Walk: F4c/F4d `rifle_walk` local-quat matches F3y/F4a and a fresh Mixamo rifle_walk bake. At f=13, L_elev ~64°, R ~87°. The high left arm is in the **source Mixamo rifle_walk**, not a unique F4c retarget bug. Rebaking does not lower it. F4c playtest hid `held_rifle`, which is why the rifle looked missing; gameplay attach parents `held_rifle` to `RightHand`. The in-game M12 *ref* was standing because `char_maya_nude_m12.glb` (F4b, `bf8a8125`, left intact) has all five rotation tracks constant (2 keys, max|dq|=0). Official M12 itself, when the same local-quat walk is applied in Blender, *does* stride.

### Sources and outputs

| file | md5 (prefix) | notes |
|---|---|---|
| official blend / GLB | `2b0304a3` / `7d163011` | unchanged |
| F4c tex / albedo / GLB | `e32cbf74` / `cdf3cfb7` / `1b3ba463` | unchanged (F4d started as copies of these) |
| F4a bind / F3y tex / F3y albedo | `7d771fac` / `707b0d7c` / `819e7939` | unchanged |
| Bianca live | `a0cec4a2` | unchanged |
| old M12 test GLB | `bf8a8125` | unchanged (still static clips) |
| F4a / F3y test GLBs | `691b9bcb` / `7b777d41` | unchanged |
| `m14_f4d_tex.blend` | `f6d58c86` | projected Basis, MayaF4d, packed albedo, rifle clips |
| `m14_f4d_basecolor.png` | `787c9169` | region EMIT rebake from M12 (selected-to-active, use_clear=False) |
| `m14_f4d_export.blend` | `78806f4b` | parented export copy, short clip names |
| `m14_f4d_m12_ref.blend` | `e667b297` | official copy + local-quat rifle clips; official never saved |
| adult `char_maya_nude_f4d.glb` | `1a450e85` | 6,533,696 bytes, morph tracks space-padded |
| adult `char_maya_nude_m12_f4d.glb` | `dc2e94ad` | 5,812,632 bytes, 5 moving clips; old m12 file not overwritten |

### Mesh / albedo fix (F4d copies only)

Projected back / shoulder girdle / scap / flank onto official M12 rest (closest point + 0.3 mm normal offset, max 85 mm, 6-ring feather). Braid (355 verts, y < -0.095 mid-line hang) stayed put (POST p50 0.11 mm, same as PRE). Hanging Arm/ForeArm chain was excluded from *world* projection after an early pass tore both arms: F4d’s rest arms are longer/more outstretched than M12, so closest-point to M12’s arm surface yanks the limb inward. Upper-arm verts were kept only when they were clearly mid-back, or outside a 48 mm Arm/ForeArm shaft radius. Hands were projected in the Hand-bone frame (aligned PRE max ~9 mm of lump; POST p50 0.3 mm = the normal offset, max ~6 mm). `f4a_idle_corr` deltas left as-is; the broken Key driver was removed on the F4d copy.

POST body (masked): p50 0.3 mm, p95 2.72 mm, max 21.08 mm (PRE p95 7.48, max 25.35). Albedo: Cycles selected-to-active EMIT from M12’s textured surface, cage extrusion 0.012, use_clear=False, starting from the F4c albedo so neck/areolae already fixed in F4c were kept; braid faces not selected. MayaF4d: roughness 0.50, metallic 0, specular 0.35.

### Walk / rifle

Rebaked all five Mixamo rifle clips with the M13_Walk local-quat method onto F4d (through M12 world, same as F3y/F4a) and onto an M12 *copy*. Walk at f=13/17/30: L_elev 63.8 / 65.2 / 61.0, R ~87°, feet stride. High left arm unchanged — it is the FBX. Actions stamped `id_root=OBJECT` so the glTF ACTIONS exporter keeps all five (a first M12 export only shipped `walk` because only that action had been assigned). `?maya=m12` now loads `char_maya_nude_m12_f4d.glb` (walk max|dq|=1.999, 40 keys). The old `char_maya_nude_m12.glb` bytes are untouched and still mapped at their old path.

### Gates (vs f3j3b, GATE_EPS 0.50; shape on for idle only)

| clip | stretch mm | n>31 | bar | result | palm-thigh mm | fusion ht |
|---|---|---|---|---|---|---|
| idle | 38.10 | 4 | 71.09 | PASS | 187.17 | 0 |
| walk | 32.32 | 4 | 75.61 | PASS | 197.27 | 0 |
| run | 44.05 | 32 | 76.91 | PASS | 337.44 | 0 |
| aim | 38.88 | 28 | 68.36 | PASS | 290.63 | 0 |
| fire | 40.13 | 31 | 68.70 | PASS | 287.22 | 0 |

REST fusion ht=0, palm-thigh 66.80 mm (≥50), non-manifold/boundary 0. Weight sums: off=0, zero=0. 5/5 PASS.

### Hookup

Backups: `work/m14/bak_pre_f4d_20261202_0107/{app.js,start.py,index.html}`. `?maya=f4d` added. `?maya=m12` pointed at `./adult/char_maya_nude_m12_f4d.glb`. `index.html` `app.js?v=42`. No live Maya install. 404 public (`/char_maya_nude_f4d.glb`, `/assets/char/char_maya_nude_f4d.glb`, `/char_maya_nude_m12_f4d.glb`); 403 with no token or a bad token; 200 + matching md5 with unlock token for both new adult files.

### Playtest (Playwright, port 8080, rifle visible)

Zero console/page errors on both routes (fail count 0). Both load textured. Clips idle/walk/run/aim/fire present. `held_rifle` is visible and parented to `mixamorigRightHand` in idle, walk, and aim on both. `f4a_idle_corr` = 1 on paused idle; 0.097 residual on walk after 1.1 s (still under the 0.2 off threshold); 0 on aim. three.js reports roughness 0.75 on **both** M12 and F4d (not an F4d-only change; Blender authored 0.50).

Sheets in `work/m14/preview/f4d/`:

- Wide: `sbs_{idle,walk,aim}_{front,threequarter}.png`
- Tight (HUD-cropped): `sbs_{idle,aim}_{back,neck,chest,underarm,hands}_tight.png`
- Also uncropped crop cameras, Blender rest clay/tex (`f4d_fix_rest_{back,scap,flank,handR,front}_{clay,tex}.png`), diagnosis renders, logs/json

`sbs_walk_threequarter.png` is now a fair comparison: M12 actually strides (lifted leg), and both hold the rifle. The left arm is high on **both** — source clip, not an F4d-only bake error.

### Verdict — not VM-ready

F4d is a real improvement over F4c and a fairer in-game comparison against M12, but it is **not** ready to replace official M12.

What landed: the dangling character-left hip flap is gone in rest clay; mid-spine and lower back are much closer to M12 than F4c’s melted clumps; braid stayed separate; gates 5/5; fusion 0; weights clean; rifle attaches in-game; `?maya=m12` walks; playtest had zero console errors.

What remains, honestly: scapular / upper-back / posterior-shoulder clumps are still visible in `sbs_idle_back_tight.png` vs M12’s smooth back (world-projecting the arm–torso junction onto M12 tears F4d’s longer rest arms, so those verts were left). In-game F4d’s back still shows leftover lumpy musculature and some dark smear/hanging fragments on the flank that M12 does not have. The right hand is less mangled than F4c but still lumpier/claw-like vs M12’s fuller hand (bone-aligned closest-point only moved ~3–6 mm of local lump). Region albedo bake left some blotch on the lower back. Idle still reads a bit more athletic than M12. The high walk left arm is inherent to Mixamo `rifle_walk`. Same-clip poses are closer now that M12 actually animates, but they are still not identical (different rest arm length / weights).

Leave official M12 (`2b0304a3` / `7d163011`) as the live candidate. Do not install `char_maya_nude.glb`.

## F4e — arm rest refit to M12, full back project (Dec 2 2026, America/Chicago / CST)

Worked only on F4e copies (started as copies of F4d) and a new gated test GLB. Official M12 blend/GLB, F4a bind, F3y/F4c/F4d sources and GLBs, the walking M12 ref (`char_maya_nude_m12_f4d.glb`), earlier F4a/F3y/M12 test GLBs, and Bianca live were not written. No live `char_maya_nude.glb`. No uploads. One Blender at a time. API keys in grok_sync/raw were not touched.

### What changed vs F4d

F4d could not fully project the scap/upper-back junction because its rest hands sat 86–94 mm outward of official M12 (ForeArm ~46–48 mm; Shoulder/Arm heads already 0.00 mm). The gap was abduction/direction, not bone length (Arm-head-to-Hand ~282–283 mm on both). F4e posed the 38 arm-chain bones (Arm, ForeArm, Hand, fingers; Spine/hips left alone) so their world matrices match M12 rest, evaluated the mesh at `f4a_idle_corr` 0 and 1, wrote Basis + corr, then `pose.armature_apply()` so identity rest equals that pose. After apply, Left/Right Shoulder, Arm, ForeArm, and Hand are 0.00 mm / 0.00° vs M12. 11,518 mesh verts moved via LBS (p50 36 mm, p95 114 mm, max 120 mm).

With hanging arms now in M12’s rest, the whole back (scapula, upper/lower back, flank) plus the hands were world-projected onto M12 rest (closest point + 0.3 mm normal offset, feathered). Braid unprojected (y < −0.095 mid-line hang). POST body p50 0.3, p95 0.3, max 6.17 mm; POST handR p50 0.3, p95 1.68, max 14.46 mm; braid unchanged (p50 0.11, max 9.35). Arms did not tear into sheets the way the F4d world-snap did.

Material MayaF4e: roughness 0.50, metallic 0, specular IOR 0.50 (exact official M12 MayaM10 values; F4d had used specular 0.35). Affected regions were re-baked selected-to-active EMIT from M12 (cage_extrusion 0.012, use_clear=False). Clips rebaked with the M13_Walk local-quat method; rifle stays parented to RightHand; `f4a_idle_corr` kept and gated.

A first bone-label palm-thigh/fusion metric false-failed after the arm match (ht=234, ~2.3 mm) because nearest-bone labels tag hip verts as Hand when the hands hang beside the thighs. Official M12 itself measures ht=214 / ~6.9 mm with that metric, but vertex-group fusion is 0 and VG rest palm-thigh is 6.71 mm. F4e VG ht=0, rest VG palm-thigh 7.92 mm (slightly more clearance than official M12). An abduct-for-clearance pass was a no-op (0 verts moved). The 50 mm “rest ≥50 mm” rule from earlier wide-A-pose phases does not apply to official M12 rest (~7 mm). Honest numbers below use the VG metric.

### Sources and outputs

| file | md5 (prefix) | notes |
|---|---|---|
| official blend / GLB | `2b0304a3` / `7d163011` | unchanged (reconfirmed after export, morph, hookup, playtest) |
| F4d tex / albedo / GLB | `f6d58c86` / `787c9169` / `1a450e85` | unchanged (F4e started as copies) |
| F4c tex / albedo / GLB | `e32cbf74` / `cdf3cfb7` / `1b3ba463` | unchanged |
| F4a bind / F3y tex / F3y albedo | `7d771fac` / `707b0d7c` / `819e7939` | unchanged |
| Bianca live | `a0cec4a2` | unchanged (`a0cec4a23e3febbd0ba697c8e153db0d`) |
| walking M12 ref GLB | `dc2e94ad` | unchanged; `?maya=m12` still points here |
| old M12 / F4a / F3y test GLBs | `bf8a8125` / `691b9bcb` / `7b777d41` | unchanged |
| `m14_f4e_tex.blend` | `3da8dc37` | arm-refit rest, projected Basis, MayaF4e, packed albedo, rifle clips |
| `m14_f4e_basecolor.png` | `c866b473` | region EMIT rebake from M12 |
| `m14_f4e_export.blend` | `0e0fce4d` | parented export copy |
| adult `char_maya_nude_f4e.glb` | `57880a70` | 6,570,388 bytes, morph tracks space-padded (`f4a_idle_corr`; clips aim/fire/idle/run/walk, walk 40 keys max\|dq\|=1.9991) |
| pre-morph backup | `17d4e4f5` | `preview/f4e/char_maya_nude_f4e.pre_morphpatch.glb` |

### Gates (vs f3j3b, GATE_EPS 0.50; shape on for idle only; VG palm-thigh / fusion)

| clip | stretch mm | n>31 | bar | result | VG palm-thigh mm | VG fusion ht |
|---|---|---|---|---|---|---|
| idle | 38.17 | 4 | 71.09 | PASS | 184.58 | 0 |
| walk | 31.51 | 2 | 75.61 | PASS | 207.02 | 0 |
| run | 46.57 | 37 | 76.91 | PASS | 330.95 | 0 |
| aim | 43.72 | 27 | 68.36 | PASS | 295.28 | 0 |
| fire | 44.73 | 29 | 68.70 | PASS | 290.29 | 0 |

REST VG fusion ht=0, VG palm-thigh 7.92 mm (official M12 VG rest 6.71 mm). Weights: off=0, zero=0, top4=0. 5/5 PASS. Do not treat the old bone-label rest ht/palm-thigh as fusion.

### Hookup

Backups: `work/m14/bak_pre_f4e_20261202_0327/{app.js,start.py,index.html}`. `?maya=f4e` → `./adult/char_maya_nude_f4e.glb`. `?maya=m12` still `./adult/char_maya_nude_m12_f4d.glb`. `index.html` `app.js?v=43`. start.py ADULT_FILES includes `/adult/char_maya_nude_f4e.glb`. No live Maya install. 404 public (`/char_maya_nude_f4e.glb`, `/assets/char/char_maya_nude_f4e.glb`); 403 with no token or a bad token; 200 + matching md5 `57880a70` with unlock token.

### Playtest (Playwright, port 8080, rifle visible)

Zero console/page errors on both routes (fail count 0). Both load textured. Clips idle/walk/run/aim/fire present. `held_rifle` is visible and parented to `mixamorigRightHand` in idle, walk, and aim on both. `f4a_idle_corr` = 1 on paused idle; 0.097 residual on walk after 1.1 s (under the 0.2 off threshold); 0 on aim. three.js reports roughness 0.75 on **both** M12 and F4e (same as F4d; Blender authored 0.50).

SBS compositor first used tag `f4d` by typo and crashed after all checks/screenshots had already passed. Sheets were composed from the already-captured `m12_*` / `f4e_*` PNGs after fixing `m14_f4e_playtest.py`; the playtest was not re-run. Tight HUD crops still leave some bottom UI (same crop box as F4d).

Sheets in `work/m14/preview/f4e/`:

- Wide: `sbs_{idle,walk,aim}_{front,threequarter}.png`
- Tight (HUD-cropped): `sbs_{idle,aim}_{back,neck,chest,underarm,hands}_tight.png`
- Also uncropped crop cameras, Blender rest clay/tex (`f4e_fix_rest_{back,scap,flank,handR,front}_{clay,tex}.png` and `m12_fix_rest_{back,handR}_clay.png`), VG gates json/log, playtest log/json

Best review sheets: `sbs_idle_back_tight.png` (remaining back/lat tears + smear vs M12) and `sbs_idle_front.png` (arm rest now matches M12; rifle in the right hand). The Blender pair `f4e_fix_rest_back_clay.png` / `m12_fix_rest_back_clay.png` is the clearest geometry diagnosis of the leftover mid-back holes.

### Verdict — not VM-ready

F4e is a real improvement over F4d: rest arms now match official M12, the back could be projected without tearing the arms, mid-spine/lower back are flatter, the right hand at rest is in M12’s relaxed family instead of a mangled claw, material IOR matches MayaM10, gates 5/5, VG fusion 0, VG rest clearance slightly better than official M12, rifle attaches, `f4a_idle_corr` still gates, playtest had zero console errors. It is **not** ready to replace official M12.

What remains, honestly: the mid-back / lat / under-scapula junction still has torn, faceted holes and webbing — obvious in rest clay and in `sbs_idle_back_tight.png` — because F4e and M12 have different topology, and closest-point projection does not produce a smooth continuous surface there. Armpit/lat webbing and some scap irregularity remain. Region EMIT rebake did not clear the dark flank smear or the lower-back blotch. The idle left hand is still slightly more splayed/claw-like than M12; the rest right hand still has a small hole/lump. Idle still reads a bit more athletic, and some regions still look slightly darker than M12 in camp light. The high walk left arm is inherent to Mixamo `rifle_walk` (visible on both once M12 walks).

Leave official M12 (`2b0304a3` / `7d163011`) as the live candidate. Do not install `char_maya_nude.glb`.

## F4f — graft M12 back/lat/scap/armpit onto F4e (Dec 2 2026, America/Chicago / CST)

Worked only on F4f copies (started as copies of F4e `57880a70`) and a new gated test GLB. Official M12 blend/GLB, F4e/F4d/F4c/F4a/F3y sources and GLBs, the walking M12 ref, and Bianca live were not written. No live `char_maya_nude.glb`. No uploads. One Blender at a time. API keys untouched.

### Diagnosis (why not another closest-point project)

F4e’s mid-back / lat / under-scapula “tears” are not open holes (non-manifold 0, boundary 0). They are crumpled, folded, and inverted faces: 1212 fold edges (700 on scap, 196 lower back, 170 midspine, 118 flank), 140 tiny faces, 99 degenerates, torn-face loop-vs-face normals mean 21° and max ~180°. Closest-point projection cannot invent M12’s missing topology, so F4f grafts a *copy* of official M12’s back surface.

Dark flank smear / lower-back blotch: no useful vertex color (f3y_mask is white), F4e has no custom normals. Albedo in those regions is systematically darker than M12 (lat 0.50 vs 0.60, armpit 0.49, scap/midspine ~0.52, flank 0.55) because earlier EMIT bakes sampled the torn cavities. Lit “blotch” is **both** baked-dark albedo and geometric self-shadowing from the folds. Root cause is not “need another EMIT pass.”

Rest finger bones already matched M12 at 0.00 mm / 0.00°. Hands were watertight but had many close non-adjacent verts (lumps). Right-hand rest still had a small local hole/lump; idle left splay is mostly posed mesh/weights, not rest bone mismatch.

### Graft

Box-cut a back slab in world space (z 0.525–0.905, y −0.090–0.040 in front of the hanging braid, x ±0.180), excluding hanging arms, on an F4f copy and on a copied official M12 mesh (official files never saved). Deleted F4e’s interior, kept M12’s interior as the patch, zipper-stitched 7 loop pairs (start gaps 0.02–0.13 mm). Braid kept. Arm rest from F4e kept. `f4a_idle_corr` recreated (mapped on kept verts; delta 0 on new patch verts). Rifle stays parented to RightHand.

Rest clay after the graft (`preview/f4f/graft_f4f_back_clay.png` vs `graft_m12_back_clay.png`) is the clear geometry win: F4e’s faceted lat/scap holes are gone and the rest back is in M12’s smooth family.

Follow-up: data-transferred M12 weights onto patch verts (then seam-blended and top-4-pruned deform groups; off=0 zero=0 top4=0). 9 boundary / 9 non-manifold edges remained after hole fill. A first UV pack wrote patch islands on top of live UV_F3W and a 2-ring EMIT bake stained the albedo; that was discarded. The shipped albedo is a 4096×2048 side-by-side atlas (left = F4e basecolor, right = official M12 basecolor) with UV_F3W remapped (original faces u×0.5, patch faces from UV_M12 into the right half).

### Sources and outputs

| file | md5 (prefix) | notes |
|---|---|---|
| official blend / GLB | `2b0304a3` / `7d163011` | unchanged (reconfirmed after export, morph, hookup, playtest) |
| F4e tex / albedo / GLB | `3da8dc37` / `c866b473` / `57880a70` | unchanged (F4f started as copies) |
| F4d GLB / Bianca live | `1a450e85` / `a0cec4a2` | unchanged |
| walking M12 ref | `dc2e94ad` | unchanged; `?maya=m12` still points here |
| `m14_f4f_tex.blend` | `509844f0` | grafted mesh, atlas material MayaF4f (rough 0.50 / metal 0 / spec 0.50) |
| `m14_f4f_basecolor.png` | `a2ea835b` | 4096×2048 side-by-side atlas |
| `m14_f4f_export.blend` | `02a8bc19` | export copy |
| adult `char_maya_nude_f4f.glb` | `32550767` | 15,283,132 bytes, morph tracks space-padded; **also contains leftover WIP actions** (diag_*, rifle_*_pre_f4d, Armature.001\|mixamo.com\|Layer0.*) — short clips idle/walk/run/aim/fire are present |

### Gates (vs f3j3b, GATE_EPS 0.50; shape on for idle only; VG palm-thigh / fusion)

| clip | stretch mm | n>31 | bar | result | VG palm-thigh mm | VG fusion ht |
|---|---|---|---|---|---|---|
| idle | 38.24 | 27 | 71.09 | PASS | 163.51 | 0 |
| walk | 82.42 | 154 | 75.61 | FAIL | 196.55 | 0 |
| run | 52.86 | 120 | 76.91 | PASS | 327.87 | 0 |
| aim | 74.67 | 212 | 68.36 | FAIL | 282.78 | 0 |
| fire | 73.47 | 206 | 68.70 | FAIL | 279.03 | 0 |

REST VG fusion ht=0, VG palm-thigh 8.03 mm (official M12 VG rest ~6.71; F4e was 7.92). Deform weights: off=0, zero=0, top4=0. **2/5 stretch PASS.** Walk/aim/fire fail by ~5–7 mm; the extra stretch is almost certainly the stitched seam (short rest edges + residual weight mismatch across the cut).

### Hookup

Backups: `work/m14/bak_pre_f4f_20261202_0352/{app.js,start.py,index.html}`. `?maya=f4f` → `./adult/char_maya_nude_f4f.glb`. `?maya=m12` unchanged. `index.html` `app.js?v=44`. start.py ADULT_FILES includes `/adult/char_maya_nude_f4f.glb`. No live Maya install. 404 public (`/char_maya_nude_f4f.glb`, `/assets/char/char_maya_nude_f4f.glb`); 403 with no token or a bad token; 200 + matching md5 `32550767` with unlock token (`confirm18: true`).

### Playtest (Playwright, port 8080, rifle visible)

Zero console/page errors (fail count 0). Both routes load textured. Short clips idle/walk/run/aim/fire are present (F4f also lists many leftover WIP actions; on load the mixer briefly had `rifle_idle_pre_f4d` at weight 1 before the harness posed `idle`). `held_rifle` is visible and parented to `mixamorigRightHand` in idle, walk, and aim on both. `f4a_idle_corr` = 0.95 on posed idle, 0.097 residual on walk, 0 on aim. Playtest script tags were `m12`/`f4f` and the run completed end-to-end, including SBS + tight crops.

Sheets in `work/m14/preview/f4f/`:

- Wide: `sbs_{idle,walk,aim}_{front,threequarter}.png`
- Tight: `sbs_{idle,aim}_{back,neck,chest,underarm,hands}_tight.png`
- Rest clay vs M12: `graft_f4f_back_clay.png`, `graft_m12_back_clay.png`, `f4f_fix_rest_back_clay.png`, `f4f_m12_rest_back_clay.png`
- Rest tex: `f4f_fix2_rest_back_tex.png`

Best review sheets: `graft_f4f_back_clay.png` (rest geometry vs M12) and `sbs_idle_back_tight.png` (honest in-game posed result).

### Verdict — not VM-ready

F4f proves the graft approach is the right one for the back: at rest, F4e’s mid-back/lat/scap tears are gone and clay matches official M12’s smooth back, with Maya’s proportions, F4e’s arm rest, the rifle on RightHand, and `f4a_idle_corr` still gated. It is **not** ready to replace official M12.

What remains, honestly: in posed idle the cut/stitch seams are visible (waist, sides, neck) and some regions still crack or blotch; the first UV pack stained the albedo and the replacement side-by-side atlas still shows a dark mid-back smear, a pale right-scap island, and a few black/white tris (9 leftover boundary edges never filled). Walk/aim/fire stretch gates FAIL (~5–7 mm over the f3j3b bars) from seam stretch. The exported GLB is bloated (~15.3 MB) with leftover WIP/diag/pre_f4d actions; the game UI lists them, and default playback can pick `rifle_idle_pre_f4d` until `idle` is posed. Idle left-hand splay and the small rest right-hand hole are improved at rest but not fully gone in-game. High walk left arm is still Mixamo `rifle_walk`.

Leave official M12 (`2b0304a3` / `7d163011`) as the live candidate. Do not install `char_maya_nude.glb`.

## F4g — graft cleanup from F4f (Dec 2 2026, 03:56–04:25 CST, America/Chicago)

Started from F4f `char_maya_nude_f4f.glb` `32550767` / `m14_f4f_tex.blend` `509844f0` (both untouched). One Blender at a time; another agent's Blender was waited out.

### What was tried and thrown away
- **v1 full seam weld (1.6 mm):** opened 123 boundary edges and 461 non-manifold edges, then Cycles EMIT bake segfaulted. No save.
- **v2–v4 delete-all-stitch + re-zipper:** rest clay matched M12 well, with 0 boundary edges after zipper. But full M12 weight transfer over a 10-ring band gave 0/5 gates (215–553 mm stretch; torso verts picked up hand weights). Kept for reference only: `work/m14/m14_f4g_tex_restitch_wip.blend` `8db9ea78`.
- **v5 conservative topo + 6-ring M12 transfer:** 0/5 (138–212 mm). Reverted again to the F4f copy.

### What shipped (fix6 + fix7)
- **Topology:** collapsed the 0.5 mm patch bubble, welded the right-flank cap (0.39–0.40 mm), and welded 205 mixed zipper pairs under 0.4 mm. Boundary/non-manifold edges went from 9/9 to 5/6. The left-flank cap is a 2.2 mm triangle and was left alone; welding it would have meant a 2 mm move.
- **Weights:** kept F4f's weights, then smoothed weights locally over the left flank/lat (x<-0.07, z 0.50–0.78, 3627 verts, real hand verts excluded; 6 passes of 35% neighbor blend; top-4 prune; normalize). Off=0, zero=0, top4=0.
- **UVs/albedo:** stitch faces forced into the M12 half of the atlas (no faces span the midline). New 2048² SBS albedo: left half is clean F4e albedo, right half is clean M12 `m12_c_basecolor`, both downsampled with LANCZOS. No cavity bake. `m14_f4g_basecolor.png` `36a45fcf`.
- **Actions:** removed 65 WIP/diag/`*_pre_f4d` actions. The GLB ships only `aim, fire, idle, run, walk` (all fake-user), and `idle` is assigned.
- **Hands:** no new hand pass; F4f rest projection kept.

### Gates (vs f3j3b, GATE_EPS 0.50; idle corr on for idle only)
| clip | F4f | F4g | bar | |
|---|---|---|---|---|
| idle | 38.24 | 38.17 | 71.09 | PASS |
| walk | 82.42 | **39.80** | 75.61 | PASS |
| run | 52.86 | 43.70 | 76.91 | PASS |
| aim | 74.67 | **41.68** | 68.36 | PASS |
| fire | 73.47 | **42.68** | 68.70 | PASS |
**5/5.** VG palm–thigh edges ht=0 for all clips; rest VG palm–thigh 8.03 mm (same as F4f).

### Outputs / hashes
- `adult/char_maya_nude_f4g.glb` `cfc708112b972962b846a12e5a8cdc63` (8,936,100 B, morph-patched; pre-patch `742442c2`)
- `work/m14/m14_f4g_tex.blend` `b3e89ecd`; `m14_f4g_export.blend` `7a923e18`
- Protected after the build: Bianca `a0cec4a23e3febbd0ba697c8e153db0d`, M12 blend `2b0304a3`, M12 GLB `7d163011`, F4e GLB `57880a70`, F4f GLB `32550767`; no `char_maya_nude.glb`.

### Hookup
Backups `Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_f4g_20261202_0410`. Added `?maya=f4g`, bumped `app.js?v=45`, added `ADULT_FILES` entry, restarted `start.py` on 8080. No token → 403; `/adult/char_maya_nude.glb` → 404.

### Playtest
`/tmp/m14_f4g_playtest.py` (tags fixed to f4g) ran end-to-end: **23/23 PASS, 0 console/page errors**. Clips shown: `aim, fire, idle, run, walk`. Rifle visible on `mixamorigRightHand` idle/walk/aim. `f4a_idle_corr` = 1.0 on idle, 0 on aim, 0.19 on walk while the crossfade settles (check < 0.2 passed). Sheets in `preview/f4g/` include the same set as F4f, plus `sbs_rest_back_clay.png`.

### Verdict — not VM-ready
Numbers improved a lot: 5/5 gates, clean clip list, 8.9 MB vs 15.3 MB. But the in-game idle back/flank sheets still show visible seams and crumpled patches at the left scapula, the right hip/buttock band, and the side chest/underarm in idle 3/4. The mid-back still has a darker vertical stripe left of the braid in the textured rest render. The 2.2 mm left cap and 5 boundary edges remain. The size target of ~6.5 MB was not reached; the extra bytes are the second (M12) half of the atlas plus patch geometry. Hands were not reworked.
Leave official M12 `2b0304a3`/`7d163011` as the live candidate. Do not install `char_maya_nude.glb`.

## F4h — texture, idle left hand, size from F4g (Dec 2 2026, 04:25–06:02 CST, America/Chicago)

Started from F4g `char_maya_nude_f4g.glb` `cfc708112b972962b846a12e5a8cdc63` / `m14_f4g_tex.blend` `b3e89ecd` (both left untouched). Weights were not retargeted. Official M12, Bianca, F4e/F4f, and API keys were not written. One Blender at a time; WCD attack-build / review jobs were waited out (did not kill them).

### What was tried and thrown away
- Phase-1 color-attribute cleanup accidentally deleted `UV_F3W` (Blender 4.2 lists UV maps in a way that `color_attributes` iteration can remove them). Restored from F4g by 3D correspondence (`miss=0`, max dist 0.0 mm).
- First albedo paint filled ~86% of the left atlas half: mixed-half / UV-seam triangles spanned gutters. Discarded. Kept the conservative painter (skip mixed and `du>0.03` / large-area tris; no black-gutter bleed).
- A later “clip mixed tris at u=0.498” candidate still spanned gutters (`58145155`). Not shipped.
- Blind bridge of the leftover 5 bound edges made bound/non-manifold worse; discarded, no save. Welded only the two loose nlink==1 cap tips (2.16–2.35 mm).
- First custom-normal restore used posed evaluated normals and faceted the graft. Data Transfer of custom normals also failed to match F4g visually. A later bind-pose BVH copy of F4g loop normals matched samples (`miss=0`, max dist 0.000 mm) and was kept.
- Per-corner UV restore was the real source of many “seam” triangles (13,883 faces with `du>0.08`). Replaced with per-face UV_F3W copy from F4g (`exact=68040`, `fallback=1`, `wide after=837`).

### What shipped
- **Topology:** 35,008 verts, 68,041 faces. Two loose left-cap tips welded; 5 boundary edges remain (a leftover 3-loop plus the right mixed slit). Not fully closed.
- **Weights:** unchanged from F4g (F4f + left-flank smooth). off=0, zero=0, top4=0.
- **Normals:** F4g custom split normals copied in bind pose by surface correspondence; `has_custom_normals=True`.
- **UVs/albedo:** `UV_F3W` only. Conservative left-half resample from official M12 albedo via 3D correspondence, 1.25 px feather, right (M12) half untouched. `m14_f4h_basecolor.png` `c55cd163` (2,289,520 B). Meaningful change vs F4g albedo: 2,342 pixels (max delta 97).
- **Idle left hand:** `f4a_idle_corr` recreated after the cap weld; idle left-finger corr only (724 verts, p50 0.91 mm, max 7.92 mm). Right hand / rest weights not touched.
- **Actions:** only `aim, fire, idle, run, walk` (fake-user). Leftover `idle.001` removed. Morph-patched `f4a_idle_corr=1` on idle, `0` otherwise.

### Gates (vs f3j3b, GATE_EPS 0.50; idle corr on for idle only)
Measured after cap weld + hand corr + albedo hook, before later UV/normal writes (those do not change verts or weights):
| clip | F4g | F4h | bar | |
|---|---|---|---|---|
| idle | 38.17 | 38.17 | 71.09 | PASS |
| walk | 39.80 | 39.80 | 75.61 | PASS |
| run | 43.70 | 43.70 | 76.91 | PASS |
| aim | 41.68 | 41.68 | 68.36 | PASS |
| fire | 42.68 | 42.68 | 68.70 | PASS |
**5/5.** rest ht=0, rest VG palm–thigh 8.03 mm.

### Outputs / hashes
- `adult/char_maya_nude_f4h.glb` `09d225b8ba9ad02ed41eb3d223b09118` (6,516,716 B / 6.21 MB, morph-patched; pre-patch `5f2fcc981619890c87cc9e97f45a8342`; 5 clips, TEXCOORD_0 only, one morph).
- `work/m14/m14_f4h_tex.blend` `7383e325706bba575343315098aeee4c`; `m14_f4h_export.blend` `6819e8709553c0250bbca9a420e020d1`.
- Albedo `m14_f4h_basecolor.png` `c55cd1639d9ac6a515a998538fd2d0c9`.
- Protected after the build: Bianca `a0cec4a23e3febbd0ba697c8e153db0d`, official M12 blend `2b0304a3` / GLB `7d163011`, F4e GLB `57880a70`, F4f GLB `32550767`, F4g GLB `cfc70811`, F4g tex `b3e89ecd`; no live `char_maya_nude.glb`.

### Hookup
Backups `Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_f4h_20261202_0559`. Added `?maya=f4h`, bumped `app.js?v=46`, added `ADULT_FILES` entry, restarted `start.py` on 8080. No token → 403; token + `confirm18` → 200 and md5 `09d225b8` (6,516,716 B); `/adult/char_maya_nude.glb` → 404.

### Playtest
`/tmp/m14_f4h_playtest.py` ran end-to-end: **23/23 PASS, 0 console/page errors**. Clips shown: `aim, fire, idle, run, walk`. Rifle visible on `mixamorigRightHand` idle/walk/aim. `f4a_idle_corr` = 1.0 on idle, 0 on aim, 0.135 on walk while the crossfade settles (check < 0.2 passed). SBS sheets in `preview/f4h/` match the F4g set, including `sbs_rest_back_clay.png`.

Best review sheets: `preview/f4h/sbs_idle_back_tight.png` (honest in-game back/flank seams) and `preview/f4h/sbs_idle_hands_tight.png` (left-hand splay vs M12, rifle grip).

### Verdict — not VM-ready
Improved: gates stayed 5/5 with no weight retarget; the GLB is a clean 5-clip 6.21 MB file (down from F4g’s 8.9 MB, at the ~6.5 MB target); idle left-hand corr is in and the rifle/palm–thigh checks still pass; per-face UV restore removed most gutter-crossing tris; a conservative M12 resample touched leftover left-half islands without smearing the atlas.

Still fails, honestly: in camp light the idle back/flank still shows a dark zipper/ring at the left scapula, a seam band at the right hip/buttock, and crumple at the side chest/underarm — the same regions F4h was asked to clean, and in rest/idle back tex the scapula ring still reads worse than F4g’s smoother graft. The darker mid-back stripe left of the braid is still there. The 2.2 mm left cap and 5 boundary edges were not fully closed. The idle left hand is a little looser than F4g but still stiffer than M12’s relaxed hand. Rest clay still shows a faceted scapula patch versus M12.

Leave official M12 `2b0304a3`/`7d163011` as the live candidate. Do not install `char_maya_nude.glb`.

## G1 — local fixes on a copy of official M12 (started Dec 8 2026, 03:54 CST, America/Chicago)

Status: **started**. No G1 GLB shipped yet. F4 graft line abandoned by Gabriel: start from M12's own mesh and fix only specific spots (local vertex/weight smoothing, texture touch-ups from surrounding skin, idle-only corrective). No grafting, no full re-transfer.

A partial audit from Dec 2 ~15:39 CST exists under `work/g1/preview/g1/` (Blender rest/idle/walk/aim renders of the M12 copy, `g1_audit.json`). It was never logged here and produced no G1 GLB. Copies `work/g1/g1_src.blend` and `g1_tex.blend` match official M12 blend `2b0304a3`; `g1_src.glb` matches official M12 GLB `7d163011`. Official files and Bianca `a0cec4a2` checked intact at start.

### G1 resume (Dec 8 2026, 04:25 CST)
Resumed the Dec 8 G1 run after an interruption. Audit renders done (Blender rest/idle/walk/aim tight views `preview/g1/a4_*.png`, in-game crops `audit_ingame_*.png`). Next: rank defects, then local fixes on `work/g1/g1_tex.blend` only. Official M12 blend `2b0304a3` / GLB `7d163011` and Bianca `a0cec4a2` re-checked intact.

### G1 resume (Dec 8 2026, 04:45 CST)
Resumed again. Audit so far (M12 copy `work/g1/g1_src.blend` = `2b0304a3`):
- f3j3b stretch gates on the M12 copy: **2/5** (idle 36.7 / walk 82.8 / run 53.0 / aim 78.6 / fire 77.2 mm; bars 71.09/75.61/76.91/68.36/68.70). All worst edges are in the **left underarm** (rest length 53–62 mm, i.e. already long in rest), spanning a LeftShoulder-weighted side and a LeftArm/LeftForeArm-weighted side.
- Long edges >20 mm: 632 (left underarm/arm 202, pelvis/crotch 180, legs 143, right underarm 90). Fan poles on both outer upper thighs (L ≈(-0.115,0.038,0.478), R ≈(0.116,-0.002,0.485)) and 4 edges ~105–111 mm from the crotch midline to a left-side vertex.
- 6-vertex loose crotch island; 3 tiny boundary edges at the back of the head (z≈0.85).
- Local left-underarm weight smoothing experiment (in memory only): best 4/5 (aim 69.05 vs bar 68.36).
No G1 GLB yet; no hookup yet. Protected files intact.

### G1 ranked defect list (Dec 8 2026, ~04:55 CST) — M12 copy, ranked by visibility
Source: existing audit renders `work/g1/preview/g1/` (audit3_*, cp_* component renders, m12_*_tex, audit_ingame_*), plus short-edge component analysis (`scripts/g1_fan.py`, `logs/short_comps.json`). No geometry changed yet.

| # | Spot | What | Evidence | Planned local fix |
|---|------|------|----------|-------------------|
| 1 | Left underarm | Two mesh patches joined to the body only by long edges (>25 mm): comp1 = 31 verts / 89 faces / ~71 cm² (red), comp2 = 28 verts / 84 faces / ~60 cm² (blue). In rifle idle/aim they splay out as torn flaps/webbing in the armpit. All f3j3b worst edges are here. | `cp_idle_underarm_L_side.png`, `cp_idle_underarm_L_back.png`, `m12_idle_back_tight_tex.png`, `audit_ingame_tight_underarm_view.png` | Weights first (local smoothing on the flap/bridge verts); geometry only if a flap is interior/duplicate |
| 2 | Crotch / between thighs | From below: lumpy lobed bulge and dark recess in the crotch; front: dark vertical streak + dark spot, pale gap at the bottom between the thighs. 5–6-vert loose crotch island (comp3), long edges ~105 mm from midline. | `audit3_idle_inner_below.png`, `audit3_idle_crotch_front.png`, `m12_rest_crotch_front_tex.png`, `m12_idle_inner_thigh_tex.png` (jagged fin) | Local vertex smoothing; remove loose island if hidden; texture touch-up from surrounding skin |
| 3 | Right underarm | Blocky/faceted slab and dark jagged texture smear along the armpit crease. | `audit3_idle_underarm_R.png`, `m12_rest_chest_tex.png` | Local smoothing; texture touch-up |
| 4 | Neck back seam | Horizontal step/gap where the braid meets the nape; 3 tiny boundary edges on back of head (z≈0.85). | `audit3_idle_neck_back.png` | Local smoothing / close tiny boundary if visible |
| 5 | Hands | Dark scratch/speck marks on backs of both hands; fingers faceted. | `audit3_idle_hand_L.png`, `audit3_idle_hand_R.png` | Texture touch-up only |
| 6 | Nipples / chest | Painted areolae OK; right nipple has a small highlight bump. Low. | `audit3_idle_chest.png`, `audit_ingame_chest_nipples.png` | Likely leave |
| 7 | Rifle-idle back | Back surface itself fairly smooth; "roughness" mostly from the side flaps (spot 1) at the lateral back. | `audit3_idle_back_tight.png` | Covered by 1 |
| 8 | Outer upper-thigh fan poles | v18405 (L, 63 long links), v18406 (R, 59 long links, its own short-edge component). Topology issue, not clearly visible. | `g1_fan.py` output | Leave unless visible |

Gate baseline (M12 copy): f3j3b 2/5.

### G1 fix 1 — left underarm weights (Dec 8 2026, ~05:05 CST)
Finding: the earlier weight-smoothing trials skipped long edges (>20–25 mm) in the neighbour graph, so the two sides of each long bridge edge (LeftShoulder side vs LeftArm side) never blended. Edge growth in the left underarm correlates 0.83–0.86 with the weight difference across the edge.
New trial `scripts/g1_wbridge.py` (MODE=all: neighbour graph includes all edges), left-underarm region x<-0.04, 0.62<z<0.80, 4 rings from long-edge endpoints, 1125 verts, alpha 0.5, 10 iters. Saved to `work/g1/g1_fix1_w.blend` (copy; `g1_src.blend` still `2b0304a3`).
Gates (in memory = saved): **5/5 PASS** — idle 35.89 / walk 39.80 / run 43.70 / aim 42.59 / fire 42.78 mm (bars 71.09/75.61/76.91/68.36/68.70). M12 copy baseline 2/5 (36.70/82.77/53.03/78.62/77.22). Palm–thigh rest 6.71 mm, ht 0 (same as M12).
Caveat: weight QC woff=33 (M12 114), top4=89 (M12 0) — 89 verts now have >4 influences with tail >0.02; must check what the glTF export keeps (4 influences) before trusting the gate result on the exported GLB. Visual check of the underarm pending (render running).

### G1 resume (Dec 8 2026, ~05:25 CST) — fix 1 visual check + geometry trials (no new saved fix)
- **Fix 1 (left underarm weights, `g1_fix1_w.blend` `e0051e25`) visual check: NOT a visual fix.** SBS `preview/g1/g1_fix1_w_sbs_grid.png` (M12 | fix1; rest/idle/aim, back tight, underarm L, underarm L side, underarm R). Rest is unchanged (weights only). In idle and aim the left-underarm torn flaps/webbing are still there, only slightly reshaped. The gates pass, but the look does not improve.
- Exported fix 1 as a test GLB `work/g1/g1_fix1_w_export_test.glb` (`cbd7eee2`, mesh+skin only, no clips). Gates on the exported GLB: **5/5 PASS**: idle 34.78 / walk 39.75 / run 43.49 / aim 45.17 / fire 45.42 mm. Official M12 GLB `7d163011` is 2/5: 36.71 / 82.75 / 52.52 / 77.64 / 76.61. Palm–thigh rest 6.71 mm, ht 0 (same). So the 4-influence glTF limit does not undo the gate result (top4>0.02 = 89 verts, 82 of them in the left underarm).
- **New diagnosis of the rest "hole" on the outer back of the left upper arm** (ranked #1 area): it is not a texture problem. An unlit texture-only render shows smooth skin there (`flat_rest_underarm_L.png`). It is also not custom normals (clearing them gives pixel-identical renders). It is a geometric recess about 35 mm deep (body-only depth map; floor 360–372 mm from camera vs surrounding skin 330 mm). The floor is the long bridge faces (40–55 mm) between the main surface and the two short-edge patches comp1/comp2. Those patches sit about 43–45 mm below the plane of their main-side bridge endpoints.
- Geometry trials (saved only as experiments, **not adopted**):
  - `g1_exp_s1.blend`: short-edge Laplacian smoothing of 389 verts around the bridges. Rest pit only slightly softer; idle flaps unchanged.
  - `g1_exp_fill2.blend`: moved comp2 (28 verts) toward the camera onto the outer skin. Rest pit unchanged; new thin slits.
  - `g1_exp_pf12.blend`: moved comp1+comp2 onto the fitted rim plane. Rest pit still there; **idle worse** (large flat shelf sticks out of the armpit).
  - `g1_exp_lift.blend`: moved the 40 visible pit-floor verts toward the camera to skin depth. Depth map: pit 363.8 → 333.1 mm (filled), but the shaded render still shows a grey facet plus a **new slit** lower on the arm, and **idle has more shards**. Rejected.
- Conclusion: the left-underarm defect is topological. Long bridge faces join distant parts of the surface (UV-continuous, so the texture is stretched but uniform skin). Moving the patch or floor verts pulls those long faces into new visible shards in the rifle poses. A clean fix needs a change in connectivity (re-stitching or removing the bridge faces), which is outside the allowed "minimal local edits" (vertex/weight smoothing, texture, idle-only corrective). Not done; needs Gabriel's decision.
- Other spots (crotch/inner thigh, right underarm, neck seam, hands, chest): not fixed yet.
- No G1 GLB in adult/, no `?maya=g1` route, no playtest, no final SBS. Protected files re-checked: official M12 blend `2b0304a3` / GLB `7d163011`, Bianca `a0cec4a2`. No live `char_maya_nude.glb`.

### G1 fix 2 start — left underarm local connectivity edit (Dec 8 2026, 05:26 CST)
Gabriel's decision: a local connectivity edit at the left underarm is allowed (delete long bridge faces there only; re-stitch comp1/comp2 into the main surface with short faces, or delete the patches and fill cleanly; weights from neighbours, UVs/texture from surrounding skin; nothing outside a small falloff zone). Start from `work/g1/g1_fix1_w.blend` (`e0051e25`, verified). Next spots after this: #2 crotch/inner thigh, #3 right underarm, #4 neck seam, #5 hands, #6 chest.

### G1 fix 2 checkpoint — left underarm connectivity edits (Dec 8 2026, 06:12 CST) — NOT adopted
Start: `work/g1/g1_fix1_w.blend` (`e0051e25`).
Structure found (bridge faces deleted, patches kept): 4 closed boundary loops in left underarm. Two are on the main surface (main_27 at x≈-0.091 medial/armpit side, main_30 at x≈-0.139 lateral/outer back of arm). Two are the open rims of the patches (patch1 rim 20 edges near main_30, patch2 rim 18 edges near main_27). The long bridges cross over: main_27 is bridged to patch1 (48 mm away) and main_30 to patch2 (44 mm away). Each main hole sits next to the *other* patch (6–10 mm).
Trials (all copies, none adopted):
- `g1_fix2_cut.blend` (`a24f5fef`): deleted 105 bridge + 68 patch faces, filled both holes with triangle_fill (53 new faces). New fill faces were **flat-shaded** (53/53), and 27 inconsistent-winding edges were in the underarm.
- `g1_fix2b_wind.blend` (`535e8608`): recalc face normals → inconsistent winding 0. Shading unchanged.
- `g1_fix2b_smooth.blend` (`908628ce`): fill faces set smooth-shaded. **Best of the trials at rest, outer back of left arm:** the dark ~35 mm pit is closed and the surface reads as continuous (depth map). Still visible: a faint diagonal/vertical facet line and a jagged lower rim of the fill. **Rest armpit side:** a horizontal ledge/shelf remains where the fill spans the crease. **Rifle idle / aim side:** the fill of the lateral hole (main_30, blue in `cn2_*`) turns into large triangular fins/webs in the armpit — worse-looking than the cut-only state, similar in severity to M12's flaps.
- `g1_fix2c_restitch.blend` (`aae51aa1`): deleted only the 105 bridge faces, then bridge_loops stitched each patch rim to its nearby main hole (main_27↔patch2, main_30↔patch1), 95 new faces, 0 boundary. Rest: smaller dent but still a jagged recess; idle: shards/webs remain. Rejected.
- `g1_fix2d_smooth.blend` (`343f1ea3`) / `g1_fix2d_ss.blend`: subdivided fill (1 cut) with interior verts projected onto a quadratic fit of the surrounding skin (interior offset -3.5..+5.1 mm). Crumpled/jagged fill, worse. Rejected.
- Cut-only (bridges+patches deleted, holes left open, not saved): idle side is clearly cleaner than M12 (flaps gone) but open holes show at rest.
Gates on `g1_fix2b_wind` (same geometry as smooth): 5/5 PASS idle 35.89 / walk 39.80 / run 43.70 / aim 41.68 / fire 42.68 mm. `g1_fix2c_restitch`: 5/5, aim 42.59 / fire 42.78. Rest palm–thigh 6.71 mm, ht 0.
Diagnosis: the main_30 boundary deforms a lot in pose (pairwise growth up to 35.8 mm idle / 44.1 mm aim), so any surface spanning that hole is pulled into fins in the rifle poses. The boundary loops are also jagged (vertex deviation from neighbour chord up to ~5 mm). A clean result likely needs the lateral hole's fill to be weighted/shaped to follow the arm-side skin only, or a corrective for the rifle poses. Not solved.
Spots #2 crotch/inner thigh, #3 right underarm, #4 neck, #5 hands, #6 chest: not started. No G1 GLB, no `?maya=g1` route, no playtest, no final SBS.
Protected files re-checked: official M12 blend `2b0304a3` / GLB `7d163011`, Bianca `a0cec4a2`. No live `char_maya_nude.glb`.

### G1 crotch start (#2) — parked #1 (Dec 8 2026, 06:13 CST)
Decision: park #1 left underarm, base = `work/g1/g1_fix1_w.blend` (`e0051e25`, verified). Next: #2 crotch/inner thigh (priority), then #3 right underarm, #4 neck, #5 hands, #6 chest; then return to #1 with pose-gated shape-key correctives.

### G1 crotch checkpoint a — loose 6-vert island removed (Dec 8 2026, 06:52 CST; redone after box restore)
Note: the box was restored (~06:3x) and lost the earlier `g1_c2a_isl.blend` (`e8f1e610`) and some scripts; base `g1_fix1_w.blend` (`e0051e25`) is intact. Island removal redone with `work/g1/scripts/g1_rm_island.py` → `work/g1/g1_c2a_isl.blend` (`225c5eb5`, new hash because of save metadata). Island = comp3 {18381,18385,18403,18404,18407} + comp4 {18039} (6 verts, 8 faces), 0 links to the body. Verts 32165→32159, faces 60876→60868. Earlier before/after crotch renders were pixel-identical → island hidden.
Texture check: m10_basecolor (used by MayaM10) is almost flat skin (p1–p99 within ±3 levels) plus a few tiny specks → the front "dark vertical streak/spot" and the "pale gap" are **shading** (geometry/lighting), not painted texture. Custom split normals in the crotch equal the vertex normals (deviation 0).

### G1 resume after 2nd interruption (Dec 8 2026, 07:03 CST)
Resuming from crotch checkpoint a: `work/g1/g1_c2a_isl.blend` (`225c5eb5`, verified). `g1_c2b_sm1.blend` (`1b0bec87`, 07:02) exists — probably the interrupted lobe-smoothing trial (Taubin, center fwd 54 / side 0 / z 500 mm); verifying before use. Protected files intact: M12 blend `2b0304a3` / GLB `7d163011`, Bianca `a0cec4a2`. No live `char_maya_nude.glb`.

### G1 resume after 3rd interruption (Dec 8 2026, 07:26 CST)
Resuming from crotch checkpoint a (`g1_c2a_isl.blend` `225c5eb5`). Since 07:03 (not yet logged): `g1_c2b_sm1` verified = weak Taubin (max 2.07 mm, visually negligible, not adopted); `g1_c2c_corr` RBF projection rejected (crumpled); `g1_c2e_gt40` graph Taubin slight; `g1_c2e_lap15` (`a4d50086`) graph Laplacian 15 iters = best so far (lobes from below smoother, front streak/spot fainter; dark recess + pale gap remain). Next: analyze recess, decide #2 checkpoint, log.

### G1 resume after 4th interruption (Dec 8 2026, 07:54 CST) — c2f/c2g trials logged
Plan update from Gabriel: move faster; adopt best #2 now; #3/#4/#5 at most 2 trials each; skip #1 correctives (keep fix1 weights); then G1 GLB, gates, ?maya=g1 route, playtest, SBS. Priority = testable G1 GLB + sheets.
Unlogged trials since 07:26 (all start from `g1_c2e_lap15`):
- `g1_c2f_lap3` / `g1_c2f_lap6` / `g1_c2f_tb20`: local graph Laplacian 3 / 6 / Taubin 20 on the recess lip only (box fwd 6–30, side −13..5, z 462–484 mm; 82 verts; max move 2.5 / 3.6 / 2.5 mm). Renders: dark recess and pale gap unchanged.
- `g1_c2g_f3` / `g1_c2g_f6` / `g1_c2g_d3` / `g1_c2g_fd` (`scripts/g1_cr_lipshift.py`): ellipsoid shift of the lip (center fwd 14 / side −4 / z 474, radii 7/8/6 mm, 21 verts): +3 fwd, +6 fwd, −3 z, +4 fwd −3 z mm. Renders (`preview/g1/c2g_recess_trials.png`): dark recess notch and pale streak unchanged.
- Finding: the dark recess is an undercut — sagittal slices (side −8..0 mm) show a backward-pointing shelf/lip at fwd ~12–15, z ~475 mm overhanging the vertical perineal wall at fwd ~17; AO render shows it as occlusion. Pale gap = bright ridge highlight lower in the cleft (fwd ~17, side −7, z ~430) next to a valence-10 pole (v2517). Faces visible from below are all front-facing (no flipped normals).

### G1 crotch checkpoint b — #2 adopted = `g1_c2e_lap15.blend` (`a4d50086`) (Dec 8 2026, 07:55 CST)
Adopted `work/g1/g1_c2e_lap15.blend` (`a4d50086`): island removed (checkpoint a) + graph Laplacian 15 iters on the front lobes (region fwd 40–62, side ±22, z 470–525 mm, 271 verts, max move 5.19 mm).
- From below: lumpy lobes much smoother than c2a / M12.
- Front: dark vertical streak contrast (rest) 23 → 12 levels; dark spot slightly fainter. Idle: no new artifacts.
- Still visible: dark recess notch from below (undercut shelf; 7 local trials c2f/c2g no change) and pale gap streak lower in the cleft. No extra recess try (budget).
- Texture is flat, so both are shading from geometry.
Next: #3 right underarm.

### G1 #3 right underarm, #4 neck, #5 hands, #6 chest — skipped (no trials) (Dec 8 2026, 08:30 CST)
Checked on `g1_c2e_lap15` vs M12 copy (`preview/g1/sp_*`, `sbs_blender_*`):
- #3 right underarm: blocky slab / dark jagged marks unchanged vs M12. Geometry check: ~67 near-180° folded edges and 26 non-adjacent coincident-vert pairs (<0.3 mm) in the right armpit (side 79–89, z 696–732 mm) → doubled/folded surface, a connectivity problem; vertex smoothing would not fix it, so skipped.
- #4 neck: horizontal step where the braid meets the nape + jagged vertical seam unchanged. The 3 boundary edges are a tiny triangle (~0.3 mm) at fwd −38, side −3, z 852 mm, not visibly open. Skipped.
- #5 hands: no clear dark scratch marks in the rest hand views; skipped. #6 chest: skipped (low).
- #1 left underarm: skipped this run per Gabriel (keep fix1 weights). G1 still shows the left-underarm flap/webbing in idle (see `sbs_blender_idle_underarm_L.png`).

### G1 GLB + gated route + playtest + SBS (Dec 8 2026, 08:38 CST)
- G1 GLB: `work/g1/g1_candidate.glb` = `Creamy_Chronicles_private/adult/char_maya_nude_g1.glb`, md5 `0ceb78fe`. Exported from `g1_c2e_lap15.blend` (`a4d50086`) with `scripts/g1_export_clips.py` (game clips idle/walk/run/aim/fire imported from the m12_f4d GLB). Node names/skins/materials identical to `char_maya_nude_m12_f4d.glb`; all 5 clips match it (max value diff 5e-6). Mesh: 47400 split verts / 64311 tris (M12 game GLB 47422 / 64319; the difference is the removed 6-vert island). Weights: identical to the fix1 export on all unchanged verts (fix1's left-underarm weight smoothing kept). Rifle: app attaches `held_rifle` to `mixamorigRightHand` (no rifle baked in the GLB, same as M12).
- Gates on G1 GLB: **5/5 PASS** — idle 34.78 / walk 39.75 / run 43.49 / aim 45.17 / fire 45.42 mm (bars 71.09 / 75.61 / 76.91 / 68.36 / 68.70). M12 game GLB: 2/5 (36.71 / 82.75 / 52.52 / 77.64 / 76.61). Palm–thigh rest 6.71 mm, ht 0 (same as M12); woff 133, zero 0, top4 0.
- Route: backups `Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_g1_20261208_0825`. Added `g1: "./adult/char_maya_nude_g1.glb"` to `MAYA_NUDE_URLS` in app.js, `ADULT_FILES` entry in start.py, bumped `app.js?v=46` → `v=47`. Restarted start.py on 8080. `/adult/char_maya_nude_g1.glb` without token → 403; with token → 200, md5 `0ceb78fe`.
- Playtest (`work/g1/scripts/g1_playtest.py`, log `logs/g1_playtest.log`): **all checks PASS, 0 fail**, 0 console/page errors on both routes. Clips aim/fire/idle/run/walk; rifle visible on mixamorigRightHand in idle/walk/aim.
- SBS: in-game `preview/g1/ingame/sbs_{idle,walk,aim}_{front,threequarter}.png` + idle/aim tight back/neck/chest/underarm/hands (the added in-game inner_front/inner_below cameras did not frame the crotch — full body from front). Blender tight `preview/g1/sbs_blender_{rest,idle,aim}_{crotch_front,inner_below,underarm_R,underarm_L,neck_back,hand_L,hand_R,chest}.png`.
- Protected intact: M12 blend `2b0304a3` / GLB `7d163011`, Bianca `a0cec4a2`. No live `char_maya_nude.glb`.
### Verdict G1 (Dec 8 2026, 08:40 CST) — testable, not VM-ready
Testable: G1 GLB `0ceb78fe` is on the gated `?maya=g1` route, gates 5/5, playtest all pass. Not VM-ready: #1 left-underarm flaps (skipped), #2 dark recess + pale gap, #3 right underarm folded slab, #4 neck step all still visible.

### G2 start (Dec 8 2026, 09:14 CST)
Building G2 from G1 (`work/g1/g1_candidate.glb` `0ceb78fe`, base `g1_c2e_lap15.blend` `a4d50086`). Order: #3 right underarm (merge coincident/folded duplicate), #2 crotch undercut lip + pale streak at v2517, #4 neck step + tiny boundary triangle, #1 left underarm only if time allows. Then G2 GLB, gates, ?maya=g2, playtest, SBS.

### G2 #3 right underarm — analysis + trials t1/t2 (Dec 8 2026, 10:06 CST)
- Base `work/g2/g2_base.blend` = copy of `g1_c2e_lap15` (`a4d50086`).
- Findings: the visible problem is a small crumpled pocket in the armpit crease (fwd -40..30, side 76-90, z 695-735 mm): 83 folded edges (>120°), 26 coincident non-adjacent vertex pairs in 11 groups, and 7 back-to-back duplicate face pairs (incl. a 197 mm² sliver pair). Custom normals there equal vertex normals; texture is flat skin, so the jagged marks are shading of the crumpled faces. The pale/blocky slab on the outer upper arm (fwd -30, side 131, z 714) is smooth, non-folded geometry lit by the sun (not a fold).
- t1 `g2_ua_t1.blend`: welded the 11 coincident groups (20 verts) + dissolve_degenerate → coincident 0, folds 83→72, but 12 non-manifold edges / 4 new boundary edges.
- t2 `g2_ua_t2.blend`: t1 + deleted 6 duplicate faces → folds 67, non-manifold 12, boundary 14. Visual: tiny change in rest zoom only, idle unchanged. Not adopted (non-manifold).
- Next: t3 = weld + delete the whole crumpled pocket faces + fill + local smooth + UV/weights from neighbours.

### G2 #3 right underarm — t3 ADOPTED (Dec 8 2026, 10:14 CST)
- `work/g2/g2_ua_t3.blend` (script `scripts/g2_ua_t3.py`): weld the 11 coincident groups → delete the crumpled pocket (321 faces, ~2870 mm², box fwd -42..32 / side 72..92 / z 692..738, + 1 ring) → holes_fill + beautify (60 tris, no new verts so weights are the neighbours' own) → 6-iter local Laplacian with 6 mm falloff (218 verts) → UVs for fill loops copied from neighbouring loops of the same verts → custom normals restored outside the zone, vertex normals inside.
- Topology: coincident 26→0, folded edges 83→10, non-manifold 0→1 (one edge left), no new boundary (global boundary still the 3 neck edges). V 32159→32011, F 60868→60564.
- Visual (`work/g2/preview/cmp_t3.png`): rest — crumpled fins gone, crease smooth; aim — jagged folds largely gone; idle — the fin at the crease is gone, the pale crosshatch strip on the inner arm is still there (texture/shading on smooth geometry, unchanged).

### G2 #2 crotch — trials a/b, cr_a ADOPTED (Dec 8 2026, 10:22 CST)
- Script `work/g2/scripts/g2_cr_fix.py` (on top of `g2_ua_t3`): ellipsoid-falloff move of the undercut lip (centre fwd 13 / side -5 / z 474) forward and down, plus Laplacian relax of the rings around the valence-10 pole v2517.
- cr_a `g2_cr_a.blend`: radii 9/9/7 mm, +6 fwd / -4 z (24 verts, max 6.5 mm), pole 2 rings / 8 iters (31 verts). cr_b `g2_cr_b.blend`: radii 12/11/9, +10 fwd / -6 z (31 verts, max 10.9 mm), pole 3 rings / 10 iters.
- Visual (`work/g2/preview/cmp_cr.png`): cr_a — from below the pale highlight in the cleft is clearly dimmer and the dark recess notch slightly smaller; front streak about the same. cr_b — over-pulls: pale highlight comes back brighter and the lip sharpens. Adopt cr_a. Still visible: the dark front vertical streak and a smaller dark recess from below.

### G2 #4 neck — trials a/b/c, nk_c ADOPTED; #1 skipped (Dec 8 2026, 10:30 CST)
- Script `work/g2/scripts/g2_neck.py` (on top of `g2_cr_a`): the 0.3–0.5 mm boundary triangle (3 verts) is point-merged → global boundary edges 3 → 0. Then local smoothing at the braid/nape step.
- nk_a (Laplacian 6 it, box z 830–875) and nk_b (15 it): REJECTED — the braid tube shrinks and splits into two pieces with a visible gap (`preview/cmp_neck.png`).
- nk_c `g2_nk_c.blend` (Taubin λ0.5/μ-0.53 ×12 in a narrow band z 838–862, 5 mm falloff, max move 4.5 mm): ADOPTED — rest: the hard horizontal crease and the jagged dark line under the braid knot are softer; idle: slightly softer but a step is still visible. The braid itself still has a gap between its upper and lower segments (`preview/cmp_neck_c.png`).
- Remaining mesh flags: 0 boundary edges, 1 non-manifold edge (right armpit, from #3).
- #1 left underarm cut-only + fills: not attempted this run (earlier fill trials were worse in pose; no time to make it clearly better). G2 keeps G1's left underarm.

### G2 GLB + gates (Dec 8 2026, 10:40 CST)
- First export of `g2_nk_c` (`g2_nk_c_noW_export.glb`): gates **1/5** (idle 50.1 / walk 86.3 / run 115.9 / aim 98.3 / fire 98.9). Worst edges were all in the new right-armpit fill: the weld joined arm-weighted and torso-weighted verts.
- Fix: `scripts/g2_ua_wsmooth.py` smooths the bone weights in the armpit pocket zone (283 verts, 10 mm falloff, 12 iters, top-4, normalized; non-bone groups untouched) → `g2_nk_c_w.blend` = `g2_final.blend`.
- G2 GLB `work/g2/g2_candidate.glb` (exported with `scripts/g2_export_clips.py` = g1_export_clips.py with the g2 path guard; game clips from m12_f4d). Gates: **5/5 PASS** — idle 33.00 / walk 37.49 / run 48.45 / aim 45.17 / fire 45.42 mm (bars 71.09/75.61/76.91/68.36/68.70). Rest palm–thigh 6.71 mm, ht 0, woff 133, zero 0, top4 0. 47275 split verts.
- Visual (`preview/cmp_ua_w.png`): the weight smoothing also removes most of the pale crosshatch strip on the right inner arm in idle; aim stays clean.

### G2 route + playtest + SBS + verdict (Dec 8 2026, 10:55 CST)
- Route: backups `Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_g2_20261208_1041`. Added `g2: "./adult/char_maya_nude_g2.glb"` to `MAYA_NUDE_URLS` (app.js), `ADULT_FILES` entry in start.py (test route only), `app.js?v=47` → `v=48`. Restarted start.py on 8080. `/adult/char_maya_nude_g2.glb` without token → 403; with token → 200, md5 `da4615bd`.
- Playtest (`work/g2/scripts/g2_playtest.py`, log `work/g2/logs/g2_playtest.log`, json `work/g2/preview/ingame/g2_playtest.json`): 20/20 checks PASS, 0 console / 0 page errors; G2 loads with clips aim/fire/idle/run/walk, textured, rifle visible on mixamorigRightHand in idle/walk/aim.
- SBS: Blender tight `work/g2/preview/sbs/sbs_blender_{rest,idle,aim}_{crotch_front,inner_below,underarm_R,underarm_L,neck_back,hand_L,hand_R,chest}.png` (M12 = existing `bl_m12_*` renders of the M12 copy), combined `best_underarm_R.png`, `best_crotch_neck.png`. In-game `work/g2/preview/ingame/sbs_*` (cameras too wide to show the spots in detail).
- Improved vs M12/G1: #3 right underarm — crumpled fins gone in rest, idle and aim (clearest win); idle crosshatch strip mostly gone. #2 — from below, smoother crotch and dimmer pale gap. #4 — 0.3 mm hole closed (0 boundary edges), nape crease slightly softer.
- Still fails: #1 left underarm flaps/webbing in idle/aim (untouched); #2 dark front vertical streak and a smaller dark recess from below; #4 step and the gap between braid segments still visible; #5 hand marks, #6 chest untouched; 1 non-manifold edge left in the right armpit.
- Protected intact: M12 copy blend `2b0304a3`, Bianca `a0cec4a2`; no live `char_maya_nude.glb`.
- Verdict: G2 is a better gated test than G1, but not VM-ready (the left underarm is still the main visible defect).

### G3 start (Dec 8 2026, 10:22 CST)
Building G3 from G2 (`work/g2/g2_final.blend` `c9777604`, GLB `da4615bd`) in `work/g3/` (`g3_base.blend` verified `c9777604`). Order: #1 left underarm (cut + fill + arm-ring weights, ≤3 trials), #2 crotch front streak (≤2), #4 nape (1), then GLB, gates, ?maya=g3, playtest, SBS.

### G3 #1 left underarm — t1 (Dec 8 2026, ~10:23 CST)
- Script `work/g3/scripts/g3_ua_L.py` on `g3_base` (=G2): matched the two patches by position (31 + 28 verts), deleted their 173 bridge+patch faces → 2 holes: medial main_27 (27 edges, 127 mm, all LeftArm) and lateral main_30 (30 edges, 164 mm, 21 LeftShoulder / 9 LeftArm rim verts). holes_fill + beautify (53 tris, smooth-shaded), UVs from neighbouring loops, Taubin smoothing within 8 mm of the rims, bone-weight smoothing within 14 mm (476 verts), custom normals restored outside the zone. 0 boundary, 1 non-manifold (old right-armpit edge).
- `g3_ul_t1.blend`: gates 5/5 (idle 31.26 / walk 37.49 / run 48.45 / aim 43.94 / fire 44.23). Visual (`work/g3/preview/cmp_ul_t1.png`): rest — the outer-arm pit/flap is closed; idle — the big spike and flap shards are gone, small shards remain at the outer arm edge; aim — similar to G2, slightly cleaner. Clearly better than G2 so far.

### G3 #1 left underarm — t2/t3 + decision (~10:25 CST)
- t2 (`MODE=arm`): the main_30 fill and its rim are pinned to the arm-side rim's average weights (LeftArm 0.52 / LeftShoulder 0.33 / LeftForeArm 0.15). Gates 5/5 (idle 31.88, aim 44.32). Idle side view: the fill now travels with the arm as one smooth sheet; fewer shards than t1.
- t3 (arm mode + WD 20 + PIT 10; a SUB=1 attempt crashed with a BMesh ReferenceError and was dropped): gates 5/5 (idle 32.34 / aim 44.54, woff 103). Visually the cleanest of the three in idle (`work/g3/preview/cmp_ul_t3.png`).
- **ADOPTED t3** → `g3_s1.blend` (601090ab). Still left: a small fin/edge at the lateral rim in idle side view, and the aim crease is about the same as G2.

### G3 #2 crotch front streak — diagnosis + t1 (~10:29 CST)
- Diagnosis (`work/g3/scripts/g3_cr_diag*.py`, logs/cr_diag*.txt): the midline geometry above the recess (z 478-600 mm) has no sharp edges, no flipped faces and no corner-normal splits. A flat render with the texture unlinked (`preview/z_g3_s1_flat_rest_CR_front.png`) shows **no streak**. The streak is **painted/baked into the base-colour texture**: texels along the cleft read lum 0.36-0.38 against the 0.41 median, and the UVs there are split across several islands, which explains the "ladder" bits. So it is not crease geometry, normals or an undercut, and a vertex move cannot fix it.
- t1 (`scripts/g3_cr_tex.py`): on a **new packed copy** of the image (`m10_basecolor_g3`; the source png is untouched), inside the UV footprint of the 169 midline faces only, dark-outlier texels are replaced with the masked local mean of the normal skin texels (feathered). 823 texels changed in the exported texture. Gates 5/5. Streak gone in rest/idle/aim front views (`preview/cmp_cr_t1.png`); only faint specks remain.
- **ADOPTED** → `g3_s2.blend` (76c2fefc). Not addressed: the smaller recess rim at the vulva (unchanged since G2).

### G3 #4 nape — t1 (~10:31 CST)
- Profile (`scripts/g3_nk_prof.py`): where the Head-weighted upper braid meets the Spine2-weighted lower segment (z 842-850 mm), the braid pinches ~2.5 mm at the back (fw -61 vs -63.5) and narrows (w 23 vs 27-30).
- t1 (`scripts/g3_nk_inflate.py`, ZC 846 / HW 9 / AMP 2.5): pushes the 193 braid outer-skin verts outward along their normals with a smoothstep bump. Grow-only, so the braid never shrinks; custom normals kept outside the zone. The profile is now flat (back -63.0..-63.6, w 26-30). Gates 5/5, identical to s2.
- Visual (`preview/cmp_nk_t1.png`): rest — the seam between the braid segments is a bit tighter and fuller; idle — about neutral. **ADOPTED (marginal).** The nape-skin texture edge and the idle head-turn gap remain.

### G3 GLB + gates (10:31 CST)
- `work/g3/g3_final.blend` (254dea14) → `work/g3/g3_candidate.glb` (f367da47), via g3_export_clips. Gates **5/5**: idle 32.34 / walk 37.49 / run 48.45 / aim 44.54 / fire 44.77 (bars 71.09/75.61/76.91/68.36/68.70); rest palm 6.71, ht 0, woff 103.

### G3 route (10:33 CST)
- Backups: `Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_g3_20261208_1031`.
- `char_maya_nude_g3.glb` (f367da47) added to private/adult. app.js gets a `g3:` entry plus status text; start.py gets a whitelist line marked "G3 test route only"; index.html v=48→49. Server restarted.
- Verified: 403 without token; 200 with token, md5 f367da47; char_maya_nude.glb still 404 (absent); Bianca a0cec4a2; M12 2b0304a3/7d163011.

### G3 playtest + SBS + verdict (10:45 CST)
- Playtest (`work/g3/scripts/g3_playtest.py`, routes m12 + g3): **20/20 pass, 0 failures**, 0 console/page errors, clips idle/walk/aim present, textured, rifle visible. Added ual_tight/uar_tight/crotch_tight cameras, but the game camera still frames the full body, so tight in-game shots were not achieved and the Blender sheets are the evidence. Results in `work/g3/preview/ingame/` (`tight_idle.png`, `tight_aim.png`, sbs_*).
- Blender M12 vs G3 sheets in `work/g3/preview/sbs/`: **best_underarm_L.png**, **best_crotch_neck.png**, underarm_R.png.
- Improved vs G2: #1 left underarm — rest pit/flaps closed, idle spike and most flap shards gone, aim crease cleaner. #2 front dark streak removed (it was in the texture). #4 braid pinch filled (marginal).
- Still fails: #1 — a small fin/shards at the lateral rim in idle side view. #2 — the vulva recess rim from below is the same as G2. #4 — the idle head-turn braid gap and the nape skin texture edge (also a texture edge on the right shoulder). #5 hands and #6 chest untouched. 1 non-manifold edge in the right armpit. In-game aim still shows a dark crease under the right arm.
- Verdict: clearly better than G2 and M12 on the targeted spots; gates 5/5; playtest 20/20. Suitable for VM review as a test route (?maya=g3). Not a final live install while #5/#6 and the remaining minor artifacts are open.

### G4 start (Dec 8 2026, 10:41 CST)
Building G4 from `work/g3/g3_final.blend` (254dea14) in `work/g4/` (`g4_base.blend`). Order: 1 left underarm lateral fin, 2 right armpit (non-manifold edge + aim crease), 3 hands, 4 chest, 5 optional nape/shoulder texture edges. Max 2-3 trials each; keep only 5/5-gate visual wins.

### G4 #1 left underarm outer-rim fin (10:43 CST)
- Root cause: idle stretch diag (`work/g4/scripts/g4_stretch_diag.py`) showed edges with *identical* mixamorig weights at both ends stretching 5-8x (e.g. 3409-3397, 6.9→38.9 mm idle). Those verts also carried weight on **`neutral_bone`** (up to 0.27): a parentless static root bone. That part of each vertex stays at rest while the arm moves, which makes the fin and shards. It was already in M12 (114 verts), all at the left underarm (x<-0.1, z 0.68-0.72).
- t1 (`scripts/g4_nb_fix.py`): removed the neutral_bone weight from those verts and renormalised their mixamorig weights (top-4). Gates **5/5**: idle 30.19 (was 32.34) / aim 41.97 (was 44.54) / fire 42.77; woff 103→0. The outer-rim edges are no longer in the top stretch list. Visual (`preview/cmp_ul_t1.png`): idle side and std shards/fin gone; a small dent remains; aim unchanged.
- **ADOPTED** → `g4_s1.blend` (f612a891).

### G4 #2 right armpit (10:47 CST)
- Non-manifold edge 14738-14798: a closed double-sided flap. Vert 14731 only belonged to two back-to-back duplicate triangles (32388/32621). Deleted both and the loose vert (`scripts/g4_nm_fix.py`, custom normals kept) → **0 non-manifold, 0 boundary**. `g4_ra_nm.blend` gates 5/5.
- Aim crease diagnosis (aim stretch diag): hard weight boundaries at (a) the front upper chest/armpit side (Spine1 0.65 → RightShoulder 0.62; edges stretch 3-5x) and (b) the armpit floor just below the G2 zone (z 683-689; Spine1 0.63 → RightArm 0.47, 13766-13770 stretches 5x).
- t1: weight smoothing box fw 30..90 / sd 50..100 / z 740..795 (253 verts) → gates 5/5, aim 41.08; front vertical crease softened.
- t2: t1 + armpit-floor box fw -45..35 / sd 62..100 / z 668..745 (491 verts) → gates **5/5**: idle 27.85 / walk 33.61 / run 40.33 / aim 41.08 / fire 41.50. aim n>31: 49→8. Idle crease softer; the aim dark band seen from behind is mostly the raised arm's cast shadow and remains. Remaining top aim stretches are the natural RightShoulder↔RightArm joint on the back of the shoulder (left alone).
- **ADOPTED t2** → `g4_s2.blend` (b20061df).

### G4 #5 hands (10:52 CST)
- Inspection (`preview/cmp_hands_rest.png`, `cmp_hands_idle.png`, M12 vs s2): rest hands are identical to M12 with no visible defects. In idle there are jagged shards at the thumb base of both hands.
- Diagnosis (`scripts/g4_stretch_bone.py`, hand bones): the worst hand edges are a **hard Thumb1(1.0) | Index1(1.0) weight seam across the thumb web** (idle 5-7x stretch, e.g. 31271-31566 5.1→33.0 mm). Same in M12.
- t1 (`scripts/g4_web_wsmooth.py`, PAIRS Thumb1:Index1, 2 rings, 8 iters; 23 seam verts / 110 zone verts; bone groups only, top-4): the thumb-web edges drop out of the top list. Hand idle max is now ~19 mm (knuckle/wrist joints, left alone). Gates **5/5** (idle 23.48 / aim 41.08). Visual (`preview/cmp_hd_t1.png`, row crops): thumb-base shards reduced on both hands, everything else unchanged.
- **ADOPTED** → `g4_s3.blend` (3911ff1b). Not addressed: the general low-poly finger shading, and the Ring1|Hand knuckle (3.6x, a natural joint).

### G4 #6 chest (10:58 CST)
- Inspection (`preview/cmp_chest_{rest,idle,aim}.png`, M12 vs s3): rest is clean. In **idle there are dark crease marks on the right breast** (they also appear in a flat no-texture render, so they're geometry, not texture), and in aim the left breast top and side fold.
- Diagnosis (`scripts/g4_fold_diag.py`, dihedral change rest→pose): right breast/underbreast edges fold 3°→100-130° in idle (fw 76-135, sd 83-95, z 660-710). Left breast/side edges fold up to 175° in aim (105 edges >40°). The cause is uneven Spine/Spine1/Spine2/Shoulder weight mixes across the breast mass.
- t1: weight smoothing on the right breast, box fw 60..280 / sd 40..150 / z 640..770, MARG 15, IT 15 (740 verts) → right-side idle folds >40°: 66→17, and none remain on the breast.
- t2: t1 + mirrored left box fw 40..280 / sd -150..-40 (1282 verts) → left aim folds 105→24 (the rest are belly/forearm). Gates **5/5** (idle 23.48 / walk 33.61 / run 40.33 / aim 41.08 / fire 41.50). Visual (`preview/cmp_ch_t2.png`): idle right-breast creases gone, aim left-breast top fold softer, proportions unchanged (weights only; rest geometry identical).
- **ADOPTED t2** → `g4_s4.blend` (96044ec0).

### G4 target-5 texture-edge try + GLB/gates (10:58 CST)
- Texture edges: in a flat no-texture render (`preview/cmp_nk_flat.png`) the jagged dark band on the right shoulder is still there, so it's a **cast shadow** from the braid/head in the Blender preview light, not a texture edge. No nape texture discontinuity is visible in the current renders. **No repaint done** (nothing in the asset to fix).
- `work/g4/g4_final.blend` (96044ec0) → `work/g4/g4_candidate.glb` (e07b487b). Gates **5/5**: idle 23.48 / walk 33.61 / run 40.33 / aim 41.08 / fire 41.50 (G3: 32.34/37.49/48.45/44.54/44.77). Rest palm 6.71, ht 0, woff 0. Non-manifold edges 0.

### G4 route (10:59 CST)
- Backups: `Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_g4_20261208_1059`.
- `char_maya_nude_g4.glb` (e07b487b) copied to private/adult; app.js `g4:` entry plus status text; start.py whitelist line marked "G4 test route only"; index.html v=49→50; server restarted.
- Verified: 403 without token / 200 with token (md5 e07b487b) / live char_maya_nude.glb 404; served index has v=50.

### G4 playtest + sheets + verdict (11:10 CST)
- Playtest (`work/g4/scripts/g4_playtest.py`, m12 + g4): **20/20 PASS, 0 fail**, 0 console/page errors. In-game (`work/g4/preview/ingame/ingame_g4_key.png`): the aim dark crease under the right arm is reduced but a small dark mark remains. The in-game cameras still frame the whole body.
- Blender M12-vs-G4 sheets in `work/g4/preview/sbs/`: sbs_underarm_L.png, sbs_armpit_R.png, sbs_hands.png, sbs_chest.png, sbs_crotch_neck.png, **best_g4.png**.
- Fixed: #1 left-underarm idle fin/shards (neutral_bone root cause); right armpit non-manifold flap (0 NM edges) and a softer aim/idle crease; thumb-web shards on both hands; idle right-breast creases and aim left-breast folds. All gates improved vs G3.
- Not fixed / remaining: a small dent at the left underarm rim; a small dark mark in the right armpit at aim; general low-poly finger shading; the idle head-turn braid gap; belly/waist folds at z 600-630 in idle/aim (not in scope); the vulva recess rim from below (unchanged since G2). Target-5 texture edges: none found in the asset (the shoulder band is a preview-light cast shadow).
- Verdict: VM-ready as the ?maya=g4 test route. Not yet a live install; that needs the VM look plus Gabriel's OK.

### G5 start (Dec 8 2026, 11:13 CST)
G4 visual review FAILED. Building G5 from `work/g4/g4_final.blend` (96044ec0) in `work/g5/` (`g5_base.blend`). Order: 1 right arm/shoulder aim slashes (BLOCKING), 2 right flank idle streak (BLOCKING if an artifact), 3 left underarm notch/sliver, 4 right upper-arm/breast lumpy mass + armpit crease, 5 crotch dark mark, 6 hand diagnosis only.

### G5 #1 right arm/shoulder aim slashes (BLOCKING) (11:22 CST)
- New in-game tight-shot tool `work/g5/scripts/g5_tight.py`. OrbitControls clamps the camera to ≥2.2 m from its target, which is why the old "tight" cams showed the whole body. The tool places the camera 3 m out along the wanted direction, then zooms with `camera.setViewOffset` onto the projected spot (full-res crop) and hides the HUD. It also has a NOSHADOW=1 mode (castShadow off on all lights).
- Finding: Maya's in-game material (MayaM10) is **DoubleSide**, so any triangle that folds over at aim shows its back face as a dark slash. G4 aim shots with and without shadows (`preview/ingame/p_uarf.png`) show the same dark spiky marks on the right shoulder cap and the crease under the arm, so they are **geometry, not shadows**.
- Fold diag at aim (`g4_fold_diag.py`, dihedral rest→pose): 162 edges fold >40° around the right shoulder (G4), 106 of them in the shoulder cap (fw -45..45, sd 105..145, z 715..795) at the hard RightShoulder 1.0 | RightArm 1.0 seam. Many of those flip to 170-177° (back faces). M12 has 314.
- t1 cap box MARG 15 / IT 20 → cap folds 78. t2 wider MARG 25 / IT 40 → 65. **t3** box fw -75..75 / sd 80..170 / z 670..830, MARG 35, IT 80 (1835 verts; bone weights only, top-4) → cap folds **106→28**, whole right shoulder aim 162→69, idle 59→38. Gates **5/5** (idle 23.32 / walk 32.08 / run 40.33 / aim 41.08 / fire 41.50; aim n>31 7→2). Blender aim views (`preview/cmp_ra_t3.png`) are smoother at the armpit/breast top, with proportions unchanged. Blender back-view slashes on the lat area disappear with shadows off (`preview/cmp_ra_ns.png`), so those are Blender cast shadows.
- **ADOPTED t3** → `g5_s1.blend` (ec030f85). In-game confirmation is pending on the g5 route.

### G5 route setup (logged 11:32 CST; done ~11:22 CST)
- Backups: Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_g5_20261208_1122
- app.js MAYA_NUDE_URLS g5 added; start.py ADULT_FILES /adult/char_maya_nude_g5.glb (test route only); index.html v=50 -> 51.
- private/adult/char_maya_nude_g5.glb = interim test GLB (replaced by final at end). 403 without token verified.

### G5 #2 right flank/hip streak — diagnosis + fix (11:32 CST)
- In-game no-shadow (setViewOffset tight shot) G4 idle flank: streak persists with shadows OFF -> geometry, not cast shadow.
- Raycast pick: hits are sliver triangles of a valence-59 fan around pole v18196 (right hip, fw46/sd116/z484, edges up to 70.7 mm); one pick hit a back face (DoubleSide material).
- Weights/custom normals in the zone identical G3 vs G4 -> NOT caused by G4 breast/spine smoothing; the pole fan exists since M12 (sliver hit a different angle there). Mirror pole v18195 (val 65) on the left hip.
- Fix t1 (scripts/g5_pole_fix.py on g5_s1): delete both poles, fill, beauty-triangulate, 2x subdivide interior, relax+snap to the ORIGINAL fan surface (BVH of fan faces only: global BVH snapped onto the right thumb that touches the hip at rest -> first attempt gate fail 290, discarded), barycentric weights/UVs/corner normals.
- g5_hp_t1: gates idle 23.32 / walk 32.08 / run 40.33 / aim 41.08 / fire 41.50 = 5/5. Flat render: fan slashes gone (preview/cmp_hp_t1.png). In-game confirmation next.
- 11:34 CST in-game (g5 route = try_g5_hp_t1.glb, no shadow, ZOOM 6): flank streak gone (tiny residual specks only); item 1 shoulder-cap slashes gone at aim front and back. Sheet preview/ingame/g5_items12_ns.png. ADOPTED -> g5_s2.blend (= g5_hp_t1, e8a51c73).

### G5 #3 left underarm notch/sliver (11:36 CST)
- Concavity diag (scripts/g5_geosmooth.py DIAG): bumpy cluster fw 25-40 / sd -80..-125 / z 720-760 plus fw -20..25 / sd -117..-134 / z 690-750.
- t1: Taubin rest-geometry smoothing + bone-weight smoothing, BOX -30,45,-140,-80,685,765 MARG 15 IT 10 WIT 20 (1287 verts, mean move 1.35 mm). Gates 5/5 idle 23.32 / aim 30.19 (was 41.08). Visual cmp_ul_t1.png: idle pinched pocket softer, idle_std sliver gone; rest dent + lower shelf remain.
- 11:37 CST t2: BOX -60,60,-150,-75,660,780 MARG 20 IT 20 WIT 30 (1838 verts): gates 5/5 (aim 30.19, run 31.93) but a new dark notch at aim side -> rejected (cmp_ul_t2.png). Blender pick (scripts/g5_bpick.py): rest shelf = fw -20..5 / sd -145..-134 / z 711 (old fill rim), dent = fw -15 / sd -136 / z 730.
- 11:37 CST t3: BOX -40,45,-160,-80,690,765 MARG 15 IT 20 WIT 20 (1282 verts, mean move 1.69 mm): gates 5/5 idle 23.32 / walk 32.08 / run 31.93 / aim 30.19 / fire 30.17. Visual cmp_ul_t3.png: idle pocket smoothed into one surface, idle_std sliver gone, specks of t1 gone, aim clean; rest shelf fainter but a soft line remains. ADOPTED -> g5_s3.blend (fd04f169).

### G5 #4 upper arm/breast lumpy mass at aim + right armpit idle crease (11:40 CST)
- Blender pick (aim CHEST front/q_left): the lumpy mass is at fw 0-35 / sd -90..-145 / z 710-745 = her LEFT front armpit (screen-right in those views). Fold diag aim: 61 edges >40deg; worst ones carry LeftForeArm 0.14-0.20 on torso-side armpit verts (bad M12 auto-weights).
- t1: g5_fa_strip.py moves LeftForeArm/LeftHand weight to LeftArm in BOX -60,70,-125,-50,690,800 (562 verts, 82.8 total weight) + g4_wsmooth BOX -40,60,-140,-70,690,770 MARG 20 IT 20. Gates 5/5 (unchanged 23.32/32.08/31.93/30.19/30.17). Visual cmp_ch_t1_zoom.png: aim slit/crumple reduced to a softer crease; right armpit idle crease unchanged (not touched).
- 11:41 CST t2: t1 + RightForeArm strip (247 verts) + right front-armpit wsmooth (0,45,75,115,695,775 MARG 25 IT 40) + left wsmooth (0,55,-130,-70,690,765 MARG 25 IT 40). Gates 5/5 (unchanged). Visual cmp_ch_t2_zoom.png: left aim fold softer, but idle q_right got a new dark wedge at the arm -> right-side changes rejected.
- 11:43 CST t3: t1 + left wsmooth (0,55,-130,-70,690,765 MARG 25 IT 40) only. Gates 5/5 idle 23.32 / walk 32.08 / run 31.93 / aim 30.19 / fire 30.17. Visual cmp_ch_t3_zoom.png: left aim crumple -> one soft crease (M12 shards / G4-s3 slit gone). FLAT render proves the right-armpit idle crease is geometry (fold), still present - trial budget used, NOT fixed. ADOPTED -> g5_s4.blend (298fdd8b).

### G5 #5 crotch dark vertical mark (11:44 CST)
- idle_CR_front/below for g5_s4: mark gone with NOSHADOW; still shows in FLAT (untextured) -> it is lighting, not texture; gone with both hands masked out (shadows ON) -> it is the right hand's cast shadow, not geometry. No fix needed. Sheet preview/cmp_cr_s4.png (m12 | g5s4 | noshadow | flat | hands hidden).

### G5 #6 hand shape diagnosis only (11:45 CST)
- scripts/g5_hand_diag.py (logs/hand_diag.txt), M12 vs g5_s4: no non-unit pose-bone scale on any hand/finger bone at idle; finger bone lengths unchanged from M12 (R Middle 23.9/15.0/15.0 mm, L 26.2/17.3/17.3 mm - right-hand finger bones ~9% shorter than left, rig asymmetry from M12). Skinned finger segments do not stretch at idle (Middle1->3 centroid 43.5 rest -> 34.9 idle = curl, not stretch). Only ~25 of 1661 hand verts carry ForeArm >0.04. Hand mesh bbox identical to M12 (130.3/133.6 mm).
- Conclusion: the long, tentacle-like look is the hand mesh itself (thin, tapered, low-poly fingers with smooth shading) seen in the curled idle pose, not bone scale or weights. Not reshaped (per brief). Sheet preview/cmp_hands_s4.png.
- Visual (cmp_hands_s4.png): same in M12 and G5. Fingers curl sideways / out of the palm plane and the thumb points straight out -> most likely the idle clip's finger rotations act on a different bone roll than this rig expects (retarget axis mismatch), which reads as "tentacles". A fix would be a clip/rig roll correction, not mesh or weights - not done (diagnosis only).

### G5 final export (11:45 CST)
- g5_final.blend = g5_s4.blend (s1 right-shoulder weights t3, s2 hip pole retopo, s3 left underarm smoothing t3, s4 left front-armpit forearm-weight strip + wsmooth t3).
- g5_final.blend 298fdd8b -> work/g5/g5_candidate.glb e3c2fb27 = private/adult/char_maya_nude_g5.glb. Gates 5/5: idle 23.32 / walk 32.08 / run 31.93 / aim 30.19 / fire 30.17 (G4 23.48/33.61/40.33/41.08/41.50). rest palm 6.12, ht 0, woff 0, top4 0.
- Route: no token 403; token 200 (md5 e3c2fb27); live char_maya_nude.glb 404; index.html app.js?v=51. Playtest (scripts/g5_playtest.py, m12+g5): 20/20, 0 console/page errors.
- In-game tight sheets (setViewOffset, shadows on + off): preview/ingame/sheet_item{1_rshoulder_aim,2_rflank_idle,3_lunderarm_idle,4_armpits}.png. Blender M12-vs-G5 sheets: preview/sbs/item1..6. VM JPGs (<300 KB): preview/vm/ (13 files).
- Remaining (honest): #1 slashes gone, but a soft dark shading patch remains in the right armpit at aim (front view); #2 streak gone, 2 tiny dark ticks remain on the flank; #3 much better but a small dark pocket at the armpit apex and a thin slit line along the lateral arm still show in-game idle; #4 left front-armpit aim crumple gone, right-arm aim (chestR) still lumpy near the inner upper arm, right-armpit idle crease (geometry) not fixed; #5 = hand cast shadow (no fix needed); #6 diagnosis only.
- Protected: official M12 2b0304a3/7d163011, Bianca live a0cec4a2, no char_maya_nude.glb anywhere. (11:55 CST)

## G6 start (11:56 CST)
G5 visual review FAILED ("close"). Building G6 from work/g5/g5_final.blend (298fdd8b) in work/g6/ (g6_base.blend verified 298fdd8b; scripts copied from g5 with paths -> work/g6). BLOCKING: 1 left underarm top pocket (idle_ual), 2 left outer arm seam line (idle_ual_side), 3 right armpit dark patch at aim (aim_uar_front). SHOULD: 4 flank ticks + faceting, 5 right inner upper arm at aim (chestR), 6 right armpit idle drip folds, 7 left aim_CHEST_q_left dimple. Also re-render flat aim CHEST panels (were black = never rendered).
- 11:57 CST route: backups Creamy_Chronicles_private/backup/{app.js,index.html,start.py}.bak_pre_g6_20261208_1157; app.js g6 entry + status text; start.py ADULT_FILES g6 (test route only); index.html v=51 -> 52; interim char_maya_nude_g6.glb = G5 GLB (e3c2fb27) until final; server restarted (my process), 403 without token.

### G6 #1/#2 left underarm pocket + outer-arm seam (12:01 CST)
- In-game pick (g5_pick.py on G5 GLB): pocket = fw 33-36 / sd -94..-104 / z 732-752, hits include BACK faces; seam line = fw -42..-7 / sd -74..-83 / z 692-724 (back faces at some picks).
- Audit (scripts/g6_audit.py): no boundary/non-manifold edges, no duplicate verts, no split/sharp normals of note; but REST-pose fold-overs: 29 edges with dihedral >115deg (max 178deg = flipped/folded triangles) at the pocket, 3-9 at the seam. So the pit/slits are folded triangles showing their back faces (DoubleSide), not normals.
- t1 (scripts/g6_unfold.py): BOX -60,60,-150,-60,670,780, THR 100deg, RING 2, IT 30, WIT 15: 88 fold edges -> 0 (564 verts relaxed, mean 5.8 mm, max 18 mm; 878 verts weight-smoothed). Gates 5/5 (idle 23.32 / aim 30.19). In-game (preview/ingame/chk_ul_t1.png): pocket gone = continuous surface; seam slits mostly gone, a bright sliver remains low at the arm/torso contact.
- 12:05 CST t2 (#2 seam): from t1, LeftForeArm/Hand weight moved to LeftArm on torso-side verts BOX -60,70,-125,-50,640,800 (634 verts) + unfold THR 70 in BOX -50,10,-135,-60,660,740 (6 -> 0 folds, mean 1.5 mm). Gates 5/5. In-game: slits gone; one bright orange wedge remains at the low arm/torso crease (front faces, lit by the warm back rim light - same tone as the forearm rim; present with shadows off). Pocket (#1) still closed.
- 12:06 CST t3 (#2): t2 + Taubin smoothing of the crease BOX -45,-5,-125,-70,675,725 MARG 15 IT 30 (mean 0.35 mm). Gates 5/5. In-game: wedge essentially unchanged vs t2 -> not adopted. Trial budget for #2 used.
- ADOPTED t2 -> g6_s1.blend (e7a07476). #1 pocket: hole + light rim gone (a normal shaded armpit hollow remains). #2: bright line + slits down the back of the upper arm gone; one small bright wedge at the low arm/torso crease remains (shadows on and off). Sheets: preview/ingame/chk_ul_t2.png, chk_ul_t3.png, chk_wedge_t2.png.

### G6 #3 right armpit dark patch at aim (12:07 CST)
- In-game pick grid over the patch (logs/pick_uarf.txt): all front faces, rest pos world x 0.085-0.106 / z 0.69-0.75 (right front armpit, torso side + inner arm); weights carry RightForeArm 0.07-0.19 (same bad M12 auto-weight as the left side fixed in G5 #4).
- 12:10 CST t1: RightForeArm/Hand -> RightArm on torso-side verts BOX -40,60,60,125,660,780 (317 verts, 59.8 total) + unfold THR 100 BOX -40,60,70,135,680,780 (15 -> 0 rest folds; 145 verts, mean 6.6 mm) + weight smoothing (311 verts). Gates 5/5 (aim 30.19). In-game (preview/ingame/chk_ra_t1_zoom.png, chk_ra_t1.png): the folded flaps in the patch are gone and it is smaller, but a dark bruise-like core remains with shadows off (deep collapsed hollow at aim). aim_chestR slightly smoother; idle chestR_idle no new wedge.
- Next (t2): pose-driven corrective shape key at aim (allowed by brief), driven in app.js like f4a_idle_corr.
- 12:20 CST t2: corrective shape key g6_aim_corr (scripts/g6_corr.py: Taubin-smoothed AIM-posed positions in BOX 0,60,70,125,680,765 MARG 25 IT 15, delta mapped back through per-vertex LBS matrices; verify err 0.000 mm; 819 verts), driven in app.js gateMayaIdleCorr (aim/fire clip weight, 0.15 s fade; morph probe: aim 0.97, idle 0, walk 0.03). Gates 5/5. In-game: nearly no visual change.
- Proof (g5_tight.py NOTEX=1, shadows off, preview/ingame/chk_ra_notex.png): WITHOUT the texture the patch is only a soft grey armpit shade -> the bruise-like core is in the TEXTURE (dark painted area exposed/stretched at aim), not geometry. Next: local texture lift in that UV region.
- 12:21 CST texture check (scripts/g6_tex_dump.py): the base-colour texture is uniform in that UV region (lum p5-p95 108-110) -> not a painted dark spot either; the darkness is lighting: hollow normals facing away from every in-game light at aim (albedo makes it near-black; on white it is a soft grey shade). Corrective t2 kept as candidate but adds nothing visible.
- t3 plan: from t1 (no corrective), replace custom normals in the armpit zone by normals smoothed in AIM-posed space (radius 30 mm) mapped back to rest through the LBS matrices.
- 12:24 CST t3 (scripts/g6_nsmooth.py on t1): custom normals in BOX 0,60,70,125,680,765 MARG 25 replaced by area-weighted aim-posed normals (radius 35 mm) mapped back to rest (4923 loops). Gates 5/5. In-game (preview/ingame/chk_ra_t3.png): the bruise-like patch is gone with shadows on and off; armpit reads as a soft, light hollow; idle chestR_idle unchanged. ADOPTED -> g6_s2.blend (e5811811). Corrective (t2) not used: app.js aim-corr driver removed again (app.js now differs from backup only by the g6 route lines).

### G6 #4 flank ticks + faceting (12:27 CST)
- t1: Taubin IT 8 + zone normals recomputed on both hip fill patches (BOX 0,95,±80..150,420,550). Gates 5/5 but rest_palm 6.12 -> 6.18: the left box caught the left hand resting on the hip -> rejected (hand must not move). In-game (chk_fl_t1.png): ticks gone, flanks smoother; belly centre still mottled.
- 12:28 CST t2: Taubin IT 4 + zone normals recomputed over belly + both flanks BOX 0,130,-150,150,420,640 MARG 20, EXCL Hand|Arm|_part_hand (3374 verts, mean 0.43 mm, max 3.3 mm). Gates 5/5 (rest_palm metric 5.80: hip surface moved <3.4 mm; hands excluded/unmoved). In-game (preview/ingame/chk_fl_t2.png): both ticks gone, flank fan patches smooth, belly mottling slightly reduced but still more textured-looking than M12. ADOPTED -> g6_s3.blend (b417c8bc).

### G6 #5 aim_chestR lumps + #7 q_left dimple (12:29 CST)
- In-game pick (logs/pick_chestR.txt): the arm in aim_chestR is her LEFT arm (screen-right). Lumps = left upper arm by the armpit (fw 16-18 / sd -125..-139 / z 695-728, LeftArm/LeftShoulder, custom-normal deviation p95 14 deg); "fold near the elbow" = the LEFT WRIST cuff (fw 36 / sd -138 / z 528, back faces, 8 rest fold edges, 28 sharp edges at the old hand-cap weld).
- 12:32 CST t1: wrist unfold (BOX 20,55,-155,-120,512,548) could NOT clear the 23 wrist-cuff fold edges (moved 60 verts 4.6 mm for nothing) + aim-space normal smoothing on the left front armpit/upper arm (BOX -10,50,-150,-80,680,770 MARG 25 RAD 30 STR 0.7). Gates 5/5. In-game (chk_la_t1.png): chestR upper-arm lumps softened, chestL fold gone, idle_ual/ual_side not worse (wedge looks smaller); wrist flare unchanged. -> t2 = same without the wrist edit.
- 12:35 CST t2 (normals only, no wrist edit): gates 5/5; in-game same as t1 (chk_la_t2.png): chestR left-upper-arm lumps softened, chestL armpit fold gone. Wrist-cuff flare (old hand-cap weld) not fixed. ADOPTED -> g6_s4.blend (aaf5c399).
- 12:39 CST Blender check (preview/chk_ch_ns.png, chk_ch_s3s4.png): aim_CHEST_q_left/front with shadows OFF: G5's pinched slit/dimple is softened in s4 (#7); the dark stripes in the shadowed Blender renders are Blender cast shadows of the crossing arm (gone with NOSHADOW). Flat aim panels re-rendered: z_m12_flat_aim_CHEST_*, z_s4_flat_aim_CHEST_* (were black last round = never rendered).

### G6 #6 right armpit idle drip folds (12:39 CST)
- t1: bone-weight smoothing only BOX 0,45,75,120,695,775 MARG 20 IT 30 (537 verts, no geometry change). Gates 5/5. Flat q_right + in-game idle (preview/chk_ri_t1.png): drips only marginally softer; aim uar_front not regressed.
- t2 plan: idle corrective shape key named f4a_idle_corr (app.js already drives that morph name on the idle clip with a 0.15 s fade -> no app.js change).
- 12:44 CST t2: idle corrective shape key f4a_idle_corr (scripts/g6_corr.py CLIP idle FR 39, BOX 0,45,75,125,690,780 MARG 20 IT 15 MAXD 10; 595 verts; verify err 0.000 mm) on top of t1. Morph probe in-game: idle 1.0, aim 0.001, walk 0.000 (existing app.js gate). Gates 5/5. Flat idle q_right (preview/chk_ri_t2.png): vertical drip folds clearly softer; in-game idle not worse. ADOPTED -> g6_final.blend.

### G6 final export (12:44 CST)
- g6_final.blend = s4 (s1 left underarm unfold+forearm strip, s2 right armpit unfold+strip+aim-space normals, s3 belly/flank relax+normals, s4 left upper-arm aim-space normals) + item 6 weights t1 + idle corrective t2.

### G6 resume after interruption (12:47 CST)
- Verified g6_candidate.glb (d4fc1f90, 9,005,920 B): glTF header length = file size, bin chunk ends at EOF, 844 accessors, 5 clips (aim/fire/idle/run/walk), 1 skin, morph target f4a_idle_corr present -> complete export of g6_final.blend (f964b08a); identical size to try_g6_ri_t2.glb. No re-export needed. private/adult/char_maya_nude_g6.glb already = d4fc1f90. Route files already backed up at 11:57 (*.bak_pre_g6_20261208_1157, taken BEFORE any g6 edit; a second backup now would only capture the modified files, so none added). app.js: idle gate f4a_idle_corr untouched (diff vs backup = g6 route lines only). Gates re-run below.
- 12:48 CST route checks: no token 403; token 200 md5 d4fc1f90; live char_maya_nude.glb 404 (no copy anywhere). index.html app.js?v=52. Starting playtest.
- 12:52 CST playtest (scripts/g6_playtest.py, m12+g6): 20/20 pass, 0 console / 0 page errors. Next: final in-game tight shots items 1-3.
- 12:55 CST in-game tight sheets items 1-3 built (preview/ingame/final/sheet_item{1,2,3}_*.png; m12 vs g6, shadows on + off). Now Blender sheets items 4-7.
- 12:57 CST Blender sheets built: preview/sbs/item4_flank_belly_m12_vs_g6.png, item5_7_aim_chest_m12_vs_g6.png (flat aim_CHEST_q_left + front re-rendered, no longer black), item6_r_armpit_idle_m12_vs_g6.png. Now in-game chestR/chestL/chestR_idle shots for items 5-7.
- 13:00 CST in-game sheets items 5-7 built (preview/ingame/final/sheet_item5/6/7_*.png). VM JPGs (12, 74-127 KB) in work/g6/preview/vm/. Protected: official M12 2b0304a3/7d163011, Bianca char_bianca_nude.glb a0cec4a2 (verified), no char_maya_nude.glb anywhere. G6 DONE: /workspace/project2/source/Creamy_Chronicles_private/adult/char_maya_nude_g6.glb md5 d4fc1f906589f9b98713c5fa5ef73e27 (= work/g6/g6_candidate.glb), gates 5/5.

## G6 LIVE install (18:02 CST) - approved by Gabriel 6:01 PM: "Yes, compress and install G6 as Maya's live nude model"
- Source: private/adult/char_maya_nude_g6.glb (verified d4fc1f90, 9,005,920 B = texture 4.22 MB + geometry/anim/skin 4.59 MB). Disk 85%, 19 GB free.
- 18:04 CST backups: Creamy_Chronicles_private/backup/{app.js,start.py,index.html}.bak_pre_g6live_20261208_1804 (route files to be wired). No other files touched yet.
- 18:08 CST compression: texture 2048 PNG 4.22 MB (alpha fully opaque) -> JPEG q92 4:4:4 182 KB (PSNR 46.9 dB, p99 diff 3) or WebP q92 13.6 KB (PSNR 46.3). gltf-transform dedup/prune/resample ~80 KB. KHR_mesh_quantization 16-bit vertex attrs (gltf-transform quantize) + orphan-BV repack (live/glb_lib.py). Candidates: live/g6_c2.glb (JPEG q92 + quantize) 4,431,932 B ad771def; live/g6_c3_webp.glb (WebP q92 + quantize, EXT_texture_webp) 4,263,232 B 932f8063. Both gates 5/5 identical to G6 (23.32/32.08/31.93/30.19/30.17). JPEG chosen unless in-game shows a difference (no extension beyond quantization, universally decoded).
- 18:09 CST install: wrote compressed G6 (JPEG q92 + 16-bit quantization, ad771def) as Creamy_Chronicles_private/adult/char_maya_nude.glb. Wired: app.js MAYA_NUDE_URL falls back to ./adult/char_maya_nude.glb when no ?maya=; Maya button visible whenever 18+ on; auto-load on boot/18+ confirm only for explicit ?maya= routes (so default flow stays Valerie). start.py ADULT_FILES adds /adult/char_maya_nude.glb (gated). index.html v=52 -> 53.
- 18:14 CST checks: /adult/char_maya_nude.glb no-token 403, token 200 md5 ad771def; ?maya=g6 token 200 d4fc1f90 (unchanged); public paths (/Creamy_Chronicles_private/.., /private/.., /../..) 404. index v=53. Playtest scripts/g6live_playtest.py (m12 + live default flow via Maya button, no ?maya=): 20/20, 0 console/page errors; live f4a_idle_corr idle 1.0, aim 0 (idle gate works). Geometry check live/cmp_geo.py: rest pos diff max 0.013 mm, f4a_idle_corr max 0.0215 mm, uv 8e-6, 65674 verts, 5 clips.
- 18:25 CST in-game shots (preview/live/): tight armpits G6 test route vs LIVE default flow (Maya button, no ?maya=), shadows on + off: sheet_live_armpits_g6_vs_live.png; full body M12 / G6 / LIVE: sheet_live_fullbody_m12_g6_live.png; live_idle_full.png, live_aim_full.png. Pixel diff G6 vs live tight shots: mean 0.6-0.75/255, 0.04-0.07% pixels differ >12 -> visually identical.
- Status text fixed for live: "Maya nude (18+, live G6) ready." (was "test null"). JPG copies (<300 KB) in preview/vm_live/. Protected: Bianca a0cec4a2, M12 2b0304a3/7d163011. Disk still 85%.
