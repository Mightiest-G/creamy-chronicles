# Round-3 calves/knees: (1) band-pass smoothing of the lower legs (removes the knotty calf bulb, knobby knee caps and the
# back-of-knee hollow), (2) per-height radial scale about each leg's slice centre to hit a target width profile.
# -- in out alpha t1 "hn:s,hn:s,..."   (hn = (z-zmin)/H as in r2/sil.py; s = radial scale, linear between points, 1 outside)
import bpy,sys,numpy as np
sys.path.insert(0,'/workspace/project2/tripo_nude/work'); import lap,scipy.sparse as sp,scipy.sparse.linalg as spl
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); AL=float(a[2]); T1=float(a[3])
prof=sorted([tuple(map(float,p.split(":"))) for p in a[4].split(",")]) if len(a)>4 and a[4] else []
o=bpy.data.objects["state_nude"]; me=o.data; gname={g.index:g.name for g in o.vertex_groups}
P=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices]); n=len(P)
dom=np.array([gname[max(v.groups,key=lambda g:g.weight).group] if v.groups else "" for v in me.vertices])
zmin=P[:,2].min(); H=P[:,2].max()-zmin; hn=(P[:,2]-zmin)/H
leg=np.array([("Leg" in d or "UpLeg" in d) for d in dom])
E=np.array([e.vertices[:] for e in me.edges])
A=sp.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr()
Lm=sp.diags(1/np.asarray(A.sum(1)).ravel())@A; Lu=sp.identity(n)-Lm
ss=lambda x,lo,hi: np.clip((x-lo)/(hi-lo),0,1)**2*(3-2*np.clip((x-lo)/(hi-lo),0,1))
al=AL*leg*ss(hn,0.09,0.12)*(1-ss(hn,0.30,0.34))
for _ in range(10): al=0.5*al+0.5*(Lm@al)
if AL>0:
    T=np.array([t for p in me.polygons for t in [[p.vertices[0],p.vertices[k],p.vertices[k+1]] for k in range(1,len(p.vertices)-1)]])
    D=lap.bandpass_normal(P,N,T,T1)
    P1=P+(al*D)[:,None]*N
    m=al>0.3; print("smooth: verts",int((al>0.05).sum()),"definition p95 mm",round(float(np.percentile(np.abs(D[m]),95))*1000,2),"-> ",round(float(np.percentile(np.abs(D[m]*(1-al[m])),95))*1000,2),"max move mm",round(float(np.abs(al*D).max())*1000,1))
else: P1=P.copy()
P2=P1.copy()
if prof:
    hs=np.array([p[0] for p in prof]); sv=np.array([p[1] for p in prof])
    s=np.where((hn>=hs[0])&(hn<=hs[-1]),np.interp(hn,hs,sv),1.0)
    for sidex in (1,-1):
        sel=np.where(leg&(np.sign(P[:,0])==sidex)&(hn<0.5))[0]
        # slice centres (2 mm bins), smoothed
        bins=np.round(hn[sel]/0.004).astype(int); cen={}
        for b in np.unique(bins): cen[b]=P1[sel[bins==b],:2].mean(0)
        ks=np.array(sorted(cen)); C=np.array([cen[k] for k in ks])
        for _ in range(20): C[1:-1]=0.25*C[:-2]+0.5*C[1:-1]+0.25*C[2:]
        c=np.stack([np.interp(hn[sel]/0.004,ks,C[:,0]),np.interp(hn[sel]/0.004,ks,C[:,1])],1)
        P2[sel,:2]=c+(P1[sel,:2]-c)*s[sel,None]
    print("scale: verts changed",int((np.abs(s-1)>1e-4).sum()&0 or (np.abs(s[leg]-1)>1e-4).sum()),"min/max s",s[leg].min().round(3),s[leg].max().round(3))
mv=np.linalg.norm(P2-P,axis=1); print("total max move mm",round(float(mv.max())*1000,1),"moved>0.5mm",int((mv>0.0005).sum()))
me.vertices.foreach_set("co",P2.ravel().astype(np.float32)); me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
