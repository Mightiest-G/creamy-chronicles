# export posed v17 skin (verts, weights, faces) + tripo posed verts/faces to npz for region-aware transfer
import bpy,bmesh,numpy as np
W="/workspace/project2/tripo_nude/work/"
bpy.ops.wm.open_mainfile(filepath=W+"s3_rest.blend")
arm=bpy.data.objects["Valerie_Rig"]; names=[b.name for b in arm.data.bones]
def weights(o):
    gi={g.index:g.name for g in o.vertex_groups}; Wt=np.zeros((len(o.data.vertices),len(names)),np.float32)
    for v in o.data.vertices:
        for g in v.groups:
            n=gi[g.group]
            if n in names: Wt[v.index,names.index(n)]=g.weight
    s=Wt.sum(1,keepdims=True); s[s==0]=1; return Wt/s
s=bpy.data.objects["v17_posed"]; me=s.data; me.calc_loop_triangles()
SV=np.array([v.co[:] for v in me.vertices]); SF=np.array([t.vertices[:] for t in me.loop_triangles]); SW=weights(s)
t=bpy.data.objects["tripo_rest"]; t.data.calc_loop_triangles()
TF=np.array([tt.vertices[:] for tt in t.data.loop_triangles])
TV=np.load(W+"Vtripo_posed.npy")
np.savez(W+"xfer_in.npz",SV=SV,SF=SF,SW=SW,TV=TV,TF=TF,names=np.array(names))
print("ok",SV.shape,TV.shape)
