# B16a: rebuild outer hip flats. Per 1 cm slice and side: fit axis-aligned ellipse to the flanking arcs (lateral sector excluded),
# subdivide the patch once, push patch verts radially onto the ellipse, Taubin-fair. Writes vertex attr 'hipfix' (0..1) for the normal rebake.
import bpy,bmesh,sys,json,math,numpy as np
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
import os
if os.environ.get('HIPDIAG'):
    D=[]
    for k in (62,66,70,74,78,82,86,90,94):
        f={str(s_):(list(fits[(k,s_)]['cf']),list(fits[(k,s_)]['c0'])) for s_ in (-1,1) if (k,s_) in fits}
        D.append(dict(k=k,pts=C[k][:,:2].tolist(),fits=f))
    json.dump(D,open(os.environ['HIPDIAG'],'w'))
# patch: lateral sector verts that are inside their slice ellipse by >1.5 mm
bm=bmesh.new(); bm.from_mesh(me)
RL=bm.verts.layers.float.new('regtag'); lay=bm.verts.layers.float.new('hipfix'); bm.verts.ensure_lookup_table()
def target(co):
    z=co.z; s=1 if co.x>0 else -1; k0=int(math.floor(z*100)); t=z*100-k0
    res=[]
    for k,w in ((k0,1-t),(k0+1,t)):
        f=fits.get((k,s))
        if not f: continue
        c0=f['c0']; cf=f['cf']; th=math.atan2(co.y-c0[1],(co.x-c0[0])*s)
        res.append((w,cf[0]+cf[1]*th+cf[2]*th*th,math.hypot(co.x-c0[0],co.y-c0[1]),c0,math.degrees(th)))
    if not res: return None
    W=sum(r[0] for r in res); rt=sum(r[0]*r[1] for r in res)/W; rc=sum(r[0]*r[2] for r in res)/W
    c0=res[0][3]
    return rt,rc,0,c0[0],c0[1],res[0][4]
patch=set()
for v in bm.verts:
    i=v.index
    if not body[i] or not (Z0<v.co.z<Z1) or abs(v.co.x)<0.06: continue
    t=target(v.co)
    if t and abs(t[5])<EXC+4 and t[0]-t[1]>0.0015 and t[0]-t[1]<0.03: patch.add(v)
PS={'L':sum(1 for v in patch if v.co.x>0),'R':sum(1 for v in patch if v.co.x<0)}
# grow by one ring so the boundary is a smooth transition, subdivide patch faces once
ring=set(patch)
for v in list(patch): ring|=set(e.other_vert(v) for e in v.link_edges)
ring={v for v in ring if body[v.index]}
for v in ring: v[RL]=1.0
pf=[f for f in bm.faces if all(v in ring for v in f.verts)]
pe=list({e for f in pf for e in f.edges})
nv0=len(bm.verts)
bmesh.ops.subdivide_edges(bm,edges=pe,cuts=1,use_grid_fill=True)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
bm.verts.ensure_lookup_table()
reg=set(v for v in bm.verts if v[RL]>0.5)
newv=[None]*(len(bm.verts)-nv0)
body=np.concatenate([body,np.ones(len(bm.verts)-nv0,bool)])
# push radially (from fitted ellipse centre) onto the ellipse; weight by sector + z falloff
moved={}
for v in reg:
    t=target(v.co)
    if not t: continue
    rt,rc,ang,cx,cy,la=t
    rc=math.hypot(v.co.x-cx,v.co.y-cy)
    if rt<=rc: continue
    ws=1.0 if abs(la)<EXC-8 else max(0.0,(EXC+4-abs(la))/12)
    wz=min(1,(v.co.z-Z0)/0.04,(Z1-v.co.z)/0.04); wz=max(0,wz)
    w=ws*wz; w=w*w*(3-2*w)
    if w<=0: continue
    d=Vector((v.co.x-cx,v.co.y-cy)).normalized(); nr=rc+(rt-rc)*w
    v.co.x=cx+d.x*nr; v.co.y=cy+d.y*nr; moved[v]=w
# fair: Taubin over region (+1 ring)
fair=set(reg)
for v in list(reg): fair|=set(e.other_vert(v) for e in v.link_edges)
fair=[v for v in fair if v[RL]>0.5 or (v.index<len(body) and body[v.index])]
nb={v:[e.other_vert(v) for e in v.link_edges] for v in fair}
for it in range(24):
    lam=0.45 if it%2==0 else -0.47; new={}
    for v in fair:
        c=sum((u.co for u in nb[v]),Vector())/len(nb[v]); new[v]=v.co+(c-v.co)*lam
    for v,c in new.items(): v.co=c
# attribute for normal rebake
for v in fair: v[lay]=1.0
for v in reg: v[lay]=1.0
sides=PS
mx=max(moved.values()) if moved else 0
st=dict(fits=len(fits),patch=len(patch),patch_sides=sides,new_verts=len(newv),moved=len(moved),fair=len(fair),
        bound=sum(1 for e in bm.edges if e.is_boundary),nonman=sum(1 for e in bm.edges if not e.is_manifold),tris=sum(len(f.verts)-2 for f in bm.faces))
bm.to_mesh(me); bm.free()
# fill empty weights of new verts (subdivide interpolates deform data; check)
st['unweighted']=sum(1 for v in me.vertices if not v.groups)
print('HIPFIX',json.dumps(st))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
