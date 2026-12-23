import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/tripo_nude/work/s2_lo.blend")
bpy.data.objects["tripo_hi"].hide_render=True
sc=rh.setup(12,(500,800))
o=bpy.data.objects["tripo_lo"]
for n,d in [("f",(0,-1,0)),("b",(0,1,0)),("s",(1,0,0))]:
    rh.shot(f"/workspace/project2/tripo_nude/work/r/lo_{n}.png",(0,0,0.49),d,3,ortho=1.05)
