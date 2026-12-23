import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); arm=bpy.data.objects["Valerie_Rig"]; arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name!="state_nude")
sc=rh.setup(24,(600,600))
for n,d in {"f":(0,-1,0.05),"s":(-1,0,0.05),"q":(-0.7,-0.7,0.1)}.items(): rh.shot(f"{a[1]}_{n}.png",(0,-0.1,1.3),d,1.0)
