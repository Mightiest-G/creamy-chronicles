"""M12.D — knuckle volume, left dorsum crease, improved rest/fist/grip poses.
Start from C3 blend, reload C3b albedo from disk, pack, sculpt hands, preview, save.
"""
import bpy, math, os, gc
from mathutils import Vector
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_c3.blend')
TEX=os.path.join(WORK,'m12_c_basecolor.png')
OUT=os.path.join(WORK,'m12_d.blend')
PRE=os.path.join(WORK,'preview')

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.D knuckle volume + poses ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
me=body.data
mw=body.matrix_world
# reload latest albedo from disk and pack (file contents, no foreach_set)
img=None
for mat in me.materials:
    if not mat or not mat.use_nodes: continue
    for n in mat.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            img=n.image
            n.extension='EXTEND'
if img and img.packed_file:
    try: img.unpack(method='REMOVE')
    except Exception as e: log('unpack '+str(e))
if img:
    img.filepath=TEX
    img.source='FILE'
    img.reload()
    img.pack()
    log(f'reloaded albedo {TEX} {tuple(img.size)}')

# ---------- knuckle sculpt in rest pose ----------
# ensure rest, depsgraph
for b in arm.pose.bones:
    b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
bpy.context.view_layer.update()
me.update()

part={g.name:g.index for g in body.vertex_groups if g.name.startswith('_part')}
def in_group(v, name):
    gi=part.get(name)
    if gi is None: return False
    return any(g.group==gi and g.weight>0.3 for g in v.groups)

# bone world heads (rest, armature in world)
def bone_head(name):
    b=arm.data.bones.get(name)
    if not b: return None
    return arm.matrix_world @ b.head_local
def bone_tail(name):
    b=arm.data.bones.get(name)
    if not b: return None
    return arm.matrix_world @ b.tail_local
def bone_axis(name):
    """bone y-axis (along bone) and a guessed dorsal axis from hand bone."""
    b=arm.data.bones.get(name)
    if not b: return None, None
    M=arm.matrix_world @ b.matrix_local
    y=(M.to_3x3() @ Vector((0,1,0))).normalized()
    z=(M.to_3x3() @ Vector((0,0,1))).normalized()
    x=(M.to_3x3() @ Vector((1,0,0))).normalized()
    return y, (x,y,z)

# dorsal = back of hand: use Hand bone's -Z or +Z, chosen as the axis more aligned with +Y world
# (in this bind, palms face roughly inward, backs face roughly +Y / outward-front)
def hand_dorsal(side):
    y,(x,yy,z)=bone_axis(f'mixamorig:{side}Hand')
    # pick the axis with greatest +Y (toward camera / back of hanging hand is often +Y)
    cands=[x,-x,z,-z]
    return max(cands, key=lambda v: v.y)

# joints to inflate: MCP = finger *1 head, PIP = *2 head
joints=[]
for side in ('Left','Right'):
    dors=hand_dorsal(side)
    log(f'{side} dorsal ~ {tuple(round(c,3) for c in dors)}')
    for finger in ('Index','Middle','Ring','Pinky'):
        h1=bone_head(f'mixamorig:{side}Hand{finger}1')
        h2=bone_head(f'mixamorig:{side}Hand{finger}2')
        h3=bone_head(f'mixamorig:{side}Hand{finger}3')
        if h1: joints.append(('MCP', side, h1, 0.0032, 0.010, dors))  # 3.2mm, 10mm falloff
        if h2: joints.append(('PIP', side, h2, 0.0022, 0.008, dors))
        # slight DIP knuckle
        if h3: joints.append(('DIP', side, h3, 0.0012, 0.006, dors))
    # thumb MCP/IP milder
    t1=bone_head(f'mixamorig:{side}HandThumb2')
    t2=bone_head(f'mixamorig:{side}HandThumb3')
    if t1: joints.append(('TMCP', side, t1, 0.0016, 0.008, dors))
    if t2: joints.append(('TIP', side, t2, 0.0010, 0.006, dors))

# also add a soft pad over the dorsum of the hand (metacarpal ridge) near Hand bone tail
for side in ('Left','Right'):
    d=hand_dorsal(side)
    ht=bone_tail(f'mixamorig:{side}Hand')
    if ht:
        joints.append(('META', side, ht, 0.0014, 0.018, d))

# move only hand verts, only on the dorsal side of each joint
part_of={'Left':'_part_handL','Right':'_part_handR'}
delta=[Vector((0,0,0)) for _ in me.vertices]
nmove=0
# precollect hand vert indices
hand_idx={s:[i for i,v in enumerate(me.vertices) if in_group(v, part_of[s])] for s in ('Left','Right')}
log(f'hand verts L={len(hand_idx["Left"])} R={len(hand_idx["Right"])}')

# vertex normals in world
me.calc_normals_split() if hasattr(me,'calc_normals_split') else None
me.update()
wnor=[]
inv=mw.inverted().transposed().to_3x3()
for v in me.vertices:
    wnor.append((inv @ v.normal).normalized())

for kind,side,center,amp,fall,dors in joints:
    idxs=hand_idx[side]
    local_n=0; local_max=0
    for i in idxs:
        p=mw@me.vertices[i].co
        off=p-center
        # only dorsal hemisphere
        if off.dot(dors) < -0.002:  # allow a little around the equator
            continue
        d=off.length
        if d>fall*1.6: continue
        w=math.exp(-(d*d)/(2*(fall*0.45)**2))
        # also weight by how dorsal the normal is
        nd=max(0.0, wnor[i].dot(dors))
        w *= 0.4+0.6*nd
        if w<0.02: continue
        # move along world normal (outward) plus a bit of dorsal
        direc=(0.7*wnor[i] + 0.3*dors).normalized()
        dv=direc*(amp*w)
        delta[i]+=dv
        local_n+=1
        local_max=max(local_max, dv.length)
    nmove+=local_n
    log(f'  {side} {kind} n={local_n} max={local_max*1000:.2f}mm')

# left dorsum crease: inflate concave verts on left hand back
Lidx=hand_idx['Left']
dorsL=hand_dorsal('Left')
# laplacian in world
# build adjacency
adj=defaultdict(set)
for e in me.edges:
    a,b=e.vertices
    adj[a].add(b); adj[b].add(a)
crease=0; cmax=0
for i in Lidx:
    if wnor[i].dot(dorsL)<0.25: continue  # dorsal only
    p=mw@me.vertices[i].co
    nbrs=list(adj[i])
    if len(nbrs)<3: continue
    c=Vector((0,0,0))
    for j in nbrs:
        c+=mw@me.vertices[j].co
    c/=len(nbrs)
    lap=c-p  # points toward neighbors; if this aligns with dorsal, vert is a valley on the back
    depth=lap.dot(dorsL)
    if depth>0.0008:  # 0.8mm valley
        w=min(1.0, depth/0.003)
        dv=dorsL*(0.0018*w)  # up to 1.8mm fill
        delta[i]+=dv
        crease+=1
        cmax=max(cmax, dv.length)
log(f'left dorsum crease fill n={crease} max={cmax*1000:.2f}mm')

# apply, clamp total displacement
applied=0; amax=0
for i,dv in enumerate(delta):
    L=dv.length
    if L<1e-7: continue
    if L>0.0055:  # cap 5.5 mm
        dv=dv*(0.0055/L); L=0.0055
    me.vertices[i].co += mw.inverted().to_3x3() @ dv
    applied+=1; amax=max(amax,L)
me.update()
log(f'applied sculpt verts={applied} max={amax*1000:.2f}mm')

# topology check
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
bm.verts.index_update(); bm.edges.index_update()
bound=sum(1 for e in bm.edges if not e.is_manifold or e.is_boundary)
nonman=sum(1 for e in bm.edges if not e.is_manifold)
log(f'after sculpt v={len(bm.verts)} f={len(bm.faces)} bound={bound} nonman={nonman}')
bm.free()

# ---------- improved poses ----------
def fingers(side, sign, curl, thumb_opp=35, thumb_curl=40, index_scale=1.0, thumb1=None, pinky_scale=0.95):
    keys=[]; a1,a2,a3=curl
    for finger,sc in (('Index',index_scale),('Middle',1.0),('Ring',1.0),('Pinky',pinky_scale)):
        keys.append((f'{side}Hand{finger}1', (sign*a1*sc,0,0)))
        keys.append((f'{side}Hand{finger}2', (sign*a2*sc,0,0)))
        keys.append((f'{side}Hand{finger}3', (sign*a3*sc,0,0)))
    t1 = thumb1 if thumb1 is not None else (sign*8, sign*thumb_opp, 18)
    keys.append((f'{side}HandThumb1', t1))
    keys.append((f'{side}HandThumb2', (sign*thumb_curl, 0, 0)))
    keys.append((f'{side}HandThumb3', (sign*thumb_curl*0.85, 0, 0)))
    return keys

# rest: relaxed curl, not a flat board and not a claw
REST=(fingers('Left', 1,(16,24,14), thumb_opp=20, thumb_curl=16, thumb1=(8,20,12))
     +fingers('Right',-1,(16,24,14), thumb_opp=20, thumb_curl=16, thumb1=(-8,-20,12)))
# fist: rounded — more even curl, thumb wraps over
FIST=(fingers('Left', 1,(50,88,68), thumb_opp=58, thumb_curl=48, thumb1=(12,58,28), pinky_scale=1.0)
     +fingers('Right',-1,(50,88,68), thumb_opp=58, thumb_curl=48, thumb1=(-12,-58,28), pinky_scale=1.0))
# grip: rifle/pipe, index slightly less, thumb opposes
GRIP=(fingers('Left', 1,(40,58,42), thumb_opp=42, thumb_curl=32, index_scale=0.62, thumb1=(10,42,20))
     +fingers('Right',-1,(40,58,42), thumb_opp=42, thumb_curl=32, index_scale=0.62, thumb1=(-10,-42,20)))

# store as custom properties / actions so later evidence can reuse
def make_action(name, keys):
    act=bpy.data.actions.get(name) or bpy.data.actions.new(name)
    act.fcurves.clear()
    # just store pose as a single keyframe 1
    # we'll also stash as a text block
    return act
# write keys to a text block for the evidence script
import json
pose_dump={
    'REST':[(n,list(eu)) for n,eu in REST],
    'FIST':[(n,list(eu)) for n,eu in FIST],
    'GRIP':[(n,list(eu)) for n,eu in GRIP],
}
open(os.path.join(WORK,'m12_hand_poses.json'),'w').write(json.dumps(pose_dump))
log('wrote m12_hand_poses.json')

# ---------- previews ----------
for o in list(bpy.data.objects):
    if o.type=='MESH' and o is not body:
        o.hide_render=True
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples=4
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

def clear_pose():
    for b in arm.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
def apply(keys):
    clear_pose()
    for n,eu in keys:
        bn='mixamorig:'+n
        if bn in arm.pose.bones:
            b=arm.pose.bones[bn]; b.rotation_mode='XYZ'
            b.rotation_euler=[math.radians(x) for x in eu]
    bpy.context.view_layer.update()

# clay mat swap helper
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

def shot(path, tgt, off, keys, lens=50, resy=560, resx=560):
    sc.render.resolution_y=resy; sc.render.resolution_x=resx
    apply(keys)
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log('  render '+os.path.basename(path))

# both hands front at each pose, textured + clay; plus chest to confirm areolae after C3b
shot(os.path.join(PRE,'d_chest.png'), (0,0.10,0.66),(0,0.62,0.04), [], lens=50)
shot(os.path.join(PRE,'d_rest.png'), (0,0.02,0.50),(0,0.70,0.10), REST)
shot(os.path.join(PRE,'d_fist.png'), (0,0.02,0.50),(0,0.70,0.10), FIST)
shot(os.path.join(PRE,'d_grip.png'), (0,0.02,0.50),(0,0.70,0.10), GRIP)
# close L and R fist (the critical "not a claw" test)
shot(os.path.join(PRE,'d_fist_L.png'), (-0.12,0.05,0.48),(0.05,0.45,0.08), FIST)
shot(os.path.join(PRE,'d_fist_R.png'), (0.13,0.00,0.48),(-0.05,0.45,0.08), FIST)
set_clay(True)
shot(os.path.join(PRE,'d_clay_rest.png'), (0,0.02,0.50),(0,0.70,0.10), REST)
shot(os.path.join(PRE,'d_clay_fist.png'), (0,0.02,0.50),(0,0.70,0.10), FIST)
shot(os.path.join(PRE,'d_clay_fist_L.png'), (-0.12,0.05,0.48),(0.05,0.45,0.08), FIST)
shot(os.path.join(PRE,'d_clay_grip.png'), (0,0.02,0.50),(0,0.70,0.10), GRIP)
set_clay(False)
clear_pose()

bpy.ops.wm.save_as_mainfile(filepath=OUT)
log(f'saved {OUT}')
print('M12D_DONE')
