# export v17 REST skin + tripo rest verts for final weight transfer
import bpy,numpy as np
W="/workspace/project2/tripo_nude/work/"
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
arm=bpy.data.objects["Valerie_Rig"]; names=[b.name for b in arm.data.bones]
import bmesh
n=bpy.data.objects["state_nude"]; src=n.copy(); src.data=n.data.copy(); bpy.context.scene.collection.objects.link(src)
if src.data.shape_keys: src.shape_key_clear()
bm=bmesh.new(); bm.from_mesh(src.data)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index>3],context='FACES')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(src.data); bm.free()
gi={g.index:g.name for g in src.vertex_groups}; SW=np.zeros((len(src.data.vertices),len(names)),np.float32)
for v in src.data.vertices:
    for g in v.groups:
        if gi[g.group] in names: SW[v.index,names.index(gi[g.group])]=g.weight
s=SW.sum(1,keepdims=True); s[s==0]=1; SW/=s
src.data.calc_loop_triangles(); SF=np.array([t.vertices[:] for t in src.data.loop_triangles]); SV=np.array([v.co[:] for v in src.data.vertices])
bpy.ops.wm.open_mainfile(filepath=W+"s3_rest2.blend")
t=bpy.data.objects["tripo_rest"]; t.data.calc_loop_triangles()
TF=np.array([x.vertices[:] for x in t.data.loop_triangles]); TVr=np.array([v.co[:] for v in t.data.vertices])
np.savez(W+"xfer_rest_in.npz",SV=SV,SF=SF,SW=SW,TV=np.load(W+"Vtripo_posed.npy"),TVrest=TVr,TF=TF,names=np.array(names))
print("ok",SV.shape,TVr.shape)
