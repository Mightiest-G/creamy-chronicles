# -- blend pen.npy prefix clip frame
import bpy,sys,numpy as np; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); dep=np.load(a[1])
b=bpy.data.objects["state_nude"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=not (o.name in ("state_nude","prop_story_rifle"))
c=np.clip(dep/0.03,0,1); col=np.stack([0.85*np.ones_like(c),0.75*(1-c),0.65*(1-c),np.ones_like(c)],1)
ca=b.data.color_attributes.new("pen",'FLOAT_COLOR','POINT'); ca.data.foreach_set("color",col.astype(np.float32).ravel())
m=bpy.data.materials.new("pm"); m.use_nodes=True; nt=m.node_tree; at=nt.nodes.new("ShaderNodeAttribute"); at.attribute_name="pen"
nt.links.new(at.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Base Color"])
for i in range(len(b.data.materials)): b.data.materials[i]=m
sc=rh.setup(10,(700,700)); arm=bpy.data.objects["Valerie_Rig"]
arm.animation_data.action=bpy.data.actions[a[3]]; sc.frame_set(int(a[4]))
bpy.data.objects["prop_story_rifle"].hide_render=True
for n,d in [("f",(0,-1,0.2)),("r",(-1,-0.6,0.2))]:
    rh.shot(f"{a[2]}_{n}.png",(-0.05,-0.1,1.25),d,1.0,lens=50)
bpy.data.objects["prop_story_rifle"].hide_render=False
rh.shot(f"{a[2]}_rr.png",(-0.05,-0.1,1.25),(-1,-0.6,0.2),1.0,lens=50)
