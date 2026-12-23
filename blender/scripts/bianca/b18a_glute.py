# B18 step 1: rebuild the LEFT glute + back of the left thigh from the mirror image of the right side (symmetry plane x = X0).
# Each region vert moves onto the mirrored mesh (ray along its normal, both ways, <= 7 cm; else nearest point), blended by a smooth box falloff,
# then a short Taubin relax. Weights become the mirrored (Left<->Right swapped) weights of the nearest mirrored vertex, blended the same way.
# The rest delta goes to every shape key.  Args: src out   env X0, ZLO, ZHI, YMIN, XMAX
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=float(os.environ.get('X0','-0.0195')); ZLO=float(os.environ.get('ZLO','0.50')); ZHI=float(os.environ.get('ZHI','1.02')); YMIN=float(os.environ.get('YMIN','-0.03')); XMAX=float(os.environ.get('XMAX','0.20'))
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; nv=len(me.vertices); VG={g.index:g.name for g in o.vertex_groups}; GI={g.name:g.index for g in o.vertex_groups}
R=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices])
M=R.copy(); M[:,0]=2*X0-R[:,0]
polys=[list(p.vertices) for p in me.polygons]
eye=np.zeros(nv,bool)
for p in me.polygons:
    if p.material_index==1: eye[list(p.vertices)]=True
arm=np.array([sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','RightArm','LeftArm')))>0.01 for v in me.vertices])
Mpolys=[p[::-1] for p in polys]   # mirrored winding
bt=BVHTree.FromPolygons([Vector(p) for p in M],Mpolys)
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
x,y,z=R[:,0],R[:,1],R[:,2]
f=ss((x-X0-0.004)/0.012)*ss((X0+XMAX-x)/0.05)*ss((y-YMIN)/0.04)*ss((z-ZLO)/0.06)*ss((ZHI-z)/0.06)
f[eye|arm]=0
ids=np.where(f>1e-3)[0]; print('REGION verts',len(ids),'full',int((f>0.99).sum()))
T=R.copy(); hit=0
for i in ids:
    p=Vector(R[i]); n=Vector(N[i]); best=None
    for s in (1,-1):
        h=bt.ray_cast(p-n*s*1e-4,n*s,0.07)
        if h[0] is not None and (best is None or h[3]<best[1]): best=(h[0],h[3])
    if best is None:
        loc,nn,fi,d=bt.find_nearest(p); best=(loc,d)
    else: hit+=1
    T[i]=np.array(best[0])
D=(T-R)*f[:,None]; print('ray hits',hit,'/',len(ids),'move mm p50/p95/max',np.round(np.percentile(np.linalg.norm(D[ids],axis=1)*1000,[50,95]),1).tolist(),round(float(np.linalg.norm(D,axis=1).max()*1000),1))
E=np.array([e.vertices[:] for e in me.edges]); NB=[[] for _ in range(nv)]
for a,b in E: NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
# low-pass the displacement field (broad volume change only, no ledges): DSM iterations of neighbour averaging, region edge pinned by f
Dt=(T-R); Dt[f<=1e-3]=0
for it in range(int(os.environ.get('DSM','60'))):
    Dt[ids]=np.array([Dt[NB[i]].mean(0) for i in ids])
D=Dt*f[:,None]; print('smoothed move mm p50/p95/max',np.round(np.percentile(np.linalg.norm(D[ids],axis=1)*1000,[50,95]),1).tolist(),round(float(np.linalg.norm(D,axis=1).max()*1000),1))
P=R+D
for it in range(int(os.environ.get('TAUBIN','12'))):
    for lam in (0.5,-0.53):
        avg=np.array([P[NB[i]].mean(0) for i in ids]); P[ids]+=lam*f[ids,None]*(avg-P[ids])
D=P-R
me.vertices.foreach_set('co',P.ravel())
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        C=np.empty(nv*3); kb.data.foreach_get('co',C); kb.data.foreach_set('co',(C.reshape(-1,3)+D).ravel())
# weights
def sw(n): return n.replace('Left','#').replace('Right','Left').replace('#','Right')
W0=np.zeros((nv,len(o.vertex_groups)))
for v in me.vertices:
    for g in v.groups: W0[v.index,g.group]=g.weight
perm=np.array([GI.get(sw(g.name),g.index) for g in o.vertex_groups])
kd=cKDTree(M); _,j=kd.query(P[ids]+0.0)   # nearest mirrored vert to the new position
Wm=np.zeros((len(ids),W0.shape[1])); Wm[:,perm]=W0[j]
Wn=W0[ids]*(1-f[ids,None])+Wm*f[ids,None]; Wn[Wn<0.01]=0; Wn/=np.maximum(Wn.sum(1,keepdims=True),1e-9)
for k,i in enumerate(ids):
    v=me.vertices[int(i)]
    for g in list(v.groups): o.vertex_groups[g.group].remove([int(i)])
    for gi in np.nonzero(Wn[k])[0]: o.vertex_groups[int(gi)].add([int(i)],float(Wn[k,gi]),'REPLACE')
at=me.attributes.get('glute18') or me.attributes.new('glute18','FLOAT','POINT'); at.data.foreach_set('value',f.astype(np.float32))
me.update(); bpy.ops.wm.save_as_mainfile(filepath=OUT)
