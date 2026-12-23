# Round-3 fix 1: the Tripo auto-weights put some lateral-breast skin on LeftArm (0.3-0.55) -> those verts count as "arm" and kept
# 0 in the corrective key between moved torso verts (checkerboard spikes). Fill the key for arm-dominant verts lying on the chest
# (rest distance to torso-dominant verts < FILL_D, inside the key's support) by iterative neighbour averaging (torso verts fixed).
# -- in.blend keys.npz out_keys.npz [fill_d=0.012]
import bpy,sys,numpy as np
from scipy.spatial import cKDTree
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); K=np.load(a[1]); FD=float(a[3]) if len(a)>3 else 0.012
o=bpy.data.objects["state_nude"]; me=o.data; N=len(me.vertices); g={x.index:x.name for x in o.vertex_groups}
dom=[g[max(v.groups,key=lambda q:q.weight).group] if v.groups else "" for v in me.vertices]
TOR=np.array([any(k in d for k in ("Spine","Hips","jiggle_breast","Shoulder")) for d in dom]); ARM=~TOR&np.array([any(k in d for k in ("Arm","ForeArm")) for d in dom])
P=np.array([v.co[:] for v in me.vertices]); E=np.zeros((N,3)); E[K['ids']]=K['B'][0]
sup=np.linalg.norm(E,axis=1)>1e-6; ks=cKDTree(P[sup]); kt=cKDTree(P[TOR])
cand=np.where(ARM&(kt.query(P)[0]<FD)&(ks.query(P)[0]<0.02))[0]
nb=[[] for _ in range(N)]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
for it in range(60):
    En=E.copy()
    for i in cand:
        if nb[i]: En[i]=E[nb[i]].mean(0)
    E=En
# light global smoothing of the whole field (removes residual shear), SMOOTH passes, lambda 0.5
import os
allv=np.where((ks.query(P)[0]<0.02)&(TOR|ARM))[0]
for it in range(int(os.environ.get("SMOOTH","4"))):
    En=E.copy()
    for i in allv:
        if nb[i]: En[i]=0.5*E[i]+0.5*E[nb[i]].mean(0)
    E=En
ids=np.where(np.linalg.norm(E,axis=1)>1e-7)[0]
print("FILL verts",len(cand),"max fill mm",round(float(np.linalg.norm(E[cand],axis=1).max())*1000,1) if len(cand) else 0)
np.savez_compressed(a[2],names=K['names'],ids=ids,B=E[ids][None].astype(np.float32),nids=K['nids'],dN=K['dN'],rest=K['rest'])
