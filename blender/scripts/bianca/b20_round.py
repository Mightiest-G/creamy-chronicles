# B20 step 1c: round the inner-thigh walls into convex (elliptic) cross-sections.
# Per side s and 1 cm z-bin, leg slice centre c=(xc,yc) (bounding-box centre; the vertex centroid is biased by the denser wall). In polar coords about c, on the gap-facing half (cos(theta) toward the gap > CMIN):
# a = radius toward the gap (median r for |theta|<12 deg), bf/bb = front/back half-depths (median r near +-90 deg).
# Target = ellipse r_e(theta) = a*b/sqrt((b cos)^2+(a sin)^2). Verts outside it (the flat wall's sharp front/back corners) are pulled in to r_e
# (weight w(z), tapered at Z0/Z1 and toward CMIN), never pushed out. Then Taubin (TIT) on moved verts + 2 rings. Deltas go to every shape key.
# Args: src out ; env Z0 Z1 CMIN TIT AS(scale on a, >1 = flatter)
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
X0=-0.0195; Z0=float(os.environ.get('Z0','0.46')); Z1=float(os.environ.get('Z1','0.655')); CMIN=float(os.environ.get('CMIN','0.0'))
TIT=int(os.environ.get('TIT','10')); AS=float(os.environ.get('AS','1.0'))
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices]); nv=len(R)
NB=[[] for _ in range(nv)]
for e in me.edges: a,b=e.vertices; NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
s=np.sign(R[:,0]-X0); P=R.copy(); moved=np.zeros(nv,bool)
zb=np.arange(Z0-0.03,Z1+0.031,0.01)
for sd in (1,-1):
    leg=(s==sd)&(np.abs(R[:,0]-X0)<0.17)&(np.abs(R[:,1])<0.15)
    prm=[]
    for z in zb:
        m=leg&(np.abs(R[:,2]-z)<0.006)
        if m.sum()<20: prm.append([np.nan]*5); continue
        c=(R[m,:2].min(0)+R[m,:2].max(0))/2; d=R[m,:2]-c; r=np.linalg.norm(d,axis=1); th=np.arctan2(d[:,1],-sd*d[:,0])  # theta=0 toward the gap
        def med(lo,hi): k=(th>lo)&(th<hi); return np.median(r[k]) if k.sum()>2 else np.nan
        prm.append([c[0],c[1],med(-0.21,0.21),med(-np.pi/2-0.25,-np.pi/2+0.25),med(np.pi/2-0.25,np.pi/2+0.25)])
    prm=np.array(prm)
    for k in range(5):
        ok=~np.isnan(prm[:,k]); prm[:,k]=np.interp(zb,zb[ok],prm[ok,k])
        for _ in range(3): prm[1:-1,k]=(prm[:-2,k]+prm[1:-1,k]+prm[2:,k])/3
    ii=np.where(leg&(R[:,2]>Z0-0.02)&(R[:,2]<Z1+0.01))[0]
    pz=np.array([np.interp(R[ii,2],zb,prm[:,k]) for k in range(5)]).T
    d=R[ii,:2]-pz[:,:2]; r=np.linalg.norm(d,axis=1); th=np.arctan2(d[:,1],-sd*d[:,0]); cth=np.cos(th)
    a=pz[:,2]*AS; b=np.where(th<0,pz[:,3],pz[:,4])
    re=a*b/np.sqrt((b*np.cos(th))**2+(a*np.sin(th))**2)
    w=ss((R[ii,2]-(Z0-0.02))/0.03)*ss((Z1-R[ii,2])/0.02)*ss((cth-CMIN)/0.25)
    nr=r-w*np.maximum(r-re,0)
    P[ii,:2]=pz[:,:2]+d*(nr/np.maximum(r,1e-9))[:,None]
    mv=(r-nr)>1e-4; moved[ii[mv]]=True
    print('ROUND side',sd,'verts',len(ii),'moved',int(mv.sum()),'max mm',round(float((r-nr).max()*1000),1),'a mm',np.round(prm[:,2]*1000).astype(int).tolist(),'b',np.round(prm[:,3]*1000).astype(int).tolist())
rr=moved.copy()
for _ in range(2): rr|=np.array([rr[n].any() for n in NB])
jj=np.where(rr)[0]
for _ in range(TIT):
    for lam in (0.5,-0.53):
        av=np.array([P[NB[i]].mean(0) for i in jj]); P[jj]+=lam*(av-P[jj])
D=P-R
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        X=np.empty(nv*3); kb.data.foreach_get('co',X); kb.data.foreach_set('co',(X.reshape(-1,3)+D).ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
print('ROUND total moved',int(moved.sum()),'max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),1))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
