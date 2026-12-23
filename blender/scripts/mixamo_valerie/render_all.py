import bpy,sys,math
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
blend,outp=args[0],args[1]; states=args[2].split(","); clips=args[3].split(","); views=args[4].split(",")
bpy.ops.wm.open_mainfile(filepath=blend)
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]
for t in arm.animation_data.nla_tracks: t.mute=True
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50
l=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); l.data.energy=3; l.rotation_euler=(0.9,0.1,-0.5); sc.collection.objects.link(l)
w=bpy.data.worlds.new("w"); sc.world=w; w.color=(0.35,0.35,0.38)
sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.render.resolution_x=400; sc.render.resolution_y=400
V={"front":Vector((0,-1,0.05)),"right":Vector((-1,0,0.05)),"q34":Vector((-0.7,-0.7,0.15)),"left":Vector((1,-0.3,0.1))}
ALL=["state_intact","state_damaged","state_underwear","state_nude"]
for s in states:
    for o in ALL: bpy.data.objects[o].hide_render=(o!=s)
    for c in clips:
        ac=bpy.data.actions[c]; arm.animation_data.action=ac
        f=int((ac.frame_range[0]+ac.frame_range[1])/2); sc.frame_set(f)
        tgt=arm.matrix_world@arm.pose.bones["mixamorig:Neck"].head-Vector((0,0,0.2))
        for vn in views:
            cam.location=tgt+V[vn].normalized()*2.0
            cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
            sc.render.filepath=f"{outp}_{s.replace('state_','')}_{c}_{vn}.png"; bpy.ops.render.render(write_still=True)
