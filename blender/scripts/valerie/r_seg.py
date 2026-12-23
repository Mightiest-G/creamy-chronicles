# close-up renders with seg vertex colors: -- blend obj prefix
import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name!=a[1])
o=bpy.data.objects[a[1]]
m=bpy.data.materials.new("segm"); m.use_nodes=True; nt=m.node_tree; at=nt.nodes.new("ShaderNodeAttribute"); at.attribute_name="seg"
nt.links.new(at.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Base Color"]); nt.nodes["Principled BSDF"].inputs["Roughness"].default_value=0.8
for i in range(len(o.data.materials)): o.data.materials[i]=m
sc=rh.setup(10,(800,800))
for nn,c,d in [("armpitL",(0.2,0,1.2),(1,-0.6,0.1)),("armpitL_b",(0.2,0,1.2),(0.6,1,0.1)),("armpitR",(-0.2,0,1.2),(-1,-0.6,0.1)),("crotch",(0,0,0.8),(0,-1,-0.2)),("butt",(0,0.1,0.85),(0.3,1,0)),("hipL",(0.25,0,0.9),(1,-0.3,0))]:
    rh.shot(f"/workspace/project2/tripo_nude/work/r/{a[2]}_{nn}.png",c,d,1.2,lens=50)
