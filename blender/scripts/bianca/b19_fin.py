# B19 step 1b: remove the thin fin left inside the rest gap (the lower end of the cut wall on her left side hangs below the point where the
# thigh surface turns outward; two back-to-back sheets, 170 deg crease at z~0.587), which renders as the hanging tab/spike in idle.
# Fin verts = gap-box verts whose ray along -normal hits the mesh again within TH (sheet thinner than TH), dilated DIL rings.
# Fix: harmonic (pure Laplacian, boundary fixed) relaxation of fin positions -> the fin zips up into its attachment line;
# deform weights of fin verts get the same harmonic fill from the boundary; position deltas are added to every shape key.
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
X0=-0.0195; TH=float(os.environ.get('TH','0.004')); DIL=int(os.environ.get('DIL','1')); IT=int(os.environ.get('IT','300'))
BOX=[float(x) for x in os.environ.get('BOX','0.06,-0.1,0.12,0.54,0.67').split(',')]
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices]); nv=len(R)
NB=[[] for _ in range(nv)]
for e in me.edges: a,b=e.vertices; NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
bt=BVHTree.FromPolygons([Vector(p) for p in R],[p.vertices[:] for p in me.polygons])
box=np.where((np.abs(R[:,0]-X0)<BOX[0])&(R[:,1]>BOX[1])&(R[:,1]<BOX[2])&(R[:,2]>BOX[3])&(R[:,2]<BOX[4]))[0]
fin=np.zeros(nv,bool)
for i in box:
    n=Vector(N[i]); h=bt.ray_cast(Vector(R[i])-n*1e-4,-n,TH)
    if h[0] is not None and h[1].dot(n)<-0.3: fin[i]=True
seed=fin.copy()
for _ in range(DIL): fin|=np.array([fin[n].any() for n in NB])
inb=np.zeros(nv,bool); inb[box]=True; fin&=inb
ii=np.where(fin)[0]
print('FIN seeds',int(seed.sum()),'verts',len(ii),'bbox',R[ii].min(0).round(3).tolist() if len(ii) else None,R[ii].max(0).round(3).tolist() if len(ii) else None)
P=R.copy()
for _ in range(IT):
    P[ii]=np.array([P[NB[i]].mean(0) for i in ii])
gn=[g.name for g in o.vertex_groups]; dgi=[k for k,n in enumerate(gn) if n.startswith('mixamorig:')]
Wm=np.zeros((nv,len(gn)))
for v in me.vertices:
    for g in v.groups: Wm[v.index,g.group]=g.weight
W2=Wm.copy()
for _ in range(IT): W2[ii]=np.array([W2[NB[i]].mean(0) for i in ii])
s=W2[:,dgi].sum(1); s[s==0]=1; W2[:,dgi]/=s[:,None]
for i in ii:
    for k in dgi:
        w=float(W2[i,k])
        if w>1e-4: o.vertex_groups[k].add([int(i)],w,'REPLACE')
        elif Wm[i,k]>0: o.vertex_groups[k].remove([int(i)])
D=P-R
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        X=np.empty(nv*3); kb.data.foreach_get('co',X); kb.data.foreach_set('co',(X.reshape(-1,3)+D).ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
print('FIN max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),2))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
