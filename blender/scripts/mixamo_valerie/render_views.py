import bpy,sys,math
from mathutils import Vector
blend,outp=sys.argv[-2],sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]
for t in arm.animation_data.nla_tracks: t.mute=True
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=50
l=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); l.data.energy=3; l.rotation_euler=(0.9,0.1,-0.5); sc.collection.objects.link(l)
w=bpy.data.worlds.new("w"); sc.world=w; w.color=(0.35,0.35,0.38)
sc.render.engine='CYCLES'; sc.cycles.samples=10; sc.render.resolution_x=500; sc.render.resolution_y=500
# views: name -> direction from target to camera (character faces -Y, her right is -X)
V={"front":Vector((0,-1,0.05)),"right":Vector((-1,0,0.05)),"q34":Vector((-0.7,-0.7,0.15))}
for clip in ["idle","walk","aim","fire"]:
    ac=bpy.data.actions[clip]; arm.animation_data.action=ac
    f=int((ac.frame_range[0]+ac.frame_range[1])/2); sc.frame_set(f)
    tgt=arm.matrix_world@arm.pose.bones["mixamorig:Neck"].head-Vector((0,0,0.15))
    for vn,d in V.items():
        cam.location=tgt+d.normalized()*2.2
        cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f"{outp}_{clip}_{vn}.png"; bpy.ops.render.render(write_still=True)
