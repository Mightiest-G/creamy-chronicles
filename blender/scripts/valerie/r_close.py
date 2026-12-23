# close-ups: -- blend obj prefix [mat:clay|keep]
import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name not in a[1].split(","))
if len(a)<4 or a[3]=="clay":
    m=bpy.data.materials.new("clay"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.75,0.6,0.5,1)
    for n in a[1].split(","):
        o=bpy.data.objects[n]
        for i in range(len(o.data.materials)): o.data.materials[i]=m
sc=rh.setup(12,(700,700))
for nn,c,d,dist in [("handL_top",(0.47,-0.045,0.92),(0.3,-0.2,1),0.55),("handL_bot",(0.47,-0.045,0.92),(0.3,-0.3,-1),0.55),("handR_top",(-0.47,-0.045,0.92),(-0.3,-0.2,1),0.55),("handR_front",(-0.47,-0.045,0.92),(-0.2,-1,0.1),0.55),("face",(0,-0.05,1.62),(0,-1,0.05),0.9),("feet",(0,-0.05,0.08),(0.2,-1,0.6),1.4)]:
    rh.shot(f"/workspace/project2/tripo_nude/work/r/{a[2]}_{nn}.png",c,d,dist,lens=50)
