"""M12.E2 — in-place walk: copy bone-local quaternions, no root travel."""
import bpy, math, os, json
from mathutils import Vector
import numpy as np

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_d.blend')
FBX='/workspace/ri-mixamo/clips/03_walking.fbx'
OUT=os.path.join(WORK,'m12_e.blend')
PRE=os.path.join(WORK,'preview')

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.E2 in-place quaternion walk ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
for o in list(bpy.data.objects):
    if o.type=='MESH' and o is not body:
        o.hide_render=True; o.hide_viewport=True

before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=FBX, automatic_bone_orientation=False, use_anim=True)
new_objs=[o for o in bpy.data.objects if o not in before]
src_arm=next(o for o in new_objs if o.type=='ARMATURE')
src_act=src_arm.animation_data.action if src_arm.animation_data else None
log(f'src {src_arm.name} act={src_act.name if src_act else None}')

# frame range
frs=[]
if src_act:
    for fc in src_act.fcurves:
        frs += [kp.co[0] for kp in fc.keyframe_points]
f0,f1=int(min(frs)), int(max(frs))
log(f'frames {f0}..{f1}')
sc=bpy.context.scene
sc.frame_start=f0; sc.frame_end=f1

def map_name(sn):
    if sn in arm.data.bones: return sn
    if not sn.startswith('mixamorig:') and ('mixamorig:'+sn) in arm.data.bones:
        return 'mixamorig:'+sn
    return None

# put dest bones in quaternion
for b in arm.pose.bones:
    b.rotation_mode='QUATERNION'
    b.rotation_quaternion=(1,0,0,0)
    b.location=(0,0,0)
    b.scale=(1,1,1)
if arm.animation_data:
    arm.animation_data.action=None
arm.animation_data_create()
new=bpy.data.actions.new('M12_Walk')
arm.animation_data.action=new

# bake each frame: copy local quats, zero locations (in-place)
n_mapped=0
for fi in range(f0, f1+1):
    sc.frame_set(fi)
    bpy.context.view_layer.update()
    for sb in src_arm.pose.bones:
        dn=map_name(sb.name)
        if not dn: continue
        db=arm.pose.bones[dn]
        db.rotation_mode='QUATERNION'
        db.rotation_quaternion=sb.rotation_quaternion.copy()
        # no location (in-place). keep scale 1
        db.location=(0,0,0)
        db.keyframe_insert('rotation_quaternion', frame=fi, group=dn)
        if fi==f0: n_mapped+=1
log(f'mapped bones={n_mapped} baked {f1-f0+1} frames')

# measure feet for sheet frames
def foot(side, fi):
    sc.frame_set(fi); bpy.context.view_layer.update()
    b=arm.pose.bones.get(f'mixamorig:{side}Foot')
    p=arm.matrix_world @ b.head
    return np.array([p.x,p.y,p.z])

frames=list(range(f0,f1+1))
ptsL=np.array([foot('Left',fi) for fi in frames])
ptsR=np.array([foot('Right',fi) for fi in frames])
rng=ptsL.max(0)-ptsL.min(0)
log(f'L foot range x,y,z={tuple(np.round(rng,4))} mid={tuple(np.round(ptsL.mean(0),4))}')
rngR=ptsR.max(0)-ptsR.min(0)
log(f'R foot range x,y,z={tuple(np.round(rngR,4))}')
# forward = axis with max range among x,y (not z)
axis=0 if rng[0]>=rng[1] else 1
log(f'forward axis={axis} ({"X" if axis==0 else "Y"})')
fwdL,fwdR=ptsL[:,axis], ptsR[:,axis]
iCL=int(np.argmax(fwdL)); iCR=int(np.argmax(fwdR))
dist=np.abs(fwdL-fwdR)
iP=int(np.argmin(dist))
# second passing: min in the other half of the cycle
half=len(frames)//2
if iP<half:
    iP2=half+int(np.argmin(dist[half:]))
else:
    iP2=int(np.argmin(dist[:half]))
picks={'contact_L':frames[iCL],'contact_R':frames[iCR],'passing':frames[iP],'passing2':frames[iP2]}
log('picks '+str(picks))
open(os.path.join(WORK,'m12_walk_frames.json'),'w').write(json.dumps(picks))
for fi in frames[::max(1,len(frames)//6)]:
    log(f'  f{fi} L={tuple(np.round(ptsL[frames.index(fi)],3))} R={tuple(np.round(ptsR[frames.index(fi)],3))}')

# remove imported
for o in list(new_objs):
    bpy.data.objects.remove(o, do_unlink=True)

# render
body.hide_render=False
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples=4
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=False
sc.render.resolution_x=480; sc.render.resolution_y=640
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
cam.data.lens=70
t=Vector((0,0,0.90)); cam.location=t+Vector((0,2.55,0.12))
cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()

# 4 unique frames
used=set(); ordered=[]
for k in ('contact_L','passing','contact_R','passing2'):
    fi=int(picks[k])
    if fi in used:
        fi=frames[(frames.index(fi)+len(frames)//4)%len(frames)]
    used.add(fi); ordered.append((k,fi))
for k,fi in ordered:
    sc.frame_set(int(fi))
    bpy.context.view_layer.update()
    sc.render.filepath=os.path.join(PRE, f'e2_walk_{k}_{fi}.png')
    bpy.ops.render.render(write_still=True)
    log(f'  render e2_walk_{k}_{fi}.png')

# leave action on armature but park at rest-looking frame? keep frame_start
# evidence will set frames for the sheet and clear for stills
sc.frame_set(f0)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log(f'saved {OUT}')
print('M12E2_DONE')
