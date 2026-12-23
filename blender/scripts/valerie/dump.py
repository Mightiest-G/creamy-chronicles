import bpy,numpy as np
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
arm=bpy.data.objects["Valerie_Rig"]
n=bpy.data.objects["state_nude"]
V=np.array([n.matrix_world@v.co for v in n.data.vertices])
names=[b.name for b in arm.data.bones]
gi={g.index:g.name for g in n.vertex_groups}
W=np.zeros((len(V),len(names)),np.float32)
for v in n.data.vertices:
    for g in v.groups:
        nm=gi[g.group]
        if nm in names: W[v.index,names.index(nm)]=g.weight
F=np.array([list(p.vertices) for p in n.data.polygons if len(p.vertices)==3]) 
ML=np.array([np.array(arm.matrix_world@b.matrix_local) for b in arm.data.bones])
H=np.array([arm.matrix_world@b.head_local for b in arm.data.bones]); T=np.array([arm.matrix_world@b.tail_local for b in arm.data.bones])
P=np.array([names.index(b.parent.name) if b.parent else -1 for b in arm.data.bones])
print("arm mw identity?",arm.matrix_world)
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/tripo_nude/work/s2_lo.blend")
t=bpy.data.objects["tripo_lo"]; TV=np.array([v.co[:] for v in t.data.vertices])*1.931
TF=np.array([list(p.vertices) for p in t.data.polygons])
np.savez("/workspace/project2/tripo_nude/work/dump.npz",V=V,W=W,ML=ML,H=H,T=T,P=P,names=np.array(names),TV=TV,TF=TF)
print("ok",V.shape,TV.shape, "nude polys tri?", len(F), len(n.data.polygons))
