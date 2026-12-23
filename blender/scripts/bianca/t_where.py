import bpy,sys,json,numpy as np,collections
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; arm=bpy.data.objects['Bianca_Rig']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
E=np.array([e.vertices[:] for e in me.edges]); R=np.array([v.co[:] for v in me.vertices]); L0=np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1)
top=[max(v.groups,key=lambda g:g.weight).group if v.groups else -1 for v in me.vertices]
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene
for act,f in (('idle',31),('aim',5),('walk',11)):
    arm.animation_data.action=bpy.data.actions[act]; sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh(); P=np.array([v.co[:] for v in m.vertices]); oe.to_mesh_clear()
    L=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); dl=L-L0
    bad=np.where(dl>0.02)[0]
    c=collections.Counter(tuple(sorted((VG.get(top[E[i,0]],'?')[10:],VG.get(top[E[i,1]],'?')[10:]))) for i in bad)
    print(act,f,'edges grown >20mm',len(bad),c.most_common(12))
