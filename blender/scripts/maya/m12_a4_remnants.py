"""M12.A4 — simple-cycle fill, hanging-only web delete.
Record attachment loops BEFORE deleting web faces; delete loose web verts;
fill the saved loops. Thigh/solid lumps: shrinkwrap only (narrow).
"""
import bpy, bmesh, os, math
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
from collections import defaultdict, Counter

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_src.blend')
OUT=os.path.join(WORK,'m12_a4.blend')
PRE=os.path.join(WORK,'preview')
NUDE_GLB='/workspace/drive_nov15/ex/Maya-Nude.glb'
UW_GLB='/workspace/drive_nov15/ex/Maya-Underwear.glb'
os.makedirs(PRE, exist_ok=True)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12.A4 remnants (simple cycles, hanging-only) ---\n')
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
log(f'opened src v={len(body.data.vertices)} f={len(body.data.polygons)}')

before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=NUDE_GLB)
nude=None; nude_arm=None
for o in list(bpy.data.objects):
    if o in before: continue
    o.name='NUDE_'+o.name
    if o.type=='MESH' and 'retopo' in o.name.lower(): nude=o
    elif o.type=='ARMATURE': nude_arm=o
    else:
        if o.type=='MESH': o.hide_set(True)
        o.hide_render=True
nude.hide_render=True
before2=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=UW_GLB)
straps=[]; rm=[]
for o in list(bpy.data.objects):
    if o in before2: continue
    if o.type=='MESH' and any(s in o.name for s in ('Strap','Bra','Pantie')):
        o.name='UW_'+o.name; straps.append(o); o.hide_render=True
    else: rm.append(o)
for o in rm:
    try: bpy.data.objects.remove(o, do_unlink=True)
    except Exception: pass
log(f'nude={nude.name} straps={[s.name for s in straps]}')

AU=[('LeftArm',(-80,0,0)),('RightArm',(80,0,0)),('LeftShoulder',(-10,0,0)),('RightShoulder',(10,0,0))]

def clear_pose(a):
    for b in a.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)

def apply_keys(a, keys):
    clear_pose(a)
    for n,eu in keys:
        bn='mixamorig:'+n if not n.startswith('mixamorig:') else n
        if bn in a.pose.bones:
            pb=a.pose.bones[bn]; pb.rotation_mode='XYZ'
            pb.rotation_euler=[math.radians(x) for x in eu]
    bpy.context.view_layer.update()

def eval_world_co(obj):
    dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg); mw=ev.matrix_world
    if ev.data and len(ev.data.vertices)==len(obj.data.vertices):
        return [mw@v.co.copy() for v in ev.data.vertices]
    mesh=ev.to_mesh(); cos=[mw@v.co.copy() for v in mesh.vertices]; ev.to_mesh_clear(); return cos

def build_kd(cs):
    kd=kdtree.KDTree(len(cs))
    for i,c in enumerate(cs): kd.insert(c,i)
    kd.balance(); return kd

part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
vert_part=['']*len(body.data.vertices)
for v in body.data.vertices:
    best=''; bw=-1
    for g in v.groups:
        if g.group in part_idx and g.weight>bw:
            bw=g.weight; best=part_idx[g.group]
    vert_part[v.index]=best
PROTECTED=set(); mw=body.matrix_world
for v in body.data.vertices:
    w=mw@v.co; p=vert_part[v.index]
    if w.z>=0.845 or any(k in p for k in ('head','braid','hand','cuff')):
        PROTECTED.add(v.index)

clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
m11_rest=eval_world_co(body); nude_rest=eval_world_co(nude)
kd_rest=build_kd(nude_rest)
dist_rest=[kd_rest.find(c)[2] for c in m11_rest]
apply_keys(arm, AU); apply_keys(nude_arm, AU)
m11_up=eval_world_co(body); nude_up=eval_world_co(nude)
kd_up=build_kd(nude_up)
dist_up=[kd_up.find(c)[2] for c in m11_up]
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()

def in_shoulder_armpit(w):
    x,y,z=w
    if z<0.655 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False
    if abs(x)<0.035 and y>0.02: return False
    return True

def in_thigh_flap(w):
    x,y,z=w
    if z<0.390 or z>0.510 or abs(x)<0.075 or y<-0.04 or y>0.08: return False
    return True

strap_kds=[]
for s in straps:
    cs=[s.matrix_world@v.co for v in s.data.vertices]
    kd=kdtree.KDTree(len(cs))
    for i,c in enumerate(cs): kd.insert(c,i)
    kd.balance(); strap_kds.append(kd)

def near_strap(w, tol=0.016):
    return any(kd.find(w)[2]<=tol for kd in strap_kds)

core=set(); reasons=Counter()
for i,w in enumerate(m11_rest):
    if i in PROTECTED: continue
    dr,du=dist_rest[i],dist_up[i]
    sh,th=in_shoulder_armpit(w),in_thigh_flap(w)
    tag=None
    if sh and (dr>=0.008 or du>=0.014): tag='shoulder_far'
    elif sh and near_strap(w) and (dr>=0.005 or du>=0.010): tag='strap_near'
    elif th and (dr>=0.007 or du>=0.010): tag='thigh_far'
    elif sh and du>=0.018 and dr>=0.004: tag='armpit_web_up'
    if tag: core.add(i); reasons[tag]+=1
log(f'core={len(core)} {dict(reasons)}')

adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
grow=set(core)
for _ in range(2):
    add=set()
    for i in grow:
        for j in adj[i]:
            if j in PROTECTED or j in grow: continue
            w=m11_rest[j]
            if (in_shoulder_armpit(w) or in_thigh_flap(w) or near_strap(w,0.020)) and (dist_rest[j]>=0.003 or dist_up[j]>=0.006):
                add.add(j)
    grow |= add
log(f'grown={len(grow)}')

me=body.data; me.update()
bm_w=bmesh.new(); bm_w.from_mesh(me)
for v in bm_w.verts: v.co = mw@v.co
bvh=BVHTree.FromBMesh(bm_w, epsilon=1e-7)
imat=mw.inverted().transposed().to_3x3()
wnor=[(imat@v.normal).normalized() for v in me.vertices]
thin=set()
for i in grow:
    n=wnor[i]; o=m11_rest[i]
    for sign in (1,-1):
        loc,nrm,idx,d=bvh.ray_cast(o+n*(sign*0.0015), n*sign, 0.008)
        if loc is not None and 0.0012<d<0.0075:
            thin.add(i); break
bm_w.free()
log(f'thin={len(thin)}')

faces_del=set()
# 1) strictly hanging webs in arms-up
for p in me.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs): continue
    cr=sum((m11_rest[v] for v in vs), Vector())/len(vs)
    if not in_shoulder_armpit(cr): continue
    n_g=sum(1 for v in vs if v in grow)
    cu=sum((m11_up[v] for v in vs), Vector())/len(vs)
    d_up=kd_up.find(cu)[2]
    if d_up>=0.016 and n_g>=2:
        faces_del.add(p.index)
# 2) flood through adjacent thin/far faces so the cut reaches the body
changed=True
allp=list(me.polygons)
# face adjacency
fadj=defaultdict(set)
e2f=defaultdict(list)
for p in me.polygons:
    for a,b in zip(p.vertices, list(p.vertices)[1:]+list(p.vertices)[:1]):
        e2f[(min(a,b),max(a,b))].append(p.index)
for e,fs in e2f.items():
    for a in fs:
        for b in fs:
            if a!=b: fadj[a].add(b)
while changed:
    changed=False
    for fi in list(faces_del):
        for fj in fadj[fi]:
            if fj in faces_del: continue
            p=me.polygons[fj]
            vs=list(p.vertices)
            if any(v in PROTECTED for v in vs): continue
            cr=sum((m11_rest[v] for v in vs), Vector())/len(vs)
            if not in_shoulder_armpit(cr): continue
            n_t=sum(1 for v in vs if v in thin)
            n_g=sum(1 for v in vs if v in grow)
            d_rest=kd_rest.find(cr)[2]
            cu=sum((m11_up[v] for v in vs), Vector())/len(vs)
            d_up=kd_up.find(cu)[2]
            if (n_t>=2 and n_g>=2 and d_rest>=0.004) or d_up>=0.012:
                faces_del.add(fj); changed=True
log(f'web faces (hanging+flood)={len(faces_del)}')

# ===== delete using saved attachment loops =====
bm=bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
del_faces=set(bm.faces[i] for i in faces_del)
# border edges: one del face, one keep face
border_e=[]
for f in del_faces:
    for e in f.edges:
        n_keep=sum(1 for lf in e.link_faces if lf not in del_faces)
        n_del=sum(1 for lf in e.link_faces if lf in del_faces)
        if n_keep>=1 and n_del>=1:
            border_e.append(e)
border_e=list(set(border_e))
log(f'attachment/border edges={len(border_e)}')

# decompose border into SIMPLE cycles (even-degree Eulerian; split figure-8s)
v2be=defaultdict(list)
for e in border_e:
    v2be[e.verts[0]].append(e); v2be[e.verts[1]].append(e)
deg=Counter(len(v2be[v]) for v in v2be)
log(f'border vert degrees={dict(deg)}')
odd=[v for v,es in v2be.items() if len(es)%2]
log(f'odd-degree border verts={len(odd)}')

def split_simple(verts):
    # verts is a walk, may or may not close
    out=[]
    stack=[]; pos={}
    for v in verts:
        if v in pos:
            i=pos[v]
            cyc=stack[i:]  # starts with v, goes to just before repeat
            if len(cyc)>=3:
                out.append(cyc[:])
            for u in stack[i+1:]:
                pos.pop(u, None)
            stack=stack[:i+1]
        else:
            pos[v]=len(stack)
            stack.append(v)
    return out

unused=set(border_e)
simple=[]
while unused:
    e0=next(iter(unused))
    unused.remove(e0)
    walk=[e0.verts[0], e0.verts[1]]
    cur=e0.verts[1]
    guard=0
    while guard<100000:
        guard+=1
        cands=[e for e in v2be[cur] if e in unused]
        if not cands:
            break
        e=cands[0]; unused.remove(e)
        cur=e.other_vert(cur)
        walk.append(cur)
        if cur==walk[0]:
            break
    got=split_simple(walk)
    simple.extend(got)
# unique-ify by frozenset of verts+length
uniq=[]; seen=set()
for cyc in simple:
    key=(len(cyc), frozenset(cyc))
    if key in seen: continue
    seen.add(key); uniq.append(cyc)
loops=[(cyc, True) for cyc in uniq]
log(f'simple attachment loops: {len(loops)} sizes={[len(c) for c,_ in loops]}')

# delete web faces, then loose verts/edges (interior of webs)
bmesh.ops.delete(bm, geom=list(del_faces), context='FACES')
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
loose_v=[v for v in bm.verts if not v.link_faces]
loose_e=[e for e in bm.edges if not e.link_faces]
log(f'loose verts={len(loose_v)} loose edges={len(loose_e)}')
if loose_e:
    bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
if loose_v:
    # don't delete border verts (they still have keep faces... loose shouldn't include them)
    bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
log(f'after delete+loose: v={len(bm.verts)} f={len(bm.faces)} bound={bound} nonman={nonman}')

# fill saved closed loops (skip invalid verts)
nfill=0; nfan=0
inv=mw.inverted()
for loop,closed in loops:
    vs=[v for v in loop if v.is_valid]
    if len(vs)<3: 
        log(f'  skip loop remaining {len(vs)}')
        continue
    # try as a single face (ok if planar-ish; we'll triangulate later if needed)
    if closed and len(vs)==len(loop):
        try:
            f=bm.faces.new(vs); f.smooth=True; nfill+=1
            continue
        except Exception as ex:
            log(f'  faces.new n={len(vs)} failed: {ex}')
    # fan from centroid projected onto nude
    c=sum((v.co for v in vs), Vector())/len(vs)
    loc,idx,d=kd_rest.find(mw@c)
    cv=bm.verts.new(inv@loc)
    ok=0; fail=0
    chain=vs if not closed else vs
    # ensure closed fan
    pairs=list(zip(chain, chain[1:]+([chain[0]] if closed or (chain[0] is not chain[-1]) else [])))
    if closed:
        pairs=list(zip(vs, vs[1:]+vs[:1]))
    for a,b in pairs:
        if not a.is_valid or not b.is_valid: continue
        if a==b: continue
        try:
            f=bm.faces.new((cv,a,b)); f.smooth=True; ok+=1
        except Exception:
            fail+=1
    nfan+=ok
    log(f'  fan n={len(vs)} closed={closed} tris={ok} fail={fail}')
log(f'filled nfill={nfill} nfan_tris={nfan}')

# any remaining boundary? try triangle_fill / holes_fill / bpy
bm.edges.ensure_lookup_table()
left=[e for e in bm.edges if e.is_boundary]
log(f'bound after saved-loop fill={len(left)}')
if left:
    try:
        ret=bmesh.ops.holes_fill(bm, edges=left, sides=0)
        log(f'  holes_fill +{len(ret.get("faces") or [])}')
    except Exception as ex:
        log(f'  holes_fill {ex}')
    try:
        left=[e for e in bm.edges if e.is_valid and e.is_boundary]
        if left:
            ret=bmesh.ops.triangle_fill(bm, use_beauty=True, edges=left)
            log(f'  triangle_fill +{len(ret.get("faces") or [])}')
    except Exception as ex:
        log(f'  triangle_fill {ex}')

# triangulate any n-gons from faces.new so later ops are happier
try:
    ng=[f for f in bm.faces if len(f.verts)>4]
    if ng:
        bmesh.ops.triangulate(bm, faces=ng)
        log(f'triangulated {len(ng)} n-gons')
except Exception as ex:
    log(f'triangulate {ex}')

try:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
except Exception as ex:
    log(f'recalc {ex}')

bm.to_mesh(me); me.update(); bm.free()

# bpy fill_holes as backup
bpy.context.view_layer.objects.active=body
for o in bpy.data.objects:
    o.select_set(o is body)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.mesh.fill_holes(sides=0)
    log('bpy fill_holes ok')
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
log(f'post-fill validate: v={len(bm.verts)} f={len(bm.faces)} bound={bound} nonman={nonman} vol={vol:.6f}')
if bound:
    # dump leftover bound vert positions
    bverts=[v for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
    log(f'  leftover bound verts={len(bverts)}')
    for v in bverts[:20]:
        w=mw@v.co
        log(f'    ({w.x:.3f},{w.y:.3f},{w.z:.3f})')
bm.free()

# ===== shrinkwrap bumps + new caps, NARROW =====
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
mw=body.matrix_world; inv=mw.inverted()
now=[mw@v.co for v in body.data.vertices]
new_verts=[v.index for v in body.data.vertices if not any(
    body.vertex_groups[g.group].name.startswith('mixamorig:') for g in v.groups)]
log(f'unweighted={len(new_verts)}')
hand_idx={g.index for g in body.vertex_groups if 'Hand' in g.name}
PROTECTED2=set()
for v in body.data.vertices:
    w=mw@v.co
    if w.z>=0.845: PROTECTED2.add(v.index); continue
    hw=sum(g.weight for g in v.groups if g.group in hand_idx)
    if hw>0.45 and w.z<0.60: PROTECTED2.add(v.index)

shrink_w=[0.0]*len(body.data.vertices)
for i,w in enumerate(now):
    if i in PROTECTED2: continue
    d=kd_rest.find(w)[2]
    sh,th=in_shoulder_armpit(w), in_thigh_flap(w)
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
        log('copied eval coords')

# mild relax+resnap
kd_n=build_kd(eval_world_co(nude))
mw=body.matrix_world; inv=mw.inverted()
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
cos=[v.co.copy() for v in body.data.vertices]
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
    rest={}
    for p in ev.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs,vs[1:]+vs[:1]):
            e=(min(a,b),max(a,b))
            if e not in rest:
                rest[e]=(mw@verts[a].co-mw@verts[b].co).length
    apply_keys(arm, keys)
    dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    best=0; ba=bb=be=None
    for e,L0 in rest.items():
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
matc=bpy.data.materials.new('m12_clay_a4'); matc.use_nodes=True; nt=matc.node_tree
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

shot(os.path.join(PRE,'a4_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'a4_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(os.path.join(PRE,'a4_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'a4_shoulder_up.png'), (0,0.02,0.78),(0,0.90,0.10), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a4_armpit_L_up.png'), (-0.10,0.00,0.76),(0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a4_armpit_R_up.png'), (0.08,0.00,0.76),(-0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a4_thigh.png'), (-0.10,0.02,0.44),(0.05,0.55,0.12), lens=50, resy=600)
shot(os.path.join(PRE,'a4_back.png'), (0,0,0.90),(0,-2.55,0.12))

body.data.materials.clear()
for m in mat_store: body.data.materials.append(m)
for o in list(bpy.data.objects):
    if o.name.startswith('NUDE_') or o.name.startswith('UW_'):
        bpy.data.objects.remove(o, do_unlink=True)
try:
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
except Exception:
    pass
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log(f'saved {OUT}')
print('M12A4_DONE')
