# B27: disc-topology region mask + constrained ARAP (libigl) at aim/fire.
# Mask: local sail seed + 6 face rings (a geodesic 15-25 mm ring is only 1 long
# edge on this mesh; 6 rings puts the boundary on healthy skin and stays a disc).
# Interior free, boundary (and everything else) pinned at skinned positions.
# Rest mesh is the ARAP reference. Args: dump.npz out.npz
import sys, os, json, numpy as np
from collections import Counter
import igl

DUMP, OUT = sys.argv[1], sys.argv[2]
X0 = -0.0195
D = np.load(DUMP)
R, F, E = D['R'], D['F'], D['E']
nv = len(R)
Paim = D['aim_P'][list(D['aim_frames']).index(34)]
Pfire_all = D['fire_P']
fire_frames = np.asarray(D['fire_frames'])
print('loaded', DUMP, 'nv', nv, 'faces', len(F))

VF = [[] for _ in range(nv)]
for fi, (a, b, c) in enumerate(F):
    VF[int(a)].append(fi); VF[int(b)].append(fi); VF[int(c)].append(fi)

GUN_MID = 0.5 * (R[27388] + R[27781])
GUN_L0 = float(np.linalg.norm(R[27388] - R[27781]))

def face_rings(seed, nring):
    verts = set(int(i) for i in seed)
    for _ in range(nring):
        add = set()
        for v in verts:
            for fi in VF[v]:
                add.update(int(x) for x in F[fi])
        verts |= add
    return verts

def local_seed(side, P, radius=0.040, rmin=2.3):
    if side == 'L':
        landmark = GUN_MID
        def ok(mid): return mid[0] > X0
    else:
        landmark = GUN_MID.copy(); landmark[0] = X0 - (GUN_MID[0] - X0)
        def ok(mid): return mid[0] < X0
    seed = set()
    for a, b in E:
        a, b = int(a), int(b)
        mid = 0.5 * (R[a] + R[b])
        if not ok(mid) or np.linalg.norm(mid - landmark) > radius:
            continue
        l0 = np.linalg.norm(R[a] - R[b])
        if l0 < 1e-6:
            continue
        if np.linalg.norm(P[a] - P[b]) / l0 >= rmin:
            seed.add(a); seed.add(b)
    return seed

def compact_patch(dilated):
    vids = np.array(sorted(dilated), dtype=np.int64)
    imap = -np.ones(nv, dtype=np.int64); imap[vids] = np.arange(len(vids))
    faces = [(imap[f[0]], imap[f[1]], imap[f[2]]) for f in F
             if imap[f[0]] >= 0 and imap[f[1]] >= 0 and imap[f[2]] >= 0]
    Fl = np.array(faces, dtype=np.int64)
    used = np.unique(Fl)
    if len(used) < len(vids):
        remap = -np.ones(len(vids), dtype=np.int64); remap[used] = np.arange(len(used))
        Fl = remap[Fl]; vids = vids[used]
    loops = igl.boundary_loop_all(Fl)
    if isinstance(loops, np.ndarray) and loops.ndim == 1:
        loops = [loops]
    elif isinstance(loops, np.ndarray):
        loops = [loops[i] for i in range(len(loops))]
    C = igl.vertex_components(Fl)
    es = set(tuple(sorted((int(a), int(b)))) for a, b, c in Fl for a, b in ((a, b), (b, c), (c, a)))
    ncc = int(len(np.unique(C)))
    euler = len(vids) - len(es) + len(Fl)
    return dict(vids=vids, Fl=Fl, loops=loops, ncc=ncc, nloops=len(loops), euler=euler,
                is_disc=(ncc == 1 and len(loops) == 1 and euler == 1),
                nV=len(vids), nF=len(Fl), nE=len(es))

def self_isect(U, Fl):
    n = len(Fl); tri = U[Fl]
    mn, mx = tri.min(1), tri.max(1)
    cell = 0.012; grid = {}
    for i in range(n):
        a = (mn[i] / cell).astype(int); b = (mx[i] / cell).astype(int)
        for x in range(int(a[0]), int(b[0]) + 1):
            for y in range(int(a[1]), int(b[1]) + 1):
                for z in range(int(a[2]), int(b[2]) + 1):
                    grid.setdefault((x, y, z), []).append(i)
    seen = set(); hits = 0
    for bucket in grid.values():
        for ii in range(len(bucket)):
            for jj in range(ii + 1, len(bucket)):
                i, j = bucket[ii], bucket[jj]
                if i > j: i, j = j, i
                if (i, j) in seen:
                    continue
                seen.add((i, j))
                if len(set(map(int, Fl[i])).intersection(map(int, Fl[j]))) > 0:
                    continue
                if (mx[i, 0] < mn[j, 0] or mx[j, 0] < mn[i, 0] or
                    mx[i, 1] < mn[j, 1] or mx[j, 1] < mn[i, 1] or
                    mx[i, 2] < mn[j, 2] or mx[j, 2] < mn[i, 2]):
                    continue
                A, B, C = tri[i]; D, Ee, Ff = tri[j]
                try:
                    ok = igl.tri_tri_intersection_test_3d(A, B, C, D, Ee, Ff)
                    hit = bool(ok[0] if isinstance(ok, tuple) else ok)
                except Exception:
                    hit = False
                if hit:
                    hits += 1
    return hits

def arap_solve(patch, P, pin_extra_gids=None, iters=150):
    vids, Fl = patch['vids'], patch['Fl']
    gmap = {int(v): i for i, v in enumerate(vids)}
    bound = set(int(x) for lp in patch['loops'] for x in np.asarray(lp).ravel())
    if pin_extra_gids:
        for g in pin_extra_gids:
            if g in gmap:
                bound.add(gmap[g])
    b = np.array(sorted(bound), np.int32)
    Vr = np.ascontiguousarray(R[vids], np.float64)
    U0 = np.ascontiguousarray(P[vids], np.float64)
    data = igl.ARAPData()
    data.max_iter = int(iters)
    data.energy = igl.ARAP_ENERGY_TYPE_SPOKES_AND_RIMS
    igl.arap_precomputation(Vr, np.ascontiguousarray(Fl, np.int64), 3, b, data)
    U2 = igl.arap_solve(np.ascontiguousarray(U0[b], np.float64), data, U0.copy())
    return np.ascontiguousarray(U2, np.float64), b, U0

def stats(tag, patch, U2, U0, b):
    vids = patch['vids']; gmap = {int(v): i for i, v in enumerate(vids)}
    mv = np.linalg.norm(U2 - U0, axis=1)
    bound = set(map(int, b))
    rs = []; gun = None
    for a, bb in E:
        a, bb = int(a), int(bb)
        if a not in gmap or bb not in gmap:
            continue
        l0 = np.linalg.norm(R[a] - R[bb])
        if l0 < 1e-6:
            continue
        r = np.linalg.norm(U2[gmap[a]] - U2[gmap[bb]]) / l0
        typ = 'int' if (gmap[a] not in bound and gmap[bb] not in bound) else (
            'bnd' if gmap[a] in bound and gmap[bb] in bound else 'inc')
        rs.append((r, typ, a, bb))
        if {a, bb} == {27388, 27781}:
            gun = float(r)
    rs.sort(reverse=True)
    Fl = patch['Fl']
    a, b_, c = U0[Fl[:, 0]], U0[Fl[:, 1]], U0[Fl[:, 2]]
    a2, b2, c2 = U2[Fl[:, 0]], U2[Fl[:, 1]], U2[Fl[:, 2]]
    n0 = np.cross(b_ - a, c - a); n2 = np.cross(b2 - a2, c2 - a2)
    flips = int((np.einsum('ij,ij->i', n0, n2) < 0).sum())
    hits = self_isect(U2, Fl)
    cnt = Counter(t for r, t, _, _ in rs if r > 2.5)
    maxr = float(rs[0][0]) if rs else 0.0
    print(f'{tag} free={len(vids)-len(bound)} pin={len(bound)} '
          f'move {mv.max()*1000:.1f}/{mv.mean()*1000:.1f}mm >40={int((mv>0.04).sum())} '
          f'gun={None if gun is None else round(gun,2)} maxr={maxr:.2f}({rs[0][1] if rs else ""}) '
          f'>2.5{dict(cnt)} flips_vs_skin={flips} isect={hits} DISC={patch["is_disc"]}')
    return dict(gun=gun, maxr=maxr, flips=flips, hits=hits, move=float(mv.max()),
                mean=float(mv.mean()), n_over40=int((mv > 0.04).sum()))

# -------- build disc masks from aim (anatomical, reused for fire) --------
NRING = 6
SEEDS, PATCHES = {}, {}
print(f'\n=== MASK: local sail seed + {NRING} face rings (aim hold) ===')
for side in ('L', 'R'):
    seed = local_seed(side, Paim, 0.040, 2.3)
    dil = face_rings(seed, NRING)
    p = compact_patch(dil)
    SEEDS[side] = seed
    PATCHES[side] = p
    reach = float(np.linalg.norm(R[p['vids']] - R[list(seed)].mean(0), axis=1).max())
    print(f'  {side} seed={len(seed)} V={p["nV"]} F={p["nF"]} E={p["nE"]} '
          f'euler={p["euler"]} cc={p["ncc"]} loops={p["nloops"]}{[len(l) for l in p["loops"]]} '
          f'DISC={p["is_disc"]} reach_mm={reach*1000:.0f}')
    if not p['is_disc']:
        print('  WARNING: not a disc')

def apply(P, patches, free_rings=None):
    """ARAP each side; free_rings=None means all interior free."""
    Q = P.copy()
    meta = {}
    for side, p in patches.items():
        pin_extra = None
        if free_rings is not None:
            free = face_rings(SEEDS[side], free_rings)
            pin_extra = [int(v) for v in p['vids'] if int(v) not in free]
        U2, b, U0 = arap_solve(p, P, pin_extra_gids=pin_extra)
        Q[p['vids']] = U2
        meta[side] = stats(f'    {side}', p, U2, U0, b)
    return Q, meta

def gun(P):
    return float(np.linalg.norm(P[27388] - P[27781]) / GUN_L0)

# candidates: A = full interior (best ratio), B = free 3 rings (safer motion)
print('\n======= ARAP aim f34 =======')
print('BEFORE gun', round(gun(Paim), 2), 'posed mm',
      round(np.linalg.norm(Paim[27388] - Paim[27781]) * 1000, 1))
print('  -- candidate A (all interior free) --')
Qaim_A, metaA = apply(Paim, PATCHES, free_rings=None)
print('  -- candidate B (free 3 rings, outer rings pinned as soft handles) --')
Qaim_B, metaB = apply(Paim, PATCHES, free_rings=3)

# fire: same anatomical mask, all frames, both candidates
print('\n======= ARAP fire (all frames) =======')
print('BEFORE fire guns', [round(gun(P), 2) for P in Pfire_all])
Qfire_A = []; Qfire_B = []; fire_meta = []
for i, fr in enumerate(fire_frames):
    print(f'  fire f{int(fr)}')
    Qa, ma = apply(Pfire_all[i], PATCHES, free_rings=None)
    Qb, mb = apply(Pfire_all[i], PATCHES, free_rings=3)
    Qfire_A.append(Qa); Qfire_B.append(Qb)
    fire_meta.append({'frame': int(fr), 'A': {s: {k: v for k, v in ma[s].items()} for s in ma},
                      'B': {s: {k: v for k, v in mb[s].items()} for s in mb}})

# pick fire bake frame: worst pre-ARAP gun
pre = [gun(P) for P in Pfire_all]
fire_pick = int(np.argmax(pre))
print('FIRE pick frame', int(fire_frames[fire_pick]), 'pre-gun', round(pre[fire_pick], 2))

# posed-delta consistency across fire (for one-key decision)
def delta_spread(Qs, Ps):
    Ds = [Q - P for Q, P in zip(Qs, Ps)]
    # compare each to the pick
    ref = Ds[fire_pick]
    mx = [float(np.linalg.norm(d - ref, axis=1).max()) for d in Ds]
    return mx

print('fire A posed-delta vs pick max-mm', [round(x * 1000, 2) for x in delta_spread(Qfire_A, Pfire_all)])
print('fire B posed-delta vs pick max-mm', [round(x * 1000, 2) for x in delta_spread(Qfire_B, Pfire_all)])

# pack
out = dict(
    R=R, F=F, E=E,
    nring=np.array([NRING]),
    Paim=Paim, Qaim_A=Qaim_A, Qaim_B=Qaim_B,
    Pfire_all=Pfire_all, fire_frames=fire_frames,
    Qfire_A=np.stack(Qfire_A, 0), Qfire_B=np.stack(Qfire_B, 0),
    fire_pick=np.array([int(fire_frames[fire_pick])]),
    fire_pick_idx=np.array([fire_pick]),
    gun_aim_before=np.array([gun(Paim)]),
    gun_aim_A=np.array([gun(Qaim_A)]),
    gun_aim_B=np.array([gun(Qaim_B)]),
    gun_fire_before=np.array([gun(P) for P in Pfire_all]),
    gun_fire_A=np.array([gun(Q) for Q in Qfire_A]),
    gun_fire_B=np.array([gun(Q) for Q in Qfire_B]),
)
for side, p in PATCHES.items():
    out[f'{side}_vids'] = p['vids']
    out[f'{side}_Fl'] = p['Fl']
    out[f'{side}_seed'] = np.array(sorted(SEEDS[side]), np.int32)
    out[f'{side}_is_disc'] = np.array([int(p['is_disc'])])
    out[f'{side}_euler'] = np.array([p['euler']])
    out[f'{side}_nloops'] = np.array([p['nloops']])
    bound = np.array(sorted({int(p['vids'][int(x)]) for lp in p['loops'] for x in np.asarray(lp).ravel()}), np.int32)
    out[f'{side}_boundary'] = bound
    interior = np.array(sorted(set(map(int, p['vids'])) - set(map(int, bound))), np.int32)
    out[f'{side}_interior'] = interior

os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
np.savez_compressed(OUT, **out)
# json summary
summ = {
    'nring': NRING,
    'L': {k: (int(PATCHES['L'][k]) if k != 'loops' else [len(lp) for lp in PATCHES['L']['loops']])
          for k in ('nV', 'nF', 'nE', 'euler', 'ncc', 'nloops', 'is_disc')},
    'R': {k: (int(PATCHES['R'][k]) if k != 'loops' else [len(lp) for lp in PATCHES['R']['loops']])
          for k in ('nV', 'nF', 'nE', 'euler', 'ncc', 'nloops', 'is_disc')},
    'aim': {'before_gun': gun(Paim), 'A': {s: metaA[s] for s in metaA}, 'B': {s: metaB[s] for s in metaB},
            'gun_A': gun(Qaim_A), 'gun_B': gun(Qaim_B)},
    'fire_pick': int(fire_frames[fire_pick]),
    'fire_guns_A': [gun(Q) for Q in Qfire_A],
    'fire_guns_B': [gun(Q) for Q in Qfire_B],
}
# make json-safe
def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(x) for x in o]
    if isinstance(o, (np.floating, float)):
        return float(o)
    if isinstance(o, (np.integer, int, bool, np.bool_)):
        return int(o) if not isinstance(o, (bool, np.bool_)) else bool(o)
    if o is None:
        return None
    return o
jpath = os.path.splitext(OUT)[0] + '_summary.json'
with open(jpath, 'w') as f:
    json.dump(clean(summ), f, indent=2)
print('SAVED', OUT, jpath)
print('aim gun A/B', round(gun(Qaim_A), 2), round(gun(Qaim_B), 2),
      'fire pick A/B', round(gun(Qfire_A[fire_pick]), 2), round(gun(Qfire_B[fire_pick]), 2))
