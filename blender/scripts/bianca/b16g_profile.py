# B16g profile pass (no topology change): same per-slice polar-quadratic hip profile fit as b16a; ALL lateral-sector body verts (in or out) are moved radially onto the profile with sector/z falloff, then Taubin-faired. Removes the hand-imprint rim / flap left by b16a. Args: src out EXC
# subdivide the patch once, push patch verts radially onto the ellipse, Taubin-fair. Writes vertex attr 'hipfix' (0..1) for the normal rebake.
import bpy,bmesh,sys,json,math,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
Z0,Z1=0.68,0.96; EXC=float(A[2]) if len(A)>2 else 38.0; WIN=80.0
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
SIDE=os.environ.get('SIDE','R')
nv=len(P); NP=P.copy(); reg=np.zeros(nv,bool); dev=[]
for i in range(nv):
    x,y,z=P[i]
    if not body[i] or not (Z0<z<Z1) or abs(x)<0.06: continue
    if SIDE=='R' and x>0: continue
    t=target(x,y,z)
    if not t: continue
    rt,c0,la=t
    if abs(la)>EXC+4: continue
    rc=math.hypot(x-c0[0],y-c0[1])
    if abs(rt-rc)>0.03: continue
    ws=1.0 if abs(la)<EXC-8 else max(0.0,(EXC+4-abs(la))/12)
    wz=max(0,min(1,(z-Z0)/0.04,(Z1-z)/0.04)); w=ws*wz; w=w*w*(3-2*w)
    if w<=0: continue
    d=np.array([x-c0[0],y-c0[1]])/rc; nr=rc+(rt-rc)*w
    NP[i,0]=c0[0]+d[0]*nr; NP[i,1]=c0[1]+d[1]*nr; reg[i]=True; dev.append((rt-rc)*w)
Eall=np.array([e.vertices[:] for e in me.edges])
fair=reg.copy(); fair[Eall[:,0][reg[Eall[:,1]]]]=True; fair[Eall[:,1][reg[Eall[:,0]]]]=True; fair&=body
nbr=[[] for _ in range(nv)]
for a_,b_ in Eall: nbr[a_].append(b_); nbr[b_].append(a_)
F=np.where(fair)[0]
for it in range(int(os.environ.get('TAUBIN','30'))):
    lam=0.45 if it%2==0 else -0.47
    C=np.array([NP[nbr[i]].mean(0) for i in F]); NP[F]=NP[F]+(C-NP[F])*lam
dev=np.array(dev); disp=np.linalg.norm(NP-P,axis=1)
me.vertices.foreach_set('co',NP.ravel()); me.update()
at=me.attributes.get('hipfix2') or me.attributes.new('hipfix2','FLOAT','POINT'); at.data.foreach_set('value',fair.astype(np.float32))
print('PROFILE',json.dumps(dict(fits=len(fits),moved=int(reg.sum()),fair=int(fair.sum()),out_mm=round(float(dev.max())*1000,1),in_mm=round(float(dev.min())*1000,1),max_disp_mm=round(float(disp.max())*1000,1))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
