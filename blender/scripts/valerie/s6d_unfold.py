# Round-2 L-hip paint-out, geometry: the hand-contact remnant has FOLDED (flipped, ~180deg dihedral) triangles that
# smoothing can't fix. Re-embed the disc around the patch: Tutte/harmonic (u,v) with the boundary fixed (no flips),
# height from a quadric fit of the surrounding ring. Coordinates only (topology, UVs, weights untouched).
# -- in out cx,cy,cz R
import bpy,sys,numpy as np,bmesh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); c=np.array([float(x) for x in a[2].split(",")]); R=float(a[3])
o=bpy.data.objects["state_nude"]; me=o.data
P=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices])
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
r=np.linalg.norm(P-c,axis=1); seed=int(np.argmin(r))
reg={seed}; st=[seed]
while st:
    i=st.pop()
    for j in nb[i]:
        if j not in reg and r[j]<R: reg.add(j); st.append(j)
reg=np.array(sorted(reg)); inreg=np.zeros(len(P),bool); inreg[reg]=True
bnd=np.array([i for i in reg if any(not inreg[j] for j in nb[i])]); interior=np.array([i for i in reg if i not in set(bnd)])
# reference plane + quadric height from the ring just outside
ringset=set()
for i in reg:
    for j in nb[i]:
        if not inreg[j]: ringset.add(j)
ring=np.where((r>=R)&(r<R+0.02))[0]
n=N[ring].mean(0); n/=np.linalg.norm(n); u=np.cross(n,[0,0,1.0]); u/=np.linalg.norm(u); v=np.cross(n,u)
L=lambda X:np.stack([(X-c)@u,(X-c)@v,(X-c)@n],1)
feat=lambda Q:np.stack([np.ones(len(Q)),Q[:,0],Q[:,1],Q[:,0]**2,Q[:,0]*Q[:,1],Q[:,1]**2,Q[:,0]**3,Q[:,0]**2*Q[:,1],Q[:,0]*Q[:,1]**2,Q[:,1]**3],1)
Qr=L(P[np.concatenate([ring,bnd])]); coef=np.linalg.lstsq(feat(Qr),Qr[:,2],rcond=None)[0]
print("region verts",len(reg),"boundary",len(bnd),"ring fit rms mm",round(float(np.sqrt(np.mean((feat(Qr)@coef-Qr[:,2])**2))*1000),2))
Q=L(P); UV=Q[:,:2].copy()
idx={g:k for k,g in enumerate(interior)}
import scipy.sparse as sp, scipy.sparse.linalg as spl
rows=[];cols=[];vals=[]; bx=np.zeros((len(interior),2))
for k,i in enumerate(interior):
    rows.append(k); cols.append(k); vals.append(len(nb[i]))
    for j in nb[i]:
        if j in idx: rows.append(k); cols.append(idx[j]); vals.append(-1)
        else: bx[k]+=UV[j]
A=sp.csr_matrix((vals,(rows,cols)),shape=(len(interior),)*2)
UVi=np.stack([spl.spsolve(A,bx[:,0]),spl.spsolve(A,bx[:,1])],1)
UV[interior]=UVi
h=feat(np.c_[UV[interior],np.zeros(len(interior))])@coef
# boundary residual (actual - fit), harmonically extended inward -> C0-continuous at the boundary
res=np.zeros(len(P)); res[bnd]=Q[bnd,2]-feat(np.c_[UV[bnd],np.zeros(len(bnd))])@coef
br=np.zeros(len(interior))
for k,i in enumerate(interior):
    for j in nb[i]:
        if j not in idx: br[k]+=res[j]
h=h+spl.spsolve(A,br)
print("boundary residual mm max",round(float(np.abs(res[bnd]).max())*1000,2))
newP=P.copy(); newP[interior]=c+UV[interior,0:1]*u+UV[interior,1:2]*v+h[:,None]*n
mv=np.linalg.norm(newP-P,axis=1)
# flipped-tri check in the plane
bm=bmesh.new(); bm.from_mesh(me)
def flips(X):
    cnt=0
    for f in bm.faces:
        ids=[vv.index for vv in f.verts]
        if not all(inreg[ids]): continue
        p=L(X[ids])[:,:2]
        for k in range(1,len(ids)-1):
            a0,a1,a2=p[0],p[k],p[k+1]; cr=(a1[0]-a0[0])*(a2[1]-a0[1])-(a1[1]-a0[1])*(a2[0]-a0[0])
            cnt+=cr<0
    return cnt
print("planar flipped tris before",flips(P),"after",flips(newP),"max move mm",round(float(mv.max())*1000,1),"moved >0.5mm",int((mv>0.0005).sum()))
me.vertices.foreach_set("co",newP.ravel().astype(np.float32)); me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
