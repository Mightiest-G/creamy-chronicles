import bpy,bmesh,time,os
T=int(os.environ.get("TRIS","100000"))
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/tripo_nude/work/s2_hi.blend")
hi=bpy.data.objects["tripo_hi"]
lo=hi.copy(); lo.data=hi.data.copy(); lo.name="tripo_lo"; bpy.context.scene.collection.objects.link(lo)
d=lo.modifiers.new("dec",'DECIMATE'); d.ratio=T/len(hi.data.polygons); d.use_collapse_triangulate=True
bpy.context.view_layer.objects.active=lo; t=time.time(); bpy.ops.object.modifier_apply(modifier="dec"); print("dec time",time.time()-t)
print("lo tris",len(lo.data.polygons),"verts",len(lo.data.vertices))
for p in lo.data.polygons: p.use_smooth=True
hi.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/tripo_nude/work/s2_lo.blend")
