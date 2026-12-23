"""M12.B — conservative cut of A8 left (and remaining right) hanging tongues;
stitch a local Maya-Nude surface patch into each hole; weights from neighbouring
M11 verts only (no nude weight transfer). Target arms-up <= 31 mm, no sail.
"""
import bpy, bmesh, os, math
from mathutils import Vector, kdtree
from collections import defaultdict, Counter

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_a8.blend')
OUT=os.path.join(WORK,'m12_b.blend')
PRE=os.path.join(WORK,'preview')
NUDE_GLB='/workspace/drive_nov15/ex/Maya-Nude.glb'
os.makedirs(PRE, exist_ok=True)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12.B Nude patch stitch from A8 ---\n')
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
log(f'opened A8 v={len(body.data.vertices)} f={len(body.data.polygons)}')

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
log(f'nude={nude.name} v={len(nude.data.vertices)}')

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

clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
rest=eval_world_co(body)
nrest=eval_world_co(nude)
kdr=build_kd(nrest)
apply_keys(arm,AU); apply_keys(nude_arm,AU)
up=eval_world_co(body)
nup=eval_world_co(nude)
kdu=build_kd(nup)
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()

part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
PROTECTED=set()
for v in body.data.vertices:
    best=''; bw=-1
    for g in v.groups:
        if g.group in part_idx and g.weight>bw:
            bw=g.weight; best=part_idx[g.group]
    if rest[v.index].z>=0.845 or any(k in best for k in ('head','hand','cuff','braid')):
        PROTECTED.add(v.index)

def in_shoulder(w, side=None):
    x,y,z=w
    if z<0.640 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False
    if side=='L' and x> -0.02: return False
    if side=='R' and x<  0.02: return False
    return True

def face_comps(faces):
    e2f=defaultdict(list)
    for p in body.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs, vs[1:]+vs[:1]):
            e2f[(min(a,b),max(a,b))].append(p.index)
    fadj=defaultdict(set)
    for e,fs in e2f.items():
        for a in fs:
            for b in fs:
                if a!=b: fadj[a].add(b)
    seen=set(); comps=[]
    for f in faces:
        if f in seen: continue
        st=[f]; seen.add(f); c=[]
        while st:
            u=st.pop(); c.append(u)
            for v in fadj[u]:
                if v in faces and v not in seen:
                    seen.add(v); st.append(v)
        comps.append(c)
    comps.sort(key=len, reverse=True)
    return comps

# conservative hanging tongues: 16mm, comps >= 20, both sides (left required; right if still hanging)
hang=set()
for p in body.data.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs): continue
    cr=sum((rest[v] for v in vs), Vector())/len(vs)
    if not in_shoulder(cr, None): continue
    cu=sum((up[v] for v in vs), Vector())/len(vs)
    if kdu.find(cu)[2]>=0.016:
        hang.add(p.index)
comps=face_comps(hang)
keep_comps=[c for c in comps if len(c)>=20]
log(f'hanging faces={len(hang)} comps={[len(c) for c in comps[:12]]} keep={[len(c) for c in keep_comps]}')
for i,c in enumerate(keep_comps):
    ctr=sum((sum((rest[v] for v in body.data.polygons[fi].vertices), Vector())/len(body.data.polygons[fi].vertices) for fi in c), Vector())/len(c)
    log(f'  K{i} n={len(c)} center=({ctr.x:.3f},{ctr.y:.3f},{ctr.z:.3f}) side={"L" if ctr.x<0 else "R"}')

faces_del=set(i for c in keep_comps for i in c)
log(f'deleting {len(faces_del)} tongue faces')

# ----- bmesh: delete, then stitch a nude patch per hole -----
me=body.data
bm=bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
mw=body.matrix_world
inv=mw.inverted()

del_faces=[bm.faces[i] for i in faces_del if i < len(bm.faces)]
# remember world bbox of deleted face centers for patch search (from rest[])
del_pts=[]
for fi in faces_del:
    vs=list(body.data.polygons[fi].vertices)
    del_pts.append(sum((rest[v] for v in vs), Vector())/len(vs))
del_bbox_min=Vector((min(p.x for p in del_pts)-0.04, min(p.y for p in del_pts)-0.04, min(p.z for p in del_pts)-0.04))
del_bbox_max=Vector((max(p.x for p in del_pts)+0.04, max(p.y for p in del_pts)+0.04, max(p.z for p in del_pts)+0.04))
log(f'delete bbox {tuple(round(x,3) for x in del_bbox_min)} .. {tuple(round(x,3) for x in del_bbox_max)}')

bmesh.ops.delete(bm, geom=del_faces, context='FACES')
loose_e=[e for e in bm.edges if not e.link_faces]
loose_v=[v for v in bm.verts if not v.link_faces]
if loose_e: bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
if loose_v:
    log(f'loose verts after tongue delete={len(loose_v)} (removing)')
    bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
bound_n=sum(1 for e in bm.edges if e.is_boundary)
log(f'after delete: v={len(bm.verts)} f={len(bm.faces)} bound={bound_n}')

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

def boundary_cycles(bm):
    bedges=[e for e in bm.edges if e.is_boundary]
    v2e=defaultdict(list)
    for e in bedges:
        v2e[e.verts[0]].append(e); v2e[e.verts[1]].append(e)
    unused=set(bedges); cycles=[]
    while unused:
        e0=next(iter(unused)); unused.remove(e0)
        walk=[e0.verts[0], e0.verts[1]]; cur=e0.verts[1]
        for _ in range(200000):
            cands=[e for e in v2e[cur] if e in unused]
            if not cands: break
            e=cands[0]; unused.remove(e)
            cur=e.other_vert(cur); walk.append(cur)
            if cur==walk[0]: break
        cycles.extend(split_simple(walk))
    return cycles

cycles=boundary_cycles(bm)
log(f'hole cycles: {len(cycles)} sizes={[len(c) for c in cycles]}')

# remaining M11 world positions (valid verts only) for "already covered" test
remain_world=[]
remain_index_map=[]  # parallel to remain_world -> bm vert
for v in bm.verts:
    if not v.is_valid: continue
    remain_world.append(mw@v.co)
    remain_index_map.append(v)
kd_remain=build_kd(remain_world)

# hole-loop world kd
loop_verts=set(v for cyc in cycles for v in cyc)
loop_world=[mw@v.co for v in loop_verts]
kd_loop=build_kd(loop_world) if loop_world else None

# also a kd of deleted-region points (the hole interior approximation)
kd_hole=build_kd(del_pts)

# select nude faces that fill the hole + a small flange
# a nude face is kept if:
#   1) its center is inside the expanded delete bbox
#   2) it is near the hole (center within 25mm of some del_pt OR within 12mm of a loop vert)
#   3) AND (center is > 2.0mm from remaining M11  OR  within 8mm of the loop — flange)
patch_fids=[]
n_in_bbox=0
for p in nude.data.polygons:
    vs=list(p.vertices)
    c=sum((nrest[v] for v in vs), Vector())/len(vs)
    if not (del_bbox_min.x<=c.x<=del_bbox_max.x and del_bbox_min.y<=c.y<=del_bbox_max.y and del_bbox_min.z<=c.z<=del_bbox_max.z):
        continue
    n_in_bbox+=1
    d_hole=kd_hole.find(c)[2]
    d_loop=kd_loop.find(c)[2] if kd_loop else 1e9
    if d_hole>0.028 and d_loop>0.014:
        continue
    d_rem=kd_remain.find(c)[2]
    if d_rem<=0.0020 and d_loop>0.008:
        # already covered by remaining M11, not near seam
        continue
    patch_fids.append(p.index)
log(f'nude faces in bbox={n_in_bbox} selected patch faces={len(patch_fids)}')

if not patch_fids:
    log('ERROR: no patch faces; aborting stitch (mesh left with holes)')
else:
    # unique verts
    pvert=set()
    for fi in patch_fids:
        for v in nude.data.polygons[fi].vertices:
            pvert.add(v)
    log(f'patch verts={len(pvert)}')
    # add into body bmesh in body-local space
    vmap={}  # nude vert index -> BMVert
    # classify flange vs interior
    n_flange=0; n_int=0
    for ni in pvert:
        w=nrest[ni]
        d_rem=kd_remain.find(w)[2]
        d_loop=kd_loop.find(w)[2] if kd_loop else 1e9
        # skip verts that sit on remaining M11 and are away from the seam (duplicate surface)
        if d_rem<0.0015 and d_loop>0.010:
            continue
        lv=inv@w
        bv=bm.verts.new(lv)
        vmap[ni]=bv
        if d_loop<=0.010 or d_rem<=0.003:
            n_flange+=1
        else:
            n_int+=1
    log(f'added patch verts={len(vmap)} flange-ish={n_flange} interior={n_int}')
    nfaces=0
    for fi in patch_fids:
        vs=[]
        ok=True
        for ni in nude.data.polygons[fi].vertices:
            if ni not in vmap:
                ok=False; break
            vs.append(vmap[ni])
        if not ok or len(vs)<3: continue
        try:
            f=bm.faces.new(vs); f.smooth=True; nfaces+=1
        except Exception:
            # already exists or non-manifold add; skip
            pass
    log(f'added patch faces={nfaces}')

    # snap + weld flange verts to hole loop (NOT arm-to-torso)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    loop_now=[v for v in loop_verts if v.is_valid]
    patch_added=list(vmap.values())
    # snap each loop vert's nearest patch vert (within 10mm) and merge
    welded=0
    used_p=set()
    for lv in loop_now:
        lw=mw@lv.co
        best=None; bd=0.012  # 12mm max
        for pv in patch_added:
            if not pv.is_valid or pv in used_p: continue
            d=(mw@pv.co - lw).length
            if d<bd:
                bd=d; best=pv
        if best is None: continue
        mid = (lv.co + best.co)/2.0
        try:
            bmesh.ops.pointmerge(bm, verts=[lv, best], merge_co=mid)
            used_p.add(best); welded+=1
        except Exception:
            pass
    log(f'welded loop-to-patch pairs={welded} / loop_verts={len(loop_now)}')

    # leftover boundary: try holes_fill / small fans, no huge soap films
    bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    left_cycles=boundary_cycles(bm)
    log(f'leftover cycles after weld: {len(left_cycles)} sizes={[len(c) for c in left_cycles]}')
    for cyc in left_cycles:
        vs=[v for v in cyc if v.is_valid]
        if len(vs)<3: continue
        # only auto-fill small slits / small holes (conservative — no 50+ vert soap film)
        if len(vs)>24:
            log(f'  skip large leftover cycle n={len(vs)}')
            continue
        try:
            f=bm.faces.new(vs); f.smooth=True
        except Exception:
            if len(vs)<=12:
                c=sum((v.co for v in vs), Vector())/len(vs)
                # project center to nude
                loc,idx,d=kdr.find(mw@c)
                cv=bm.verts.new(inv@loc)
                for a,b in zip(vs, vs[1:]+vs[:1]):
                    try:
                        f=bm.faces.new((cv,a,b)); f.smooth=True
                    except Exception:
                        pass

try:
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.is_valid])
except Exception as ex:
    log(f'recalc {ex}')

# triangulate any n-gons
ng=[f for f in bm.faces if f.is_valid and len(f.verts)>4]
if ng:
    try:
        bmesh.ops.triangulate(bm, faces=ng)
        log(f'triangulated {len(ng)} n-gons')
    except Exception as ex:
        log(f'tri {ex}')

bm.to_mesh(me); me.update(); bm.free()

# bpy fill_holes for tiny leftovers only (sides limited)
bpy.context.view_layer.objects.active=body
for o in bpy.data.objects:
    o.select_set(o is body)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.mesh.fill_holes(sides=8)  # only small holes
    log('bpy fill_holes sides=8')
except Exception as ex:
    log(f'fill_holes {ex}')
try:
    bpy.ops.mesh.normals_make_consistent(inside=False)
except Exception:
    pass
bpy.ops.object.mode_set(mode='OBJECT')

bm=bmesh.new(); bm.from_mesh(me)
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
vol=0
try: vol=bm.calc_volume()
except Exception: pass
# leftover cycle sizes
if bound:
    cyc=boundary_cycles(bm)
    log(f'still-open cycles sizes={[len(c) for c in cyc]}')
bm.free()
log(f'post-stitch v={len(me.vertices)} f={len(me.polygons)} bound={bound} nonman={nonman} vol={vol:.6f}')

# ----- weights for new/unweighted verts from neighbouring M11 bone weights only -----
bone_idx={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
part_body=body.vertex_groups.get('_part_body')
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
unw=[v.index for v in body.data.vertices if not any(g.group in bone_idx and g.weight>0 for g in v.groups)]
log(f'unweighted (new patch) verts={len(unw)}')
for _ in range(12):
    still=[]
    for i in unw:
        acc=defaultdict(float); wsum=0.0
        for j in adj[i]:
            for g in body.data.vertices[j].groups:
                if g.group in bone_idx and g.weight>0:
                    acc[g.group]+=g.weight; wsum+=g.weight
        if wsum<=0:
            still.append(i); continue
        items=sorted(((gid,wt/wsum) for gid,wt in acc.items()), key=lambda t:-t[1])[:4]
        s=sum(wt for _,wt in items) or 1
        for g in list(body.data.vertices[i].groups):
            if g.group in bone_idx:
                body.vertex_groups[g.group].remove([i])
        for gid,wt in items:
            body.vertex_groups[gid].add([i], wt/s, 'REPLACE')
        if part_body: part_body.add([i], 1.0, 'REPLACE')
    unw=still
    if not still: break
log(f'still unweighted={len(unw)}')

# clamp 4 on all
over=0
for v in body.data.vertices:
    infl=[(g.group,g.weight) for g in v.groups if g.group in bone_idx and g.weight>0]
    if len(infl)>4:
        over+=1
        infl.sort(key=lambda t:-t[1])
        keep,drop=infl[:4],infl[4:]
        s=sum(w for _,w in keep) or 1
        for gid,_ in drop: body.vertex_groups[gid].remove([v.index])
        for gid,w in keep: body.vertex_groups[gid].add([v.index], w/s, 'REPLACE')
log(f'clamped >4 were {over}')

# UVs for new/bad faces — unique micro tris in skin pack if no neighbor UV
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
            for li,u in zip(p.loop_indices, uvs):
                uv.data[li].uv=u
        else:
            bu=0.025+(slot%80)*0.0008; bv=0.862+(slot//80)*0.0008; slot+=1
            tris=[(0,0),(0.0005,0),(0,0.0005)]
            for k,li in enumerate(p.loop_indices):
                a,b=tris[k%3]
                uv.data[li].uv=Vector((bu+a, bv+b))
                vert_uv[body.data.loops[li].vertex_index].append(uv.data[li].uv.copy())
    log(f'fixed {len(bad)} bad UV faces')
for p in body.data.polygons:
    p.use_smooth=True

# validate + stretch
bm=bmesh.new(); bm.from_mesh(body.data)
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
vol=0
try: vol=bm.calc_volume()
except Exception: pass
bm.free()
zs=[(body.matrix_world@v.co).z for v in body.data.vertices]
log(f'validate v={len(body.data.vertices)} f={len(body.data.polygons)} bound={bound} nonman={nonman} vol={vol:.6f} z={min(zs):.3f}:{max(zs):.3f}')

def max_stretch(keys):
    clear_pose(arm); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    restL={}
    for p in ev.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs, vs[1:]+vs[:1]):
            e=(min(a,b),max(a,b))
            if e not in restL:
                restL[e]=(mw@verts[a].co - mw@verts[b].co).length
    apply_keys(arm, keys)
    dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    best=0; ba=bb=be=None
    for e,L0 in restL.items():
        if L0<1e-8: continue
        a,b=e; g=(mw@verts[a].co - mw@verts[b].co).length - L0
        if g>best:
            best=g; be=e; ba=mw@verts[a].co; bb=mw@verts[b].co
    clear_pose(arm)
    return best,be,ba,bb

g,e,ba,bb=max_stretch(AU)
log(f'arms-up stretch {g*1000:.1f}mm edge={e} at {tuple(round(x,4) for x in ba) if ba else None} -- {tuple(round(x,4) for x in bb) if bb else None}')

# remaining hanging in arms-up (sail check)
apply_keys(arm,AU); apply_keys(nude_arm,AU)
up3=eval_world_co(body); kdu3=build_kd(eval_world_co(nude))
clear_pose(arm); clear_pose(nude_arm)
hang_n=0; hang_max=0; hang_pt=None
for p in body.data.polygons:
    vs=list(p.vertices)
    cu=sum((up3[v] for v in vs), Vector())/len(vs)
    # left/right shoulder only
    cr=sum(( (body.matrix_world@body.data.vertices[v].co) for v in vs), Vector())/len(vs)
    if not in_shoulder(cr, None): continue
    d=kdu3.find(cu)[2]
    if d>=0.016:
        hang_n+=1
        if d>hang_max:
            hang_max=d; hang_pt=cu
log(f'post hang faces d_up>=16mm: {hang_n} max={hang_max*1000:.1f}mm at {tuple(round(x,3) for x in hang_pt) if hang_pt else None}')

# clay previews
mat_store=list(body.data.materials)
matc=bpy.data.materials.new('m12_clay_b'); matc.use_nodes=True; nt=matc.node_tree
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

shot(os.path.join(PRE,'b_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'b_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(os.path.join(PRE,'b_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'b_shoulder_up.png'), (0,0.02,0.78),(0,0.90,0.10), AU, lens=50, resy=600)
shot(os.path.join(PRE,'b_armpit_L_up.png'), (-0.10,0.00,0.76),(0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'b_armpit_R_up.png'), (0.08,0.00,0.76),(-0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'b_back.png'), (0,0,0.90),(0,-2.55,0.12))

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
print('M12B_DONE')
