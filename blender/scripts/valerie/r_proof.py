# proof renders from the EXPORTED GLB scene: textured, camera-relative 3-point light, auto-fit framing
# -- scene.blend outdir
import bpy,sys,math,os,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a=sys.argv[sys.argv.index("--")+1:]; OUT=a[1]; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=a[0])
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]; body=bpy.data.objects["state_nude"]; rifle=bpy.data.objects["prop_story_rifle"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=o.name not in ("state_nude","prop_story_rifle")
# check material is textured
for m in body.data.materials:
    tex=[n.image.name for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    print("MAT",m.name,tex)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=96; sc.cycles.use_denoising=True
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0.0
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.film_transparent=False
w=bpy.data.worlds.new("pw"); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.62,0.64,0.68,1); bg.inputs[1].default_value=0.55
cam=bpy.data.objects.new("pcam",bpy.data.cameras.new("pcam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
L={}
for n,e,s in (("key",4.0,0.5),("fill",1.6,0.8),("rim",3.0,0.3),("top",1.0,1.0)):
    ld=bpy.data.lights.new(n,'SUN'); ld.energy=e; ld.angle=math.radians(8*s); ob=bpy.data.objects.new(n,ld); sc.collection.objects.link(ob); L[n]=ob
def aim(ob,d): ob.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler()
def pts(with_rifle):
    dg=bpy.context.evaluated_depsgraph_get(); P=[]
    for o in ([body,rifle] if with_rifle else [body]):
        e=o.evaluated_get(dg); m=e.to_mesh(); co=np.array([v.co[:] for v in m.vertices]); e.to_mesh_clear()
        M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]; P.append(co[::7])
    return np.concatenate(P)
def shot(path,d,res,with_rifle=True,ortho=False,margin=0.06,lens=70):
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100
    P=pts(with_rifle); c=Vector(((P.min(0)+P.max(0))/2).tolist()); d=Vector(d).normalized()
    side=d.cross(Vector((0,0,1))).normalized(); up=side.cross(d).normalized()
    # camera-relative lights: key from camera-right/up, fill camera-left/low, rim from behind, top
    aim(L["key"],(d*1.0+side*0.8+Vector((0,0,0.9)))); aim(L["fill"],(d*1.0-side*0.9+Vector((0,0,0.1)))); aim(L["rim"],(-d+side*0.3+Vector((0,0,0.6)))); aim(L["top"],(0,0,1))
    if ortho:
        cam.data.type='ORTHO'; cam.location=c+d*5; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
        R=np.array(cam.matrix_world.inverted())
        Q=P@R[:3,:3].T+R[:3,3]; ar=res[0]/res[1]
        cx,cy=(Q[:,0].min()+Q[:,0].max())/2,(Q[:,1].min()+Q[:,1].max())/2
        wid,hei=np.ptp(Q[:,0]),np.ptp(Q[:,1])
        cam.data.ortho_scale=(max(hei,wid/ar) if ar<1 else max(wid,hei*ar))/(1-2*margin)  # ORTHO_DONE
        cam.location=cam.location+cam.matrix_world.to_3x3()@Vector((cx,cy,0))
    else:
        cam.data.type='PERSP'; cam.data.lens=lens; cam.data.sensor_fit='AUTO'
        lo,hi=0.5,20.0
        for _ in range(40):
            D=(lo+hi)/2; cam.location=c+d*D; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
            V=np.array([world_to_camera_view(sc,cam,Vector(p.tolist()))[:2] for p in P[::3]])
            # recentre
            off=(V.min(0)+V.max(0))/2-0.5
            if (V.min()<margin) or (V.max()>1-margin): lo=D
            else: hi=D
        D=hi; cam.location=c+d*D; bpy.context.view_layer.update()
        V=np.array([world_to_camera_view(sc,cam,Vector(p.tolist()))[:2] for p in P[::3]]); off=(V.min(0)+V.max(0))/2-0.5
        # shift camera laterally to centre the subject, then refit once
        cam.data.shift_x=off[0]*(1 if res[0]>=res[1] else res[0]/res[1]); cam.data.shift_y=off[1]*(res[1]/res[0] if res[0]>=res[1] else 1)
        bpy.context.view_layer.update()
        V=np.array([world_to_camera_view(sc,cam,Vector(p.tolist()))[:2] for p in P]); print("FIT",path,V.min(0).round(3),V.max(0).round(3))
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
    cam.data.shift_x=cam.data.shift_y=0
# 1) rest pose, rifle hidden, ortho front/back (for reference comparison)
arm.animation_data.action=None
if body.data.shape_keys:
    if body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    for kb in body.data.shape_keys.key_blocks[1:]: kb.value=0.0
for pb in arm.pose.bones: pb.matrix_basis.identity()
rifle.hide_render=True; sc.frame_set(1); bpy.context.view_layer.update()
shot(f"{OUT}/rest_front.png",(0,-1,0),(800,1200),False,True,0.04)
shot(f"{OUT}/rest_back.png",(0,1,0),(800,1200),False,True,0.04)
rifle.hide_render=False
# 2) one frame per clip, 3/4 front (her right, rifle side) + back
FR={"idle":67,"walk":25,"run":8,"aim":60,"fire":4}
for clip,f in FR.items():
    arm.animation_data.action=bpy.data.actions[clip]
    sk=body.data.shape_keys   # R3: per-clip corrective morph = what the GLB weights channel plays (1 for its clip, 0 otherwise)
    if sk:
        if sk.animation_data: sk.animation_data_clear()
        for kb in sk.key_blocks[1:]: kb.value=1.0 if kb.name==f"selfcol_{clip}" else 0.0
    sc.frame_set(f); bpy.context.view_layer.update()
    shot(f"{OUT}/{clip}_f{f}_q.png",(-0.75,-1,0.22),(800,1000))
    shot(f"{OUT}/{clip}_f{f}_b.png",(-0.45,1,0.18),(800,1000))
