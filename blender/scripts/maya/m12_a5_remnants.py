"""M12.A5 — delete hanging web tongues; split mixed attachment loops with a
crease path walked on the Maya-Nude surface; fill each single-side hole.
Thigh/solid lumps: shrinkwrap only.
"""
import bpy, bmesh, os, math, heapq
from mathutils import Vector, kdtree
from collections import defaultdict, Counter

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_src.blend')
OUT=os.path.join(WORK,'m12_a5.blend')
PRE=os.path.join(WORK,'preview')
NUDE_GLB='/workspace/drive_nov15/ex/Maya-Nude.glb'
os.makedirs(PRE, exist_ok=True)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12.A5 remnants (crease-split mixed loops) ---\n')
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
log(f'opened src v={len(body.data.vertices)} f={len(body.data.polygons)}')

before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=NUDE_GLB)
nude=nude_arm=None
for o in list(bpy.data.objects):
    if o in before: continue
    o.name='NUDE_'+o.name
    if o.type=='MESH' and 'retopo' in o.name.lower(): nude=o
    elif o.type=='ARMATURE': nude_arm=o
    else:
        if o.type=='MESH': o.hide_set(True)
        o.hide_render=True
nude.hide_render=True
log(f'nude={nude.name}')

AU=[('LeftArm',(-80,0,0)),('RightArm',(80,0,0)),('LeftShoulder',(-10,0,0)),('RightShoulder',(10,0,0))]

def clear_pose(a):
    for b in a.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
def apply_keys(a, keys):
    clear_pose(a)
    for n,eu in keys:
        bn='mixamorig:'+n
        if bn in a.pose.bones:
            pb=a.pose.bones[bn]; pb.rotation_mode='XYZ'
            pb.rotation_euler=[math.radians(x) for x in eu]
    bpy.context.view_layer.update()
def eval_world_co(obj):
    dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg); mw=ev.matrix_world
    return [mw@v.co.copy() for v in ev.data.vertices]
def build_kd(cs):
    kd=kdtree.KDTree(len(cs))
    for i,c in enumerate(cs): kd.insert(c,i)
    kd.balance(); return kd

part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
PROTECTED=set(); mw=body.matrix_world
vert_part=['']*len(body.data.vertices)
for v in body.data.vertices:
    best=''; bw=-1
    for g in v.groups:
        if g.group in part_idx and g.weight>bw:
            bw=g.weight; best=part_idx[g.group]
    vert_part[v.index]=best
    w=mw@v.co
    if w.z>=0.845 or any(k in best for k in ('head','braid','hand','cuff')):
        PROTECTED.add(v.index)

clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
rest=eval_world_co(body); nrest=eval_world_co(nude); kdr=build_kd(nrest)
dist_rest=[kdr.find(c)[2] for c in rest]
apply_keys(arm,AU); apply_keys(nude_arm,AU)
up=eval_world_co(body); nup=eval_world_co(nude); kdu=build_kd(nup)
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()

def in_shoulder_armpit(w):
    x,y,z=w
    if z<0.655 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False
    if abs(x)<0.035 and y>0.02: return False
    return True
def in_thigh_flap(w):
    x,y,z=w
    return (0.390<=z<=0.510) and abs(x)>=0.075 and (-0.04<=y<=0.08)

def vclass(i):
    armw=sh=tor=0
    for g in body.data.vertices[i].groups:
        nm=body.vertex_groups[g.group].name
        if 'Hand' in nm: continue
        if 'Arm' in nm or 'ForeArm' in nm: armw+=g.weight
        elif 'Shoulder' in nm: sh+=g.weight
        elif any(s in nm for s in ('Spine','Hips','Neck')): tor+=g.weight
    # shoulder counts as torso-side for crease split (the body), unless arm dominates
    if armw>=sh and armw>=tor and armw>0.15:
        return 'arm'
    return 'torso'

# hanging faces
faces_del=set()
for p in body.data.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs): continue
    cr=sum((rest[v] for v in vs), Vector())/len(vs)
    if not in_shoulder_armpit(cr): continue
    cu=sum((up[v] for v in vs), Vector())/len(vs)
    if kdu.find(cu)[2]>=0.016:
        faces_del.add(p.index)
log(f'hanging faces={len(faces_del)}')

# comps
e2f=defaultdict(list)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        e2f[(min(a,b),max(a,b))].append(p.index)
fadj=defaultdict(set)
for e,fs in e2f.items():
    for a in fs:
        for b in fs:
            if a!=b: fadj[a].add(b)
seen=set(); comps=[]
for f in faces_del:
    if f in seen: continue
    st=[f]; seen.add(f); c=[]
    while st:
        u=st.pop(); c.append(u)
        for v in fadj[u]:
            if v in faces_del and v not in seen:
                seen.add(v); st.append(v)
    comps.append(c)
comps.sort(key=len, reverse=True)
# keep significant tongues
keep_comps=[c for c in comps if len(c)>=10]
log(f'comps={[len(c) for c in comps]} keep={[len(c) for c in keep_comps]}')
faces_del=set(i for c in keep_comps for i in c)
log(f'deleting {len(faces_del)} hanging faces')

# ----- nude adjacency for crease Dijkstra (built once, queried in bbox) -----
nude_mw=nude.matrix_world
nude_adj=defaultdict(list)
for p in nude.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        nude_adj[a].append(b)
log(f'nude adj ready, verts={len(nude.data.vertices)}')

def crease_path_world(w0, w1, pad=0.08):
    """Dijkstra on nude verts in a bbox around w0,w1. Returns list of world points (incl ends projected)."""
    # bbox
    mn=Vector((min(w0.x,w1.x)-pad, min(w0.y,w1.y)-pad, min(w0.z,w1.z)-pad))
    mx=Vector((max(w0.x,w1.x)+pad, max(w0.y,w1.y)+pad, max(w0.z,w1.z)+pad))
    # candidate verts
    cand=[]
    for i,c in enumerate(nrest):
        if mn.x<=c.x<=mx.x and mn.y<=c.y<=mx.y and mn.z<=c.z<=mx.z:
            cand.append(i)
    cand_set=set(cand)
    if len(cand)<5:
        log(f'  crease bbox too small n={len(cand)}; loosening')
        pad=0.14
        mn=Vector((min(w0.x,w1.x)-pad, min(w0.y,w1.y)-pad, min(w0.z,w1.z)-pad))
        mx=Vector((max(w0.x,w1.x)+pad, max(w0.y,w1.y)+pad, max(w0.z,w1.z)+pad))
        cand=[i for i,c in enumerate(nrest) if mn.x<=c.x<=mx.x and mn.y<=c.y<=mx.y and mn.z<=c.z<=mx.z]
        cand_set=set(cand)
    # nearest to ends
    def nearest(w):
        best=None; bd=1e9
        for i in cand:
            d=(nrest[i]-w).length
            if d<bd: bd=d; best=i
        return best, bd
    s,ds=nearest(w0); t,dt=nearest(w1)
    if s is None or t is None:
        log('  crease: no cand'); return [w0,w1]
    # dijkstra
    dist={s:0.0}; prev={}; pq=[(0.0,s)]; seen=set()
    while pq:
        d,u=heapq.heappop(pq)
        if u in seen: continue
        seen.add(u)
        if u==t: break
        for v in nude_adj[u]:
            if v not in cand_set: continue
            nd=d+(nrest[u]-nrest[v]).length
            if nd<dist.get(v,1e18):
                dist[v]=nd; prev[v]=u; heapq.heappush(pq,(nd,v))
    if t not in prev and t!=s:
        log(f'  crease dijkstra failed s={s} t={t} cand={len(cand)}; fallback lerp+project')
        pts=[]
        for k in range(1,6):
            a=k/6.0
            mid=w0.lerp(w1,a)
            loc,idx,d=kdr.find(mid)
            pts.append(loc)
        return [w0]+pts+[w1]
    # reconstruct
    chain=[t]
    while chain[-1]!=s:
        chain.append(prev[chain[-1]])
    chain.reverse()
    world=[nrest[i] for i in chain]
    # subsample to ~4-8 mm spacing
    out=[w0]
    acc=0.0
    for a,b in zip(world, world[1:]):
        acc+=(a-b).length
        if acc>=0.005:
            out.append(b); acc=0.0
    if (out[-1]-w1).length>0.001:
        out.append(w1)
    else:
        out[-1]=w1
    return out

# ===== bmesh delete + split-fill =====
me=body.data
bm=bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
inv=mw.inverted()

def split_simple(verts):
    out=[]; stack=[]; pos={}
    for v in verts:
        if v in pos:
            i=pos[v]; cyc=stack[i:]
            if len(cyc)>=3: out.append(cyc[:])
            for u in stack[i+1:]: pos.pop(u, None)
            stack=stack[:i+1]
        else:
            pos[v]=len(stack); stack.append(v)
    return out

# record loops per component from current bmesh, then delete all, then fill
loops_info=[]  # list of (list of BMVert, label)
all_del=set()
for ci,comp in enumerate(keep_comps):
    del_faces=set(bm.faces[i] for i in comp if i<len(bm.faces))
    all_del |= del_faces
    border=set()
    for f in del_faces:
        for e in f.edges:
            n_keep=sum(1 for lf in e.link_faces if lf not in del_faces)
            n_del=sum(1 for lf in e.link_faces if lf in del_faces)
            if n_keep and n_del: border.add(e)
    v2e=defaultdict(list)
    for e in border:
        v2e[e.verts[0]].append(e); v2e[e.verts[1]].append(e)
    unused=set(border); cycles=[]
    while unused:
        e0=next(iter(unused)); unused.remove(e0)
        walk=[e0.verts[0], e0.verts[1]]; cur=e0.verts[1]
        for _ in range(100000):
            cands=[e for e in v2e[cur] if e in unused]
            if not cands: break
            e=cands[0]; unused.remove(e)
            cur=e.other_vert(cur); walk.append(cur)
            if cur==walk[0]: break
        cycles.extend(split_simple(walk))
    log(f'  H{ci} faces={len(comp)} cycles={[len(c) for c in cycles]}')
    for cyc in cycles:
        loops_info.append((cyc, f'H{ci}'))

bmesh.ops.delete(bm, geom=list(all_del), context='FACES')
# loose
loose_e=[e for e in bm.edges if not e.link_faces]
loose_v=[v for v in bm.verts if not v.link_faces]
if loose_e: bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
log(f'after delete: v={len(bm.verts)} f={len(bm.faces)} bound={sum(1 for e in bm.edges if e.is_boundary)} loose_v={len(loose_v)}')

def fill_loop(vs, tag):
    vs=[v for v in vs if v.is_valid]
    if len(vs)<3: return 0
    try:
        f=bm.faces.new(vs); f.smooth=True
        log(f'    fill {tag} n={len(vs)} as ngon')
        return 1
    except Exception as ex:
        c=sum((v.co for v in vs), Vector())/len(vs)
        loc,idx,d=kdr.find(mw@c)
        cv=bm.verts.new(inv@loc)
        ok=0
        for a,b in zip(vs, vs[1:]+vs[:1]):
            try:
                f=bm.faces.new((cv,a,b)); f.smooth=True; ok+=1
            except Exception:
                pass
        log(f'    fill {tag} n={len(vs)} fan tris={ok} ({ex})')
        return ok

# process each saved loop
for cyc, tag in loops_info:
    vs=[v for v in cyc if v.is_valid]
    if len(vs)<3:
        log(f'  {tag} loop vanished n={len(vs)}'); continue
    # classify
    cls=[]
    for v in vs:
        cls.append(vclass(v.index) if v.index>=0 and v.index<len(body.data.vertices) else 'torso')
    # After bmesh from_mesh, BMVert.index should still be the original index until we add/delete verts.
    # We deleted faces and maybe loose verts — indices of remaining verts should still match original
    # .index is the mesh index at from_mesh time and may be stale after delete. Use a safer class:
    # we stored nothing. Use closest original by... actually after delete-faces-only, vert indices
    # in bmesh are unchanged until compact. loose verts were few/zero in hanging-only (tongues).
    n_arm=sum(1 for c in cls if c=='arm'); n_tor=len(cls)-n_arm
    pts=[mw@v.co for v in vs]
    c=sum(pts, Vector())/len(pts)
    rad=max((p-c).length for p in pts)
    dn=kdr.find(c)[2]
    log(f'  {tag} n={len(vs)} arm={n_arm} tor={n_tor} rad={rad*1000:.1f} d_cent={dn*1000:.1f}')
    mixed = n_arm>=3 and n_tor>=3
    if not mixed:
        fill_loop(vs, tag+'(single-side)')
        continue
    # find transitions: places where class changes
    trans=[]  # index in vs: the first vert of a new run
    for i in range(len(vs)):
        if cls[i]!=cls[i-1]:
            trans.append(i)
    log(f'    transitions={len(trans)} at {trans} classes={[cls[i] for i in trans]}')
    if len(trans)<2:
        fill_loop(vs, tag+'(no trans, fallback)')
        continue
    # if more than 2, pick the pair of adjacent-run junctions that are closest in space
    # For 2 transitions T0,T1: one crease between vs[T0] and vs[T1]... 
    # actually the junctions are the edges between vs[i-1] and vs[i] for i in trans.
    # A crease should connect the two junction locations. Use the verts on the torso-arm boundary:
    # vs[trans[k]] and vs[trans[k]-1] are the two verts at a switch. 
    # With 2 runs, 2 switches: we want to connect switch A to switch B.
    # Use the mid-verts: for each switch i, pick vs[i] (start of new run).
    # Better: the two switches give 2 verts on one side and 2 on the other; 
    # connect vs[trans[0]] to vs[trans[1]]? That's two starts of runs.
    # The runs are vs[t0:t1] and vs[t1:]+vs[:t0]. The endpoints of run 0 are vs[t0] and vs[t1-1].
    # We need to add a path between the two endpoints that are the "inside" of the pit.
    # Both pairs (vs[t0], vs[t1-1]) wait no — we add ONE path connecting the two junction regions,
    # i.e. from switch 0 to switch 1. Use vs[t0] and vs[t1] (or the closer pairing of the 4 endpoints).
    pairs=[]
    # the two switch verts (on either side of each cut) — use the pair of run-start verts
    if len(trans)==2:
        a=vs[trans[0]]; b=vs[trans[1]]
        # also consider the pre-switch verts
        a2=vs[trans[0]-1]; b2=vs[trans[1]-1]
        # pick the geometrically closest pair among (a,b),(a,b2),(a2,b),(a2,b2)
        cands=[(a,b),(a,b2),(a2,b),(a2,b2)]
        a,b=min(cands, key=lambda p: (mw@p[0].co - mw@p[1].co).length)
    else:
        # multiple tongues: connect each consecutive trans pair that is close
        # fallback: two trans verts that are closest
        best=None; bd=1e9; ia=ib=0
        for i in range(len(trans)):
            for j in range(i+1,len(trans)):
                d=(mw@vs[trans[i]].co - mw@vs[trans[j]].co).length
                if d<bd:
                    bd=d; ia=trans[i]; ib=trans[j]
        a,b=vs[ia],vs[ib]
    d_ab=(mw@a.co - mw@b.co).length
    log(f'    crease ends d={d_ab*1000:.1f}mm')
    path_w=crease_path_world(mw@a.co, mw@b.co)
    log(f'    crease path points={len(path_w)}')
    # create intermediate verts (skip ends, they are a and b)
    mid_vs=[]
    for pw in path_w[1:-1]:
        mid_vs.append(bm.verts.new(inv@pw))
    crease=[a]+mid_vs+[b]
    # two loops: walk vs from a to b along original, plus reverse crease;
    # and the other way, plus reverse crease.
    # find indices of a,b in vs
    try:
        ia=vs.index(a); ib=vs.index(b)
    except ValueError:
        log('    crease ends not both on loop; fallback fill')
        fill_loop(vs, tag+'(ends missing)')
        continue
    # path A: vs from ia to ib (forward), then crease from b back to a
    def along(vs, i, j):
        # inclusive i -> j forward
        out=[]
        k=i
        while True:
            out.append(vs[k])
            if k==j: break
            k=(k+1)%len(vs)
            if k==i: break
        return out
    loop1=along(vs, ia, ib) + list(reversed(mid_vs))
    loop2=along(vs, ib, ia) + mid_vs
    # drop duplicate ends if mid empty: loop1 = vs[ia..ib] + (empty) — that's just a chain, need mid or direct edge
    # if no mid verts, the loops close via the single edge a-b which is implicit in faces.new if we include a...b and b...a
    fill_loop(loop1, tag+'.side1')
    fill_loop(loop2, tag+'.side2')

# leftover boundary?
bm.edges.ensure_lookup_table()
left=[e for e in bm.edges if e.is_boundary]
log(f'bound after crease fills={len(left)}')
if left:
    try:
        ret=bmesh.ops.holes_fill(bm, edges=left, sides=0)
        log(f'  holes_fill +{len(ret.get("faces") or [])}')
    except Exception as ex:
        log(f'  holes_fill {ex}')

ng=[f for f in bm.faces if f.is_valid and len(f.verts)>4]
if ng:
    try:
        bmesh.ops.triangulate(bm, faces=ng)
        log(f'triangulated {len(ng)} n-gons')
    except Exception as ex:
        log(f'triangulate {ex}')
try:
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.is_valid])
except Exception as ex:
    log(f'recalc {ex}')

bm.to_mesh(me); me.update(); bm.free()

bpy.context.view_layer.objects.active=body
for o in bpy.data.objects:
    o.select_set(o is body)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.mesh.fill_holes(sides=0)
except Exception as ex:
    log(f'bpy fill_holes {ex}')
try:
    bpy.ops.mesh.normals_make_consistent(inside=False)
except Exception as ex:
    log(f'normals {ex}')
bpy.ops.object.mode_set(mode='OBJECT')

bm=bmesh.new(); bm.from_mesh(me)
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
vol=0
try: vol=bm.calc_volume()
except Exception: pass
log(f'post-fill v={len(bm.verts)} f={len(bm.faces)} bound={bound} nonman={nonman} vol={vol:.6f}')
bm.free()

# ===== narrow shrinkwrap: thigh bumps + leftover shoulder far + new verts =====
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
mw=body.matrix_world; inv=mw.inverted()
now=[mw@v.co for v in body.data.vertices]
new_verts=[v.index for v in body.data.vertices if not any(
    body.vertex_groups[g.group].name.startswith('mixamorig:') for g in v.groups)]
log(f'unweighted/new={len(new_verts)}')
hand_idx={g.index for g in body.vertex_groups if 'Hand' in g.name}
PROTECTED2=set()
for v in body.data.vertices:
    w=mw@v.co
    if w.z>=0.845: PROTECTED2.add(v.index); continue
    hw=sum(g.weight for g in v.groups if g.group in hand_idx)
    if hw>0.45 and w.z<0.60: PROTECTED2.add(v.index)

# refresh kd in case
kdr2=build_kd(eval_world_co(nude))
shrink_w=[0.0]*len(body.data.vertices)
for i,w in enumerate(now):
    if i in PROTECTED2: continue
    d=kdr2.find(w)[2]
    sh=in_shoulder_armpit(w); th=in_thigh_flap(w)
    if i in new_verts and 0.38<=w.z<=0.845:
        shrink_w[i]=1.0; continue
    if not (sh or th): continue
    if d>=0.005:
        shrink_w[i]=max(shrink_w[i], 1.0 if d>=0.008 else (d-0.005)/0.003)
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
add={}
for i,w in enumerate(shrink_w):
    if w<=0: continue
    for j in adj[i]:
        if j not in PROTECTED2:
            add[j]=max(add.get(j,0), w*0.45)
for j,wt in add.items():
    shrink_w[j]=max(shrink_w[j], wt)
log(f'shrink verts={sum(1 for w in shrink_w if w>0)}')

if 'm12_shrink' in body.vertex_groups:
    body.vertex_groups.remove(body.vertex_groups['m12_shrink'])
vg=body.vertex_groups.new(name='m12_shrink')
for i,w in enumerate(shrink_w):
    if w>0: vg.add([i], float(w), 'REPLACE')
for mod in list(body.modifiers):
    if mod.name.startswith('m12_'): body.modifiers.remove(mod)
sw=body.modifiers.new('m12_sw','SHRINKWRAP')
sw.target=nude; sw.wrap_method='NEAREST_SURFACEPOINT'; sw.wrap_mode='ON_SURFACE'
sw.offset=0.0003; sw.vertex_group='m12_shrink'
sw.use_negative_direction=True; sw.use_positive_direction=True
bpy.context.view_layer.objects.active=body
try:
    bpy.ops.object.modifier_apply(modifier='m12_sw'); log('shrinkwrap applied')
except Exception as ex:
    log(f'apply {ex}')
    dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg)
    if ev.data and len(ev.data.vertices)==len(body.data.vertices):
        for i,v in enumerate(body.data.vertices):
            v.co=ev.data.vertices[i].co.copy()
        if sw.name in body.modifiers: body.modifiers.remove(sw)

# mild relax+resnap
kd_n=kdr2
cos=[v.co.copy() for v in body.data.vertices]
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
for it in range(3):
    new=cos[:]
    for i,w in enumerate(shrink_w):
        if w<=0 or not adj[i]: continue
        avg=sum((cos[j] for j in adj[i]), Vector())/len(adj[i])
        blended=cos[i].lerp(avg, 0.25*w)
        world=mw@blended
        loc,idx,d=kd_n.find(world)
        world2=loc+((world-loc).normalized()*0.0003 if d>1e-8 else Vector((0,0,0)))
        new[i]=blended.lerp(inv@world2, 0.65*w)
    cos=new
for i,c in enumerate(cos):
    body.data.vertices[i].co=c
body.data.update()
log('relax+resnap done')

# weights
bone_idx={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
part_body=body.vertex_groups.get('_part_body')
unw=[v.index for v in body.data.vertices if not any(g.group in bone_idx and g.weight>0 for g in v.groups)]
log(f'missing weights={len(unw)}')
for _ in range(8):
    still=[]
    for i in unw:
        acc=defaultdict(float); wsum=0.0
        for j in adj[i]:
            for g in body.data.vertices[j].groups:
                if g.group in bone_idx and g.weight>0:
                    acc[g.group]+=g.weight; wsum+=g.weight
        if wsum<=0: still.append(i); continue
        items=sorted(((gid,wt/wsum) for gid,wt in acc.items()), key=lambda t:-t[1])[:4]
        s=sum(wt for _,wt in items) or 1
        for g in list(body.data.vertices[i].groups):
            if g.group in bone_idx: body.vertex_groups[g.group].remove([i])
        for gid,wt in items:
            body.vertex_groups[gid].add([i], wt/s, 'REPLACE')
        if part_body: part_body.add([i],1.0,'REPLACE')
    unw=still
    if not still: break
log(f'still unw={len(unw)}')
over=0
for v in body.data.vertices:
    infl=[(g.group,g.weight) for g in v.groups if g.group in bone_idx and g.weight>0]
    if len(infl)>4:
        over+=1; infl.sort(key=lambda t:-t[1])
        keep,drop=infl[:4],infl[4:]; s=sum(w for _,w in keep) or 1
        for gid,_ in drop: body.vertex_groups[gid].remove([v.index])
        for gid,w in keep: body.vertex_groups[gid].add([v.index], w/s, 'REPLACE')
log(f'clamped >4 were {over}')

# UVs
uv=body.data.uv_layers.active
if uv:
    vert_uv=defaultdict(list); bad=[]
    for p in body.data.polygons:
        uvs=[uv.data[li].uv.copy() for li in p.loop_indices]
        area=abs((uvs[1]-uvs[0]).cross(uvs[2]-uvs[0])) if len(uvs)>=3 else 0
        if area<=1e-12 or all(u.length<1e-8 for u in uvs):
            bad.append(p)
        else:
            for li in p.loop_indices:
                vert_uv[body.data.loops[li].vertex_index].append(uv.data[li].uv.copy())
    slot=0
    for p in bad:
        uvs=[]; missing=False
        for li in p.loop_indices:
            vi=body.data.loops[li].vertex_index
            if vert_uv[vi]:
                uvs.append(sum(vert_uv[vi], Vector((0,0)))/len(vert_uv[vi]))
            else:
                missing=True; uvs.append(None)
        if not missing:
            for li,u in zip(p.loop_indices,uvs): uv.data[li].uv=u
        else:
            bu=0.025+(slot%40)*0.0015; bv=0.862+(slot//40)*0.0015; slot+=1
            tris=[(0,0),(0.0008,0),(0,0.0008)]
            for k,li in enumerate(p.loop_indices):
                a,b=tris[k%3]
                uv.data[li].uv=Vector((bu+a,bv+b))
                vert_uv[body.data.loops[li].vertex_index].append(uv.data[li].uv.copy())
    log(f'fixed {len(bad)} bad UVs')
for p in body.data.polygons: p.use_smooth=True

bm=bmesh.new(); bm.from_mesh(body.data)
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
vol=0
try: vol=bm.calc_volume()
except Exception: pass
bm.free()
zs=[(body.matrix_world@v.co).z for v in body.data.vertices]
log(f'validate v={len(body.data.vertices)} f={len(body.data.polygons)} bound={bound} nonman={nonman} vol={vol:.6f} z={min(zs):.3f}:{max(zs):.3f}')

now=[body.matrix_world@v.co for v in body.data.vertices]
dsh=[kd_n.find(c)[2] for c in now if in_shoulder_armpit(c)]
dth=[kd_n.find(c)[2] for c in now if in_thigh_flap(c)]
if dsh: log(f'post shoulder mean={sum(dsh)/len(dsh)*1000:.2f} max={max(dsh)*1000:.2f} >8={sum(1 for d in dsh if d>0.008)}')
if dth: log(f'post thigh mean={sum(dth)/len(dth)*1000:.2f} max={max(dth)*1000:.2f} >8={sum(1 for d in dth if d>0.008)}')

def max_stretch(keys):
    clear_pose(arm); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    restL={}
    for p in ev.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs,vs[1:]+vs[:1]):
            e=(min(a,b),max(a,b))
            if e not in restL:
                restL[e]=(mw@verts[a].co-mw@verts[b].co).length
    apply_keys(arm, keys)
    dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    best=0; ba=bb=be=None
    for e,L0 in restL.items():
        if L0<1e-8: continue
        a,b=e; g=(mw@verts[a].co-mw@verts[b].co).length-L0
        if g>best:
            best=g; be=e; ba=mw@verts[a].co; bb=mw@verts[b].co
    clear_pose(arm)
    return best,be,ba,bb
g,e,ba,bb=max_stretch(AU)
log(f'arms-up stretch {g*1000:.1f}mm edge={e} at {tuple(round(x,4) for x in ba) if ba else None} -- {tuple(round(x,4) for x in bb) if bb else None}')

# clay previews
mat_store=list(body.data.materials)
matc=bpy.data.materials.new('m12_clay_a5'); matc.use_nodes=True; nt=matc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled')
bsdf.inputs['Base Color'].default_value=(0.72,0.70,0.68,1)
bsdf.inputs['Roughness'].default_value=0.55
out=nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
body.data.materials.clear(); body.data.materials.append(matc)
for o in bpy.data.objects:
    if o.type=='MESH' and o!=body: o.hide_render=True
for name in ('m12cam','m12L','m12L2'):
    o=bpy.data.objects.get(name)
    if o: bpy.data.objects.remove(o, do_unlink=True)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples=4
sc.render.film_transparent=False; sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
if sc.world is None:
    w=bpy.data.worlds.new('we12'); sc.world=w
sc.world.color=(0.42,0.42,0.44)
L=bpy.data.objects.new('m12L', bpy.data.lights.new('m12L','SUN')); L.data.energy=3.0; L.rotation_euler=(0.8,0,2.5); sc.collection.objects.link(L)
L2=bpy.data.objects.new('m12L2', bpy.data.lights.new('m12L2','SUN')); L2.data.energy=1.1; L2.rotation_euler=(1.0,0,-0.8); sc.collection.objects.link(L2)
cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam')); sc.collection.objects.link(cam); sc.camera=cam

def shot(path, tgt, off, keys=None, lens=70, resy=700):
    sc.render.resolution_y=resy; sc.render.resolution_x=600 if resy==700 else resy
    apply_keys(arm, keys or [])
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log(f'  render {os.path.basename(path)}')
    clear_pose(arm)

shot(os.path.join(PRE,'a5_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'a5_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(os.path.join(PRE,'a5_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'a5_shoulder_up.png'), (0,0.02,0.78),(0,0.90,0.10), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a5_armpit_L_up.png'), (-0.10,0.00,0.76),(0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a5_armpit_R_up.png'), (0.08,0.00,0.76),(-0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a5_thigh.png'), (-0.10,0.02,0.44),(0.05,0.55,0.12), lens=50, resy=600)
shot(os.path.join(PRE,'a5_back.png'), (0,0,0.90),(0,-2.55,0.12))

body.data.materials.clear()
for m in mat_store: body.data.materials.append(m)
for o in list(bpy.data.objects):
    if o.name.startswith('NUDE_'):
        bpy.data.objects.remove(o, do_unlink=True)
try:
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
except Exception:
    pass
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log(f'saved {OUT}')
print('M12A5_DONE')
