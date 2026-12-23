"""M12.A7 — shrinkwrap remnants to nude FIRST; transfer weights from nude;
delete only remaining arms-up zipper faces; fill small holes.
"""
import bpy, bmesh, os, math
from mathutils import Vector, kdtree
from collections import defaultdict, Counter

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_src.blend')
OUT=os.path.join(WORK,'m12_a7.blend')
PRE=os.path.join(WORK,'preview')
NUDE_GLB='/workspace/drive_nov15/ex/Maya-Nude.glb'
os.makedirs(PRE, exist_ok=True)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12.A7 remnants (shrinkwrap-first + weight transfer + zipper) ---\n')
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
# does nude have mixamo groups?
nvg=[g.name for g in nude.vertex_groups]
log(f'nude vgroups n={len(nvg)} sample={nvg[:8]}')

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
for v in body.data.vertices:
    best=''; bw=-1
    for g in v.groups:
        if g.group in part_idx and g.weight>bw:
            bw=g.weight; best=part_idx[g.group]
    w=mw@v.co
    if w.z>=0.845 or any(k in best for k in ('head','braid','hand','cuff')):
        PROTECTED.add(v.index)

clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
rest=eval_world_co(body); nrest=eval_world_co(nude); kdr=build_kd(nrest)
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

# remnant verts: far in shoulder/thigh or hanging in arms-up
core=set()
for i,w in enumerate(rest):
    if i in PROTECTED: continue
    dr=kdr.find(w)[2]; du=kdu.find(up[i])[2]
    sh,th=in_shoulder_armpit(w), in_thigh_flap(w)
    if sh and (dr>=0.006 or du>=0.012): core.add(i)
    elif th and (dr>=0.007 or du>=0.010): core.add(i)
log(f'core remnant verts={len(core)}')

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
            w=rest[j]
            if in_shoulder_armpit(w) or in_thigh_flap(w):
                if kdr.find(w)[2]>=0.002 or kdu.find(up[j])[2]>=0.005:
                    add.add(j)
    grow |= add
log(f'grown remnant verts={len(grow)}')

# shrinkwrap group, 1-ring falloff
shrink_w=[0.0]*len(body.data.vertices)
for i in grow:
    shrink_w[i]=1.0
add={}
for i in grow:
    for j in adj[i]:
        if j not in PROTECTED:
            add[j]=max(add.get(j,0), 0.45)
for j,wt in add.items():
    shrink_w[j]=max(shrink_w[j], wt)
if 'm12_shrink' in body.vertex_groups:
    body.vertex_groups.remove(body.vertex_groups['m12_shrink'])
vg=body.vertex_groups.new(name='m12_shrink')
for i,w in enumerate(shrink_w):
    if w>0: vg.add([i], float(w), 'REPLACE')
log(f'shrink vg={sum(1 for w in shrink_w if w>0)}')

for mod in list(body.modifiers):
    if mod.name.startswith('m12_'): body.modifiers.remove(mod)
sw=body.modifiers.new('m12_sw','SHRINKWRAP')
sw.target=nude; sw.wrap_method='NEAREST_SURFACEPOINT'; sw.wrap_mode='ON_SURFACE'
sw.offset=0.0003; sw.vertex_group='m12_shrink'
sw.use_negative_direction=True; sw.use_positive_direction=True
bpy.context.view_layer.objects.active=body
bpy.ops.object.modifier_apply(modifier='m12_sw')
log('shrinkwrap applied')

# data transfer weights from nude for remnant verts
if nude.vertex_groups:
    dt=body.modifiers.new('m12_dt','DATA_TRANSFER')
    dt.object=nude
    dt.use_vert_data=True
    dt.data_types_verts={'VGROUP_WEIGHTS'}
    dt.vert_mapping='POLYINTERP_NEAREST'
    dt.vertex_group='m12_shrink'
    dt.mix_mode='REPLACE'
    try:
        dt.layers_vgroup_select_src='ALL'
        dt.layers_vgroup_select_dst='NAME'
    except Exception as ex:
        log(f'dt layer flags: {ex}')
    try:
        bpy.ops.object.modifier_apply(modifier='m12_dt')
        log('data-transfer weights applied')
    except Exception as ex:
        log(f'dt apply {ex}')
        # leave modifier? remove to avoid export issues
        if 'm12_dt' in body.modifiers:
            body.modifiers.remove(body.modifiers['m12_dt'])
else:
    log('nude has no vgroups; skip DT')

# clamp 4
bone_idx={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
over=0
for v in body.data.vertices:
    infl=[(g.group,g.weight) for g in v.groups if g.group in bone_idx and g.weight>0]
    if len(infl)>4:
        over+=1; infl.sort(key=lambda t:-t[1])
        keep,drop=infl[:4],infl[4:]; s=sum(w for _,w in keep) or 1
        for gid,_ in drop: body.vertex_groups[gid].remove([v.index])
        for gid,w in keep: body.vertex_groups[gid].add([v.index], w/s, 'REPLACE')
log(f'clamped >4 were {over}')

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
log(f'after SW+DT arms-up stretch {g*1000:.1f}mm edge={e} at {tuple(round(x,4) for x in ba) if ba else None} -- {tuple(round(x,4) for x in bb) if bb else None}')

# ---- zipper faces: in arms-up, face center still far from posed nude, in shoulder ----
apply_keys(arm,AU); apply_keys(nude_arm,AU)
up2=eval_world_co(body); nup2=eval_world_co(nude); kdu2=build_kd(nup2)
# rest after shrink
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
rest2=eval_world_co(body)

zip_faces=set()
for p in body.data.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs): continue
    cr=sum((rest2[v] for v in vs), Vector())/len(vs)
    if not in_shoulder_armpit(cr) and not in_thigh_flap(cr):
        continue
    cu=sum((up2[v] for v in vs), Vector())/len(vs)
    du=kdu2.find(cu)[2]
    # also large posed area vs rest area
    def area(cs, vs):
        if len(vs)<3: return 0
        a,b,c=cs[vs[0]],cs[vs[1]],cs[vs[2]]
        return (b-a).cross(c-a).length*0.5
    if du>=0.014:
        zip_faces.add(p.index)
    elif du>=0.010 and area(up2,vs)>area(rest2,vs)*4 and area(up2,vs)>0.00004:
        zip_faces.add(p.index)
log(f'zipper faces={len(zip_faces)}')

# delete zipper + fill
me=body.data
bm=bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table()
dels=[bm.faces[i] for i in zip_faces if i<len(bm.faces)]
if dels:
    bmesh.ops.delete(bm, geom=dels, context='FACES')
loose_e=[e for e in bm.edges if not e.link_faces]
loose_v=[v for v in bm.verts if not v.link_faces]
if loose_e: bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
bound=[e for e in bm.edges if e.is_boundary]
log(f'after zipper delete bound={len(bound)} loose_v={len(loose_v)}')

# simple-cycle fill; reject large spanning by geometric split if needed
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

def cycles_from_bound(bm):
    bedges=[e for e in bm.edges if e.is_boundary]
    v2e=defaultdict(list)
    for e in bedges:
        v2e[e.verts[0]].append(e); v2e[e.verts[1]].append(e)
    unused=set(bedges); cycles=[]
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
    return cycles

inv=body.matrix_world.inverted()
kdr2=build_kd(eval_world_co(nude))

def fill_loop(vs, tag):
    vs=[v for v in vs if v.is_valid]
    if len(vs)<3: return
    # if loop is large and centroid far, try a short-chord split first
    wpts=[body.matrix_world@v.co for v in vs]
    c=sum(wpts, Vector())/len(wpts)
    dn=kdr2.find(c)[2]
    n=len(vs)
    if n>=16 and dn>=0.008:
        best=None; best_score=1e9
        for i in range(n):
            for j in range(i+1,n):
                n1=j-i+1; n2=n-n1+2
                if n1<5 or n2<5: continue
                chord=(wpts[i]-wpts[j]).length
                if chord>0.025: continue
                c1=sum(wpts[i:j+1], Vector())/n1
                pts2=wpts[j:]+wpts[:i+1]
                c2=sum(pts2, Vector())/len(pts2)
                d1=kdr2.find(c1)[2]; d2=kdr2.find(c2)[2]
                score=max(d1,d2)+0.2*chord
                if score<best_score:
                    best_score=score; best=(i,j,d1,d2,chord)
        if best and best_score<dn-0.002:
            i,j,d1,d2,chord=best
            log(f'  {tag} split n={n} d={dn*1000:.1f} -> {d1*1000:.1f}/{d2*1000:.1f} chord={chord*1000:.1f}')
            a,b=vs[i],vs[j]
            loop1=vs[i:j+1]
            loop2=vs[j:]+vs[:i+1]
            fill_loop(loop1, tag+'.1'); fill_loop(loop2, tag+'.2')
            return
    try:
        f=bm.faces.new(vs); f.smooth=True
        log(f'  fill {tag} n={n} ngon dcent={dn*1000:.1f}')
    except Exception as ex:
        loc,idx,d=kdr2.find(c)
        cv=bm.verts.new(inv@loc)
        ok=0
        for a,b in zip(vs, vs[1:]+vs[:1]):
            try:
                f=bm.faces.new((cv,a,b)); f.smooth=True; ok+=1
            except Exception:
                pass
        log(f'  fill {tag} n={n} fan={ok} ({ex})')

for ci,cyc in enumerate(cycles_from_bound(bm)):
    fill_loop(cyc, f'Z{ci}')

bm.edges.ensure_lookup_table()
left=[e for e in bm.edges if e.is_boundary]
if left:
    try:
        ret=bmesh.ops.holes_fill(bm, edges=left, sides=0)
        log(f'holes_fill +{len(ret.get("faces") or [])}')
    except Exception as ex:
        log(f'holes_fill {ex}')
ng=[f for f in bm.faces if f.is_valid and len(f.verts)>4]
if ng:
    try:
        bmesh.ops.triangulate(bm, faces=ng)
        log(f'triangulated {len(ng)}')
    except Exception as ex:
        log(f'tri {ex}')
try:
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.is_valid])
except Exception:
    pass
bm.to_mesh(me); me.update(); bm.free()

bpy.context.view_layer.objects.active=body
for o in bpy.data.objects:
    o.select_set(o is body)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
try: bpy.ops.mesh.fill_holes(sides=0)
except Exception as ex: log(f'bpy fill_holes {ex}')
try: bpy.ops.mesh.normals_make_consistent(inside=False)
except Exception: pass
bpy.ops.object.mode_set(mode='OBJECT')

# shrink new fill verts
new_verts=[v.index for v in body.data.vertices if not any(g.group in bone_idx and g.weight>0 for g in v.groups)]
log(f'new/unweighted={len(new_verts)}')
if new_verts:
    if 'm12_new' in body.vertex_groups:
        body.vertex_groups.remove(body.vertex_groups['m12_new'])
    vg2=body.vertex_groups.new(name='m12_new')
    for i in new_verts: vg2.add([i],1.0,'REPLACE')
    sw=body.modifiers.new('m12_sw2','SHRINKWRAP')
    sw.target=nude; sw.wrap_method='NEAREST_SURFACEPOINT'; sw.wrap_mode='ON_SURFACE'
    sw.offset=0.0003; sw.vertex_group='m12_new'
    sw.use_negative_direction=True; sw.use_positive_direction=True
    bpy.context.view_layer.objects.active=body
    try:
        bpy.ops.object.modifier_apply(modifier='m12_sw2'); log('new verts shrinkwrapped')
    except Exception as ex:
        log(f'sw2 {ex}')
    # flood weights
    adj=defaultdict(set)
    for p in body.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs,vs[1:]+vs[:1]):
            adj[a].add(b); adj[b].add(a)
    unw=list(new_verts)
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
            for gid,wt in items:
                body.vertex_groups[gid].add([i], wt/s, 'REPLACE')
        unw=still
        if not still: break
    log(f'still unw={len(unw)}')

# UVs for bad faces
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

g,e,ba,bb=max_stretch(AU)
log(f'final arms-up stretch {g*1000:.1f}mm edge={e} at {tuple(round(x,4) for x in ba) if ba else None} -- {tuple(round(x,4) for x in bb) if bb else None}')

# clay shots
mat_store=list(body.data.materials)
matc=bpy.data.materials.new('m12_clay_a7'); matc.use_nodes=True; nt=matc.node_tree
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

shot(os.path.join(PRE,'a7_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'a7_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(os.path.join(PRE,'a7_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'a7_shoulder_up.png'), (0,0.02,0.78),(0,0.90,0.10), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a7_armpit_L_up.png'), (-0.10,0.00,0.76),(0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a7_armpit_R_up.png'), (0.08,0.00,0.76),(-0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a7_thigh.png'), (-0.10,0.02,0.44),(0.05,0.55,0.12), lens=50, resy=600)
shot(os.path.join(PRE,'a7_back.png'), (0,0,0.90),(0,-2.55,0.12))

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
print('M12A7_DONE')
