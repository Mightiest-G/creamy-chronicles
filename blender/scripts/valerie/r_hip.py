import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); arm=bpy.data.objects["Valerie_Rig"]; arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name!="state_nude")
sc=rh.setup(24,(500,500))
rh.shot(f"{a[1]}_R.png",(-0.2,-0.09,0.87),(-0.6,-1,0.1),0.35)
rh.shot(f"{a[1]}_L.png",(0.2,-0.02,0.9),(0.6,-1,0.1),0.35)
rh.shot(f"{a[1]}_Rs.png",(-0.2,-0.09,0.87),(-1,0,0.1),0.35)
