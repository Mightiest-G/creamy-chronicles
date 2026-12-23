import bpy, os, numpy as np
from mathutils import Vector
exec(open('/workspace/project2/maya_repair/work/g1/scripts/g1_gates_lib.py').read())
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
import_game_clips(); quat_mode(arm)
for o in bpy.data.objects:
    if o.type=='MESH' and o!=body: o.hide_render=True
sc=bpy.context.scene; sc.render.resolution_x=900; sc.render.resolution_y=900
sc.render.engine='BLENDER_EEVEE_NEXT'
if os.environ.get('NOSHADOW'):
    for L in bpy.data.lights:
        try: L.use_shadow=False
        except Exception as e: print('noshadow fail',e)
    print('NOSHADOW lights',[l.name for l in bpy.data.lights])
if os.environ.get('HIDE'):
    for gname in os.environ['HIDE'].split(','):
        if gname in body.vertex_groups:
            m=body.modifiers.new('hide_'+gname,'MASK'); m.vertex_group=gname; m.invert_vertex_group=True
    print('HIDE masks',[m.name for m in body.modifiers])
if os.environ.get('FLAT'):
    for m in body.data.materials:
        nt=m.node_tree
        for n in nt.nodes:
            if n.type=='TEX_IMAGE':
                for o in n.outputs:
                    for l in list(o.links): nt.links.remove(l)
if os.environ.get('SK') and body.data.shape_keys:
    for kv in os.environ['SK'].split(','):
        k,v=kv.split('='); kb=body.data.shape_keys.key_blocks.get(k)
        if kb: kb.value=float(v); print('SK',k,v)
PRE='/workspace/project2/maya_repair/work/g6/preview'
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz')
fw=Vector(Z['f']); uw=Vector(Z['u'])
def bw(n):
    dg=bpy.context.evaluated_depsgraph_get(); ae=arm.evaluated_get(dg)
    return ae.matrix_world@ae.pose.bones[n].head
cr0=Vector(Z['crotch'])
def W(fwd,side,z): return cr0 + fw*(fwd/1000) + uw*(side/1000) + Vector((0,0,(z-529)/1000))
def setcam(eye,target,lens):
    cam=bpy.data.objects.get('G1AUD_CAM')
    if cam is None:
        cd=bpy.data.cameras.new('G1AUD_CAM'); cam=bpy.data.objects.new('G1AUD_CAM', cd); sc.collection.objects.link(cam)
    cam.data.lens=lens; cam.data.clip_start=0.001; cam.location=eye
    cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler(); sc.camera=cam
TAG=os.environ.get('TAG','x')
SPOT=os.environ.get('SPOT','UA')
FRAMES={'idle':39,'walk':13,'run':2,'aim':62,'fire':7}
for pose in os.environ.get('POSES','rest').split(','):
    if pose=='rest': clear_pose(arm)
    else:
        arm.animation_data.action=bpy.data.actions[pose]; sc.frame_set(FRAMES[pose])
    bpy.context.view_layer.update()
    # posed body frame
    L=bw('mixamorig:LeftShoulder'); R=bw('mixamorig:RightShoulder')
    u=Vector((R.x-L.x, R.y-L.y, 0)); u.normalize(); f=Vector((u.y, -u.x, 0))
    if f.y<0: f=-f
    def P(base, fwd, side, up): return Vector((base.x + f.x*fwd + u.x*side, base.y + f.y*fwd + u.y*side, base.z + up))
    ra=bw('mixamorig:RightArm'); crotch=(bw('mixamorig:LeftUpLeg')+bw('mixamorig:RightUpLeg'))/2; neck=bw('mixamorig:Neck')
    if SPOT=='UA':
        views={'std':(P(ra,-0.30,0.22,-0.05), P(ra,-0.02,0.02,-0.06), 80),'front':(P(ra,0.50,0.35,-0.12), P(ra,0.0,-0.03,-0.10), 45),'back':(P(ra,-0.50,0.35,0.0), P(ra,0.0,0.0,-0.05), 45)}
        if pose=='rest':
            c=W(-9.4,84.7,712.5)
            views['zoom']=(-fw*0.10+uw*0.03+c, c, 80)
    elif SPOT=='HANDS':
        lh=bw('mixamorig:LeftHandMiddle1'); rh=bw('mixamorig:RightHandMiddle1')
        views={'L_front':(P(lh,0.28,-0.08,0.02), lh, 60),'L_out':(P(lh,0.0,-0.30,0.03), lh, 60),'L_back':(P(lh,-0.28,-0.08,0.02), lh, 60),
               'R_front':(P(rh,0.28,0.08,0.02), rh, 60),'R_out':(P(rh,0.0,0.30,0.03), rh, 60),'R_back':(P(rh,-0.28,0.08,0.02), rh, 60)}
    elif SPOT=='CHEST':
        s2=bw('mixamorig:Spine2')
        views={'front':(P(s2,0.75,0,-0.02), P(s2,0.08,0,-0.06), 50),'q_left':(P(s2,0.55,-0.50,0.0), P(s2,0.08,-0.04,-0.06), 50),
               'q_right':(P(s2,0.55,0.50,0.0), P(s2,0.08,0.04,-0.06), 50),'under':(P(s2,0.50,0,-0.40), P(s2,0.10,0,-0.10), 50)}
    elif SPOT=='HIP':
        rl=bw('mixamorig:RightUpLeg')
        views={'front':(P(rl,0.65,0.30,0.18), P(rl,0.05,0.06,0.10), 55),'side':(P(rl,0.25,0.65,0.15), P(rl,0.03,0.08,0.10), 55)}
    elif SPOT=='UAL':
        la=bw('mixamorig:LeftArm')
        views={'std':(P(la,-0.30,-0.22,-0.05), P(la,-0.02,-0.02,-0.06), 80),'side':(P(la,-0.05,-0.40,0.0), P(la,-0.02,-0.02,-0.04), 90)}
    elif SPOT=='CR':
        views={'below':(P(crotch,0.20,0,-0.40), P(crotch,0,0,-0.02), 55),
               'front':(P(crotch,0.42,0,0.02), crotch, 75)}
    elif SPOT=='NECK':
        views={'back':(P(neck,-0.36,0,0.05), P(neck,-0.03,0,0.02), 85)}
    for k,(e,t,l) in views.items():
        setcam(e,t,l)
        sc.render.filepath=os.path.join(PRE,f'{TAG}_{pose}_{SPOT}_{k}.png'); bpy.ops.render.render(write_still=True)
print('DONE zoom')
