"""M12.A2 — rerun remnant repair from M11 src.
Thigh/solid lumps: shrinkwrap only (narrow). Armpit/sleeve webs: delete thin hanging
faces only, robust-fill holes, shrinkwrap new caps. Keep head/hands/cuffs. Target bound=0.
"""
import bpy, bmesh, os, json, math, gc
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
from collections import defaultdict, Counter

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_src.blend')
OUT_BLEND=os.path.join(WORK,'m12_a2.blend')
PRE=os.path.join(WORK,'preview')
NUDE_GLB='/workspace/drive_nov15/ex/Maya-Nude.glb'
UW_GLB='/workspace/drive_nov15/ex/Maya-Underwear.glb'
os.makedirs(PRE, exist_ok=True)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12.A2 remnants (retry, robust fill) ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
log(f'opened src v={len(body.data.vertices)} f={len(body.data.polygons)}')

# import nude
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=NUDE_GLB)
nude=None; nude_arm=None
for o in list(bpy.data.objects):
    if o in before: continue
    o.name='NUDE_'+o.name
    if o.type=='MESH' and 'retopo' in o.name.lower():
        nude=o
    elif o.type=='ARMATURE':
        nude_arm=o
    else:
        if o.type=='MESH':
            o.hide_set(True)
        o.hide_render=True
nude.hide_render=True

before2=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=UW_GLB)
straps=[]; rm=[]
for o in list(bpy.data.objects):
    if o in before2: continue
    if o.type=='MESH' and any(s in o.name for s in ('Strap','Bra','Pantie')):
        o.name='UW_'+o.name; straps.append(o); o.hide_render=True
    else:
        rm.append(o)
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
            b=a.pose.bones[bn]; b.rotation_mode='XYZ'
            b.rotation_euler=[math.radians(x) for x in eu]
    bpy.context.view_layer.update()

def eval_world_co(obj):
    dg=bpy.context.evaluated_depsgraph_get()
    ev=obj.evaluated_get(dg)
    mw=ev.matrix_world
    if ev.data and len(ev.data.vertices)==len(obj.data.vertices):
        return [mw@v.co.copy() for v in ev.data.vertices]
    mesh=ev.to_mesh()
    cos=[mw@v.co.copy() for v in mesh.vertices]
    ev.to_mesh_clear()
    return cos

def build_kd(world_cos):
    kd=kdtree.KDTree(len(world_cos))
    for i,c in enumerate(world_cos):
        kd.insert(c,i)
    kd.balance()
    return kd

def bone_head(a, name):
    pb=a.pose.bones.get(name)
    return a.matrix_world @ pb.head if pb else None

# parts
part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
vert_part=['']*len(body.data.vertices)
for v in body.data.vertices:
    best=''; bw=-1
    for g in v.groups:
        if g.group in part_idx and g.weight>bw:
            bw=g.weight; best=part_idx[g.group]
    vert_part[v.index]=best
PROTECTED=set()
mw=body.matrix_world
for v in body.data.vertices:
    w=mw@v.co
    p=vert_part[v.index]
    if w.z>=0.845 or any(k in p for k in ('head','braid','hand','cuff')):
        PROTECTED.add(v.index)
log(f'protected={len(PROTECTED)} parts={Counter(vert_part)}')

# distances
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
m11_rest=eval_world_co(body)
nude_rest=eval_world_co(nude)
kd_rest=build_kd(nude_rest)
dist_rest=[kd_rest.find(c)[2] for c in m11_rest]
apply_keys(arm, AU); apply_keys(nude_arm, AU)
m11_up=eval_world_co(body)
nude_up=eval_world_co(nude)
kd_up=build_kd(nude_up)
dist_up=[kd_up.find(c)[2] for c in m11_up]
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()

def in_shoulder_armpit(w):
    x,y,z=w
    if z<0.655 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False  # breasts
    if abs(x)<0.035 and y>0.02: return False
    return True

def in_thigh_flap(w):
    x,y,z=w
    if z<0.390 or z>0.510: return False
    if abs(x)<0.075: return False
    if y<-0.04 or y>0.08: return False
    return True

strap_kds=[]
for s in straps:
    cos=[s.matrix_world@v.co for v in s.data.vertices]
    kd=kdtree.KDTree(len(cos))
    for i,c in enumerate(cos): kd.insert(c,i)
    kd.balance(); strap_kds.append(kd)

def near_strap(w, tol=0.016):
    for kd in strap_kds:
        if kd.find(w)[2]<=tol: return True
    return False

core=set(); reasons=Counter()
for i,w in enumerate(m11_rest):
    if i in PROTECTED: continue
    dr,du=dist_rest[i],dist_up[i]
    sh,th=in_shoulder_armpit(w), in_thigh_flap(w)
    tag=None
    if sh and (dr>=0.008 or du>=0.014): tag='shoulder_far'
    elif sh and near_strap(w) and (dr>=0.005 or du>=0.010): tag='strap_near'
    elif th and (dr>=0.007 or du>=0.010): tag='thigh_far'
    elif sh and du>=0.018 and dr>=0.004: tag='armpit_web_up'
    if tag:
        core.add(i); reasons[tag]+=1
log(f'core={len(core)} {dict(reasons)}')

adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
grow=set(core)
for _ in range(2):
    add=set()
    for i in grow:
        for j in adj[i]:
            if j in PROTECTED or j in grow: continue
            w=m11_rest[j]
            if in_shoulder_armpit(w) or in_thigh_flap(w) or near_strap(w,0.020):
                if dist_rest[j]>=0.003 or dist_up[j]>=0.006:
                    add.add(j)
    grow |= add
log(f'grown={len(grow)}')

# thickness on grow verts
me=body.data; me.update()
bm_w=bmesh.new(); bm_w.from_mesh(me)
for v in bm_w.verts:
    v.co = mw @ v.co
bvh=BVHTree.FromBMesh(bm_w, epsilon=1e-7)
imat=mw.inverted().transposed().to_3x3()
wnor=[(imat @ v.normal).normalized() for v in me.vertices]
thin=set()
for i in grow:
    n=wnor[i]; o=m11_rest[i]
    for sign in (1,-1):
        loc,nrm,idx,d=bvh.ray_cast(o+n*(sign*0.0015), n*sign, 0.008)
        if loc is not None and 0.0012 < d < 0.0075:
            thin.add(i); break
bm_w.free()
log(f'thin verts={len(thin)}')

# faces to delete: hanging webs in SHOULDER only (not thigh)
faces_del=set()
for p in me.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs): continue
    cr=sum((m11_rest[v] for v in vs), Vector())/len(vs)
    if not in_shoulder_armpit(cr):
        continue
    n_g=sum(1 for v in vs if v in grow)
    n_t=sum(1 for v in vs if v in thin)
    cu=sum((m11_up[v] for v in vs), Vector())/len(vs)
    d_up=kd_up.find(cu)[2]
    d_rest=kd_rest.find(cr)[2]
    hanging = d_up>=0.014
    thin_off = n_t>=2 and d_rest>=0.005 and n_g>=2
    far_sheet = n_g>=len(vs)-0 and d_rest>=0.010 and n_t>=1
    if hanging and n_g>=2:
        faces_del.add(p.index)
    elif thin_off and (hanging or d_rest>=0.008):
        faces_del.add(p.index)
    elif far_sheet and hanging:
        faces_del.add(p.index)
log(f'web faces to delete (shoulder only): {len(faces_del)}')

# bump verts: grow verts not exclusively on deleted faces, plus thigh, for shrinkwrap
# (computed after delete by distance)

# ========== DELETE + FILL ==========
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
del_faces=[bm.faces[i] for i in faces_del if i < len(bm.faces)]
log(f'deleting {len(del_faces)} faces')
if del_faces:
    bmesh.ops.delete(bm, geom=del_faces, context='FACES')
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
log(f'bound after delete={sum(1 for e in bm.edges if e.is_boundary)} nonman={sum(1 for e in bm.edges if not e.is_manifold)}')

def extract_cycles(bm):
    bedges=[e for e in bm.edges if e.is_boundary]
    v2e=defaultdict(list)
    for e in bedges:
        v2e[e.verts[0]].append(e); v2e[e.verts[1]].append(e)
    used=set(); cycles=[]
    # start from degree-2 verts first
    starts=sorted(bedges, key=lambda e: (min(len(v2e[e.verts[0]]), len(v2e[e.verts[1]])), e.index))
    for e0 in starts:
        if e0 in used: continue
        loop=[e0.verts[0]]
        used.add(e0)
        cur, nxt = e0.verts[0], e0.verts[1]
        guard=0
        while nxt is not None and nxt != loop[0] and guard<10000:
            guard+=1
            loop.append(nxt)
            # pick unused boundary edge from nxt, prefer degree 2
            cands=[e for e in v2e[nxt] if e not in used]
            if not cands:
                nxt=None; break
            cands.sort(key=lambda e: len(v2e[e.other_vert(nxt)]))
            e=cands[0]; used.add(e)
            cur, nxt = nxt, e.other_vert(nxt)
        if nxt==loop[0] and len(loop)>=3:
            cycles.append(loop)
        elif len(loop)>=3:
            # open chain — still try if almost closed (first-last share an unused edge)
            for e in v2e[loop[-1]]:
                if e.other_vert(loop[-1])==loop[0]:
                    cycles.append(loop); break
    return cycles, bedges

def fill_cycles(bm, kd, mw, inv):
    cycles, bedges = extract_cycles(bm)
    log(f'  cycles={len(cycles)} sizes={[len(c) for c in cycles]} leftover_bound={len(bedges)}')
    nfill=0
    for loop in cycles:
        try:
            f=bm.faces.new(loop); f.smooth=True; nfill+=1; continue
        except Exception:
            pass
        # triangle fan from centroid projected to nude
        c=sum((v.co for v in loop), Vector())/len(loop)
        loc,idx,d=kd.find(mw@c)
        cv=bm.verts.new(inv @ loc)
        ok=0
        for a,b in zip(loop, loop[1:]+loop[:1]):
            try:
                f=bm.faces.new((cv,a,b)); f.smooth=True; ok+=1
            except Exception:
                pass
        nfill+=ok
    return nfill

inv=mw.inverted()
# try blender triangle_fill first
try:
    ret=bmesh.ops.triangle_fill(bm, use_beauty=True, edges=[e for e in bm.edges if e.is_boundary])
    log(f'triangle_fill faces={len(ret.get("faces") or [])}')
except Exception as ex:
    log(f'triangle_fill: {ex}')
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
log(f'bound after triangle_fill={sum(1 for e in bm.edges if e.is_boundary)}')

# holes_fill too
try:
    ret=bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    log(f'holes_fill faces={len(ret.get("faces") or [])}')
except Exception as ex:
    log(f'holes_fill: {ex}')

# write and use bpy fill_holes
bm.to_mesh(me); me.update()
bm.free()
bpy.context.view_layer.objects.active=body
body.select_set(True)
# deselect others
for o in bpy.data.objects:
    if o!=body: o.select_set(False)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.mesh.fill_holes(sides=0)
    log('bpy fill_holes ran')
except Exception as ex:
    log(f'bpy fill_holes: {ex}')
try:
    bpy.ops.mesh.normals_make_consistent(inside=False)
except Exception as ex:
    log(f'normals: {ex}')
bpy.ops.object.mode_set(mode='OBJECT')

# remaining holes: bmesh fan
bm=bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
for attempt in range(6):
    bound=sum(1 for e in bm.edges if e.is_boundary)
    if bound==0: break
    n=fill_cycles(bm, kd_rest, mw, inv)
    bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    # merge 2-vert slits
    slits=[]
    v2e=defaultdict(list)
    for e in bm.edges:
        if e.is_boundary:
            v2e[e.verts[0]].append(e); v2e[e.verts[1]].append(e)
    for v,es in list(v2e.items()):
        if len(es)==1:
            o=es[0].other_vert(v)
            if (v.co-o.co).length<0.004:
                try:
                    bmesh.ops.pointmerge(bm, verts=[v,o], merge_co=(v.co+o.co)/2)
                except Exception:
                    pass
    bm.edges.ensure_lookup_table()
    log(f'  fill attempt {attempt}: added~{n} bound now {sum(1 for e in bm.edges if e.is_boundary)}')
    if n==0 and sum(1 for e in bm.edges if e.is_boundary)>0:
        # last resort: collapse remaining boundary verts onto nude and merge close
        bverts=[v for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
        for v in bverts:
            loc,idx,d=kd_rest.find(mw@v.co)
            if d>0.001:
                v.co = inv @ loc
        try:
            bmesh.ops.remove_doubles(bm, verts=bverts, dist=0.0015)
        except Exception as ex:
            log(f'  remove_doubles: {ex}')
        bm.edges.ensure_lookup_table()

# kill non-manifold extra faces: if an edge has 3+ faces, drop the smallest-area face
bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
killed=0
for e in list(bm.edges):
    if not e.is_valid: continue
    fs=[f for f in e.link_faces if f.is_valid]
    if len(fs)>=3:
        fs.sort(key=lambda f: f.calc_area())
        try:
            bm.faces.remove(fs[0]); killed+=1
        except Exception:
            pass
log(f'removed {killed} overlapping faces on nonman edges')
try:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
except Exception as ex:
    log(f'recalc: {ex}')

bm.to_mesh(me); me.update(); bm.free()
bm=bmesh.new(); bm.from_mesh(me)
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
vol=0
try: vol=bm.calc_volume()
except Exception: pass
bm.free()
log(f'after fill: v={len(me.vertices)} f={len(me.polygons)} bound={bound} nonman={nonman} vol={vol:.6f}')

# ========== SHRINKWRAP bumps + new caps (NARROW) ==========
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
now=[mw@v.co for v in body.data.vertices]
# new unweighted verts
new_verts=[v.index for v in body.data.vertices if not any(
    body.vertex_groups[g.group].name.startswith('mixamorig:') for g in v.groups)]
log(f'unweighted verts={len(new_verts)}')

# rebuild protected
hand_idx={g.index for g in body.vertex_groups if 'Hand' in g.name}
PROTECTED2=set()
for v in body.data.vertices:
    w=mw@v.co
    if w.z>=0.845:
        PROTECTED2.add(v.index); continue
    hw=sum(g.weight for g in v.groups if g.group in hand_idx)
    if hw>0.45 and w.z<0.60:
        PROTECTED2.add(v.index)

shrink_w=[0.0]*len(body.data.vertices)
for i,w in enumerate(now):
    if i in PROTECTED2: continue
    d=kd_rest.find(w)[2]
    sh=in_shoulder_armpit(w); th=in_thigh_flap(w)
    if i in new_verts and 0.38<=w.z<=0.845:
        shrink_w[i]=1.0
        continue
    if not (sh or th): continue
    if d>=0.005:
        # full at 8mm, fade 5-8mm — tighter than A1
        wt=1.0 if d>=0.008 else (d-0.005)/0.003
        shrink_w[i]=max(shrink_w[i], min(1.0, wt))

# 1-ring falloff only
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
add={}
for i,w in enumerate(shrink_w):
    if w<=0: continue
    for j in adj[i]:
        if j in PROTECTED2: continue
        add[j]=max(add.get(j,0), w*0.45)
for j,wt in add.items():
    shrink_w[j]=max(shrink_w[j], wt)
n_sh=sum(1 for w in shrink_w if w>0)
log(f'shrinkwrap verts (narrow)={n_sh}')

if 'm12_shrink' in body.vertex_groups:
    body.vertex_groups.remove(body.vertex_groups['m12_shrink'])
vg=body.vertex_groups.new(name='m12_shrink')
for i,w in enumerate(shrink_w):
    if w>0: vg.add([i], float(w), 'REPLACE')

for mod in list(body.modifiers):
    if mod.name.startswith('m12_'): body.modifiers.remove(mod)
sw=body.modifiers.new('m12_sw','SHRINKWRAP')
sw.target=nude
sw.wrap_method='NEAREST_SURFACEPOINT'
sw.wrap_mode='ON_SURFACE'
sw.offset=0.0003
sw.vertex_group='m12_shrink'
sw.use_negative_direction=True
sw.use_positive_direction=True
bpy.context.view_layer.objects.active=body
try:
    bpy.ops.object.modifier_apply(modifier='m12_sw')
    log('shrinkwrap applied')
except Exception as ex:
    log(f'apply failed {ex}')
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg)
    if ev.data and len(ev.data.vertices)==len(body.data.vertices):
        for i,v in enumerate(body.data.vertices):
            v.co=ev.data.vertices[i].co.copy()
        if sw.name in body.modifiers: body.modifiers.remove(sw)
        log('copied evaluated coords')

# light relax + resnap (2 iters, mild)
nude_now=eval_world_co(nude)
kd_n=build_kd(nude_now)
inv=body.matrix_world.inverted(); mw=body.matrix_world
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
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
        world2 = loc + ((world-loc).normalized()*0.0003 if d>1e-8 else loc)
        new[i]=blended.lerp(inv@world2, 0.65*w)
    cos=new
for i,c in enumerate(cos):
    body.data.vertices[i].co=c
body.data.update()
log('relax+resnap done')

# weights for new verts
bone_gs_idx={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
part_body=body.vertex_groups.get('_part_body')
unweighted=[v.index for v in body.data.vertices if not any(g.group in bone_gs_idx and g.weight>0 for g in v.groups)]
log(f'missing bone weights={len(unweighted)}')
for _ in range(8):
    still=[]
    for i in unweighted:
        acc=defaultdict(float); wsum=0.0
        for j in adj[i]:
            for g in body.data.vertices[j].groups:
                if g.group in bone_gs_idx and g.weight>0:
                    acc[g.group]+=g.weight; wsum+=g.weight
        if wsum<=0:
            still.append(i); continue
        items=sorted(((gid,wt/wsum) for gid,wt in acc.items()), key=lambda t:-t[1])[:4]
        s=sum(wt for _,wt in items) or 1
        for g in list(body.data.vertices[i].groups):
            if g.group in bone_gs_idx:
                body.vertex_groups[g.group].remove([i])
        for gid,wt in items:
            body.vertex_groups[gid].add([i], wt/s, 'REPLACE')
        if part_body: part_body.add([i],1.0,'REPLACE')
    unweighted=still
    if not still: break
log(f'still unweighted={len(unweighted)}')

# clamp 4
over=0
for v in body.data.vertices:
    infl=[(g.group,g.weight) for g in v.groups if g.group in bone_gs_idx and g.weight>0]
    if len(infl)>4:
        over+=1
        infl.sort(key=lambda t:-t[1])
        keep,drop=infl[:4],infl[4:]
        s=sum(w for _,w in keep) or 1
        for gid,_ in drop: body.vertex_groups[gid].remove([v.index])
        for gid,w in keep: body.vertex_groups[gid].add([v.index], w/s, 'REPLACE')
log(f'clamped >4, were {over}')

# UVs for bad faces
uv=body.data.uv_layers.active
if uv:
    vert_uv=defaultdict(list)
    bad=[]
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
            for li,u in zip(p.loop_indices, uvs):
                uv.data[li].uv=u
        else:
            base_u=0.025+(slot%40)*0.0015
            base_v=0.862+(slot//40)*0.0015
            slot+=1
            tris=[(0,0),(0.0008,0),(0,0.0008)]
            for k,li in enumerate(p.loop_indices):
                a,b=tris[k%3]
                uv.data[li].uv=Vector((base_u+a, base_v+b))
                vert_uv[body.data.loops[li].vertex_index].append(uv.data[li].uv.copy())
    log(f'fixed {len(bad)} bad UV faces')

for p in body.data.polygons:
    p.use_smooth=True

# validate
bm=bmesh.new(); bm.from_mesh(body.data)
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
vol=0
try: vol=bm.calc_volume()
except Exception: pass
# leftover loop sizes
if bound:
    cycles,_=extract_cycles(bm)
    log(f'still-open cycles sizes={[len(c) for c in cycles]}')
bm.free()
zs=[(body.matrix_world@v.co).z for v in body.data.vertices]
log(f'validate: v={len(body.data.vertices)} f={len(body.data.polygons)} bound={bound} nonman={nonman} vol={vol:.6f} z={min(zs):.3f}:{max(zs):.3f}')

# distances post
now=[body.matrix_world@v.co for v in body.data.vertices]
dsh=[kd_n.find(c)[2] for c in now if in_shoulder_armpit(c)]
dth=[kd_n.find(c)[2] for c in now if in_thigh_flap(c)]
if dsh: log(f'post shoulder mean={sum(dsh)/len(dsh)*1000:.2f} max={max(dsh)*1000:.2f} >8={sum(1 for d in dsh if d>0.008)} n={len(dsh)}')
if dth: log(f'post thigh mean={sum(dth)/len(dth)*1000:.2f} max={max(dth)*1000:.2f} >8={sum(1 for d in dth if d>0.008)} n={len(dth)}')

def max_stretch(keys):
    clear_pose(arm); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    rest={}
    for p in ev.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs, vs[1:]+vs[:1]):
            e=(min(a,b),max(a,b))
            if e not in rest:
                rest[e]=(mw@verts[a].co - mw@verts[b].co).length
    apply_keys(arm, keys)
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    best=0; ba=bb=None; be=None
    for e,L0 in rest.items():
        if L0<1e-8: continue
        a,b=e
        g=(mw@verts[a].co - mw@verts[b].co).length - L0
        if g>best:
            best=g; be=e; ba=mw@verts[a].co; bb=mw@verts[b].co
    clear_pose(arm)
    return best, be, ba, bb

g,e,ba,bb=max_stretch(AU)
log(f'arms-up stretch {g*1000:.1f}mm edge={e} at {tuple(round(x,4) for x in ba) if ba else None} -- {tuple(round(x,4) for x in bb) if bb else None}')

# clay previews
mat_store=list(body.data.materials)
matc=bpy.data.materials.new('m12_clay_a2')
matc.use_nodes=True
nt=matc.node_tree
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
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples=4
sc.render.film_transparent=False
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
if sc.world is None:
    w=bpy.data.worlds.new('we12'); sc.world=w
sc.world.color=(0.42,0.42,0.44)
L=bpy.data.objects.new('m12L', bpy.data.lights.new('m12L','SUN')); L.data.energy=3.0; L.rotation_euler=(0.8,0,2.5); sc.collection.objects.link(L)
L2=bpy.data.objects.new('m12L2', bpy.data.lights.new('m12L2','SUN')); L2.data.energy=1.1; L2.rotation_euler=(1.0,0,-0.8); sc.collection.objects.link(L2)
cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam')); sc.collection.objects.link(cam); sc.camera=cam

def shot(path, tgt, off, keys=None, lens=70, resy=700):
    sc.render.resolution_y=resy
    sc.render.resolution_x=600 if resy==700 else resy
    apply_keys(arm, keys or [])
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log(f'  render {path}')
    clear_pose(arm)

shot(os.path.join(PRE,'a2_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'a2_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(os.path.join(PRE,'a2_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'a2_shoulder_up.png'), (0,0.02,0.78),(0,0.90,0.10), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a2_armpit_L_up.png'), (-0.10,0.00,0.76),(0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a2_armpit_R_up.png'), (0.08,0.00,0.76),(-0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a2_thigh.png'), (-0.10,0.02,0.44),(0.05,0.55,0.12), lens=50, resy=600)
shot(os.path.join(PRE,'a2_back.png'), (0,0,0.90),(0,-2.55,0.12))

body.data.materials.clear()
for m in mat_store:
    body.data.materials.append(m)

for o in list(bpy.data.objects):
    if o.name.startswith('NUDE_') or o.name.startswith('UW_'):
        bpy.data.objects.remove(o, do_unlink=True)
try:
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
except Exception:
    pass
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
log(f'saved {OUT_BLEND}')
print('M12A2_DONE')
