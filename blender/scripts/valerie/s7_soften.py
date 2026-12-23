# Round-3 musculature softening: remove a fraction ALPHA of the muscle "definition" = normal component of
# (Taubin-smoothed surface - surface). Regions: back/sides of torso (traps, lats, rear delts, spine groove),
# upper arms + forearms (biceps etc.), abs (light). Coordinates only; topology/UV/weights untouched.
# -- in out alpha_back alpha_arm alpha_abs t1(implicit smoothing scale, edge-units^2)  [mask.npy out]
import bpy,sys,numpy as np
sys.path.insert(0,'/workspace/project2/tripo_nude/work'); import lap,scipy.sparse as sp
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); AB,AA,AX=map(float,a[2:5]); IT=int(a[5])
o=bpy.data.objects["state_nude"]; me=o.data; gname={g.index:g.name for g in o.vertex_groups}
P=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices]); n=len(P)
dom=np.array([gname[max(v.groups,key=lambda g:g.weight).group] if v.groups else "" for v in me.vertices])
E=np.array([e.vertices[:] for e in me.edges])
A=sp.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr()
deg=np.asarray(A.sum(1)).ravel(); Lm=sp.diags(1/deg)@A   # umbrella average
# band-pass "definition": implicit-Laplacian smooth at scale t1 (~muscle size), minus its own very smooth part
# (scale t2) so the overall body form / global shrink is NOT removed.  IT = t1, t2 = 16*t1
import scipy.sparse.linalg as spl
Lu=sp.identity(n)-Lm
T=np.array([t for p in me.polygons for t in [[p.vertices[0],p.vertices[k],p.vertices[k+1]] for k in range(1,len(p.vertices)-1)]])
D=lap.bandpass_normal(P,N,T,IT)   # cotangent weights: uniform-Laplacian normal component was noisy on this irregular mesh
ss=lambda x,lo,hi: np.clip((x-lo)/(hi-lo),0,1)**2*(3-2*np.clip((x-lo)/(hi-lo),0,1))
z,x,ny=P[:,2],P[:,0],N[:,1]
torso=np.isin(dom,[d for d in set(dom) if any(k in d for k in ("Spine","Shoulder","Neck","Hips"))])
armg=np.array([("Arm" in d and "Hand" not in d) for d in dom])
back=torso*ss(ny,-0.35,0.05)*ss(z,0.98,1.06)*(1-ss(z,1.50,1.58))
reardelt=armg*ss(ny,-0.1,0.3)*ss(z,1.22,1.32)
arms=armg*(1.0)
abs_=torso*ss(-ny,0.2,0.5)*ss(z,0.96,1.0)*(1-ss(z,1.17,1.22))*(1-ss(np.abs(x),0.10,0.14))
al=np.maximum.reduce([AB*back,AB*reardelt,AA*arms,AX*abs_])
for _ in range(15): al=0.5*al+0.5*(Lm@al)    # soft region borders
newP=P+(al*D)[:,None]*N
mv=np.abs(al*D)
print("verts with alpha>0.05",int((al>0.05).sum()),"max move mm",round(float(mv.max())*1000,2),"mean move (alpha>.05) mm",round(float(mv[al>0.05].mean())*1000,2))
for nm,m in (("back",back>0.5),("arms",arms>0.5),("abs",abs_>0.5)):
    print(" region",nm,int(m.sum()),"definition |D| p95 mm",round(float(np.percentile(np.abs(D[m]),95))*1000,2),"after",round(float(np.percentile(np.abs(D[m]*(1-al[m])),95))*1000,2))
me.vertices.foreach_set("co",newP.ravel().astype(np.float32)); me.update()
if len(a)>6: np.save(a[6],al)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
