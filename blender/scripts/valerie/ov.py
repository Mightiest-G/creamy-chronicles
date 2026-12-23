import bpy,sys,numpy as np; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
arm=bpy.data.objects["Valerie_Rig"]; arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.ops.wm.append(filename="tripo_lo",directory="/workspace/project2/tripo_nude/work/s2_lo.blend/Object/")
t=bpy.data.objects["tripo_lo"]; S=float(sys.argv[-1]); t.scale=(S,S,S)
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=True
sc=rh.setup(4,(600,1000)); sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'
for nm in ["state_nude","tripo_lo"]:
    bpy.data.objects[nm].hide_render=False
    for n,d in [("f",(0,-1,0)),("s",(1,0,0))]:
        rh.shot(f"/workspace/project2/tripo_nude/work/r/ov_{nm}_{n}.png",(0,0,0.95),d,4,ortho=2.0)
    bpy.data.objects[nm].hide_render=True
# print bone heads in 2D for overlay
import json
J={b.name:list(arm.matrix_world@b.head_local) for b in arm.data.bones}
json.dump(J,open("/workspace/project2/tripo_nude/work/rest_joints.json","w"))
