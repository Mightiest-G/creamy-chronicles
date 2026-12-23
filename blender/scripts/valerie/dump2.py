import bpy,numpy as np
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
n=bpy.data.objects["state_nude"]; me=n.data; me.calc_loop_triangles()
F=np.array([list(t.vertices) for t in me.loop_triangles]); M=np.array([t.material_index for t in me.loop_triangles])
np.savez("/workspace/project2/tripo_nude/work/dump_v17f.npz",F=F,M=M)
