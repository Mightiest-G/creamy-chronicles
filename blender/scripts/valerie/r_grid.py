import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/tripo_nude/work/s2_lo.blend")
bpy.data.objects["tripo_hi"].hide_render=True
o=bpy.data.objects["tripo_lo"]; o.scale=(1.931,)*3
# clay
m=bpy.data.materials.new("clay"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.75,0.6,0.5,1)
m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=0.7
o.data.materials[0]=m
sc=rh.setup(8,(1000,2000))
for n,d in [("f",(0,-1,0)),("s",(1,0,0)),("sl",(-1,0,0)),("t",(0,0.0001,1)),("b",(0,1,0))]:
    rh.shot(f"/workspace/project2/tripo_nude/work/r/g_{n}.png",(0,0,1.0),d,4,ortho=2.0)
