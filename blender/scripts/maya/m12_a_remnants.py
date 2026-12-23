"""M12.A — detect clothing remnants vs Maya-Nude and rebuild deltoid/armpit/thigh surfaces.
Keep topology where we can (project bumps). Delete only thin flaps/webs, then fill + shrinkwrap.
Do not touch head/braid graft or hands/cuffs.
"""
import bpy, bmesh, os, json, math, gc
from mathutils import Vector, kdtree, Matrix
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_src.blend')
OUT_BLEND=os.path.join(WORK,'m12_a.blend')
EVID='/workspace/project2/maya_repair/evidence'
NUDE_GLB='/workspace/drive_nov15/ex/Maya-Nude.glb'
UW_GLB='/workspace/drive_nov15/ex/Maya-Underwear.glb'

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

os.makedirs(WORK, exist_ok=True)
with open(LOG,'a') as f: f.write('\n--- M12.A remnants ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
log(f'opened {SRC} body v={len(body.data.vertices)} f={len(body.data.polygons)}')
parts=sorted(g.name for g in body.vertex_groups)
log('vgroups parts: '+', '.join(g for g in parts if g.startswith('_part') or 'part' in g.lower()))
log('all vgroups n='+str(len(body.vertex_groups)))

# --- import nude + underwear (straps) ---
# import into this file
before=set(bpy.data.objects[:])
bpy.ops.import_scene.gltf(filepath=NUDE_GLB)
after=set(bpy.data.objects[:])
imported=list(after-before)
nude=None; nude_arm=None; nude_braids=None
for o in imported:
    o.name='NUDE_'+o.name
    if o.type=='MESH' and 'retopo' in o.name.lower():
        nude=o
    elif o.type=='MESH' and 'braid' in o.name.lower():
        nude_braids=o
    elif o.type=='ARMATURE':
        nude_arm=o
# hide helpers
for o in imported:
    o.hide_render=True
    if o.type=='MESH' and o not in (nude,):
        o.hide_set(True)
# drop the icosphere
for o in list(imported):
    if o.type=='MESH' and 'Ico' in o.name:
        bpy.data.objects.remove(o, do_unlink=True)

before2=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=UW_GLB)
straps=[]
to_remove=[]
for o in list(bpy.data.objects):
    if o in before2:
        continue
    if o.type=='MESH' and any(s in o.name for s in ('Strap','Bra','Pantie')):
        o.name='UW_'+o.name
        straps.append(o)
        o.hide_render=True
    else:
        to_remove.append(o)
for o in to_remove:
    try:
        bpy.data.objects.remove(o, do_unlink=True)
    except ReferenceError:
        pass

log(f'nude={nude.name} v={len(nude.data.vertices)} arm={nude_arm.name if nude_arm else None}')
log(f'straps: {[o.name for o in straps]}')

def world_bbox(obj):
    mw=obj.matrix_world
    pts=[mw@Vector(c) for c in obj.bound_box]
    xs=[p.x for p in pts]; ys=[p.y for p in pts]; zs=[p.z for p in pts]
    return (min(xs),max(xs),min(ys),max(ys),min(zs),max(zs))

log(f'M11 bbox {world_bbox(body)}')
log(f'nude bbox {world_bbox(nude)}')

# rest-pose bone alignment check
def bone_head(a, name):
    pb=a.pose.bones.get(name)
    if not pb: return None
    return a.matrix_world @ pb.head

for bn in ('mixamorig:Hips','mixamorig:LeftArm','mixamorig:RightArm','mixamorig:LeftUpLeg','mixamorig:LeftHand','mixamorig:Head'):
    h1=bone_head(arm,bn); h2=bone_head(nude_arm,bn)
    if h1 and h2:
        d=(h1-h2).length
        log(f'  bone {bn} M11={tuple(round(x,4) for x in h1)} nude={tuple(round(x,4) for x in h2)} d={d*1000:.2f}mm')
    else:
        log(f'  bone {bn} missing M11={h1} nude={h2}')

# --- part classification from vertex groups ---
part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
log('part groups: '+str(part_idx))
vert_part=['']*len(body.data.vertices)
if part_idx:
    for v in body.data.vertices:
        best=''; bw=-1
        for g in v.groups:
            if g.group in part_idx and g.weight>bw:
                bw=g.weight; best=part_idx[g.group]
        vert_part[v.index]=best
else:
    # fallback: z-based + hand bones
    log('WARNING: no _part groups; using spatial fallback')
    hand_g=set()
    for g in body.vertex_groups:
        if 'Hand' in g.name or 'HandThumb' in g.name or 'ForeArm' in g.name:
            hand_g.add(g.index)
    for v in body.data.vertices:
        w=body.matrix_world@v.co
        if w.z>=0.845:
            vert_part[v.index]='_part_head'
        else:
            # heavy hand weight + z
            hw=0
            for g in v.groups:
                if g.group in hand_g:
                    hw=max(hw,g.weight)
            if hw>0.5 and w.z<0.58:
                vert_part[v.index]='_part_hand'
            else:
                vert_part[v.index]='_part_body'

from collections import Counter
log('part counts: '+str(Counter(vert_part)))

PROTECTED=set()
for i,p in enumerate(vert_part):
    if any(k in p for k in ('head','braid','hand','cuff','hair')):
        PROTECTED.add(i)
# also protect z>=0.845 always (head/neck graft)
mw=body.matrix_world
for v in body.data.vertices:
    w=mw@v.co
    if w.z>=0.845:
        PROTECTED.add(v.index)

log(f'protected verts (head/hand/cuff): {len(PROTECTED)}')

# --- helpers to get evaluated world coords ---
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
    mesh=ev.to_mesh()
    mw=ev.matrix_world
    # to_mesh may split? prefer ev.data if same count
    if ev.data and len(ev.data.vertices)==len(obj.data.vertices):
        cos=[mw@v.co.copy() for v in ev.data.vertices]
        ev.to_mesh_clear()
        return cos
    # fallback
    if len(mesh.vertices)==len(obj.data.vertices):
        cos=[mw@v.co.copy() for v in mesh.vertices]
        ev.to_mesh_clear()
        return cos
    log(f'WARNING eval vert count {len(mesh.vertices)} != {len(obj.data.vertices)} for {obj.name}; using to_mesh anyway?')
    cos=[mw@v.co.copy() for v in mesh.vertices]
    ev.to_mesh_clear()
    return cos

def build_kd(world_cos):
    kd=kdtree.KDTree(len(world_cos))
    for i,c in enumerate(world_cos):
        kd.insert(c, i)
    kd.balance()
    return kd

# REST comparison
clear_pose(arm); clear_pose(nude_arm)
bpy.context.view_layer.update()
m11_rest=eval_world_co(body)
nude_rest=eval_world_co(nude)
kd_rest=build_kd(nude_rest)
dist_rest=[]
for i,c in enumerate(m11_rest):
    loc,idx,d=kd_rest.find(c)
    dist_rest.append(d)
log(f'rest dist: mean={sum(dist_rest)/len(dist_rest)*1000:.2f}mm max={max(dist_rest)*1000:.2f}mm (incl head/hands)')

# ARMS-UP comparison
apply_keys(arm, AU)
apply_keys(nude_arm, AU)
m11_up=eval_world_co(body)
nude_up=eval_world_co(nude)
kd_up=build_kd(nude_up)
dist_up=[]
for i,c in enumerate(m11_up):
    loc,idx,d=kd_up.find(c)
    dist_up.append(d)
log(f'arms-up dist: mean={sum(dist_up)/len(dist_up)*1000:.2f}mm max={max(dist_up)*1000:.2f}mm (incl head/hands)')

# restore rest
clear_pose(arm); clear_pose(nude_arm)
bpy.context.view_layer.update()

# --- region tests in REST ---
# shoulder joints
la=bone_head(arm,'mixamorig:LeftArm')
ra=bone_head(arm,'mixamorig:RightArm')
log(f'LeftArm head {tuple(round(x,4) for x in la)} RightArm {tuple(round(x,4) for x in ra)}')

def in_shoulder_armpit(w):
    x,y,z=w
    if z<0.655 or z>0.845: return False
    # exclude breasts (forward, more medial)
    if y>0.085 and abs(x)<0.10 and z<0.755:
        return False
    # include lateral torso / deltoid / armpit / upper arm near shoulder
    # left or right of sternum
    if abs(x)<0.035 and y>0.02:
        return False  # center chest
    return True

def in_thigh_flap(w):
    x,y,z=w
    # outer thigh, mid, slightly front — the starburst was at (-0.110, 0.021, 0.434)
    if z<0.390 or z>0.510: return False
    if abs(x)<0.075: return False
    if y<-0.04 or y>0.08: return False
    return True

# strap proximity (rest)
strap_kds=[]
for s in straps:
    mw=s.matrix_world
    cos=[mw@v.co for v in s.data.vertices]
    if not cos: continue
    kd=kdtree.KDTree(len(cos))
    for i,c in enumerate(cos):
        kd.insert(c,i)
    kd.balance()
    strap_kds.append((s.name, kd))

def near_strap(w, tol=0.018):
    for name,kd in strap_kds:
        loc,idx,d=kd.find(w)
        if d<=tol:
            return name, d
    return None, 1e9

# classify
core=set()   # definite remnants
soft=set()   # falloff / maybe
reasons=defaultdict(int)
for i,w in enumerate(m11_rest):
    if i in PROTECTED:
        continue
    dr=dist_rest[i]; du=dist_up[i]
    sh=in_shoulder_armpit(w)
    th=in_thigh_flap(w)
    sn,sd=near_strap(w, 0.016)
    tag=None
    if sh and (dr>=0.008 or du>=0.014):
        tag='shoulder_far'
    elif sh and sn and (dr>=0.005 or du>=0.010):
        tag='strap_near'
    elif th and (dr>=0.007 or du>=0.010):
        tag='thigh_far'
    # also: thin-web in arms-up, even if rest is close — hanging flap
    if tag is None and sh and du>=0.018 and dr>=0.004:
        tag='armpit_web_up'
    if tag:
        core.add(i)
        reasons[tag]+=1

log(f'core remnant verts: {len(core)} reasons={dict(reasons)}')

# grow core by 1-2 rings along edges, stay in region, not protected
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
            if in_shoulder_armpit(w) or in_thigh_flap(w) or near_strap(w,0.020)[0]:
                # only grow onto verts that are still somewhat off the surface
                if dist_rest[j]>=0.003 or dist_up[j]>=0.006:
                    add.add(j)
    grow |= add
log(f'after 2-ring grow: {len(grow)}')

# connected clusters
seen=set(); clusters=[]
for s in grow:
    if s in seen: continue
    stack=[s]; comp=[]
    seen.add(s)
    while stack:
        u=stack.pop(); comp.append(u)
        for w in adj[u]:
            if w in grow and w not in seen:
                seen.add(w); stack.append(w)
    clusters.append(comp)
clusters.sort(key=len, reverse=True)
log(f'clusters: {len(clusters)} sizes={[len(c) for c in clusters[:25]]}')
kept=[]
for ci,comp in enumerate(clusters):
    pts=[m11_rest[i] for i in comp]
    xs=[p.x for p in pts]; ys=[p.y for p in pts]; zs=[p.z for p in pts]
    cx,cy,cz=sum(xs)/len(xs),sum(ys)/len(ys),sum(zs)/len(zs)
    dmax=max(max(dist_rest[i], dist_up[i]) for i in comp)
    dmean=sum(dist_rest[i] for i in comp)/len(comp)
    # drop tiny noise clusters far from any core? already grown from core
    # drop very small isolated (1-2 verts) unless very far
    if len(comp)<4 and dmax<0.012:
        continue
    kept.append(comp)
    kind='thigh' if in_thigh_flap(Vector((cx,cy,cz))) or (0.39<=cz<=0.51 and abs(cx)>0.07) else 'shoulder'
    log(f'  C{len(kept)-1} n={len(comp)} kind={kind} center=({cx:.3f},{cy:.3f},{cz:.3f}) bbox x {min(xs):.3f}:{max(xs):.3f} y {min(ys):.3f}:{max(ys):.3f} z {min(zs):.3f}:{max(zs):.3f} drest_mean={dmean*1000:.1f} dmax={dmax*1000:.1f}')

grow=set(i for c in kept for i in c)
log(f'kept remnant verts: {len(grow)} in {len(kept)} clusters')

# thickness: thin flap if a short ray along ±normal hits the mesh
# compute vert normals in rest
me=body.data
me.update()
# vertex normals via v.normal (Blender 4.2 has no calc_normals)
thin=set()
# build BVH of body in rest for raycast
from mathutils.bvhtree import BVHTree
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
# apply world
for v in bm.verts:
    v.co = mw @ v.co
bvh=BVHTree.FromBMesh(bm, epsilon=1e-7)
# vert normal in world
# invert so we can get world normals
wnor=[]
ok,rot,sc=mw.decompose()
# normal transform
imat=mw.inverted().transposed().to_3x3()
for v in me.vertices:
    wnor.append((imat @ v.normal).normalized())

for i in grow:
    n=wnor[i]; o=m11_rest[i]
    # skip along both directions, ignore self
    hit_thin=False
    for sign in (1,-1):
        origin=o + n*(sign*0.0015)
        loc,nrm,idx,d=bvh.ray_cast(origin, n*sign, 0.008)
        if loc is not None and 0.0012 < d < 0.0075:
            hit_thin=True
            break
    if hit_thin:
        thin.add(i)
log(f'thin-sheet verts in remnant set: {len(thin)} / {len(grow)}')
bm.free()

# decide faces to delete: faces with >=2 thin remnant verts, or >=3 remnant and mostly thin, or face center far in arms-up
faces_del=set()
for p in me.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs):
        continue
    n_g=sum(1 for v in vs if v in grow)
    n_t=sum(1 for v in vs if v in thin)
    if n_t>=2 and n_g>=2:
        faces_del.add(p.index)
        continue
    if n_g==len(vs) and n_t>=1:
        # all verts remnant and at least one thin
        faces_del.add(p.index)
        continue
    # hanging flap in arms-up: face center far
    if n_g>=2:
        c=sum((m11_up[v] for v in vs), Vector())/len(vs)
        loc,idx,d=kd_up.find(c)
        # and rest center not on breast
        cr=sum((m11_rest[v] for v in vs), Vector())/len(vs)
        if d>=0.020 and (in_shoulder_armpit(cr) or in_thigh_flap(cr)):
            faces_del.add(p.index)

log(f'faces marked for delete (thin/hanging): {len(faces_del)}')

# verts that will remain but are bumps (solid remnants): shrinkwrap
bump=set(grow)  # start with all remnant
# verts only in deleted faces and not on the boundary of remaining mesh will go away
# we'll compute after delete

# save detection json
json.dump({
    'grow': sorted(grow),
    'thin': sorted(thin),
    'faces_del': sorted(faces_del),
    'n_clusters': len(kept),
    'cluster_sizes': [len(c) for c in kept],
}, open(os.path.join(WORK,'m12_a_detect.json'),'w'))
log('wrote m12_a_detect.json')

# --- color preview (vertex colors) + render before repair ---
# store original coords
orig_co=[v.co.copy() for v in me.vertices]

# vertex color layer
if 'm12_rem' in me.vertex_colors:
    me.vertex_colors.remove(me.vertex_colors['m12_rem'])
vc=me.vertex_colors.new(name='m12_rem')
# loops
col_core=(1,0,0,1); col_thin=(1,1,0,1); col_grow=(1,0.4,0,1); col_ok=(0.6,0.6,0.6,1)
for p in me.polygons:
    for li in p.loop_indices:
        vi=me.loops[li].vertex_index
        if vi in thin:
            vc.data[li].color=col_thin
        elif vi in core:
            vc.data[li].color=col_core
        elif vi in grow:
            vc.data[li].color=col_grow
        else:
            vc.data[li].color=col_ok

# a simple preview material using vertex color, render front + arms-up + thigh
# we'll do this after setting a material override via nodes? easier: set viewport and use a temp material
# For Eevee: Attribute node

def ensure_cam_light():
    for o in list(bpy.data.objects):
        if o.type in {'LIGHT','CAMERA'} and not o.name.startswith('NUDE_'):
            # don't delete body etc. only leftover lights named L?
            pass
    # clean existing work cams
    for name in ('m12cam','m12L','m12L2'):
        o=bpy.data.objects.get(name)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    sc=bpy.context.scene
    sc.render.engine='BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples=4
    sc.render.film_transparent=False
    sc.view_settings.view_transform='Standard'
    sc.render.image_settings.file_format='PNG'
    sc.render.resolution_x=600; sc.render.resolution_y=700
    if sc.world is None:
        w=bpy.data.worlds.new('we12'); sc.world=w
    sc.world.color=(0.42,0.42,0.44)
    L=bpy.data.objects.new('m12L', bpy.data.lights.new('m12L','SUN')); L.data.energy=3.0; L.rotation_euler=(0.8,0,2.5); sc.collection.objects.link(L)
    L2=bpy.data.objects.new('m12L2', bpy.data.lights.new('m12L2','SUN')); L2.data.energy=1.1; L2.rotation_euler=(1.0,0,-0.8); sc.collection.objects.link(L2)
    cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam')); sc.collection.objects.link(cam); sc.camera=cam
    return cam, sc

def shot(cam, sc, path, tgt, off, keys=None, lens=70, resy=700):
    sc.render.resolution_y=resy
    sc.render.resolution_x=600 if resy==700 else resy
    apply_keys(arm, keys or [])
    # keep nude in same pose so we could show it, but it's hidden
    if nude_arm:
        apply_keys(nude_arm, keys or [])
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log(f'  render {path}')
    clear_pose(arm)
    if nude_arm: clear_pose(nude_arm)

# temp vertex-color material
mat_old=list(body.data.materials)
mat=bpy.data.materials.new('m12_detect')
mat.use_nodes=True
nt=mat.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
attr=nt.nodes.new('ShaderNodeVertexColor'); attr.layer_name='m12_rem'
em=nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value=1.0
nt.links.new(attr.outputs['Color'], em.inputs['Color'])
out=nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
body.data.materials.clear(); body.data.materials.append(mat)
# hide everything but body
for o in bpy.data.objects:
    if o.type=='MESH' and o!=body:
        o.hide_render=True

cam,sc=ensure_cam_light()
pre=os.path.join(WORK,'preview')
os.makedirs(pre, exist_ok=True)
shot(cam,sc, os.path.join(pre,'a_detect_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(cam,sc, os.path.join(pre,'a_detect_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(cam,sc, os.path.join(pre,'a_detect_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(cam,sc, os.path.join(pre,'a_detect_thigh.png'), (-0.10,0.02,0.44),(0.05,0.55,0.12), lens=50, resy=600)
shot(cam,sc, os.path.join(pre,'a_detect_back.png'), (0,0,0.90),(0,-2.55,0.12))

# restore materials for the actual repair; keep detect layer
body.data.materials.clear()
for m in mat_old:
    body.data.materials.append(m)

# ========== REPAIR ==========
log('--- applying remnant repair ---')

# 1) delete thin/hanging faces
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
# map orig index -> bm vert (indices match at this point)
del_faces=[bm.faces[i] for i in sorted(faces_del) if i < len(bm.faces)]
# only delete if we still have a reasonable amount
log(f'deleting {len(del_faces)} faces')
if del_faces:
    bmesh.ops.delete(bm, geom=del_faces, context='FACES')

bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
# boundary after delete
bound_edges=[e for e in bm.edges if e.is_boundary]
log(f'boundary edges after delete: {len(bound_edges)}')

# fill holes
if bound_edges:
    try:
        ret=bmesh.ops.holes_fill(bm, edges=bound_edges, sides=0)
        log(f'holes_fill created {len(ret.get("faces",[]) or [])} faces')
    except Exception as ex:
        log(f'holes_fill failed: {ex}')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bound2=[e for e in bm.edges if e.is_boundary]
    log(f'boundary edges after fill: {len(bound2)}')
    if bound2:
        # try fill by loops
        try:
            ret2=bmesh.ops.edgeloop_fill(bm, edges=bound2)
            log(f'edgeloop_fill created {len(ret2.get("faces",[]) or [])} faces')
        except Exception as ex:
            log(f'edgeloop_fill failed: {ex}')
        bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
        bound3=[e for e in bm.edges if e.is_boundary]
        log(f'boundary after edgeloop_fill: {len(bound3)}')
        if bound3:
            # last resort: triangle fan per leftover loop from average center
            # group leftover boundary into loops
            used=set()
            loops=[]
            bedge_adj=defaultdict(list)
            for e in bound3:
                a,b=e.verts
                bedge_adj[a].append((b,e)); bedge_adj[b].append((a,e))
            for e0 in bound3:
                if e0 in used: continue
                loop_v=[e0.verts[0]]
                used.add(e0)
                cur=e0.verts[0]; nxt=e0.verts[1]
                while nxt not in loop_v:
                    loop_v.append(nxt)
                    found=None
                    for nb,e in bedge_adj[nxt]:
                        if e not in used:
                            used.add(e); found=nb; break
                    if found is None: break
                    cur,nxt=nxt,found
                loops.append(loop_v)
            log(f'leftover loops: {len(loops)} sizes={[len(l) for l in loops]}')
            for loop_v in loops:
                if len(loop_v)<3: continue
                # close with a fan from centroid vert? or fill triangles along the loop
                # don't add a center vert if we can triangulate the loop
                try:
                    face=bm.faces.new(loop_v)
                    face.smooth=True
                except Exception:
                    # triangulate with a center
                    c=sum((v.co for v in loop_v), Vector())/len(loop_v)
                    cv=bm.verts.new(c)
                    for a,b in zip(loop_v, loop_v[1:]+loop_v[:1]):
                        try:
                            f=bm.faces.new((cv,a,b)); f.smooth=True
                        except Exception:
                            pass

bm.normal_update()
# recalc outside
try:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
except Exception as ex:
    log(f'recalc normals: {ex}')

# write back
bm.to_mesh(me)
bm.free()
me.update()
log(f'after fill: v={len(me.vertices)} f={len(me.polygons)}')

# boundary check
bm=bmesh.new(); bm.from_mesh(me)
bound=[e for e in bm.edges if e.is_boundary]
nonman=[e for e in bm.edges if not e.is_manifold]
log(f'bound={len(bound)} nonman={len(nonman)}')
bm.free()

# 2) shrinkwrap remnant-neighborhood onto nude (rest pose)
clear_pose(arm); clear_pose(nude_arm)
bpy.context.view_layer.update()

# rebuild world coords after topology change — vertex indices of surviving verts...
# DELETE may have reindexed. We cannot use old indices.
# Identify verts to shrinkwrap by current distance to nude and region.

m11_now=[]
mw=body.matrix_world
for v in body.data.vertices:
    m11_now.append(mw@v.co)
kd_r=build_kd(eval_world_co(nude) if False else nude_rest)
# nude_rest is still valid (nude unchanged)

# parts again (new verts have no groups yet)
# tag shrink verts: in shoulder/thigh regions and dist>3mm, plus a falloff ring
# also any new verts (no weights) near those regions

# first, which verts have no groups (new fill verts)
new_verts=[v.index for v in body.data.vertices if len(v.groups)==0]
log(f'unweighted (likely new fill) verts: {len(new_verts)}')

# rebuild protected by z and existing part / bone weights
hand_names=set(i for i,g in enumerate(body.vertex_groups) if 'Hand' in g.name)
head_names=set(i for i,g in enumerate(body.vertex_groups) if g.name.endswith('Head') or 'Neck' in g.name or 'head' in g.name.lower())
PROTECTED2=set()
for v in body.data.vertices:
    w=mw@v.co
    if w.z>=0.845:
        PROTECTED2.add(v.index); continue
    hw=sum(g.weight for g in v.groups if g.group in hand_names)
    if hw>0.45 and w.z<0.60:
        PROTECTED2.add(v.index)

shrink_w=[0.0]*len(body.data.vertices)
for i,w in enumerate(m11_now):
    if i in PROTECTED2: continue
    loc,idx,d=kd_r.find(w)
    sh=in_shoulder_armpit(w); th=in_thigh_flap(w)
    if not (sh or th): 
        # still allow new fill verts slightly outside region
        if i in new_verts and 0.38<=w.z<=0.845:
            pass
        else:
            continue
    # weight by distance
    if d>=0.003 or i in new_verts:
        # full at 8mm+, fade 3-8mm
        wt=1.0 if d>=0.008 or i in new_verts else (d-0.003)/0.005
        shrink_w[i]=max(shrink_w[i], min(1.0, wt))

# expand falloff 2 rings with halved weight
idx_pos={i for i,w in enumerate(shrink_w) if w>0}
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
for _pass, fade in ((0,0.55),(1,0.30)):
    add={}
    for i in list(idx_pos):
        for j in adj[i]:
            if j in PROTECTED2: continue
            if shrink_w[j] < shrink_w[i]*fade:
                add[j]=max(add.get(j,0), shrink_w[i]*fade)
    for j,wt in add.items():
        if wt>shrink_w[j]:
            shrink_w[j]=wt
            idx_pos.add(j)

n_sh=sum(1 for w in shrink_w if w>0)
log(f'shrinkwrap verts: {n_sh} (incl falloff)')

# vertex group
if 'm12_shrink' in body.vertex_groups:
    body.vertex_groups.remove(body.vertex_groups['m12_shrink'])
vg=body.vertex_groups.new(name='m12_shrink')
for i,w in enumerate(shrink_w):
    if w>0:
        vg.add([i], float(w), 'REPLACE')

# shrinkwrap modifier
# ensure nude is visible for modifier? doesn't need to be visible
for mod in list(body.modifiers):
    if mod.name.startswith('m12_'):
        body.modifiers.remove(mod)
sw=body.modifiers.new('m12_sw','SHRINKWRAP')
sw.target=nude
sw.wrap_method='NEAREST_SURFACEPOINT'
sw.wrap_mode='ABOVE_SURFACE'  # or ON_SURFACE
sw.offset=0.0004  # 0.4mm above to avoid z-fight/intersection
sw.vertex_group='m12_shrink'
sw.use_negative_direction=True
sw.use_positive_direction=True

# apply — body is parented to armature; apply in rest pose
# make sure shape keys? 
bpy.context.view_layer.objects.active=body
body.select_set(True)
try:
    bpy.ops.object.modifier_apply(modifier='m12_sw')
    log('applied shrinkwrap')
except Exception as ex:
    log(f'modifier_apply failed ({ex}); applying via evaluated mesh')
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg)
    # copy coords
    if ev.data and len(ev.data.vertices)==len(body.data.vertices):
        # ev coords are object-space after modifiers
        for i,v in enumerate(body.data.vertices):
            v.co = ev.data.vertices[i].co.copy()
        body.modifiers.remove(sw)
        log('copied evaluated coords')
    else:
        log('ERROR could not apply shrinkwrap')

# light relax on shrink verts (keep close to surface)
# laplacian with small factor, only those with high shrink weight
mw=body.matrix_world
inv=mw.inverted()
# rebuild kd of nude
nude_now=eval_world_co(nude)
kd_n=build_kd(nude_now)
# adjacency
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
cos=[v.co.copy() for v in body.data.vertices]
for it in range(4):
    new=cos[:]
    for i,w in enumerate(shrink_w):
        if w<=0: continue
        nbrs=adj[i]
        if not nbrs: continue
        avg=sum((cos[j] for j in nbrs), Vector())/len(nbrs)
        # mix toward avg, then snap back toward surface proportional to w
        blended=cos[i].lerp(avg, 0.35*w)
        world=mw@blended
        loc,idx,d=kd_n.find(world)
        # pull toward surface, keep 0.4mm offset along (world-loc) if possible
        if d>1e-8:
            dir=(world-loc).normalized()
            world2=loc + dir*0.0004
        else:
            world2=loc
        # only snap strongly if this vert is a core shrink
        snap=blended.lerp(inv@world2, 0.7*w)
        new[i]=snap
    cos=new
for i,c in enumerate(cos):
    body.data.vertices[i].co=c
body.data.update()
log('relax+resnap done')

# 3) weights for new verts: average from neighbors, clamp 4
def transfer_weights_new():
    # bone groups only (skip m12_shrink and _part)
    bone_gs=[g for g in body.vertex_groups if g.name.startswith('mixamorig:')]
    # also _part_body for new verts in body region
    part_body=body.vertex_groups.get('_part_body')
    me=body.data
    # build adj
    adj=defaultdict(set)
    for p in me.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs, vs[1:]+vs[:1]):
            adj[a].add(b); adj[b].add(a)
    unweighted=[v.index for v in me.vertices if not any(g.group for g in v.groups if body.vertex_groups[g.group].name.startswith('mixamorig:'))]
    log(f'verts missing bone weights: {len(unweighted)}')
    # iteratively flood from neighbors
    for _ in range(8):
        still=[]
        for i in unweighted:
            acc=defaultdict(float); wsum=0.0
            for j in adj[i]:
                vj=me.vertices[j]
                has=False
                for g in vj.groups:
                    gn=body.vertex_groups[g.group].name
                    if gn.startswith('mixamorig:') and g.weight>0:
                        acc[g.group]+=g.weight; wsum+=g.weight; has=True
                if not has:
                    continue
            if wsum<=0:
                still.append(i); continue
            # normalize and top-4
            items=sorted(((gid,wt/wsum) for gid,wt in acc.items()), key=lambda t:-t[1])[:4]
            s=sum(wt for _,wt in items) or 1.0
            # clear existing then assign
            for g in list(me.vertices[i].groups):
                if body.vertex_groups[g.group].name.startswith('mixamorig:'):
                    body.vertex_groups[g.group].remove([i])
            for gid,wt in items:
                body.vertex_groups[gid].add([i], wt/s, 'REPLACE')
            if part_body:
                part_body.add([i], 1.0, 'REPLACE')
        unweighted=still
        if not still: break
    log(f'still unweighted after flood: {len(unweighted)}')
    return len(unweighted)

nw=transfer_weights_new()

# clamp all >4 influences
over=0
bone_idx=[g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')]
bone_idx_set=set(bone_idx)
for v in body.data.vertices:
    infl=[(g.group,g.weight) for g in v.groups if g.group in bone_idx_set and g.weight>0]
    if len(infl)>4:
        over+=1
        infl.sort(key=lambda t:-t[1])
        keep=infl[:4]; drop=infl[4:]
        s=sum(w for _,w in keep) or 1.0
        for gid,_ in drop:
            body.vertex_groups[gid].remove([v.index])
        for gid,w in keep:
            body.vertex_groups[gid].add([v.index], w/s, 'REPLACE')
log(f'clamped >4 influences, were {over}')

# UVs for faces that have 0,0 or degenerate UVs (new fills)
uv=body.data.uv_layers.active
deg=0
if uv:
    # collect a skin-safe uv point from nearby body (center of body island)
    # we'll assign a tiny unique triangle in the body region later if needed; for now copy neighbor face UV centroid
    loop_uv_ok=[]
    for p in body.data.polygons:
        uvs=[uv.data[li].uv.copy() for li in p.loop_indices]
        area=abs((uvs[1]-uvs[0]).cross(uvs[2]-uvs[0])) if len(uvs)>=3 else 0
        if area>1e-10 and not all(u.length<1e-8 for u in uvs):
            loop_uv_ok.append(p)
    # faces with bad uv
    bad=[]
    for p in body.data.polygons:
        uvs=[uv.data[li].uv.copy() for li in p.loop_indices]
        area=abs((uvs[1]-uvs[0]).cross(uvs[2]-uvs[0])) if len(uvs)>=3 else 0
        if area<=1e-12 or all(u.length<1e-8 for u in uvs):
            bad.append(p)
    log(f'bad/zero UV faces: {len(bad)}')
    # map verts of ok faces
    vert_uv=defaultdict(list)
    for p in loop_uv_ok:
        for li in p.loop_indices:
            vi=body.data.loops[li].vertex_index
            vert_uv[vi].append(uv.data[li].uv.copy())
    # place bad faces as tiny tris in pack? Better: average vert UVs from neighbors
    # if a vert has no uv, skip to unique tiny slots in hand-pack? body pack is better.
    # Use a reserved micro-atlas in the known skin-filled body area, but they'll be painted later.
    # For now interpolate.
    slot=0
    for p in bad:
        uvs=[]
        missing=False
        for li in p.loop_indices:
            vi=body.data.loops[li].vertex_index
            if vert_uv[vi]:
                acc=sum(vert_uv[vi], Vector((0,0)))/len(vert_uv[vi])
                uvs.append(acc)
            else:
                missing=True; uvs.append(None)
        if not missing:
            for li,u in zip(p.loop_indices, uvs):
                uv.data[li].uv=u
        else:
            # unique micro triangle in body skin area (u 0.02-0.05, v 0.86-0.87 is just below hand pack? hand pack starts 0.888)
            # use 0.01 + slot*tiny in a safe patch 0.02-0.08, 0.86-0.875
            base_u=0.025 + (slot%40)*0.0015
            base_v=0.862 + (slot//40)*0.0015
            slot+=1
            tris=[(0,0),(0.0008,0),(0,0.0008)]
            for k,li in enumerate(p.loop_indices):
                a,b=tris[k%3]
                uv.data[li].uv=Vector((base_u+a, base_v+b))
                vi=body.data.loops[li].vertex_index
                vert_uv[vi].append(uv.data[li].uv.copy())
        deg+=1
    log(f'fixed {deg} bad UV faces')

# shade smooth in repaired regions
for p in body.data.polygons:
    p.use_smooth=True

# --- validate ---
bm=bmesh.new(); bm.from_mesh(body.data)
bound=[e for e in bm.edges if e.is_boundary]
nonman=[e for e in bm.edges if not e.is_manifold]
# volume
vol=0.0
# approximate
try:
    vol=bm.calc_volume()
except Exception:
    pass
bm.free()
zs=[(body.matrix_world@v.co).z for v in body.data.vertices]
log(f'validate: v={len(body.data.vertices)} f={len(body.data.polygons)} bound={len(bound)} nonman={len(nonman)} vol={vol:.6f} z={min(zs):.3f}:{max(zs):.3f}')

# arms-up stretch
def max_stretch(keys):
    # rest edge lengths
    rest={}
    mw=body.matrix_world
    # need rest pose
    clear_pose(arm)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg)
    mw=ev.matrix_world
    verts=ev.data.vertices
    for p in ev.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs, vs[1:]+vs[:1]):
            e=(min(a,b),max(a,b))
            if e not in rest:
                rest[e]=(mw@verts[a].co - mw@verts[b].co).length
    apply_keys(arm, keys)
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg)
    mw=ev.matrix_world
    verts=ev.data.vertices
    best=0; best_e=None; ba=bb=None
    for e,L0 in rest.items():
        if L0<1e-8: continue
        a,b=e
        L=(mw@verts[a].co - mw@verts[b].co).length
        g=L-L0
        if g>best:
            best=g; best_e=e; ba=mw@verts[a].co; bb=mw@verts[b].co
    clear_pose(arm)
    return best, best_e, ba, bb

g,e,ba,bb=max_stretch(AU)
log(f'arms-up stretch {g*1000:.1f}mm edge={e} at {ba} -- {bb}' if ba else f'arms-up stretch {g*1000:.1f}mm')

# after-repair distance in remnant regions
clear_pose(arm); clear_pose(nude_arm)
bpy.context.view_layer.update()
now=[body.matrix_world@v.co for v in body.data.vertices]
dsh=[]; dth=[]
for c in now:
    loc,idx,d=kd_n.find(c)
    if in_shoulder_armpit(c): dsh.append(d)
    if in_thigh_flap(c): dth.append(d)
if dsh:
    log(f'post shoulder dist mean={sum(dsh)/len(dsh)*1000:.2f} max={max(dsh)*1000:.2f} >8mm={sum(1 for d in dsh if d>0.008)} n={len(dsh)}')
if dth:
    log(f'post thigh-region dist mean={sum(dth)/len(dth)*1000:.2f} max={max(dth)*1000:.2f} >8mm={sum(1 for d in dth if d>0.008)} n={len(dth)}')

# clay preview after
# restore a clay mat temporarily, render, then restore real mat
mat_store=list(body.data.materials)
matc=bpy.data.materials.new('m12_clay_a')
matc.use_nodes=True
nt=matc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled')
bsdf.inputs['Base Color'].default_value=(0.72,0.70,0.68,1)
bsdf.inputs['Roughness'].default_value=0.55
out=nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
body.data.materials.clear(); body.data.materials.append(matc)
cam,sc=ensure_cam_light()
shot(cam,sc, os.path.join(pre,'a_after_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(cam,sc, os.path.join(pre,'a_after_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(cam,sc, os.path.join(pre,'a_after_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(cam,sc, os.path.join(pre,'a_after_shoulder_up.png'), (0,0.02,0.78),(0,0.90,0.10), AU, lens=50, resy=600)
shot(cam,sc, os.path.join(pre,'a_after_thigh.png'), (-0.10,0.02,0.44),(0.05,0.55,0.12), lens=50, resy=600)
shot(cam,sc, os.path.join(pre,'a_after_back.png'), (0,0,0.90),(0,-2.55,0.12))
body.data.materials.clear()
for m in mat_store:
    body.data.materials.append(m)

# remove imported heavy meshes before save to keep blend lean (we'll reimport later if needed)
# unparent? no, just remove NUDE and UW objects
for o in list(bpy.data.objects):
    if o.name.startswith('NUDE_') or o.name.startswith('UW_'):
        bpy.data.objects.remove(o, do_unlink=True)
# leftover images from import can stay or go
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

# save
# pack? keep texture packed as in M11
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
log(f'saved {OUT_BLEND}')
print('M12A_DONE')
