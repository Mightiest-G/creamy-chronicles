import os, math, bpy, bmesh, numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree

IN_BLEND  = os.environ["IN_BLEND"]
OUT_BLEND = os.environ["OUT_BLEND"]
IS_UW     = os.environ.get("IS_UW", "0") == "1"
ZMIN      = float(os.environ.get("ZMIN", "0.88"))
ZMAX      = float(os.environ.get("ZMAX", "1.34"))
DILATE    = int(os.environ.get("DILATE", "2"))
ARM_BLEND = float(os.environ.get("ARM_BLEND", "0.45"))

bpy.ops.wm.open_mainfile(filepath=IN_BLEND)
ob = [o for o in bpy.data.objects if o.type == "MESH" and "rifle" not in o.name.lower()][0]
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
me = ob.data
vg_names = [g.name for g in ob.vertex_groups]

img = None
for m in me.materials:
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                img = n.image; break
W, H = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)

def uv_rgb(u, v):
    ix = int(np.clip(u, 0.0, 0.9999) * W)
    iy = int(np.clip(v, 0.0, 0.9999) * H)
    return px[iy, ix, :3]

def is_white_bra(rgb):
    return (rgb[0] > 0.72 and rgb[1] > 0.72 and rgb[2] > 0.70 and (rgb.max() - rgb.min()) < 0.14)

def is_clean_skin(rgb):
    return (rgb[0] > 0.55 and rgb[1] > 0.35 and rgb[2] > 0.22 and (rgb[0] - rgb[2]) > 0.12 and rgb.mean() > 0.42)

def get_comps(bm):
    vis = set(); comps = []
    for v in bm.verts:
        if v.index in vis: continue
        q = [v]; vis.add(v.index); cur = []
        while q:
            u = q.pop(); cur.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in vis: vis.add(w.index); q.append(w)
        comps.append(cur)
    comps.sort(key=len, reverse=True)
    return comps

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
cap_lay = bm.faces.layers.int.get("capf")
uv_lay  = bm.loops.layers.uv.active
def_lay = bm.verts.layers.deform.active

comps = get_comps(bm)
body_vset = set(v.index for v in comps[0])
arm_comps = comps[1:3]
print(f"FL4 START: comps={[len(c) for c in comps[:6]]} IS_UW={IS_UW}")

# Collect clean skin & clean bra UV samples from torso (comp 0, capf==0, front/back)
skin_pts, skin_uvs = [], []
bra_pts, bra_uvs = [], []
for f in bm.faces:
    if cap_lay and f[cap_lay] == 1: continue
    if f.verts[0].index not in body_vset: continue
    c = f.calc_center_median()
    if not (0.75 < c.z < 1.38): continue
    uvs = [l[uv_lay].uv for l in f.loops]
    u = sum(x.x for x in uvs)/len(uvs); v = sum(x.y for x in uvs)/len(uvs)
    rgb = uv_rgb(u, v)
    if IS_UW and is_white_bra(rgb):
        bra_pts.append((c.x, c.y, c.z)); bra_uvs.append((u, v))
    elif is_clean_skin(rgb) and abs(c.x) < 0.13:
        skin_pts.append((c.x, c.y, c.z)); skin_uvs.append((u, v))

skin_tree = cKDTree(np.array(skin_pts))
bra_tree  = cKDTree(np.array(bra_pts)) if bra_pts else None
print(f"FL4 UV refs: skin={len(skin_pts)} bra={len(bra_pts)}")

# Helper to find clean bra Z band on back/side of torso for underwear
if IS_UW and bra_pts:
    bp = np.array(bra_pts)
    # Find bra band Z range on sides/back (|x| > 0.04, y > 0.02)
    back_bra = bp[(np.abs(bp[:,0]) > 0.04) & (bp[:,1] > 0.02) & (bp[:,2] > 1.05)]
    bra_z_lo = float(np.percentile(back_bra[:,2], 5)) if len(back_bra) else 1.11
    bra_z_hi = float(np.percentile(back_bra[:,2], 95)) if len(back_bra) else 1.24
    print(f"FL4 back bra Z band: [{bra_z_lo:.3f}, {bra_z_hi:.3f}]")

for side_name, sgn, sh_bone, arm_bone in [
    ("Left",  +1.0, "mixamorig:LeftShoulder",  "mixamorig:LeftArm"),
    ("Right", -1.0, "mixamorig:RightShoulder", "mixamorig:RightArm"),
]:
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    comps = get_comps(bm)
    body_vset = set(v.index for v in comps[0])
    sh_head = arm.data.bones[arm_bone].head_local.copy()
    sh_idx  = vg_names.index(sh_bone)
    arm_idx = vg_names.index(arm_bone)
    sp2_idx = vg_names.index("mixamorig:Spine2")
    sp1_idx = vg_names.index("mixamorig:Spine1")

    # 1) Seed faces to delete on comp 0 (body) for this side:
    seed = set()
    for f in bm.faces:
        if f.verts[0].index not in body_vset: continue
        c = f.calc_center_median()
        if sgn * c.x < 0.04: continue
        if not (ZMIN < c.z < ZMAX): continue
        if cap_lay and f[cap_lay] == 1:
            seed.add(f)
        # UNDERWEAR: also scoop out the folded-in dark pocket / crease & non-manifold faces on back of shoulder!
        if IS_UW and sgn * c.x > 0.085 and 1.08 < c.z < 1.32:
            out = Vector((c.x, c.y, 0.0))
            if out.length > 0.01 and f.normal.dot(out.normalized()) < 0.05:
                seed.add(f)
            elif any(not e.is_manifold for e in f.edges):
                seed.add(f)
        # NUDE: scoop out the dangling right-waist sliver (comp0 verts sticking out past |x|>0.125 at waist z=0.88..1.12)!
        if (not IS_UW) and sgn < 0 and c.x < -0.125 and 0.88 < c.z < 1.12:
            seed.add(f)

    # Dilate seed
    del_faces = set(seed)
    for _ in range(DILATE):
        nxt = set(del_faces)
        for f in list(del_faces):
            for v in f.verts:
                for nf in v.link_faces:
                    if nf.verts[0].index in body_vset:
                        nc = nf.calc_center_median()
                        if sgn * nc.x > 0.055 and (ZMIN - 0.03) < nc.z < (ZMAX + 0.02):
                            nxt.add(nf)
        del_faces = nxt

    if not del_faces:
        print(f"FL4 {side_name}: no seed faces"); continue

    # Snapshot border weights BEFORE delete
    bmesh.ops.delete(bm, geom=list(del_faces), context="FACES")

    # Delete any tiny disconnected body shards (< 400 verts) created by the cut
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    comps = get_comps(bm)
    if len(comps) > 3:
        tiny = [v for c in comps[3:] if len(c) < 400 for v in c]
        if tiny:
            bmesh.ops.delete(bm, geom=tiny, context="VERTS")
            bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()

    comps = get_comps(bm)
    body_vset = set(v.index for v in comps[0])

    # Collect open boundary edges on comp 0 for this side
    bnd_edges = [e for e in bm.edges if len(e.link_faces) == 1
                 and e.verts[0].index in body_vset
                 and sgn * ((e.verts[0].co.x + e.verts[1].co.x)*0.5) > 0.04
                 and (ZMIN - 0.05) < ((e.verts[0].co.z + e.verts[1].co.z)*0.5) < (ZMAX + 0.05)]
    bnd_verts = set(v for e in bnd_edges for v in e.verts)

    # Fill all open boundary loops cleanly
    ret = bmesh.ops.holes_fill(bm, edges=bnd_edges, sides=0)
    new_faces = list(ret.get("faces", []))
    # If any boundary edges remain, try edgeloop_fill / contextual_create
    rem = [e for e in bm.edges if len(e.link_faces) == 1
           and e.verts[0].index in body_vset
           and sgn * ((e.verts[0].co.x + e.verts[1].co.x)*0.5) > 0.04
           and (ZMIN - 0.05) < ((e.verts[0].co.z + e.verts[1].co.z)*0.5) < (ZMAX + 0.05)]
    if rem:
        ret2 = bmesh.ops.contextual_create(bm, geom=rem)
        new_faces.extend(ret2.get("faces", []))

    # Triangulate & poke/subdivide large patch faces so smoothing & skinning are smooth
    if new_faces:
        ret_t = bmesh.ops.triangulate(bm, faces=new_faces)
        patch_faces = set(ret_t.get("faces", []))
        # Subdivide interior edges of patch twice for dense smooth topology
        for _ in range(2):
            pe = [e for e in set(e for f in patch_faces for e in f.edges) if all(nf in patch_faces for nf in e.link_faces) and e.calc_length() > 0.012]
            if not pe: break
            rs = bmesh.ops.subdivide_edges(bm, edges=pe, cuts=1, use_grid_fill=False)
            for g in rs.get("geom", []):
                if isinstance(g, bmesh.types.BMFace):
                    patch_faces.add(g)
        ret_t2 = bmesh.ops.triangulate(bm, faces=list(patch_faces))
        patch_faces = set(f for f in ret_t2.get("faces", []) if f.is_valid)
    else:
        patch_faces = set()

    patch_verts = set(v for f in patch_faces for v in f.verts)
    interior_verts = patch_verts - bnd_verts

    # Smooth interior patch verts + gently inflate outward so NO concave dark pocket can form!
    for it in range(18):
        nxt_pos = {}
        for v in interior_verts:
            nbrs = [e.other_vert(v).co for e in v.link_edges]
            if not nbrs: continue
            avg = sum(nbrs, Vector((0,0,0))) / len(nbrs)
            nxt_pos[v] = v.co.lerp(avg, 0.55)
        for v, p in nxt_pos.items():
            v.co = p
    # Gentle outward convexity push on interior patch verts in shoulder zone
    for v in interior_verts:
        if 1.05 < v.co.z < 1.32:
            out = Vector((v.co.x, v.co.y, 0.0))
            if out.length > 0.02:
                v.co += out.normalized() * 0.0025

    # Ensure EVERY patch face normal points OUTWARD from torso centerline (0, 0, z)!
    flipped = 0
    for f in patch_faces:
        if not f.is_valid: continue
        f.normal_update()
        c = f.calc_center_median()
        out = Vector((c.x, c.y, 0.0))
        if out.length > 0.01 and f.normal.dot(out.normalized()) < 0.0:
            f.normal_flip()
            flipped += 1

    # Also check ALL comp0 faces in the shoulder flank zone for any remaining inward normal!
    extra_flip = 0
    for f in bm.faces:
        if not f.is_valid or f.verts[0].index not in body_vset: continue
        c = f.calc_center_median()
        if sgn * c.x > 0.09 and 1.08 < c.z < 1.32:
            f.normal_update()
            out = Vector((c.x, c.y, 0.0))
            if out.length > 0.01 and f.normal.dot(out.normalized()) < -0.15:
                f.normal_flip()
                extra_flip += 1

    # Assign clean UVs to patch faces:
    # For underwear: crisp sports-bra band (white bra UV inside clean Z band, clean skin UV outside!)
    # For nude: clean skin UV everywhere!
    bra_f_cnt = 0
    for f in patch_faces:
        if not f.is_valid: continue
        if cap_lay: f[cap_lay] = 0
        c = f.calc_center_median()
        use_bra = False
        if IS_UW and bra_tree is not None:
            # Clean smooth sports-bra side band: z between bra_z_lo and bra_z_hi (slightly tapering up toward armpit)
            z_lo = bra_z_lo - 0.005
            z_hi = bra_z_hi - 0.015 * max(0.0, min(1.0, (0.04 - c.y) / 0.08))
            if z_lo <= c.z <= z_hi:
                use_bra = True
        if use_bra:
            bra_f_cnt += 1
            for l in f.loops:
                _, idx = bra_tree.query((l.vert.co.x, l.vert.co.y, l.vert.co.z))
                l[uv_lay].uv = bra_uvs[idx]
        else:
            for l in f.loops:
                _, idx = skin_tree.query((l.vert.co.x, l.vert.co.y, l.vert.co.z))
                l[uv_lay].uv = skin_uvs[idx]

    # Assign smooth blended weights on interior patch verts + shoulder socket bridge!
    # Harmonic blend from boundary verts, then blend Shoulder/Arm near the shoulder joint!
    for v in interior_verts:
        d = v[def_lay]
        d.clear()
        d[sp2_idx if v.co.z > 1.06 else sp1_idx] = 1.0
    for _ in range(15):
        nxt_w = {}
        for v in interior_verts:
            acc = {}
            n = 0
            for e in v.link_edges:
                u = e.other_vert(v)
                for k, w in u[def_lay].items():
                    acc[k] = acc.get(k, 0.0) + w
                n += 1
            if n > 0 and acc:
                s = sum(acc.values())
                nxt_w[v] = {k: val/s for k, val in acc.items() if val/s > 0.005}
        for v, wd in nxt_w.items():
            d = v[def_lay]; d.clear()
            for k, val in wd.items(): d[k] = val

    # Shoulder-to-torso deltoid bridge: blend Shoulder + Arm into upper shoulder socket of patch
    blended_v = 0
    for v in patch_verts:
        dist = (v.co - sh_head).length
        if dist < 0.095 and v.co.z > 1.16:
            t = max(0.0, min(1.0, 1.0 - dist / 0.095))
            t = t * t * (3.0 - 2.0 * t)  # smoothstep
            w_add = ARM_BLEND * t
            d = v[def_lay]
            # Scale existing torso weights down
            for k in list(d.keys()):
                d[k] *= (1.0 - w_add)
            d[sh_idx]  = d.get(sh_idx, 0.0)  + w_add * 0.65
            d[arm_idx] = d.get(arm_idx, 0.0) + w_add * 0.35
            s = sum(d.values())
            if s > 0:
                for k in list(d.keys()): d[k] /= s
            blended_v += 1

    # Also seat the arm top rim slightly inward toward the shoulder joint (10mm) with 25% Shoulder weight
    arm_seated = 0
    comps = get_comps(bm)
    arm_comps = comps[1:3]
    for ac in arm_comps:
        ax = np.mean([v.co.x for v in ac])
        if sgn * ax < 0: continue
        for v in ac:
            dist = (v.co - sh_head).length
            if dist < 0.065 and v.co.z > 1.21:
                t = (1.0 - dist / 0.065)
                v.co = v.co.lerp(sh_head, 0.14 * t)
                d = v[def_lay]
                for k in list(d.keys()): d[k] *= (1.0 - 0.28 * t)
                d[sh_idx] = d.get(sh_idx, 0.0) + 0.28 * t
                s = sum(d.values())
                if s > 0:
                    for k in list(d.keys()): d[k] /= s
                arm_seated += 1

    rem_after = [e for e in bm.edges if len(e.link_faces) == 1
                 and e.verts[0].index in body_vset
                 and sgn * ((e.verts[0].co.x + e.verts[1].co.x)*0.5) > 0.04
                 and (ZMIN - 0.05) < ((e.verts[0].co.z + e.verts[1].co.z)*0.5) < (ZMAX + 0.05)]
    print(f"FL4 {side_name}: seed={len(seed)} del={len(del_faces)} patch_f={len(patch_faces)} flip={flipped}+{extra_flip} bra_f={bra_f_cnt} blend_v={blended_v} arm_seat={arm_seated} rem_bnd={len(rem_after)}")

# Clear any custom split normals & set smooth shading
bm.normal_update()
bm.to_mesh(me)
bm.free()
me.update()
for p in me.polygons: p.use_smooth = True
bpy.context.view_layer.objects.active = ob
bpy.ops.mesh.customdata_custom_splitnormals_clear()

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED", OUT_BLEND)
