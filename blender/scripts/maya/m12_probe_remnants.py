"""Compare M11 body to Maya-Nude retopo; locate remnant flaps; inspect areola mat, hands, walk."""
import bpy, bmesh, os, json, math
from mathutils import Vector, kdtree
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
OUT='/workspace/project2/maya_repair/work/m12'
def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12 remnant / region probe ---\n')

bpy.ops.wm.read_factory_settings(use_empty=True)
# import nude first, then M11 blend? easier: import both glbs into empty scene
bpy.ops.import_scene.gltf(filepath='/workspace/drive_nov15/ex/Maya-Nude.glb')
# rename
for o in list(bpy.data.objects):
    o.name='NUDE_'+o.name
nude=None
braids=None
for o in bpy.data.objects:
    if o.type=='MESH' and 'retopo' in o.name.lower():
        nude=o
    if o.type=='MESH' and 'braid' in o.name.lower():
        braids=o
log(f'nude mesh {nude.name} v={len(nude.data.vertices)}')

# materials on nude
for mi,m in enumerate(nude.data.materials):
    log(f'  mat[{mi}] {m.name if m else None}')
    if not m or not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type in ('BSDF_PRINCIPLED','TEX_IMAGE','RGB','EMISSION','BACKGROUND'):
            extra=''
            if n.type=='BSDF_PRINCIPLED':
                extra=f' base={tuple(round(c,3) for c in n.inputs["Base Color"].default_value)}'
            if n.type=='RGB':
                extra=f' {tuple(round(c,3) for c in n.outputs[0].default_value)}'
            if n.type=='TEX_IMAGE':
                extra=f' img={n.image.name if n.image else None}'
            log(f'    node {n.type} {n.name}{extra}')

# which faces use MayaAreola?
slot_areola=None
for i,m in enumerate(nude.data.materials):
    if m and 'reola' in m.name:
        slot_areola=i
if slot_areola is not None:
    faces=[p for p in nude.data.polygons if p.material_index==slot_areola]
    log(f'  MayaAreola faces={len(faces)}')
    if faces:
        # bbox of those faces
        vs=nude.data.vertices
        mw=nude.matrix_world
        pts=[]
        for p in faces:
            for vi in p.vertices:
                pts.append(mw@vs[vi].co)
        xs=[p.x for p in pts]; ys=[p.y for p in pts]; zs=[p.z for p in pts]
        log(f'    areola bbox x {min(xs):.4f}:{max(xs):.4f} y {min(ys):.4f}:{max(ys):.4f} z {min(zs):.4f}:{max(zs):.4f}')

# nude hand / shoulder / thigh sample
mw=nude.matrix_world
# find extreme x at hand z
# shoulder z ~ 0.73-0.82, thigh z ~ 0.40-0.55, hands z~0.35-0.55 x far
# also check if nude has clothing-like flaps: thin outstretched bits

# Import M11 glb
bpy.ops.import_scene.gltf(filepath='/workspace/project2/maya_repair/maya_repair_candidate_M11.glb')
m11=None
arm=None
for o in bpy.data.objects:
    if o.name.startswith('NUDE_'): continue
    if o.type=='MESH' and len(o.data.vertices)>10000:
        m11=o
    if o.type=='ARMATURE' and not o.name.startswith('NUDE_'):
        arm=o
log(f'M11 mesh {m11.name} v={len(m11.data.vertices)} f={len(m11.data.polygons)} arm={arm.name if arm else None}')

# vertex groups
vgs=[g.name for g in m11.vertex_groups]
log('  vgroups: '+', '.join(vgs[:40]) + f' ... n={len(vgs)}')
part_names=[g for g in vgs if g.startswith('_part')]
log('  parts: '+str(part_names))

# build KD of nude world verts (subsample if needed — 527k is fine)
nvs=nude.data.vertices
kd=kdtree.KDTree(len(nvs))
nmw=nude.matrix_world
for i,v in enumerate(nvs):
    kd.insert(nmw@v.co, i)
kd.balance()
log('kdtree built')

# classify M11 verts by part group
part_idx={}
for g in m11.vertex_groups:
    if g.name.startswith('_part'):
        part_idx[g.index]=g.name
me=m11.data
mw=m11.matrix_world
# primary part per vert
vert_part=['']*len(me.vertices)
for v in me.vertices:
    best=None; bw=-1
    for g in v.groups:
        if g.group in part_idx and g.weight>bw:
            bw=g.weight; best=part_idx[g.group]
    vert_part[v.index]=best or 'none'

# distance to nude
dists=[]
far=[]
for v in me.vertices:
    w=mw@v.co
    loc,idx,d=kd.find(w)
    dists.append(d)
    if d>0.008:  # 8mm
        far.append((d,v.index,w,vert_part[v.index]))

log(f'M11 vs nude: n={len(dists)} mean={sum(dists)/len(dists)*1000:.2f}mm  max={max(dists)*1000:.2f}mm  p95={sorted(dists)[int(0.95*len(dists))]*1000:.2f}mm  >8mm={len(far)}  >15mm={sum(1 for d,_,_,_ in far if d>0.015)}  >25mm={sum(1 for d,_,_,_ in far if d>0.025)}')

# by part
by=defaultdict(list)
for d,i,w,p in [(dists[v.index],v.index,mw@v.co,vert_part[v.index]) for v in me.vertices]:
    by[p].append((d,i,w))
for p,lst in sorted(by.items(), key=lambda kv:-max(t[0] for t in kv[1])):
    ds=[t[0] for t in lst]
    n8=sum(1 for d in ds if d>0.008)
    n15=sum(1 for d in ds if d>0.015)
    log(f'  part {p}: n={len(ds)} mean={sum(ds)/len(ds)*1000:.2f} max={max(ds)*1000:.2f} >8mm={n8} >15mm={n15}')

# region buckets on body verts
def region(w):
    x,y,z=w
    if z>=0.84: return 'head'
    if z>=0.70 and abs(x)>0.03:
        if y>0.00: return 'front_shoulder'
        return 'back_shoulder'
    if 0.68<=z<0.84 and abs(x)<=0.12:
        return 'chest_neck'
    if 0.48<=z<0.70 and abs(x)>0.05 and y>0:
        return 'flank_front'
    if 0.40<=z<0.58 and abs(x)>0.07:
        return 'outer_thigh'
    if 0.45<=z<0.58 and abs(x)<0.05 and y>0:
        return 'crotch'
    if z<0.25: return 'feet_lower'
    if z<0.45: return 'shins'
    return 'other'

reg=defaultdict(list)
for v in me.vertices:
    w=mw@v.co
    r=region(w)
    reg[r].append((dists[v.index], v.index, w, vert_part[v.index]))
for r,lst in sorted(reg.items(), key=lambda kv:-max(t[0] for t in kv[1])):
    ds=[t[0] for t in lst]
    n8=sum(1 for d in ds if d>0.008)
    n15=sum(1 for d in ds if d>0.015)
    # sample 5 farthest
    far5=sorted(lst, key=lambda t:-t[0])[:6]
    samples='; '.join(f'v{i} d={d*1000:.1f}mm ({w.x:.3f},{w.y:.3f},{w.z:.3f}) {p}' for d,i,w,p in far5)
    log(f'  REG {r}: n={len(ds)} mean={sum(ds)/len(ds)*1000:.2f} max={max(ds)*1000:.2f} >8={n8} >15={n15}')
    log(f'      far: {samples}')

# connected components of >8mm body verts in shoulder / thigh
THRESH=0.008
far_set=set()
for v in me.vertices:
    if dists[v.index]>=THRESH and vert_part[v.index] in ('', 'none', '_part_body') or (dists[v.index]>=THRESH and not vert_part[v.index].startswith('_part_hand') and not vert_part[v.index].startswith('_part_cuff') and 'head' not in vert_part[v.index] and 'braid' not in vert_part[v.index]):
        # we'll cluster all non-hand/head far verts
        if vert_part[v.index] in ('_part_hand','_part_hand_L','_part_hand_R','_part_cuff','_part_head','_part_braid') or 'hand' in vert_part[v.index] or 'head' in vert_part[v.index] or 'braid' in vert_part[v.index] or 'cuff' in vert_part[v.index]:
            continue
        far_set.add(v.index)

# adjacency
adj=defaultdict(set)
for p in me.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
        if a in far_set and b in far_set:
            adj[a].add(b); adj[b].add(a)

seen=set(); clusters=[]
for s in far_set:
    if s in seen: continue
    stack=[s]; comp=[]
    seen.add(s)
    while stack:
        u=stack.pop(); comp.append(u)
        for w in adj[u]:
            if w not in seen:
                seen.add(w); stack.append(w)
    clusters.append(comp)

clusters.sort(key=len, reverse=True)
log(f'far-body clusters >{THRESH*1000:.0f}mm: {len(clusters)}  sizes={[len(c) for c in clusters[:20]]}')
for ci,comp in enumerate(clusters[:15]):
    pts=[mw@me.vertices[i].co for i in comp]
    ds=[dists[i] for i in comp]
    xs=[p.x for p in pts]; ys=[p.y for p in pts]; zs=[p.z for p in pts]
    cx,cy,cz=sum(xs)/len(xs),sum(ys)/len(ys),sum(zs)/len(zs)
    log(f'  C{ci} n={len(comp)} center=({cx:.3f},{cy:.3f},{cz:.3f}) bbox x {min(xs):.3f}:{max(xs):.3f} y {min(ys):.3f}:{max(ys):.3f} z {min(zs):.3f}:{max(zs):.3f} d {min(ds)*1000:.1f}-{max(ds)*1000:.1f}mm')

# nude shoulder / armpit / thigh local shape vs M11 — rest-pose arms hang
# also inspect nude wrist/hand bbox vs M11 hands
def mesh_region_stats(obj, pred, label):
    pts=[]
    mw=obj.matrix_world
    for v in obj.data.vertices:
        w=mw@v.co
        if pred(w):
            pts.append(w)
    if not pts:
        log(f'  {label}: none'); return
    xs=[p.x for p in pts]; ys=[p.y for p in pts]; zs=[p.z for p in pts]
    log(f'  {label}: n={len(pts)} x {min(xs):.3f}:{max(xs):.3f} y {min(ys):.3f}:{max(ys):.3f} z {min(zs):.3f}:{max(zs):.3f}')

# approximate hands: far |x| and z 0.30-0.55
mesh_region_stats(nude, lambda w: w.z<0.55 and w.z>0.30 and abs(w.x)>0.12, 'nude likely-hands')
mesh_region_stats(m11, lambda w: w.z<0.55 and w.z>0.30 and abs(w.x)>0.12, 'm11 likely-hands')

# does nude have a head? z>0.84 on retopo
mesh_region_stats(nude, lambda w: w.z>0.84, 'nude z>0.84 (head?)')
mesh_region_stats(nude, lambda w: 0.70<=w.z<=0.84 and abs(w.x)>0.04, 'nude shoulders')
mesh_region_stats(m11, lambda w: 0.70<=w.z<=0.84 and abs(w.x)>0.04, 'm11 shoulders')

# write far vert index list for later
far_body=[i for i in far_set]
json.dump({
    'far_body': far_body,
    'clusters': [c for c in clusters[:20]],
    'thresh': THRESH,
}, open(os.path.join(OUT,'far_clusters.json'),'w'))
log('wrote far_clusters.json')

# straps from underwear for reference
log('strap/bra reference from earlier: MayaStrapL x -0.145:-0.045 y -0.090:0.089 z 0.728:0.813')
log('MayaStrapR x 0.042:0.136 y -0.108:0.083 z 0.726:0.814')
log('MayaBra x -0.103:0.131 y -0.114:0.141 z 0.630:0.744')

print('PROBE_DONE')
