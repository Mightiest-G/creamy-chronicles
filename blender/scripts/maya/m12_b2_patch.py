"""M12.B2 — tight per-hole Nude patch stitch from A8. No huge overlap patch."""
import bpy, bmesh, os, math
from mathutils import Vector, kdtree
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_a8.blend')
OUT=os.path.join(WORK,'m12_b2.blend')
PRE=os.path.join(WORK,'preview')
NUDE_GLB='/workspace/drive_nov15/ex/Maya-Nude.glb'
os.makedirs(PRE, exist_ok=True)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12.B2 tight per-hole Nude patch from A8 ---\n')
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
rest=eval_world_co(body); nrest=eval_world_co(nude)
apply_keys(arm,AU); apply_keys(nude_arm,AU)
up=eval_world_co(body); kdu=build_kd(eval_world_co(nude))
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

def in_shoulder(w):
    x,y,z=w
    if z<0.640 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False
    return True

# hanging comps >= 20 faces at 16mm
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
hang=set()
for p in body.data.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs): continue
    cr=sum((rest[v] for v in vs), Vector())/len(vs)
    if not in_shoulder(cr): continue
    cu=sum((up[v] for v in vs), Vector())/len(vs)
    if kdu.find(cu)[2]>=0.016:
        hang.add(p.index)
seen=set(); comps=[]
for f in hang:
    if f in seen: continue
    st=[f]; seen.add(f); c=[]
    while st:
        u=st.pop(); c.append(u)
        for v in fadj[u]:
            if v in hang and v not in seen:
                seen.add(v); st.append(v)
    comps.append(c)
comps=sorted((c for c in comps if len(c)>=20), key=len, reverse=True)
log(f'keep comps={[len(c) for c in comps]}')
faces_del=set(i for c in comps for i in c)
del_pts=[]
for fi in faces_del:
    vs=list(body.data.polygons[fi].vertices)
    del_pts.append(sum((rest[v] for v in vs), Vector())/len(vs))
log(f'deleting {len(faces_del)} faces, hole samples={len(del_pts)}')

me=body.data
bm=bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
mw=body.matrix_world; inv=mw.inverted()
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in faces_del], context='FACES')
loose_e=[e for e in bm.edges if not e.link_faces]
loose_v=[v for v in bm.verts if not v.link_faces]
if loose_e: bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
log(f'after delete v={len(bm.verts)} f={len(bm.faces)} bound={sum(1 for e in bm.edges if e.is_boundary)}')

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
log(f'hole cycles sizes={[len(c) for c in cycles]}')

remain_world=[mw@v.co for v in bm.verts]
kd_remain=build_kd(remain_world)
kd_hole_all=build_kd(del_pts)

# precompute nude face centers
# we'll select per cycle

def add_patch_for_cycle(bm, cyc, tag):
    loop=[v for v in cyc if v.is_valid]
    if len(loop)<3:
        log(f'{tag} loop vanished'); return 0
    loop_w=[mw@v.co for v in loop]
    kd_loop=build_kd(loop_w)
    c=sum(loop_w, Vector())/len(loop_w)
    rad=max((p-c).length for p in loop_w)
    # hole samples belonging to this loop
    local_hole=[p for p in del_pts if kd_loop.find(p)[2] <= max(0.03, rad+0.01)]
    if not local_hole:
        local_hole=list(loop_w)
    kd_h=build_kd(local_hole)
    log(f'{tag} loop n={len(loop)} rad={rad*1000:.1f}mm hole_samples={len(local_hole)} center=({c.x:.3f},{c.y:.3f},{c.z:.3f})')

    # classify nude verts in a tight bbox
    pad=max(0.02, rad+0.015)
    mn=Vector((c.x-pad, c.y-pad, c.z-pad)); mx=Vector((c.x+pad, c.y+pad, c.z+pad))
    keep_v=set()  # nude vert indices
    n_int=n_fl=0
    for i,w in enumerate(nrest):
        if not (mn.x<=w.x<=mx.x and mn.y<=w.y<=mx.y and mn.z<=w.z<=mx.z):
            continue
        d_loop=kd_loop.find(w)[2]
        d_hole=kd_h.find(w)[2]
        d_rem=kd_remain.find(w)[2]
        is_fl = d_loop <= 0.005
        is_int = (d_rem >= 0.0025 and d_hole <= 0.012)
        if is_fl or is_int:
            keep_v.add(i)
            if is_int: n_int+=1
            else: n_fl+=1
    log(f'  nude verts kept int={n_int} flange={n_fl}')
    if n_int<5:
        log(f'  too few interior verts; skip patch (leave hole for later)')
        return 0
    # faces whose verts are all kept, and at least one interior-ish (or all kept)
    fids=[]
    for p in nude.data.polygons:
        vs=list(p.vertices)
        if all(v in keep_v for v in vs):
            fids.append(p.index)
    log(f'  patch faces={len(fids)}')
    if len(fids)<5:
        log('  too few faces; skip')
        return 0
    # add to bmesh
    vmap={}
    for ni in keep_v:
        # drop verts not used by any kept face
        pass
    used=set()
    for fi in fids:
        for ni in nude.data.polygons[fi].vertices:
            used.add(ni)
    for ni in used:
        vmap[ni]=bm.verts.new(inv@nrest[ni])
    nfa=0
    for fi in fids:
        vs=[vmap[ni] for ni in nude.data.polygons[fi].vertices]
        try:
            f=bm.faces.new(vs); f.smooth=True; nfa+=1
        except Exception:
            pass
    log(f'  added verts={len(vmap)} faces={nfa}')
    # weld loop to nearest new patch vert
    bm.verts.index_update()
    patch_vs=list(vmap.values())
    welded=0
    usedp=set()
    for lv in loop:
        if not lv.is_valid: continue
        lw=mw@lv.co
        best=None; bd=0.008
        for pv in patch_vs:
            if not pv.is_valid or pv in usedp: continue
            d=(mw@pv.co-lw).length
            if d<bd:
                bd=d; best=pv
        if best is None: continue
        try:
            bmesh.ops.pointmerge(bm, verts=[lv, best], merge_co=(lv.co+best.co)/2)
            usedp.add(best); welded+=1
        except Exception:
            pass
    log(f'  welded {welded}/{len(loop)}')
    return nfa

total_added=0
# process largest cycles first
cycles_sorted=sorted(cycles, key=len, reverse=True)
for i,cyc in enumerate(cycles_sorted):
    total_added += add_patch_for_cycle(bm, cyc, f'C{i}')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()

# leftover small holes only
left=boundary_cycles(bm)
log(f'leftover cycles after patches: {len(left)} sizes={[len(c) for c in left]}')
for cyc in left:
    vs=[v for v in cyc if v.is_valid]
    if 3<=len(vs)<=16:
        try:
            f=bm.faces.new(vs); f.smooth=True
        except Exception:
            pass
    elif len(vs)>16:
        log(f'  leftover large n={len(vs)} left open for now')

try:
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.is_valid])
except Exception as ex:
    log(f'recalc {ex}')
ng=[f for f in bm.faces if f.is_valid and len(f.verts)>4]
if ng:
    try:
        bmesh.ops.triangulate(bm, faces=ng)
        log(f'triangulated {len(ng)}')
    except Exception as ex:
        log(f'tri {ex}')

bm.to_mesh(me); me.update(); bm.free()

bpy.context.view_layer.objects.active=body
for o in bpy.data.objects:
    o.select_set(o is body)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.mesh.fill_holes(sides=8)
except Exception as ex:
    log(f'fill_holes {ex}')
try:
    bpy.ops.mesh.normals_make_consistent(inside=False)
except Exception:
    pass
# delete loose
try:
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.delete_loose()
except Exception:
    pass
bpy.ops.object.mode_set(mode='OBJECT')

bm=bmesh.new(); bm.from_mesh(me)
bound=sum(1 for e in bm.edges if e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
vol=0
try: vol=bm.calc_volume()
except Exception: pass
if bound:
    cyc=boundary_cycles(bm)
    log(f'still-open sizes={[len(c) for c in cyc]}')
bm.free()
log(f'post-stitch v={len(me.vertices)} f={len(me.polygons)} bound={bound} nonman={nonman} vol={vol:.6f}')

# weights from neighbors only
bone_idx={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
part_body=body.vertex_groups.get('_part_body')
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs, vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
unw=[v.index for v in body.data.vertices if not any(g.group in bone_idx and g.weight>0 for g in v.groups)]
log(f'unweighted={len(unw)}')
for _ in range(16):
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
        for gid,wt in items:
            body.vertex_groups[gid].add([i], wt/s, 'REPLACE')
        if part_body: part_body.add([i],1.0,'REPLACE')
    unw=still
    if not still: break
log(f'still unweighted={len(unw)}')
# if still unweighted, they may be disconnected islands — delete loose islands
if unw:
    # delete verts with no bone weights and not protected
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    kill=[bm.verts[i] for i in unw if i<len(bm.verts) and i not in PROTECTED]
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        bm.to_mesh(me); me.update()
        log(f'deleted {len(kill)} leftover unweighted verts (islands)')
    bm.free()

over=0
bone_idx={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
for v in body.data.vertices:
    infl=[(g.group,g.weight) for g in v.groups if g.group in bone_idx and g.weight>0]
    if len(infl)>4:
        over+=1
        infl.sort(key=lambda t:-t[1])
        keep,drop=infl[:4],infl[4:]; s=sum(w for _,w in keep) or 1
        for gid,_ in drop: body.vertex_groups[gid].remove([v.index])
        for gid,w in keep: body.vertex_groups[gid].add([v.index], w/s, 'REPLACE')
log(f'clamped >4 were {over}')

# UVs
uv=body.data.uv_layers.active
if uv:
    from collections import defaultdict as dd
    vert_uv=dd(list); bad=[]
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
            bu=0.025+(slot%80)*0.0008; bv=0.862+(slot//80)*0.0008; slot+=1
            tris=[(0,0),(0.0005,0),(0,0.0005)]
            for k,li in enumerate(p.loop_indices):
                a,b=tris[k%3]
                uv.data[li].uv=Vector((bu+a,bv+b))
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

def max_stretch(keys):
    clear_pose(arm); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); mw=ev.matrix_world; verts=ev.data.vertices
    restL={}
    for p in ev.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs, vs[1:]+vs[:1]):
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

apply_keys(arm,AU); apply_keys(nude_arm,AU)
up3=eval_world_co(body); kdu3=build_kd(eval_world_co(nude))
clear_pose(arm); clear_pose(nude_arm)
hang_n=0; hang_max=0; hang_pt=None
for p in body.data.polygons:
    vs=list(p.vertices)
    cr=sum((body.matrix_world@body.data.vertices[v].co for v in vs), Vector())/len(vs)
    if not in_shoulder(cr): continue
    cu=sum((up3[v] for v in vs), Vector())/len(vs)
    d=kdu3.find(cu)[2]
    if d>=0.016:
        hang_n+=1
        if d>hang_max:
            hang_max=d; hang_pt=cu
log(f'post hang faces d_up>=16mm: {hang_n} max={hang_max*1000:.1f}mm at {tuple(round(x,3) for x in hang_pt) if hang_pt else None}')

# clay shots
mat_store=list(body.data.materials)
matc=bpy.data.materials.new('m12_clay_b2'); matc.use_nodes=True; nt=matc.node_tree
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
    log('  render '+os.path.basename(path))
    clear_pose(arm)

shot(os.path.join(PRE,'b2_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'b2_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(os.path.join(PRE,'b2_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'b2_shoulder_up.png'), (0,0.02,0.78),(0,0.90,0.10), AU, lens=50, resy=600)
shot(os.path.join(PRE,'b2_armpit_L_up.png'), (-0.10,0.00,0.76),(0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'b2_armpit_R_up.png'), (0.08,0.00,0.76),(-0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'b2_back.png'), (0,0,0.90),(0,-2.55,0.12))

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
print('M12B2_DONE')
