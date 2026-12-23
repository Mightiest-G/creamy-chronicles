"""M12.E — retarget Mixamo 03_walking.fbx onto the Maya 55-bone armature and render a walk sheet."""
import bpy, math, os, shutil
from mathutils import Vector, Quaternion, Euler, Matrix

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_d.blend')
FBX='/workspace/ri-mixamo/clips/03_walking.fbx'
OUT=os.path.join(WORK,'m12_e.blend')
PRE=os.path.join(WORK,'preview')

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.E walk retarget ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
# hide extras
for o in list(bpy.data.objects):
    if o.type=='MESH' and o is not body:
        o.hide_render=True; o.hide_viewport=True

# record existing objects
before=set(bpy.data.objects)
before_acts=set(bpy.data.actions)
# import fbx animation only
kwargs=dict(filepath=FBX, automatic_bone_orientation=False, use_anim=True)
try:
    bpy.ops.import_scene.fbx(**kwargs)
except TypeError:
    bpy.ops.import_scene.fbx(filepath=FBX)

new_objs=[o for o in bpy.data.objects if o not in before]
new_acts=[a for a in bpy.data.actions if a not in before_acts]
log('imported objs: '+', '.join(f'{o.name}:{o.type}' for o in new_objs))
log('imported acts: '+', '.join(a.name for a in new_acts))

src_arm=next((o for o in new_objs if o.type=='ARMATURE'), None)
if src_arm is None:
    log('ERROR no source armature')
else:
    log(f'src arm {src_arm.name} bones={len(src_arm.data.bones)} loc={tuple(round(x,4) for x in src_arm.location)} rot={tuple(round(math.degrees(x),1) for x in src_arm.rotation_euler)} scale={tuple(round(x,4) for x in src_arm.scale)}')
    # bone names
    src_names=sorted(b.name for b in src_arm.data.bones)
    dst_names=sorted(b.name for b in arm.data.bones)
    log('src bones sample: '+', '.join(src_names[:8])+' ... n='+str(len(src_names)))
    log('dst bones sample: '+', '.join(dst_names[:8])+' ... n='+str(len(dst_names)))
    common=set(src_names)&set(dst_names)
    only_s=set(src_names)-set(dst_names)
    only_d=set(dst_names)-set(src_names)
    log(f'common={len(common)} only_src={len(only_s)} only_dst={len(only_d)}')
    if only_s: log('  only src '+str(list(only_s)[:10]))
    if only_d: log('  only dst '+str(list(only_d)[:10]))
    # compare hips rest
    def world_head(a, n):
        b=a.data.bones.get(n)
        if not b: return None
        return a.matrix_world @ b.head_local
    # try hip name
    hip_n=None
    for cand in ('mixamorig:Hips','Hips','mixamorig_Hips'):
        if cand in src_arm.data.bones or cand in arm.data.bones:
            hip_n=cand if cand in src_arm.data.bones else None
    # if src has no prefix
    if hip_n is None:
        for b in src_arm.data.bones:
            if b.name.endswith('Hips') or b.name=='Hips':
                hip_n=b.name; break
    log(f'hip name src={hip_n}')
    sh=world_head(src_arm, hip_n) if hip_n else None
    dh=world_head(arm, 'mixamorig:Hips')
    log(f'hips src={None if sh is None else tuple(round(x,4) for x in sh)} dst={None if dh is None else tuple(round(x,4) for x in dh)}')

    # action on src
    src_act=None
    if src_arm.animation_data and src_arm.animation_data.action:
        src_act=src_arm.animation_data.action
    elif new_acts:
        src_act=new_acts[0]
    log(f'src action={None if src_act is None else src_act.name} fcurves={0 if src_act is None else len(src_act.fcurves)}')
    if src_act:
        frs=[]
        for fc in src_act.fcurves:
            if fc.keyframe_points:
                frs += [kp.co[0] for kp in fc.keyframe_points]
        f0,f1=(min(frs),max(frs)) if frs else (1,30)
        log(f'frame range {f0:.1f}..{f1:.1f}')
    else:
        f0,f1=1,30

    # name map: src bone -> dst bone
    def map_name(sn):
        if sn in arm.data.bones: return sn
        # add/remove prefix
        if not sn.startswith('mixamorig:') and ('mixamorig:'+sn) in arm.data.bones:
            return 'mixamorig:'+sn
        if sn.startswith('mixamorig:') and sn[10:] in arm.data.bones:
            return sn[10:]
        return None

    # Copy action fcurves, remapping bone names, and scale location of Hips/root
    # Scale factor from hips height if both exist
    scale=1.0
    if sh is not None and dh is not None and abs(sh.z)>1e-4:
        scale=dh.z/sh.z
        # also consider overall armature scale
        log(f'loc scale from hips z {scale:.4f}')
    # if scale is wild, fall back
    if not (0.3<=scale<=3.0):
        log(f'scale {scale} out of range, using 1.0 and rotation-only for non-hips')
        scale=1.0

    new=bpy.data.actions.new('M12_Walk')
    ncopy=0
    if src_act:
        for fc in src_act.fcurves:
            dp=fc.data_path  # e.g. 'pose.bones["mixamorig:Hips"].rotation_quaternion'
            # extract bone name
            if 'pose.bones[' not in dp:
                # maybe object-level; skip
                continue
            try:
                bn=dp.split('pose.bones["',1)[1].split('"]',1)[0]
            except Exception:
                continue
            dst=map_name(bn)
            if dst is None:
                continue
            suffix=dp.split('"]',1)[1]  # e.g. '.rotation_quaternion'
            new_dp=f'pose.bones["{dst}"]{suffix}'
            # skip location except for hips (root)
            is_loc='.location' in suffix
            is_hip='Hips' in dst or dst.endswith('Hips')
            if is_loc and not is_hip:
                continue
            nfc=new.fcurves.new(data_path=new_dp, index=fc.array_index, action_group=dst)
            nfc.keyframe_points.add(len(fc.keyframe_points))
            for i,kp in enumerate(fc.keyframe_points):
                co=kp.co.copy()
                if is_loc:
                    co[1]*=scale
                nfc.keyframe_points[i].co=co
                nfc.keyframe_points[i].interpolation=kp.interpolation
            nfc.update()
            ncopy+=1
    log(f'copied fcurves={ncopy} into M12_Walk')

    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action=new

    sc=bpy.context.scene
    sc.frame_start=int(math.floor(f0))
    sc.frame_end=int(math.ceil(f1))
    sc.frame_set(int(f0))
    bpy.context.view_layer.update()

    # pick walk-sheet frames: contact, passing, both extremes
    # sample hip/foot z-rot or foot x position over the cycle
    def foot_x(side, fi):
        sc.frame_set(fi)
        bpy.context.view_layer.update()
        # use LeftFoot / RightFoot bone tail
        name=f'mixamorig:{side}Foot'
        if name not in arm.pose.bones: return 0.0
        return (arm.matrix_world @ arm.pose.bones[name].tail).x  # or head
    frames=list(range(int(math.floor(f0)), int(math.ceil(f1))+1))
    lx=[]; rx=[]
    for fi in frames:
        lx.append(foot_x('Left', fi))
        rx.append(foot_x('Right', fi))
    # contact ~ when a foot x is at extreme forward (max |step|)
    # In Mixamo Y-forward or X? This character faces +Y typically? Mixamo is often +Y or -Y.
    # Use the foot bone with max forward in the character's facing (world +Y if she faces camera? Rest face is -Y? )
    # Character looks toward -Y (camera is at +Y looking at origin). Walk should move toward camera or along X.
    # Mixamo walk is usually in +Z of the FBX (which may become +Y after import).
    def foot_fwd(side, fi):
        sc.frame_set(fi)
        bpy.context.view_layer.update()
        name=f'mixamorig:{side}Foot'
        if name not in arm.pose.bones: return 0.0
        p=arm.matrix_world @ arm.pose.bones[name].head
        return p.y  # try y as forward first
    fyL=[foot_fwd('Left',fi) for fi in frames]
    fyR=[foot_fwd('Right',fi) for fi in frames]
    # also x
    def footp(side, fi):
        sc.frame_set(fi); bpy.context.view_layer.update()
        name=f'mixamorig:{side}Foot'
        p=arm.matrix_world @ arm.pose.bones[name].head
        return (p.x,p.y,p.z)
    # log a few
    for fi in frames[::max(1,len(frames)//8)]:
        pL=footp('Left',fi); pR=footp('Right',fi)
        log(f'  f{fi} Lfoot={tuple(round(x,3) for x in pL)} Rfoot={tuple(round(x,3) for x in pR)}')

    # forward axis: the one with larger range
    import numpy as np
    rng_y=max(fyL)-min(fyL)
    rng_x=max(lx)-min(lx)
    log(f'foot range X={rng_x:.4f} Y={rng_y:.4f}')
    # contact: max forward of either foot
    fwdL=fyL if rng_y>=rng_x else lx
    fwdR=fyR if rng_y>=rng_x else rx
    i_contact_L=int(np.argmax(fwdL))
    i_contact_R=int(np.argmax(fwdR))
    # passing: when feet x/y are closest (crossing)
    dist=[abs(fwdL[i]-fwdR[i]) for i in range(len(frames))]
    # two passings typically; pick two minima in different halves
    i_pass=int(np.argmin(dist))
    # extremes of the cycle: already contact L and R are the two stride extremes
    # also pick mid between them as the other passing
    mid=(i_contact_L+i_contact_R)//2
    # search min dist near mid
    window=list(range(max(0,mid-len(frames)//6), min(len(frames), mid+len(frames)//6))) or [mid]
    i_pass2=min(window, key=lambda i: dist[i])
    picks={
        'contact_L': frames[i_contact_L],
        'contact_R': frames[i_contact_R],
        'passing': frames[i_pass],
        'passing2': frames[i_pass2],
    }
    # unique, sorted for the sheet too
    log('picks '+str(picks))
    # store
    open(os.path.join(WORK,'m12_walk_frames.json'),'w').write(__import__('json').dumps(picks))

    # render walk sheet: 4 frames, one image each + a contact sheet later via PIL
    for o in list(bpy.data.objects):
        if o in new_objs:
            o.hide_render=True
            if o.type=='MESH':
                o.hide_viewport=True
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
    # NEUTRAL camera: front, eye-level, not a low squat angle
    cam.data.lens=70
    t=Vector((0,0,0.90)); cam.location=t+Vector((0,2.55,0.12))
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()

    labels=['contact_L','passing','contact_R','passing2']
    # ensure 4 distinct frames
    used=set(); ordered=[]
    for k in labels:
        fi=int(round(picks[k]))
        if fi in used:
            # pick a different frame 1/4 cycle away
            fi=frames[(frames.index(fi)+len(frames)//4)%len(frames)]
        used.add(fi); ordered.append((k,fi))
    for k,fi in ordered:
        sc.frame_set(int(fi))
        bpy.context.view_layer.update()
        sc.render.filepath=os.path.join(PRE, f'e_walk_{k}_{fi}.png')
        bpy.ops.render.render(write_still=True)
        log(f'  render e_walk_{k}_{fi}.png')

    # rest frame (clear action for a rest check? keep action, set frame later)
    # leave action on the armature but set frame to start; evidence will use it
    sc.frame_set(int(f0))

# delete imported FBX objects (keep the action)
for o in list(new_objs):
    bpy.data.objects.remove(o, do_unlink=True)
# also imported meshes/materials leftover
log('removed imported fbx objects')

bpy.ops.wm.save_as_mainfile(filepath=OUT)
log(f'saved {OUT}')
print('M12E_DONE')
