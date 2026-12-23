import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
arm=bpy.data.objects["Valerie_Rig"]; arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name!="state_nude")
m=bpy.data.materials.new("clay"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.75,0.6,0.5,1)
n=bpy.data.objects["state_nude"]
for i in range(len(n.data.materials)): n.data.materials[i]=m
sc=rh.setup(8,(1000,2000))
for nn,d in [("f",(0,-1,0)),("s",(1,0,0))]:
    rh.shot(f"/workspace/project2/tripo_nude/work/r/v17_{nn}.png",(0,0,1.0),d,4,ortho=2.0)
