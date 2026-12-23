# deformation test: per clip, per 2nd frame: edge stretch ratio stats vs rest; report worst edges + locations
import bpy,sys,json,numpy as np
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; arm=bpy.data.objects['Bianca_Rig']; me=o.data
E=np.array([e.vertices[:] for e in me.edges]); R=np.array([v.co[:] for v in me.vertices])
L0=np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1)
PER=np.linalg.norm((R[E[:,0]]+R[E[:,1]])/2-np.array([0,0.03,0.56]),axis=1)<0.10
for t in arm.animation_data.nla_tracks: t.mute=True
out={}; sc=bpy.context.scene
import os
for act in os.environ.get('CL','idle,walk,run,aim,fire').split(','):
    a=bpy.data.actions[act]; arm.animation_data.action=a
    worst=(0,None,None); cnt=0; p99=[]; per=[0,0]
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1,2):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
        P=np.empty(len(m.vertices)*3); m.vertices.foreach_get('co',P); P=P.reshape(-1,3); oe.to_mesh_clear()
        L=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); r=L/np.maximum(L0,1e-6); dl=L-L0
        i=int(np.argmax(dl)); 
        if dl[i]>worst[0]: worst=(float(dl[i]),f,[round(x,3) for x in R[E[i,0]]],float(r[i]))
        cnt+=int((r>2.0).sum()); p99.append(float(np.percentile(r,99.9))); per[0]=max(per[0],float(dl[PER].max())); per[1]=max(per[1],float(r[PER].max()))
    out[act]=dict(max_edge_growth_mm=round(worst[0]*1000,1),at_frame=worst[1],rest_pos=worst[2],ratio=round(worst[3],2),edges_over_2x_total=cnt,p999_ratio=round(max(p99),3),perineum_max_growth_mm=round(per[0]*1000,1),perineum_max_ratio=round(per[1],2))
print('DEFORM',json.dumps(out))
json.dump(out,open(A[1],'w'),indent=1)
