"""M12.F — full evidence set, walk sheet (reframed), glb export, snapshot."""
import bpy, math, os, gc, json, shutil
from mathutils import Vector
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_e.blend')
EVID='/workspace/project2/maya_repair/evidence'
PRE=os.path.join(WORK,'preview')
SNAP='/workspace/project2/maya_repair/maya_repair_candidate_M12'
LIVE='/workspace/project2/maya_repair/maya_repair_candidate'
POSES=json.loads(open(os.path.join(WORK,'m12_hand_poses.json')).read())
FRAMES=json.loads(open(os.path.join(WORK,'m12_walk_frames.json')).read())
os.makedirs(EVID, exist_ok=True)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.F evidence + export ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
me=body.data
mw=body.matrix_world

# ensure albedo is the C3b file and packed
TEX=os.path.join(WORK,'m12_c_basecolor.png')
img=None
for mat in me.materials:
    if not mat or not mat.use_nodes: continue
    for n in mat.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            img=n.image
            n.extension='EXTEND'
if img:
    if img.packed_file:
        try: img.unpack(method='REMOVE')
        except Exception: pass
    img.filepath=TEX
    img.source='FILE'
    img.reload()
    img.pack()
    log(f'albedo packed {TEX}')

WALK=arm.animation_data.action if arm.animation_data else None
log(f'walk action={WALK.name if WALK else None}')

def clear_action():
    if arm.animation_data:
        arm.animation_data.action=None
    for b in arm.pose.bones:
        b.rotation_mode='XYZ'
        b.rotation_euler=(0,0,0)
        b.location=(0,0,0)
        b.scale=(1,1,1)
    bpy.context.view_layer.update()

def apply_keys(keys):
    clear_action()
    for n,eu in keys:
        bn='mixamorig:'+n
        if bn in arm.pose.bones:
            b=arm.pose.bones[bn]; b.rotation_mode='XYZ'
            b.rotation_euler=[math.radians(float(x)) for x in eu]
    bpy.context.view_layer.update()

def enable_walk(fi):
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action=WALK
    for b in arm.pose.bones:
        b.rotation_mode='QUATERNION'
    sc.frame_set(int(fi))
    bpy.context.view_layer.update()

REST=POSES['REST']; FIST=POSES['FIST']; GRIP=POSES['GRIP']
AU=[('LeftArm',(-80,0,0)),('RightArm',(80,0,0)),('LeftShoulder',(-10,0,0)),('RightShoulder',(10,0,0))]
SP=[('LeftUpLeg',(0,0,-25)),('RightUpLeg',(0,0,25))]
HT=[('Head',(0,45,0)),('Neck',(0,15,0))]

# measure arms-up stretch
def max_stretch(keys):
    # rest edge lens
    clear_action()
    rest={}
    for e in me.edges:
        a,b=e.vertices
        rest[e.index]=(mw@me.vertices[a].co - mw@me.vertices[b].co).length
    apply_keys(keys)
    # need posed mesh: disable? armature modifier is on, pose should deform via depsgraph
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg)
    em=ev.to_mesh()
    emw=ev.matrix_world
    mx=0; edge=None
    for e in em.edges:
        a,b=e.vertices
        L=(emw@em.vertices[a].co - emw@em.vertices[b].co).length
        g=L-rest.get(e.index, L)
        if g>mx:
            mx=g
            pa=emw@em.vertices[a].co; pb=emw@em.vertices[b].co
            edge=(tuple(round(x,4) for x in pa), tuple(round(x,4) for x in pb), rest.get(e.index,0), L)
    ev.to_mesh_clear()
    return mx, edge

st,ed=max_stretch(AU)
log(f'arms-up stretch {st*1000:.1f} mm edge={ed}')

# render setup
for o in list(bpy.data.objects):
    if o.type=='MESH' and o is not body:
        o.hide_render=True
    if o.type in {'LIGHT','CAMERA'} and o.name not in {'m12L','m12L2','m12cam'}:
        try: bpy.data.objects.remove(o, do_unlink=True)
        except Exception: pass
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples=5
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=False
if sc.world is None:
    w=bpy.data.worlds.new('we'); sc.world=w
sc.world.use_nodes=False
sc.world.color=(0.42,0.42,0.44)
for name,e,rot in (('m12L',3.0,(0.8,0,2.5)),('m12L2',1.1,(1.0,0,-0.8))):
    if name not in bpy.data.objects:
        o=bpy.data.objects.new(name, bpy.data.lights.new(name,'SUN'))
        o.data.energy=e; o.rotation_euler=rot; sc.collection.objects.link(o)
cam=bpy.data.objects.get('m12cam')
if cam is None:
    cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam'))
    sc.collection.objects.link(cam)
sc.camera=cam

# clay
orig_mats=list(me.materials)
matc=bpy.data.materials.get('m12_clay') or bpy.data.materials.new('m12_clay')
matc.use_nodes=True
nt=matc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled')
bsdf.inputs['Base Color'].default_value=(0.72,0.70,0.68,1)
bsdf.inputs['Roughness'].default_value=0.55
outn=nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(bsdf.outputs['BSDF'], outn.inputs['Surface'])

def set_clay(on):
    me.materials.clear()
    if on:
        me.materials.append(matc)
    else:
        for m in orig_mats: me.materials.append(m)

def release():
    rr=bpy.data.images.get('Render Result')
    if rr:
        try: rr.buffers_free()
        except Exception: pass
    gc.collect()

def shot(name, tgt, off, keys=None, lens=70, resy=700, resx=None, walk_frame=None, dest=EVID):
    sc.render.resolution_y=resy
    sc.render.resolution_x=resx if resx else (600 if resy==700 else resy)
    if walk_frame is not None:
        enable_walk(walk_frame)
    elif keys:
        apply_keys(keys)
    else:
        clear_action()
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    path=os.path.join(dest, name)
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log('  render '+name)
    release()

# ---- M11-equivalent stills (textured) ----
shot('m12_front.png', (0,0,0.90),(0,2.55,0.12))
shot('m12_side.png', (0,0,0.90),(2.45,0.25,0.12))
shot('m12_back.png', (0,0,0.90),(0,-2.55,0.12))
shot('m12_crotch.png', (0,-0.02,0.45),(0.08,0.34,-0.05), lens=50, resy=600)
shot('m12_armsup.png', (0,0,0.95),(0,2.5,0.15), AU)
shot('m12_spread.png', (0,0,0.85),(0,2.4,0.15), SP)
shot('m12_chest.png', (0,0.08,0.68),(0,0.70,0.10), lens=50, resy=600)
shot('m12_hands.png', (-0.12,0.05,0.50),(0.05,0.50,0.08), REST, lens=50, resy=600)
shot('m12_hands_r.png', (0.13,0.00,0.50),(-0.05,0.50,0.08), REST, lens=50, resy=600)
shot('m12_rest.png', (0,0.02,0.50),(0,0.70,0.10), REST, lens=50, resy=600)
shot('m12_fist.png', (0,0.02,0.50),(0,0.70,0.10), FIST, lens=50, resy=600)
shot('m12_grip.png', (0,0.02,0.50),(0,0.70,0.10), GRIP, lens=50, resy=600)
shot('m12_headturn.png', (0,0,1.05),(0,1.3,0.12), HT, lens=50, resy=600)

# ---- walk sheet, full-body neutral cameras (front + profile) ----
# lower and farther so feet are in frame
walk_front_tgt=(0,0,0.70); walk_front_off=(0,3.2,0.25)
walk_side_tgt=(0,0,0.70); walk_side_off=(3.2,0.15,0.25)
# unique frames
used=set(); wf=[]
for k in ('contact_L','passing','contact_R','passing2'):
    fi=int(FRAMES[k])
    if fi in used: fi = fi+8 if fi+8<=32 else max(1,fi-8)
    used.add(fi); wf.append((k,fi))
for k,fi in wf:
    shot(f'm12_walk_{k}_{fi}.png', walk_front_tgt, walk_front_off, walk_frame=fi, resy=700, resx=500)
    shot(f'm12_walk_side_{k}_{fi}.png', walk_side_tgt, walk_side_off, walk_frame=fi, resy=700, resx=500)
# also a single 'm12_walk.png' as the first contact front (compat with M11 name)
shot('m12_walk.png', walk_front_tgt, walk_front_off, walk_frame=wf[0][1], resy=700, resx=500)

# ---- per-hand front/side/back at rest,fist,grip ----
def hand_center(side):
    # after pose applied
    gi=body.vertex_groups.get('_part_handL' if side=='L' else '_part_handR')
    if not gi: return Vector((-0.12 if side=='L' else 0.13, 0.02, 0.48))
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg); em=ev.to_mesh(); emw=ev.matrix_world
    acc=Vector(); n=0
    # map original group via evaluated indices (same)
    gidx=gi.index
    # evaluated mesh may lose groups; use original indices + posed coords from ev
    # safer: object-space from ev vertices of same count
    src_idx=[i for i,v in enumerate(me.vertices) if any(g.group==gidx and g.weight>0.3 for g in v.groups)]
    for i in src_idx:
        if i<len(em.vertices):
            acc += emw@em.vertices[i].co; n+=1
    ev.to_mesh_clear()
    return acc/n if n else Vector((-0.12 if side=='L' else 0.13, 0.02, 0.48))

POSEMAP={'rest':REST,'fist':FIST,'grip':GRIP}
# view offsets in world: front (+Y), side (outward X), back (-Y)
def hand_views(side, c):
    sx= -1 if side=='L' else 1
    return {
        'front': (c, (0, 0.28, 0.04)),
        'side':  (c, (sx*0.28, 0.02, 0.04)),
        'back':  (c, (0,-0.28, 0.04)),
    }

for clay in (False, True):
    set_clay(clay)
    tag='clay_' if clay else ''
    for pname,keys in POSEMAP.items():
        apply_keys(keys)
        for side in ('L','R'):
            c=hand_center(side)
            views=hand_views(side, c)
            for vname,(tgt,off) in views.items():
                shot(f'm12_{tag}hand{side}_{pname}_{vname}.png',
                     tuple(tgt), off, keys, lens=50, resy=520, resx=520)

# ---- clay body + shoulder/armpit close-ups ----
set_clay(True)
shot('m12_clay_front.png', (0,0,0.90),(0,2.55,0.12))
shot('m12_clay_crotch.png', (0,-0.02,0.45),(0.08,0.34,-0.05), lens=50, resy=600)
shot('m12_clay_hands.png', (-0.12,0.05,0.50),(0.05,0.50,0.08), REST, lens=50, resy=600)
shot('m12_clay_hands_r.png', (0.13,0.00,0.50),(-0.05,0.50,0.08), REST, lens=50, resy=600)
shot('m12_clay_armsup.png', (0,0,0.95),(0,2.5,0.15), AU)
shot('m12_clay_rest.png', (0,0.02,0.50),(0,0.70,0.10), REST, lens=50, resy=600)
shot('m12_clay_fist.png', (0,0.02,0.50),(0,0.70,0.10), FIST, lens=50, resy=600)
shot('m12_clay_grip.png', (0,0.02,0.50),(0,0.70,0.10), GRIP, lens=50, resy=600)
# shoulders + armpits, front and arms up (clay)
shot('m12_clay_shoulders.png', (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)
shot('m12_clay_armpit_L.png', (-0.08,0.02,0.70),(0.05,0.55,0.06), lens=50, resy=560, resx=560)
shot('m12_clay_armpit_R.png', (0.08,0.02,0.70),(-0.05,0.55,0.06), lens=50, resy=560, resx=560)
shot('m12_clay_shoulders_up.png', (0,0.02,0.78),(0,0.90,0.12), AU, lens=50, resy=600)
shot('m12_clay_armpit_L_up.png', (-0.10,0.02,0.72),(0.15,0.55,0.08), AU, lens=50, resy=560, resx=560)
shot('m12_clay_armpit_R_up.png', (0.10,0.02,0.72),(-0.15,0.55,0.08), AU, lens=50, resy=560, resx=560)
set_clay(False)

# also textured shoulder close for completeness
shot('m12_shoulders.png', (0,0.02,0.74),(0,0.85,0.10), lens=50, resy=600)

# ---- export rest-pose glb + blend ----
clear_action()
# keep walk action in the blend but not applied
if arm.animation_data:
    arm.animation_data.action=None
# save working blend first
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK,'m12_f.blend'))
log('saved work/m12/m12_f.blend')

# export glb at rest, with animations (walk) if exporter supports
glb_path=SNAP+'.glb'
export_kw=dict(
    filepath=glb_path,
    export_format='GLB',
    use_selection=False,
    export_apply=False,
    export_animations=True,
    export_frame_range=True,
    export_skins=True,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
)
try:
    bpy.ops.export_scene.gltf(**export_kw)
except TypeError as e:
    log('gltf kw adjust '+str(e))
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', export_skins=True, export_animations=True)
log(f'exported {glb_path} size={os.path.getsize(glb_path) if os.path.exists(glb_path) else 0}')

# snapshot blend
bpy.ops.wm.save_as_mainfile(filepath=SNAP+'.blend')
log(f'snapshot {SNAP}.blend')

print('M12F_DONE')
