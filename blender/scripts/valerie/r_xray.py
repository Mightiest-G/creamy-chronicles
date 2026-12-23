# -- blend clip frame prefix cx,cy,cz dist views ; body semi-transparent, rifle red
import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=not (o.name in ("state_nude","prop_story_rifle"))
b=bpy.data.objects["state_nude"]; m=bpy.data.materials.new("xr"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
o=nt.nodes.new("ShaderNodeOutputMaterial"); mx=nt.nodes.new("ShaderNodeMixShader"); tr=nt.nodes.new("ShaderNodeBsdfTransparent"); df=nt.nodes.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value=(0.9,0.75,0.6,1)
mx.inputs[0].default_value=0.35; nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(df.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs[0])
for i in range(len(b.data.materials)): b.data.materials[i]=m
r=bpy.data.objects["prop_story_rifle"]; mr=bpy.data.materials.new("rr"); mr.use_nodes=True; mr.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(1,0.05,0.05,1)
mr.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(1,0,0,1); mr.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=0.5
for i in range(len(r.data.materials)): r.data.materials[i]=mr
sc=rh.setup(12,(700,700)); sc.cycles.transparent_max_bounces=16; arm.animation_data.action=bpy.data.actions[a[1]]; sc.frame_set(int(a[2]))
c=[float(x) for x in a[4].split(",")]; dist=float(a[5])
for v in a[6].split(";"):
    n,d=v.split(":"); d=[float(x) for x in d.split(",")]
    rh.shot(f"{a[3]}_{n}.png",c,d,dist,lens=50)
