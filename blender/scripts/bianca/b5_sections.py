import bpy,bmesh,numpy as np,sys,json
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b4_remesh_16.blend')
o=bpy.data.objects['remesh']; me=o.data
P=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',P); P=P.reshape(-1,3)
me.calc_loop_triangles(); T=np.zeros(len(me.loop_triangles)*3,dtype=np.int64); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3)
np.save('/workspace/project2/bianca_repair/work/cache/b_rm_P.npy',P); np.save('/workspace/project2/bianca_repair/work/cache/b_rm_T.npy',T)
