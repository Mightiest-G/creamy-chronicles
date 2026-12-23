# r5 Candidate (a) v2: Delete damaged flank cap strip + DILATE rings back to clean torso skin,
# trace & fair each boundary loop, fill each loop (triangle_fill with contextual_create+triangulate fallback),
# subdivide evenly, tangent-plane / Laplacian fair, weld border, assign torso-only weights,
# recalculate smooth outward normals (clear custom normals), and assign clean skin/bra UVs.
# Also smooth arm-side cap rims + interiors.
# env: BLEND OUTBLEND STATE TAG [SIDES=Left,Right] [DILATE=2] [FAIR_IT=60] [BND_IT=10] [SUBDIV=2] [FIX_ARM=1]
import bpy, bmesh, os, json, time, math
import numpy as np
from mathutils import Vector

BLEND = os.environ['BLEND']
OUT = os.environ['OUTBLEND']
STATE = os.environ.get('STATE', 'x')
TAG = os.environ.get('TAG', STATE)
SIDES = [s.strip() for s in os.environ.get('SIDES', 'Left,Right').split(',') if s.strip()]
DILATE = int(os.environ.get('DILATE', '2'))
FAIR_IT = int(os.environ.get('FAIR_IT', '60'))
BND_IT = int(os.environ.get('BND_IT', '10'))
SUBDIV = int(os.environ.get('SUBDIV', '2'))
FIX_ARM = os.environ.get('FIX_ARM', '1') == '1'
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
        if nd.type == 'TEX_IMAGE' and nd.image and ('basecolor' in nd.image.name.lower() or 'base' in nd.image.name.lower()):
            img = nd.image
            break
    if img is None:
        for nd in me.data.materials[0].node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image:
                img = nd.image
                break

if img is not None:
    iw, ih = img.size
    pix = np.array(img.pixels[:], dtype=np.float32).reshape(ih, iw, 4)
else:
    iw = ih = 0; pix = None

def sample_rgb(u, v):
    if pix is None: return np.array([0.6, 0.45, 0.35])
    x = int(np.clip(u % 1.0, 0, 0.9999) * iw)
    y = int(np.clip(v % 1.0, 0, 0.9999) * ih)
    return pix[y, x, :3]

def is_bra_rgb(rgb):
    r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = max(r, g, b) - min(r, g, b)
    return (lum > 0.38 and sat < 0.14)

bm = bmesh.new()
bm.from_mesh(me.data)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
capl = bm.faces.layers.int.get('capf')
uvl = bm.loops.layers.uv.active
dl = bm.verts.layers.deform.active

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

gname = {g.index: g.name.replace(P, '') for g in me.vertex_groups}
ARM_BONES = {'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand'}

REP = {'state': STATE, 'tag': TAG, 'sides': {}}

for side in SIDES:
    sx = 1.0 if side == 'Left' else -1.0
    sh = arm.data.bones[P + side + 'Arm'].head_local.copy()
    seed = [f for f in body_faces if f.is_valid and (capl and f[capl] == 1)
            and (f.calc_center_median() - sh).length < 0.40
            and f.calc_center_median().x * sx > 0.03
            and f.calc_center_median().z > 0.88]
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

    # Absorb 1-face ears and tiny enclosed islands
    for _ in range(6):
        add = set()
        for f in body_faces:
            if f in kill or not f.is_valid: continue
            k_edges = sum(1 for e in f.edges if any(g in kill for g in e.link_faces))
            if k_edges >= 2:
                add.add(f)
        if not add: break
        kill |= add

    # Clean UV samples from outer border BEFORE deleting
    border_verts = set()
    for f in kill:
        for v in f.verts:
            if any(g not in kill for g in v.link_faces):
                border_verts.add(v)

    uv_skin = []; uv_bra = []; v_is_bra = {}
    for v in border_verts:
        uvs = [l[uvl].uv.copy() for l in v.link_loops if l.face not in kill]
        if not uvs: continue
        br = 0; sk = 0
        for uv in uvs:
            rgb = sample_rgb(uv.x, uv.y)
            if STATE == 'underwear' and is_bra_rgb(rgb):
                uv_bra.append((uv.x, uv.y, float(rgb.mean())))
                br += 1
            else:
                uv_skin.append((uv.x, uv.y, rgb))
                sk += 1
        v_is_bra[v] = (br >= sk and br > 0)

    if uv_skin:
        rgbs = np.array([x[2] for x in uv_skin])
        bi = int(np.argmin(np.linalg.norm(rgbs - np.median(rgbs, axis=0), axis=1)))
        skin_uv = Vector((uv_skin[bi][0], uv_skin[bi][1]))
    else:
        skin_uv = Vector((0.5, 0.5))
    if uv_bra:
        lums = np.array([x[2] for x in uv_bra])
        bi = int(np.argmin(np.abs(lums - np.median(lums))))
        bra_uv = Vector((uv_bra[bi][0], uv_bra[bi][1]))
    else:
        bra_uv = skin_uv.copy()

    n_kill = len(kill)
    bmesh.ops.delete(bm, geom=list(kill), context='FACES')
    # Delete any loose verts/edges left behind
    loose_v = [v for v in bm.verts if v.is_valid and not v.link_faces]
    if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    body_faces = {f for f in body_faces if f.is_valid}
    other_faces = {f for f in other_faces if f.is_valid}

    # Find boundary edges around the hole (only belonging to body_faces!)
    hole_edges = [e for e in bm.edges if e.is_valid and e.is_boundary
                  and any(f in body_faces for f in e.link_faces)
                  and ((e.verts[0].co + e.verts[1].co) * 0.5 - sh).length < 0.48
                  and ((e.verts[0].co + e.verts[1].co) * 0.5).x * sx > 0.01]
    hole_verts = {v for e in hole_edges for v in e.verts}

    # Fair boundary loops so sawtooths and shoulder lips smooth out
    bnd_adj = {v: [e.other_vert(v) for e in v.link_edges if e in hole_edges] for v in hole_verts}
    for _ in range(BND_IT):
        np_ = {}
        for v in hole_verts:
            nb = bnd_adj.get(v, [])
            if len(nb) == 2:
                mid = (nb[0].co + nb[1].co) * 0.5
                np_[v] = v.co.lerp(mid, 0.4)
        for v, p in np_.items():
            v.co = p

    # Split hole_edges into connected edge components and fill each
    rem = set(hole_edges)
    loops = []
    while rem:
        e0 = next(iter(rem))
        st = [e0]; rem.remove(e0); comp = [e0]
        while st:
            e = st.pop()
            for v in e.verts:
                for ne in v.link_edges:
                    if ne in rem:
                        rem.remove(ne); st.append(ne); comp.append(ne)
        loops.append(comp)

    filled_any = False
    for lp in loops:
        if len(lp) < 3: continue
        res = bmesh.ops.triangle_fill(bm, edges=lp, use_beauty=True, use_dissolve=False)
        nf = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
        if not nf:
            # Fallback: contextual_create + triangulate
            res2 = bmesh.ops.contextual_create(bm, geom=lp)
            nf = [g for g in res2.get('faces', res2.get('geom', [])) if isinstance(g, bmesh.types.BMFace)]
            if nf:
                bmesh.ops.triangulate(bm, faces=nf)
        if nf: filled_any = True

    if not filled_any:
        log('%s: failed to fill any of %d loops (sizes %s)' % (side, len(loops), [len(l) for l in loops]))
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
    bmesh.ops.recalc_face_normals(bm, faces=list(patch_faces))
    avg_nx = np.mean([f.normal.x * sx for f in patch_faces])
    if avg_nx < 0:
        bmesh.ops.reverse_faces(bm, faces=list(patch_faces))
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
                d = (v.co - u.co).dot(nu)
                tp += v.co - nu * d
            tp /= len(nb)
            a = 0.25 if it > FAIR_IT // 3 else 0.0
            tgt = lap.lerp(tp, a)
            newp[v] = v.co.lerp(tgt, 0.7)
        for v, p in newp.items():
            v.co = p

    bmesh.ops.recalc_face_normals(bm, faces=list(patch_faces))
    avg_nx = np.mean([f.normal.x * sx for f in patch_faces])
    if avg_nx < 0:
        bmesh.ops.reverse_faces(bm, faces=list(patch_faces))
    for f in patch_faces:
        f.smooth = True
        if capl: f[capl] = 1

    # Torso-only harmonic weights
    W = {}
    for v in bnd_verts:
        d = {k: float(w) for k, w in v[dl].items() if gname.get(k, '') not in ARM_BONES and w > 1e-4}
        s = sum(d.values())
        if s < 1e-4:
            sp2 = [k for k, nm in gname.items() if nm == 'Spine2']
            d = {sp2[0]: 1.0} if sp2 else {}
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
    for v in list(inner_verts) + list(bnd_verts):
        d = W[v]
        top = sorted(d.items(), key=lambda kv: -kv[1])[:4]
        s = sum(w for _, w in top) or 1.0
        for k in list(v[dl].keys()): del v[dl][k]
        for k, w in top:
            if w / s > 1e-3: v[dl][k] = w / s

    bra_val = {v: (1.0 if v_is_bra.get(v, False) else 0.0) for v in bnd_verts}
    for v in inner_verts: bra_val[v] = 0.0
    if STATE == 'underwear' and uv_bra:
        for _ in range(80):
            for v in inner_verts:
                nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in patch_verts]
                if nb: bra_val[v] = sum(bra_val[u] for u in nb) / len(nb)

    n_bra_f = 0
    for f in patch_faces:
        use_bra = (STATE == 'underwear' and uv_bra and (sum(bra_val.get(v, 0.0) for v in f.verts) / len(f.verts)) > 0.45)
        uv_t = bra_uv if use_bra else skin_uv
        if use_bra: n_bra_f += 1
        for l in f.loops: l[uvl].uv = uv_t

    body_faces |= patch_faces
    REP['sides'][side] = dict(
        seed=len(seed), deleted=n_kill, loops=len(loops), patch_faces=len(patch_faces),
        inner_verts=len(inner_verts), bnd_verts=len(bnd_verts),
        bra_bnd=sum(1 for v in bnd_verts if v_is_bra.get(v, False)),
        bra_faces=n_bra_f, skin_uv=[round(skin_uv.x, 4), round(skin_uv.y, 4)],
        bra_uv=[round(bra_uv.x, 4), round(bra_uv.y, 4)]
    )
    log('%s: %s' % (side, REP['sides'][side]))

if FIX_ARM:
    arm_rep = {}
    for ci, c in enumerate(comps[1:]):
        cf = [f for f in c if f.is_valid]
        if len(cf) < 200: continue
        acaps = [f for f in cf if capl and f[capl] == 1]
        if not acaps: continue
        bmesh.ops.recalc_face_normals(bm, faces=cf)
        acset = set(acaps)
        av = {v for f in acaps for v in f.verts}
        abnd = {v for v in av if any(f not in acset for f in v.link_faces)}
        ainn = [v for v in av if v not in abnd]
        # Gently smooth arm cap rim + interior
        for _ in range(4):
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
        auvs = []
        for v in abnd:
            for l in v.link_loops:
                if l.face not in acset:
                    uv = l[uvl].uv
                    rgb = sample_rgb(uv.x, uv.y)
                    if not (STATE == 'underwear' and is_bra_rgb(rgb)):
                        auvs.append((uv.x, uv.y, rgb))
        if auvs:
            rgbs = np.array([x[2] for x in auvs])
            bi = int(np.argmin(np.linalg.norm(rgbs - np.median(rgbs, axis=0), axis=1)))
            auv = Vector((auvs[bi][0], auvs[bi][1]))
            for f in acaps:
                f.smooth = True
                for l in f.loops: l[uvl].uv = auv
        arm_rep['arm_%d' % ci] = dict(caps=len(acaps), inner=len(ainn))
    REP['arm_caps'] = arm_rep

bm.to_mesh(me.data)
bm.free()
me.data.update()
for p in me.data.polygons: p.use_smooth = True

arm.animation_data.action = None
for c in ['idle', 'walk', 'run', 'aim', 'fire']:
    if c in bpy.data.actions:
        bpy.data.actions[c].use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(REP, open(ROOT + '/logs/r5flank_%s.json' % TAG, 'w'), indent=1)
print('R5FLANK', json.dumps(REP), flush=True)
