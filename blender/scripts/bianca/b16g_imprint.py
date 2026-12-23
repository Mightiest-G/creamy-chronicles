# B16g imprint pass: region = non-arm body verts within RAD of the rest-pose hand/forearm (the carved hand slot), moved radially onto the
# hip profile (any depth), 2-ring falloff, Taubin. Uses the same per-slice profile fit as b16a. Args: src out EXC [RAD]
# (based on b16g profile pass (no topology change): same per-slice polar-quadratic hip profile fit as b16a; ALL lateral-sector body verts (in or out) are moved radially onto the profile with sector/z falloff, then Taubin-faired. Removes the hand-imprint rim / flap left by b16a. Args: src out EXC
# subdivide the patch once, push patch verts radially onto the ellipse, Taubin-fair. Writes vertex attr 'hipfix' (0..1) for the normal rebake.
import bpy,bmesh,sys,json,math,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
Z0,Z1=float(os.environ.get('Z0','0.68')),float(os.environ.get('Z1','0.96')); EXC=float(A[2]) if len(A)>2 else 38.0; WIN=80.0
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
def armw(v): return sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','RightArm','LeftArm')))
isarm=np.array([armw(v)>0.01 for v in me.vertices]); iseye=np.array([False]*len(me.vertices))
for p in me.polygons:
    if p.material_index==1:
        for i in p.vertices: iseye[i]=True
P=np.array([v.co[:] for v in me.vertices])
body=~isarm&~iseye
def fit(xy):
    x,y=xy[:,0],xy[:,1]; M=np.stack([x*x,y*y,x,y],1); c,*_=np.linalg.lstsq(M,np.ones(len(x)),rcond=None)
    a,b,cc,d=c
    if a<=0 or b<=0: return None
    cx=-cc/(2*a); cy=-d/(2*b); k=1+a*cx*cx+b*cy*cy
    if k<=0: return None
    return cx,cy,math.sqrt(k/a),math.sqrt(k/b)
def ell_r(e,ang):   # radius of ellipse from its centre along angle
    cx,cy,ra,rb=e; return 1/math.sqrt((math.cos(ang)/ra)**2+(math.sin(ang)/rb)**2)
# pass 1: per slice/side fits and target radius function
fits={}
E=np.array([e.vertices[:] for e in me.edges]); Eb=body[E[:,0]]&body[E[:,1]]; E=E[Eb]
Pa,Pb=P[E[:,0]],P[E[:,1]]
def contour(z):
    m=(Pa[:,2]-z)*(Pb[:,2]-z)<0
    t=(z-Pa[m,2])/(Pb[m,2]-Pa[m,2]); return Pa[m]+(Pb[m]-Pa[m])*t[:,None]
C={k:contour(k/100) for k in range(int(Z0*100)-2,int(Z1*100)+3)}
for k in range(int(Z0*100),int(Z1*100)+1):
    Q=np.concatenate([C[k-1],C[k],C[k+1]]); Qk=C[k]
    if len(Qk)<30: continue
    cyb=Qk[:,1].mean()
    for s in (-1,1):
        Sd=Q[Q[:,0]*s>0.03]; Sk=Qk[Qk[:,0]*s>0.03]
        if len(Sk)<15: continue
        ext=Sk[np.argmax(Sk[:,0]*s)]
        c0=np.array([ext[0]*0.45,cyb])
        th=np.arctan2(Sd[:,1]-c0[1],(Sd[:,0]-c0[0])*s); r=np.hypot(Sd[:,0]-c0[0],Sd[:,1]-c0[1])
        fl=(np.abs(np.degrees(th))>EXC)&(np.abs(np.degrees(th))<WIN)
        if fl.sum()<10 or (th[fl]>0).sum()<3 or (th[fl]<0).sum()<3: continue
        M=np.stack([np.ones(fl.sum()),th[fl],th[fl]**2],1); cf,*_=np.linalg.lstsq(M,r[fl],rcond=None)
        # convexity guard: no inward curvature
        cf[2]=min(cf[2],0.0)
        fits[(k,s)]=dict(cf=cf,c0=c0)
        if k%5==0:
            sec=np.abs(np.degrees(th))<EXC-5
            gap=(cf[0]+cf[1]*th[sec]+cf[2]*th[sec]**2-r[sec]) if sec.any() else np.array([0])
            print('dbg',k,s,'max gap mm',round(gap.max()*1000,1),'mean',round(gap.mean()*1000,1))
print('fits',len(fits))
def target(x,y,z):
    s=1 if x>0 else -1; k0=int(math.floor(z*100)); t=z*100-k0; res=[]
    for k,w in ((k0,1-t),(k0+1,t)):
        f=fits.get((k,s))
        if not f: continue
        c0=f['c0']; cf=f['cf']; th=math.atan2(y-c0[1],(x-c0[0])*s)
        res.append((w,cf[0]+cf[1]*th+cf[2]*th*th,c0,math.degrees(th)))
    if not res: return None
    W=sum(r[0] for r in res); return sum(r[0]*r[1] for r in res)/W,res[0][2],res[0][3]
from mathutils.kdtree import KDTree
RAD=float(A[3]) if len(A)>3 else 0.035
aw=np.array([armw(v) for v in me.vertices]); hv=np.where((aw>0.5)&(P[:,2]<1.05)&(P[:,2]>0.6))[0]
kd=KDTree(len(hv))
for j,i in enumerate(hv): kd.insert(P[i],j)
kd.balance()
nv=len(P); dist=np.full(nv,9.0)
for i in range(nv):
    if body[i] and Z0-0.02<P[i,2]<Z1+0.02 and abs(P[i,0])>0.06: dist[i]=kd.find(P[i])[2]
FALL=float(os.environ.get('FALL','0.05'))
core=dist<RAD
Eall=np.array([e.vertices[:] for e in me.edges])
def grow(m):
    g=m.copy(); g[Eall[:,0][m[Eall[:,1]]]]=True; g[Eall[:,1][m[Eall[:,0]]]]=True; return g&body
def ssv(t): t=np.clip(t,0,1); return t*t*(3-2*t)
r2=dist<RAD+FALL; r3=grow(grow(r2))
wv=ssv(1-(dist-RAD)/FALL)
NP=P.copy(); dev=[]; nofit=0
if os.environ.get('SURF'):
    # one smooth r(theta,z) surface (bicubic polynomial) per side fitted to the ring around the slot (RAD+FALL .. RAD+FALL+0.06), axis at the hip-joint x
    SC=np.array([-0.10,-0.02]); ring=body&(dist>=RAD+FALL)&(dist<RAD+FALL+0.06)&(P[:,0]<-0.06)
    def feats(th,z):
        zz=(z-0.82)/0.2; return np.stack([th**a*zz**b for a in range(4) for b in range(4)],1)
    def polar(Q): return np.arctan2(Q[:,1]-SC[1],-(Q[:,0]-SC[0])), np.hypot(Q[:,0]-SC[0],Q[:,1]-SC[1])
    th,rr=polar(P[ring]); cf,*_=np.linalg.lstsq(feats(th,P[ring,2]),rr,rcond=None)
    res=feats(th,P[ring,2])@cf-rr; print('SURF ring',int(ring.sum()),'rms mm',round(float(np.sqrt((res**2).mean()))*1000,2))
    def target(x,y,z):
        if x>-0.06: return None
        t_,r_=polar(np.array([[x,y]])); return float((feats(t_,np.array([z]))@cf)[0]),SC,float(np.degrees(t_[0]))
for i in np.where(r2)[0]:
    x,y,z=P[i]; t=target(x,y,z)
    if not t: nofit+=1; continue
    rt,c0,la=t; rc=math.hypot(x-c0[0],y-c0[1])
    wz=max(0,min(1,(z-Z0)/0.03,(Z1-z)/0.03)); w=wv[i]*wz
    if w<=0: continue
    d=np.array([x-c0[0],y-c0[1]])/rc; nr=rc+(rt-rc)*w
    NP[i,0]=c0[0]+d[0]*nr; NP[i,1]=c0[1]+d[1]*nr; dev.append((rt-rc)*w)
nbr=[[] for _ in range(nv)]
for a_,b_ in Eall: nbr[a_].append(b_); nbr[b_].append(a_)
F=np.where(r3)[0]
if os.environ.get('NOPROF'): NP=P.copy()
WF=np.maximum(wv[F],0.0)[:,None] if os.environ.get('WTAUBIN') else 1.0
nb_idx=[np.array(nbr[i]) for i in F]
for it in range(int(os.environ.get('TAUBIN','30'))):
    lam=0.5 if it%2==0 else -0.53
    C=np.array([NP[n].mean(0) for n in nb_idx]); NP[F]=NP[F]+(C-NP[F])*lam*WF
dev=np.array(dev) if dev else np.zeros(1); disp=np.linalg.norm(NP-P,axis=1)
for i in [int(x) for x in os.environ.get('DBG','').split(',') if x]:
    t=target(*P[i]); rc=math.hypot(P[i,0]-t[1][0],P[i,1]-t[1][1]) if t else None
    print('DBG',i,np.round(P[i],3),'dist',round(dist[i],3),'wv',round(float(wv[i]),2),'body',bool(body[i]),'t',(round(t[0],3),np.round(t[1],3),round(t[2])) if t else None,'rc',rc and round(rc,3),'new',np.round(NP[i],3))
me.vertices.foreach_set('co',NP.ravel()); me.update()
at=me.attributes.get('hipfix2') or me.attributes.new('hipfix2','FLOAT','POINT'); at.data.foreach_set('value',r3.astype(np.float32))
print('IMPRINT',json.dumps(dict(fits=len(fits),core=int(core.sum()),coreL=int((core&(P[:,0]>0)).sum()),region=int(r2.sum()),fair=int(r3.sum()),nofit=nofit,out_mm=round(float(dev.max())*1000,1),in_mm=round(float(dev.min())*1000,1),max_disp_mm=round(float(disp.max())*1000,1))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
