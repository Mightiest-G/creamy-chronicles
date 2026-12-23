# rest-space clearance push: -- in.blend pen.npy out.blend [sigma] [margin]
import bpy,sys,numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); dep=np.load(a[1]); OUT=a[2]
SIG=float(a[3]) if len(a)>3 else 0.03; MARG=float(a[4]) if len(a)>4 else 0.004
o=bpy.data.objects["state_nude"]; me=o.data
P=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices])
gname={g.index:g.name for g in o.vertex_groups}
dom=[gname[max(v.groups,key=lambda g:g.weight).group] for v in me.vertices]
ok=np.array([not any(k in d for k in ("Hand","ForeArm","Head","Neck")) for d in dom])
src=np.where((dep>0)&ok)[0]; print("src verts",len(src),"max dep",dep[src].max() if len(src) else 0)
import sys as _s; _s.path.insert(0,"/workspace/tools/blender-4.2.3-linux-x64/4.2/python/lib/python3.11/site-packages")
from scipy.spatial import cKDTree
T=cKDTree(P)
mag=np.zeros(len(P))
for i in src:
    idx=T.query_ball_point(P[i],3*SIG)
    r=np.linalg.norm(P[idx]-P[i],axis=1); w=(dep[i]+MARG)*np.exp(-r**2/(2*SIG**2))
    # only push points facing the same way (avoid pushing back side through)
    w*=np.clip(N[idx]@N[i],0,1)
    mag[idx]=np.maximum(mag[idx],w)
mag[~ok]=0
# mirror (symmetry) across x
Pm=P.copy(); Pm[:,0]*=-1; d,j=T.query(Pm); mag=np.maximum(mag,np.where(d<0.01,mag[j],0))
P2=P-N*mag[:,None]
me.vertices.foreach_set("co",P2.ravel().astype(np.float32)); me.update()
print("pushed verts",(mag>0.0005).sum(),"max push mm",round(mag.max()*1000,1))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
