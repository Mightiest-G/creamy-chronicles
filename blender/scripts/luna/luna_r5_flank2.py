# r5 flank v3 (Trial 1 of 2 after in-game review):
# 1) Delete damaged body flank caps (ZMIN=0.70 for nude to also remove lower-hip flap & waist ribbon) + DILATE rings,
#    remove any enclosed/tiny body islands so hole is clean, fill EVERY boundary loop, enforce per-face outward normals
#    (zero dark backface holes in Three.js FrontSide rendering!).
# 2) Bridge shoulder to torso: blend LeftShoulder/LeftArm/Spine2 (and Right) weights smoothly across upper shoulder
#    socket of the flank patch + gently seat the arm top cap rim inward toward the shoulder joint with Shoulder blend.
# 3) Underwear bra edge: KDTree + harmonic-smoothed bra/skin field from clean torso faces -> crisp smooth bra armhole.
# env: BLEND OUTBLEND STATE TAG [SIDES=Left,Right] [DILATE=2] [ZMIN=0.88] [FAIR_IT=60] [BND_IT=10] [SUBDIV=2] [ARM_BLEND=0.35]
import bpy, bmesh, os, json, time, math
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

BLEND = os.environ['BLEND']
OUT = os.environ['OUTBLEND']
STATE = os.environ.get('STATE', 'x')
TAG = os.environ.get('TAG', STATE)
SIDES = [s.strip() for s in os.environ.get('SIDES', 'Left,Right').split(',') if s.strip()]
DILATE = int(os.environ.get('DILATE', '2'))
ZMIN = float(os.environ.get('ZMIN', '0.88'))
FAIR_IT = int(os.environ.get('FAIR_IT', '60'))
BND_IT = int(os.environ.get('BND_IT', '10'))
SUBDIV = int(os.environ.get('SUBDIV', '2'))
ARM_BLEND = float(os.environ.get('ARM_BLEND', '0.35'))
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/')

P = 'mixamorig:'
ROOT = '/workspace/project2/cast300k'
t0 = time.time()
def log(m): print('[%5.1fs] %s' % (time.time() - t0, m), flush=True)

bpy.ops.wm.open_mainfile(filepath=BLEND)
me = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('char_')][0]
arm = bpy.data.objects['Armature']
bpy.context.view_layer.objects.active = me
me.select_set(True)

if me.data.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()

img = None
if me.data.materials and me.data.materials[0].node_tree:
    for nd in me.data.materials[0].node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image and 'base' in nd.image.name.lower():
            img = nd.image; break
    if img is None:
        for nd in me.data.materials[0].node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image:
                img = nd.image; break

iw, ih = img.size if img else (0, 0)
pix = np.array(img.pixels[:], dtype=np.float32).reshape(ih, iw, 4) if img else None

def sample_rgb(u, v):
    if pix is None: return np.array([0.7, 0.55, 0.45])
    x = int(np.clip(u % 1.0, 0, 0.9999) * iw)
    y = int(np.clip(v % 1.0, 0, 0.9999) * ih)
    return pix[y, x, :3]

def is_bra_rgb(rgb):
    r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = max(r, g, b) - min(r, g, b)
    return (lum > 0.60 and sat < 0.15)

bm = bmesh.new()
bm.from_mesh(me.data)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
capl = bm.faces.layers.int.get('capf')
uvl = bm.loops.layers.uv.active
dl = bm.verts.layers.deform.active

# Connected components
seen = set(); comps = []
for f in bm.faces:
    if f.index in seen: continue
    s = [f]; seen.add(f.index); c = [f]
    while s:
        x = s.pop()
        for e in x.edges:
            for g in e.link_faces:
                if g.index not in seen:
                    seen.add(g.index); s.append(g); c.append(g)
    comps.append(c)
comps.sort(key=len, reverse=True)
body_faces = set(comps[0])
other_faces = {f for c in comps[1:] for f in c}

# Build clean chest bra UV & clean belly skin UV for underwear/nude
clean_bra_uvs = []; clean_skin_uvs = []
clean_torso_pts = []; clean_torso_isbra = []
for f in body_faces:
    if capl and f[capl] == 1: continue
    c = f.calc_center_median()
    if 0.95 < c.z < 1.38:
        uv = f.loops[0][uvl].uv
        rgb = sample_rgb(uv.x, uv.y)
        ib = (STATE == 'underwear' and is_bra_rgb(rgb))
        clean_torso_pts.append(c.copy())
        clean_torso_isbra.append(1.0 if ib else 0.0)
        if ib and abs(c.x) < 0.12 and c.y < -0.02 and 1.12 < c.z < 1.28:
            clean_bra_uvs.append((uv.x, uv.y, rgb))
        elif (not ib) and abs(c.x) < 0.10 and c.y < -0.02 and 1.00 < c.z < 1.10:
            clean_skin_uvs.append((uv.x, uv.y, rgb))

def pick_med_uv(lst, fallback):
    if not lst: return fallback
    rgbs = np.array([x[2] for x in lst])
    bi = int(np.argmin(np.linalg.norm(rgbs - np.median(rgbs, axis=0), axis=1)))
    return Vector((lst[bi][0], lst[bi][1]))

global_bra_uv = pick_med_uv(clean_bra_uvs, Vector((0.5, 0.5)))
global_skin_uv = pick_med_uv(clean_skin_uvs, Vector((0.5, 0.5)))

kd_torso = KDTree(len(clean_torso_pts))
for i, p in enumerate(clean_torso_pts): kd_torso.insert(p, i)
kd_torso.balance()

gname = {g.index: g.name.replace(P, '') for g in me.vertex_groups}
gidx = {g.name.replace(P, ''): g.index for g in me.vertex_groups}
ARM_BONES = {'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand'}

REP = {'state': STATE, 'tag': TAG, 'sides': {}}

for side in SIDES:
    sx = 1.0 if side == 'Left' else -1.0
    sh = arm.data.bones[P + side + 'Arm'].head_local.copy()
    seed = [f for f in body_faces if f.is_valid and (capl and f[capl] == 1)
            and f.calc_center_median().x * sx > 0.03
            and f.calc_center_median().z > ZMIN]
    if not seed:
        log('%s: no body flank caps found' % side)
        continue

    kill = set(seed)
    for _ in range(DILATE):
        add = set()
        for f in kill:
            for v in f.verts:
                for g in v.link_faces:
                    if g in body_faces and g not in kill:
                        add.add(g)
        kill |= add

    # Absorb any 1-face ears or tiny remaining islands (< 40 faces) inside the kill zone
    for _ in range(8):
        add = set()
        for f in body_faces:
            if f in kill or not f.is_valid: continue
            k_edges = sum(1 for e in f.edges if any(g in kill for g in e.link_faces))
            if k_edges >= 2: add.add(f)
        if not add: break
        kill |= add

    # Also absorb any disconnected small body islands created by removing kill (keep only main body component!)
    rem_body = body_faces - kill
    seen_b = set(); bcomps = []
    for f in rem_body:
        if f in seen_b: continue
        st = [f]; seen_b.add(f); cc = [f]
        while st:
            x = st.pop()
            for e in x.edges:
                for g in e.link_faces:
                    if g in rem_body and g not in seen_b:
                        seen_b.add(g); st.append(g); cc.append(g)
        bcomps.append(cc)
    bcomps.sort(key=len, reverse=True)
    for small in bcomps[1:]:
        if len(small) < 200:
            kill |= set(small)

    # Sample local clean skin UV from outer border
    border_skin = []
    for f in kill:
        for v in f.verts:
            for l in v.link_loops:
                if l.face not in kill and l.face in body_faces:
                    uv = l[uvl].uv
                    rgb = sample_rgb(uv.x, uv.y)
                    if not (STATE == 'underwear' and is_bra_rgb(rgb)):
                        border_skin.append((uv.x, uv.y, rgb))
    skin_uv = pick_med_uv(border_skin, global_skin_uv)
    bra_uv = global_bra_uv

    n_kill = len(kill)
    bmesh.ops.delete(bm, geom=list(kill), context='FACES')
    loose_v = [v for v in bm.verts if v.is_valid and not v.link_faces]
    if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    body_faces = {f for f in body_faces if f.is_valid}
    other_faces = {f for f in other_faces if f.is_valid}

    # Find ALL boundary edges belonging to body_faces on this side above ZMIN-0.08
    hole_edges = [e for e in bm.edges if e.is_valid and e.is_boundary
                  and any(f in body_faces for f in e.link_faces)
                  and ((e.verts[0].co + e.verts[1].co) * 0.5).x * sx > 0.01
                  and ((e.verts[0].co + e.verts[1].co) * 0.5).z > ZMIN - 0.08]
    hole_verts = {v for e in hole_edges for v in e.verts}

    # Fair boundary loops smoothly
    bnd_adj = {v: [e.other_vert(v) for e in v.link_edges if e in hole_edges] for v in hole_verts}
    for _ in range(BND_IT):
        np_ = {}
        for v in hole_verts:
            nb = bnd_adj.get(v, [])
            if len(nb) == 2:
                np_[v] = v.co.lerp((nb[0].co + nb[1].co) * 0.5, 0.4)
        for v, p in np_.items(): v.co = p

    # Connected boundary edge loops
    rem = set(hole_edges); loops = []
    while rem:
        e0 = next(iter(rem)); st = [e0]; rem.remove(e0); comp = [e0]
        while st:
            e = st.pop()
            for v in e.verts:
                for ne in v.link_edges:
                    if ne in rem: rem.remove(ne); st.append(ne); comp.append(ne)
        loops.append(comp)

    filled_any = False
    for lp in loops:
        if len(lp) < 3: continue
        res = bmesh.ops.triangle_fill(bm, edges=lp, use_beauty=True, use_dissolve=False)
        nf = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
        if not nf:
            res2 = bmesh.ops.contextual_create(bm, geom=lp)
            nf = [g for g in res2.get('faces', res2.get('geom', [])) if isinstance(g, bmesh.types.BMFace)]
            if nf: bmesh.ops.triangulate(bm, faces=nf)
        if nf: filled_any = True

    if not filled_any:
        log('%s: failed to fill loops' % side)
        continue

    def get_patch():
        bm.faces.ensure_lookup_table()
        return {f for f in bm.faces if f.is_valid and f not in body_faces and f not in other_faces}

    for _ in range(SUBDIV):
        patch_faces = get_patch()
        inner_edges = [e for e in {e for f in patch_faces for e in f.edges}
                       if e.is_valid and not e.is_boundary and all(f in patch_faces for f in e.link_faces)
                       and e.calc_length() > 0.008]
        if not inner_edges: break
        bmesh.ops.subdivide_edges(bm, edges=inner_edges, cuts=1, use_grid_fill=True)
        patch_faces = get_patch()
        bmesh.ops.triangulate(bm, faces=list(patch_faces))
        patch_faces = get_patch()
        ie = [e for e in {e for f in patch_faces for e in f.edges} if e.is_valid and not e.is_boundary and all(g in patch_faces for g in e.link_faces)]
        if ie: bmesh.ops.beautify_fill(bm, faces=list(patch_faces), edges=ie)

    patch_faces = get_patch()
    # Ensure EVERY patch face points strictly outward from torso centerline (0, 0, z)!
    bmesh.ops.recalc_face_normals(bm, faces=list(patch_faces))
    bm.normal_update()
    flipped = 0
    for f in patch_faces:
        c = f.calc_center_median()
        out_v = Vector((c.x, c.y, 0.0))
        if out_v.length > 1e-5 and f.normal.dot(out_v) < 0:
            f.normal_flip(); flipped += 1
    bm.normal_update()

    patch_verts = {v for f in patch_faces for v in f.verts}
    bnd_verts = {v for v in patch_verts if any(f not in patch_faces for f in v.link_faces)}
    inner_verts = [v for v in patch_verts if v not in bnd_verts]

    bnd_nrm = {}
    for v in bnd_verts:
        ns = [f.normal for f in v.link_faces if f not in patch_faces]
        bnd_nrm[v] = sum(ns, Vector()).normalized() if ns else Vector((sx, 0, 0))

    vnrm = {v: bnd_nrm[v].copy() for v in bnd_verts}
    for v in inner_verts: vnrm[v] = Vector((sx, 0, 0))
    for _ in range(40):
        nn = {}
        for v in inner_verts:
            nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in patch_verts]
            if nb:
                s = sum((vnrm[u] for u in nb), Vector())
                nn[v] = s.normalized() if s.length > 1e-9 else vnrm[v]
        vnrm.update(nn)

    for it in range(FAIR_IT):
        newp = {}
        for v in inner_verts:
            nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in patch_verts]
            if not nb: continue
            lap = sum((u.co for u in nb), Vector()) / len(nb)
            tp = Vector()
            for u in nb:
                nu = vnrm[u]
                tp += v.co - nu * ((v.co - u.co).dot(nu))
            tp /= len(nb)
            a = 0.25 if it > FAIR_IT // 3 else 0.0
            newp[v] = v.co.lerp(lap.lerp(tp, a), 0.7)
        for v, p in newp.items(): v.co = p

    # Re-enforce per-face outward normals AFTER fairing!
    bm.normal_update()
    flipped2 = 0
    for f in patch_faces:
        c = f.calc_center_median()
        out_v = Vector((c.x, c.y, 0.0))
        if out_v.length > 1e-5 and f.normal.dot(out_v) < 0:
            f.normal_flip(); flipped2 += 1
        f.smooth = True
        if capl: f[capl] = 1
    bm.normal_update()

    # Weights: harmonic torso base + smooth Shoulder/Arm blend near shoulder socket (deltoid bridge!)
    W = {}
    for v in bnd_verts:
        d = {k: float(w) for k, w in v[dl].items() if gname.get(k, '') not in ARM_BONES and w > 1e-4}
        s = sum(d.values())
        if s < 1e-4:
            sp2 = gidx.get('Spine2', 0); d = {sp2: 1.0}
        else:
            d = {k: w / s for k, w in d.items()}
        W[v] = d
    for v in inner_verts: W[v] = {}
    for _ in range(120):
        for v in inner_verts:
            nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in patch_verts]
            acc = {}
            for u in nb:
                for k, w in W[u].items(): acc[k] = acc.get(k, 0.0) + w
            n = len(nb) or 1
            W[v] = {k: w / n for k, w in acc.items()}

    # Add smooth Shoulder + Arm blend on the upper shoulder socket (dist < 0.11 from sh, z > sh.z - 0.12)
    gi_sh = gidx.get(side + 'Shoulder')
    gi_arm = gidx.get(side + 'Arm')
    blended_v = 0
    for v in list(inner_verts) + list(bnd_verts):
        d = dict(W[v])
        dist = (v.co - sh).length
        if ARM_BLEND > 0 and dist < 0.12 and v.co.z > sh.z - 0.12 and gi_sh is not None and gi_arm is not None:
            # Smoothfalloff 0 at dist=0.12 -> ARM_BLEND at dist<=0.04, attenuated on boundary verts
            t = max(0.0, min(1.0, (0.12 - dist) / 0.08))
            t = t * t * (3 - 2 * t) # smoothstep
            if v in bnd_verts: t *= 0.35
            wa = ARM_BLEND * t * 0.55
            ws = ARM_BLEND * t * 0.45
            keep = 1.0 - (wa + ws)
            d = {k: w * keep for k, w in d.items()}
            d[gi_arm] = d.get(gi_arm, 0.0) + wa
            d[gi_sh] = d.get(gi_sh, 0.0) + ws
            blended_v += 1
        top = sorted(d.items(), key=lambda kv: -kv[1])[:4]
        s = sum(w for _, w in top) or 1.0
        for k in list(v[dl].keys()): del v[dl][k]
        for k, w in top:
            if w / s > 1e-3: v[dl][k] = w / s

    # Clean UVs: for underwear, KDTree lookup of nearest clean torso face bra-ness + 30 it harmonic smooth!
    bra_val = {}
    if STATE == 'underwear':
        for v in patch_verts:
            # Average k=5 nearest clean torso faces
            res_k = kd_torso.find_n(v.co, 7)
            bra_val[v] = sum(clean_torso_isbra[idx] for _, idx, _ in res_k) / max(1, len(res_k))
        for _ in range(30):
            nbv = {}
            for v in inner_verts:
                nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in patch_verts]
                if nb: nbv[v] = sum(bra_val[u] for u in nb) / len(nb)
            bra_val.update(nbv)
    n_bra_f = 0
    for f in patch_faces:
        use_bra = (STATE == 'underwear' and (sum(bra_val.get(v, 0.0) for v in f.verts) / len(f.verts)) > 0.5)
        uv_t = bra_uv if use_bra else skin_uv
        if use_bra: n_bra_f += 1
        for l in f.loops: l[uvl].uv = uv_t

    body_faces |= patch_faces
    # Check remaining boundary edges in this patch
    rem_bnd = sum(1 for f in patch_faces for e in f.edges if e.is_boundary)
    REP['sides'][side] = dict(
        seed=len(seed), deleted=n_kill, loops=len(loops), patch_faces=len(patch_faces),
        flipped_fix=flipped + flipped2, rem_bnd=rem_bnd, blended_v=blended_v,
        bra_faces=n_bra_f, skin_uv=[round(skin_uv.x, 4), round(skin_uv.y, 4)],
        bra_uv=[round(bra_uv.x, 4), round(bra_uv.y, 4)]
    )
    log('%s: %s' % (side, REP['sides'][side]))

# Arm islands: smooth cap rims, seat upper shoulder rim slightly inward toward sh + small Shoulder weight blend!
arm_rep = {}
for ci, c in enumerate(comps[1:]):
    cf = [f for f in c if f.is_valid]
    if len(cf) < 200: continue
    cx = float(np.mean([f.calc_center_median().x for f in cf]))
    side = 'Left' if cx > 0 else 'Right'
    sh = arm.data.bones[P + side + 'Arm'].head_local.copy()
    gi_sh = gidx.get(side + 'Shoulder')
    bmesh.ops.recalc_face_normals(bm, faces=cf)
    acaps = [f for f in cf if capl and f[capl] == 1]
    acset = set(acaps)
    av = {v for f in acaps for v in f.verts}
    abnd = {v for v in av if any(f not in acset for f in v.link_faces)}
    ainn = [v for v in av if v not in abnd]
    for _ in range(5):
        np_ = {}
        for v in abnd:
            nb = [e.other_vert(v).co for e in v.link_edges if e.other_vert(v) in abnd]
            if len(nb) >= 2: np_[v] = v.co.lerp(sum(nb, Vector()) / len(nb), 0.35)
        for v, p in np_.items(): v.co = p
    for _ in range(30):
        np_ = {}
        for v in ainn:
            nb = [e.other_vert(v).co for e in v.link_edges if e.other_vert(v) in av]
            if nb: np_[v] = v.co.lerp(sum(nb, Vector()) / len(nb), 0.5)
        for v, p in np_.items(): v.co = p
    # Gently seat top-of-arm verts (within 9 cm of shoulder joint) 1.2 cm inward toward sh + 25% Shoulder weight
    all_av = {v for f in cf for v in f.verts}
    seated = 0
    for v in all_av:
        dist = (v.co - sh).length
        if dist < 0.09 and v.co.z > sh.z - 0.09:
            t = max(0.0, min(1.0, (0.09 - dist) / 0.06))
            t = t * t * (3 - 2 * t)
            v.co = v.co.lerp(sh, 0.18 * t)
            if gi_sh is not None:
                d = {k: float(w) for k, w in v[dl].items() if w > 1e-4}
                ws = 0.25 * t
                d = {k: w * (1.0 - ws) for k, w in d.items()}
                d[gi_sh] = d.get(gi_sh, 0.0) + ws
                top = sorted(d.items(), key=lambda kv: -kv[1])[:4]
                s = sum(w for _, w in top) or 1.0
                for k in list(v[dl].keys()): del v[dl][k]
                for k, w in top:
                    if w / s > 1e-3: v[dl][k] = w / s
            seated += 1
    # Clean skin UV on arm caps
    auvs = []
    for v in abnd:
        for l in v.link_loops:
            if l.face not in acset:
                uv = l[uvl].uv; rgb = sample_rgb(uv.x, uv.y)
                if not (STATE == 'underwear' and is_bra_rgb(rgb)): auvs.append((uv.x, uv.y, rgb))
    auv = pick_med_uv(auvs, global_skin_uv)
    for f in acaps:
        f.smooth = True
        for l in f.loops: l[uvl].uv = auv
    arm_rep[side] = dict(caps=len(acaps), seated=seated)
REP['arm_caps'] = arm_rep

bm.to_mesh(me.data)
bm.free()
me.data.update()
for p in me.data.polygons: p.use_smooth = True

arm.animation_data.action = None
for c in ['idle', 'walk', 'run', 'aim', 'fire']:
    if c in bpy.data.actions: bpy.data.actions[c].use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(REP, open(ROOT + '/logs/r5flank2_%s.json' % TAG, 'w'), indent=1)
print('R5FLANK2', json.dumps(REP), flush=True)
