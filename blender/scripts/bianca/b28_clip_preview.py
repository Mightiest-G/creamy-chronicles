# Preview a few clip-tweak settings on b24_final. Do not save the blend.
import bpy, sys, os, math
from mathutils import Vector, Quaternion

A=sys.argv[sys.argv.index('--')+1:]; SRC, ODIR = A[0], A[1]
os.makedirs(ODIR, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']
arm=bpy.data.objects['Bianca_Rig']
sc=bpy.context.scene

def bn(name):
    for pref in ('mixamorig:', ''):
        if pref+name in arm.pose.bones:
            return pref+name
    raise KeyError(name)
LS,RS,LA,RA=bn('LeftShoulder'),bn('RightShoulder'),bn('LeftArm'),bn('RightArm')

def pose_clip(act, frame):
    if arm.animation_data:
        for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    sc.frame_set(int(frame)); bpy.context.view_layer.update()

def apply_k(k, bones):
    ident=Quaternion((1,0,0,0))
    for name in bones:
        pb=arm.pose.bones[name]
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=ident.slerp(pb.rotation_quaternion, 1.0-k)
    bpy.context.view_layer.update()

# cameras / render
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA' and ob.name.startswith('b28'):
        try: bpy.data.objects.remove(ob, do_unlink=True)
        except Exception: pass
cam=bpy.data.objects.new('b28c', bpy.data.cameras.new('b28c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sh.color_type='TEXTURE'
if sc.world is None: sc.world=bpy.data.worlds.new('b28w')
sc.world.color=(0.22,0.22,0.22)
try: sh.background_type='WORLD'
except Exception: pass
sc.render.film_transparent=False
sc.render.resolution_x=800; sc.render.resolution_y=800
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'

def place(which):
    if which=='game34':
        t=Vector((0.0,-0.02,1.22)); off=Vector((0.8,-1.2,0.15)); cam.data.lens=40
    else:
        t=Vector((0.05,-0.14,1.20)); off=Vector((0.35,-0.45,0.08)); cam.data.lens=50
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()

def shoot(path, which):
    place(which)
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER', path, flush=True)

cases=[
    ('aim_k0', 'aim', 34, 0.0, []),
    ('aim_sh012', 'aim', 34, 0.12, [LS,RS]),
    ('aim_sa020', 'aim', 34, 0.20, [LS,RS,LA,RA]),
    ('aim_left025', 'aim', 34, 0.25, [LS,LA]),
    ('fire_k0', 'fire', 5, 0.0, []),
    ('fire_sh012', 'fire', 5, 0.12, [LS,RS]),
    ('fire_sa020', 'fire', 5, 0.20, [LS,RS,LA,RA]),
]
for tag,act,fr,k,bones in cases:
    pose_clip(act,fr)
    if k and bones:
        apply_k(k,bones)
    for which in ('game34','zoomL'):
        shoot(os.path.join(ODIR, f'{tag}_{which}.png'), which)

print('DONE clip preview, unsaved')
