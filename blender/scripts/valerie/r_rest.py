import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
B=sys.argv[sys.argv.index("--")+1]; OBJ=sys.argv[sys.argv.index("--")+2]; PRE=sys.argv[sys.argv.index("--")+3]
bpy.ops.wm.open_mainfile(filepath=B)
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name!=OBJ)
m=bpy.data.materials.new("clay"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.75,0.6,0.5,1)
o=bpy.data.objects[OBJ]
for i in range(len(o.data.materials)): o.data.materials[i]=m
sc=rh.setup(8,(1000,2000))
for nn,d in [("f",(0,-1,0)),("s",(1,0,0))]:
    rh.shot(f"{PRE}_{nn}.png",(0,0,1.0),d,4,ortho=2.0)
