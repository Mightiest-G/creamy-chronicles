"""Slim: pack C2 albedo into the C blend and render a few previews."""
import bpy, os, gc
from mathutils import Vector

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
TEX=os.path.join(WORK,'m12_c_basecolor.png')
SRC=os.path.join(WORK,'m12_c.blend')
OUT=os.path.join(WORK,'m12_c2.blend')
PRE=os.path.join(WORK,'preview')

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.C2 preview pack ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
me=body.data
img=None
for mat in me.materials:
    if not mat or not mat.use_nodes: continue
    for n in mat.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            img=n.image
            n.extension='EXTEND'
if img.packed_file:
    try: img.unpack(method='REMOVE')
    except Exception as e: log(f'unpack {e}')
img.filepath=TEX
img.reload()
img.pack()
log(f'packed {TEX} {tuple(img.size)}')
gc.collect()

for o in list(bpy.data.objects):
    if o.type=='MESH' and o!=body: o.hide_render=True
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples=4
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=False
if sc.world is None:
    w=bpy.data.worlds.new('we'); sc.world=w
sc.world.color=(0.42,0.42,0.44)
# lights
for name,e,rot in (('m12L',3.0,(0.8,0,2.5)),('m12L2',1.1,(1.0,0,-0.8))):
    if name not in bpy.data.objects:
        o=bpy.data.objects.new(name, bpy.data.lights.new(name,'SUN'))
        o.data.energy=e; o.rotation_euler=rot; sc.collection.objects.link(o)
cam=bpy.data.objects.get('m12cam')
if cam is None:
    cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam')); sc.collection.objects.link(cam)
sc.camera=cam

def clear_pose():
    for b in arm.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
def shot(path, tgt, off, lens=70, resy=600, resx=520):
    sc.render.resolution_y=resy; sc.render.resolution_x=resx
    clear_pose(); bpy.context.view_layer.update()
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log('  render '+os.path.basename(path))

shot(os.path.join(PRE,'c2_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'c2_chest.png'), (0,0.10,0.66),(0,0.62,0.04), lens=50)
shot(os.path.join(PRE,'c2_crotch.png'), (0,-0.02,0.45),(0.08,0.34,-0.05), lens=50)

bpy.ops.wm.save_as_mainfile(filepath=OUT)
log(f'saved {OUT}')
print('M12C2P_DONE')
