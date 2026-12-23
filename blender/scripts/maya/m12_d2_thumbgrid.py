"""Try thumb-wrap / curl variants for a non-claw fist. Left hand close-up only."""
import bpy, math, os
from mathutils import Vector
LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_d.blend')
PRE=os.path.join(WORK,'preview')
def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
sc=bpy.context.scene
cam=bpy.data.objects.get('m12cam') or bpy.data.objects.get('c')
if cam is None:
    cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam'))
    sc.collection.objects.link(cam)
sc.camera=cam
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples=3
sc.render.resolution_x=400; sc.render.resolution_y=400
sc.view_settings.view_transform='Standard'
# clay for shape
matc=bpy.data.materials.get('m12_clay')
if matc:
    body.data.materials.clear(); body.data.materials.append(matc)

def clear():
    for b in arm.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
def setb(name, eu):
    bn='mixamorig:'+name
    if bn in arm.pose.bones:
        b=arm.pose.bones[bn]; b.rotation_mode='XYZ'
        b.rotation_euler=[math.radians(x) for x in eu]

def pose_fist(curl, thumb1, tcurl):
    clear()
    a1,a2,a3=curl
    for finger,sc in (('Index',1.0),('Middle',1.0),('Ring',1.0),('Pinky',1.0)):
        setb(f'LeftHand{finger}1', (a1*sc,0,0))
        setb(f'LeftHand{finger}2', (a2*sc,0,0))
        setb(f'LeftHand{finger}3', (a3*sc,0,0))
    setb('LeftHandThumb1', thumb1)
    setb('LeftHandThumb2', (tcurl,0,0))
    setb('LeftHandThumb3', (tcurl*0.85,0,0))
    bpy.context.view_layer.update()

def shot(name, tgt=(-0.12,0.05,0.48), off=(0.05,0.40,0.10)):
    cam.data.lens=50
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(PRE,name)
    bpy.ops.render.render(write_still=True)
    log('  '+name)

# variants: (tag, curl, thumb1, tcurl)
# Mixamo left thumb often needs a large +Y (or -Y) to cross the palm
VAR=[
    ('v1', (50,88,68), (12,58,28), 48),          # current
    ('v2', (50,88,68), (20,70,10), 50),
    ('v3', (50,88,68), (-10,70,20), 50),
    ('v4', (50,88,68), (30,-60,20), 50),          # flip Y
    ('v5', (50,88,68), (10,40,-40), 55),
    ('v6', (55,90,60), (0,80,40), 60),
    ('v7', (45,80,65), (15,50,50), 45),
    ('v8', (50,88,68), (40,30,40), 50),
    ('v9', (50,88,68), (0,0,70), 40),
    ('v10',(50,88,68), (60,40,0), 40),
    ('v11',(60,80,50), (20,55,35), 55),
    ('v12',(40,95,70), (12,58,28), 48),
]
for tag,curl,t1,tc in VAR:
    pose_fist(curl,t1,tc)
    shot(f'd2_{tag}.png')
    log(f'{tag} curl={curl} thumb1={t1} tcurl={tc}')
print('GRID_DONE')
