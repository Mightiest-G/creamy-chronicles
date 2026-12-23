"""M12.A8 — shrinkwrap remnants only, no weight transfer, no delete. See if rest
looks cleaner without exploding arms-up stretch."""
import bpy, os, math
from mathutils import Vector, kdtree
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.A8 shrinkwrap-only (no DT, no delete) ---\n')
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK,'m12_src.blend'))
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath='/workspace/drive_nov15/ex/Maya-Nude.glb')
nude=nude_arm=None
for o in list(bpy.data.objects):
    if o in before: continue
    o.name='NUDE_'+o.name
    if o.type=='MESH' and 'retopo' in o.name.lower(): nude=o
    elif o.type=='ARMATURE': nude_arm=o
    else:
        if o.type=='MESH': o.hide_set(True)
        o.hide_render=True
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
    if w.z>=0.845 or any(k in best for k in ('head','hand','cuff','braid')):
        PROTECTED.add(v.index)
clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
rest=eval_world_co(body); kdr=build_kd(eval_world_co(nude))
apply_keys(arm,AU); apply_keys(nude_arm,AU)
up=eval_world_co(body); kdu=build_kd(eval_world_co(nude))
clear_pose(arm); clear_pose(nude_arm)

def in_sh(w):
    x,y,z=w
    if z<0.655 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False
    if abs(x)<0.035 and y>0.02: return False
    return True
def in_th(w):
    x,y,z=w
    return (0.390<=z<=0.510) and abs(x)>=0.075 and (-0.04<=y<=0.08)

core=set()
for i,w in enumerate(rest):
    if i in PROTECTED: continue
    dr=kdr.find(w)[2]; du=kdu.find(up[i])[2]
    if in_sh(w) and (dr>=0.008 or du>=0.014): core.add(i)
    elif in_th(w) and dr>=0.007: core.add(i)
adj=defaultdict(set)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        adj[a].add(b); adj[b].add(a)
grow=set(core)
for _ in range(1):  # 1 ring only
    add=set()
    for i in grow:
        for j in adj[i]:
            if j not in PROTECTED and (in_sh(rest[j]) or in_th(rest[j])):
                add.add(j)
    grow |= add
log(f'core={len(core)} grow={len(grow)}')
if 'm12_shrink' in body.vertex_groups:
    body.vertex_groups.remove(body.vertex_groups['m12_shrink'])
vg=body.vertex_groups.new(name='m12_shrink')
for i in grow:
    vg.add([i], 1.0 if i in core else 0.4, 'REPLACE')
sw=body.modifiers.new('m12_sw','SHRINKWRAP')
sw.target=nude; sw.wrap_method='NEAREST_SURFACEPOINT'; sw.wrap_mode='ON_SURFACE'
sw.offset=0.0003; sw.vertex_group='m12_shrink'
sw.use_negative_direction=True; sw.use_positive_direction=True
bpy.context.view_layer.objects.active=body
bpy.ops.object.modifier_apply(modifier='m12_sw')
log('shrinkwrap applied (no DT)')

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
log(f'arms-up stretch {g*1000:.1f}mm at {tuple(round(x,4) for x in ba) if ba else None} -- {tuple(round(x,4) for x in bb) if bb else None}')

# clay 4 shots
mat_store=list(body.data.materials)
matc=bpy.data.materials.new('clay'); matc.use_nodes=True; nt=matc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled')
bsdf.inputs['Base Color'].default_value=(0.72,0.70,0.68,1)
bsdf.inputs['Roughness'].default_value=0.55
out=nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
body.data.materials.clear(); body.data.materials.append(matc)
for o in bpy.data.objects:
    if o.type=='MESH' and o!=body: o.hide_render=True
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples=4
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
if sc.world is None:
    w=bpy.data.worlds.new('we'); sc.world=w
sc.world.color=(0.42,0.42,0.44)
for name in ('m12cam','m12L','m12L2'):
    o=bpy.data.objects.get(name)
    if o: bpy.data.objects.remove(o, do_unlink=True)
L=bpy.data.objects.new('m12L', bpy.data.lights.new('m12L','SUN')); L.data.energy=3.0; L.rotation_euler=(0.8,0,2.5); sc.collection.objects.link(L)
L2=bpy.data.objects.new('m12L2', bpy.data.lights.new('m12L2','SUN')); L2.data.energy=1.1; L2.rotation_euler=(1.0,0,-0.8); sc.collection.objects.link(L2)
cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam')); sc.collection.objects.link(cam); sc.camera=cam
PRE=os.path.join(WORK,'preview')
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
shot(os.path.join(PRE,'a8_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'a8_armsup.png'), (0,0,0.95),(0,2.5,0.15), AU)
shot(os.path.join(PRE,'a8_shoulder.png'), (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'a8_armpit_L_up.png'), (-0.10,0.00,0.76),(0.15,0.55,0.12), AU, lens=50, resy=600)
shot(os.path.join(PRE,'a8_thigh.png'), (-0.10,0.02,0.44),(0.05,0.55,0.12), lens=50, resy=600)
body.data.materials.clear()
for m in mat_store: body.data.materials.append(m)
for o in list(bpy.data.objects):
    if o.name.startswith('NUDE_'):
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK,'m12_a8.blend'))
log('saved m12_a8.blend')
print('M12A8_DONE')
