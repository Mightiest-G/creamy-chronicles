import bpy,numpy as np
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b2_src_scaled.blend')
b=bpy.data.objects['BiancaBody']; gn={g.index:g.name for g in b.vertex_groups}
P=np.array([v.co[:] for v in b.data.vertices]); L=np.zeros(len(P),np.int8)
for v in b.data.vertices:
    gs=[(x.weight,gn[x.group]) for x in v.groups]
    if not gs: continue
    hw=sum(w for w,nm in gs if ('Hand' in nm))
    if hw>0.5: L[v.index]=1 if 'Left' in max(gs)[1] else 2
np.save('/workspace/project2/bianca_repair/work/cache/b_srcP.npy',P); np.save('/workspace/project2/bianca_repair/work/cache/b_srcL.npy',L); print('hand verts',(L==1).sum(),(L==2).sum())
