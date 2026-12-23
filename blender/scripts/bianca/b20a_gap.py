# B20 step 1 (from b19a_gap.py): env HPROF=round gives a circular (blunt) gap top: h=HTOP+(HMID-HTOP)*sqrt(1-(1-t)^2), t=(ZT-z)/ZR, instead of the smoothstep (pointed) one.
# B19 step 1 (from b18b_split.py): gap rework - profiled clearance h(z,y) (valley at the apex, HMID mid-thigh, HLOW toward the knee, convex in y), small softness,
# apex weights blended toward the pelvis (Hips) to spread crotch stretch. Original header:
# B18 step 2: open a real gap between the fused inner thighs (topology).
# Legs are separate below z~0.58 and joined by a web up to the crotch. Faces in z<ZT are labelled L/R by multi-source geodesic distance
# from each lower thigh (seeds z SEEDLO..0.56), small islands cleaned, the mesh is split along the L/R face boundary (an open path whose two ends sit at ZT),
# each side gets its own cap (boundary path + one shared roof edge between the two ends = apex of the gap); caps are poked, subdivided and relaxed (3D Laplacian),
# then the sides are pulled apart (GAP total, tapering to 0 at the apex), caps bulge slightly, seams Taubin-relaxed, cap UVs/weights from nearest same-side verts,
# and an own-side weight shift near the cut. Shape keys: deltas re-applied by original vertex index (they only touch the chest).
# Args: src out ; env ZT GAP BULGE OWN
import bpy,bmesh,sys,os,numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components,dijkstra
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195; ZT=float(os.environ.get('ZT','0.70'))
ZWEB=float(os.environ.get('ZWEB','0.60')); CURV=float(os.environ.get('CURV','4.0')); YC=float(os.environ.get('YC','0.005'))
GAP=float(os.environ.get('GAP','0.024')); BUL=float(os.environ.get('BULGE','0.005')); OWN=float(os.environ.get('OWN','0.7'))
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; nv0=len(me.vertices); arm=bpy.data.objects['Bianca_Rig']
R0=np.array([v.co[:] for v in me.vertices]); E0=np.array([e.vertices[:] for e in me.edges])
KD={}; drv={}
if me.shape_keys:
    ad=me.shape_keys.animation_data
    for kb in me.shape_keys.key_blocks[1:]:
        C=np.empty(nv0*3); kb.data.foreach_get('co',C); KD[kb.name]=(C.reshape(-1,3)-R0,kb.slider_min,kb.slider_max)
        fc=ad.drivers.find('key_blocks["%s"].value'%kb.name) if ad else None
        if fc: drv[kb.name]=(fc.driver.type,fc.driver.expression,[(v.name,v.type,v.targets[0].id,v.targets[0].data_path) for v in fc.driver.variables])
    o.shape_key_clear()
print('KEYS',list(KD),'DRIVERS',{k:v[2][0][3] for k,v in drv.items()})
# --- labels by geodesic distance
n=nv0; L=np.linalg.norm(R0[E0[:,0]]-R0[E0[:,1]],axis=1)
low=R0[:,2]<0.58; m=low[E0[:,0]]&low[E0[:,1]]
Al=coo_matrix((np.ones(m.sum()),(E0[m,0],E0[m,1])),shape=(n,n)); k,lab=connected_components(Al,directed=False)
ids,c=np.unique(lab[low],return_counts=True); big=ids[np.argsort(-c)[:2]]
legs={}
for b in big: legs[1 if R0[lab==b,0].mean()>X0 else -1]=np.where((lab==b)&(R0[:,2]>0.50)&(R0[:,2]<0.56))[0]
G=coo_matrix((L,(E0[:,0],E0[:,1])),shape=(n,n)).tocsr(); G=G+G.T
dL=dijkstra(G,indices=legs[1],min_only=True); dR=dijkstra(G,indices=legs[-1],min_only=True)
fv=dR-dL   # >0 => closer to left leg
bm=bmesh.new(); bm.from_mesh(me); capL=bm.faces.layers.int.new('cap18'); labL=bm.faces.layers.int.new('lab18'); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
flab={}
for f in bm.faces:
    if all(v.co.z<=ZT for v in f.verts) and f.material_index!=1:
        c_=f.calc_center_median()
        if c_.z>ZWEB: flab[f]=1 if c_.x>X0 else -1
        else: flab[f]=1 if np.mean([fv[v.index] for v in f.verts])>0 else -1
# island cleanup: flip labelled-face components smaller than 30 faces
for it in range(3):
    seen=set()
    for f in list(flab):
        if f in seen: continue
        st=[f]; comp=[f]; seen.add(f)
        while st:
            g=st.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h in flab and h not in seen and flab[h]==flab[f]: seen.add(h); st.append(h); comp.append(h)
        if len(comp)<30 and any(h not in flab or flab[h]!=flab[f] for g in comp for e in g.edges for h in e.link_faces if h is not g):
            s=-flab[f]
            # only flip if surrounded by the other label (not touching unlabelled area)
            nbr=[flab.get(h) for g in comp for e in g.edges for h in e.link_faces if h not in comp]
            if all(x==s for x in nbr): 
                for g in comp: flab[g]=s
# spike cleanup: a face with two or more edges on the L/R boundary takes the other label (gives a smoother cut path)
for it in range(20):
    nfl=0
    for f in list(flab):
        dif=sum(1 for e in f.edges for h in e.link_faces if h!=f and h in flab and flab[h]!=flab[f])
        if dif>=2: flab[f]=-flab[f]; nfl+=1
    if nfl==0: break
print('SPIKES flipped rounds',it)
cut=[e for e in bm.edges if len(e.link_faces)==2 and all(h in flab for h in e.link_faces) and flab[e.link_faces[0]]!=flab[e.link_faces[1]]]
from collections import Counter
cnt=Counter(v for e in cut for v in e.verts); ends=[v for v,c_ in cnt.items() if c_==1]; branch=[v for v,c_ in cnt.items() if c_>2]
print('CUT edges',len(cut),'ends',[tuple(round(x,3) for x in v.co) for v in ends],'branch',len(branch))
cz=np.array([[x for x in v.co] for e in cut for v in e.verts]); print('CUT z',cz[:,2].min().round(3),cz[:,2].max().round(3),'x',cz[:,0].min().round(3),cz[:,0].max().round(3))
assert len(ends)==2 and not branch
F,Bk=ends
Fp=F.co.copy(); Bp=Bk.co.copy()
for f,l in flab.items(): f[labL]=l
nb0=sum(1 for e in bm.edges if len(e.link_faces)==1)
rs=bmesh.ops.split_edges(bm,edges=cut)
print('SPLIT boundary before',nb0,'after',sum(1 for e in bm.edges if len(e.link_faces)==1),'ret',len(rs['edges']))
flab={f:f[labL] for f in bm.faces if f[labL]!=0}
bnd=[e for e in bm.edges if len(e.link_faces)==1 and e.link_faces[0] in flab]
# split_edges also split the two path ends; weld the copies back so each end is one vertex shared by both sides
tm={}
cF=[v for v in bm.verts if (v.co-Fp).length<1e-6]; cB=[v for v in bm.verts if (v.co-Bp).length<1e-6]
print('ENDCOPIES',len(cF),len(cB))
F,Bk=cF[0],cB[0]
for v in cF[1:]: tm[v]=F
for v in cB[1:]: tm[v]=Bk
print('WELD',len(tm)); bmesh.ops.weld_verts(bm,targetmap=tm)
bnd=[e for e in bm.edges if e.is_valid and len(e.link_faces)==1 and e.link_faces[0] in flab]
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector as V2
SP=float(os.environ.get('SPACING','0.006'))
ES={s:[e for e in bnd if flab[e.link_faces[0]]==s] for s in (1,-1)}
nr=max(2,int((Bk.co-F.co).length/SP)); rv=[bm.verts.new(F.co.lerp(Bk.co,i/nr)) for i in range(1,nr)]
roofchain=[F]+rv+[Bk]
def walk(es):
    path=[F]; used=set()
    while path[-1]!=Bk:
        nx=[e for e in es if e not in used and path[-1] in e.verts]
        assert len(nx)==1,'walk'
        used.add(nx[0]); path.append(nx[0].other_vert(path[-1]))
    return path
def inpoly(P2,poly):
    x,y=P2[:,0],P2[:,1]; ins=np.zeros(len(P2),bool); n_=len(poly)
    for i in range(n_):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n_]
        c=((y1>y)!=(y2>y))&(x<(x2-x1)*(y-y1)/(y2-y1+1e-12)+x1); ins^=c
    return ins
for s in (1,-1):
    path=walk(ES[s]); loop=path+rv[::-1]
    poly=np.array([[v.co.y,v.co.z] for v in loop])
    ys=np.arange(poly[:,0].min()+SP/2,poly[:,0].max(),SP); zs=np.arange(poly[:,1].min()+SP/2,poly[:,1].max(),SP)
    G2=np.array([[a,b] for a in ys for b in zs]); G2=G2[inpoly(G2,poly)]
    # keep away from the boundary
    seg=np.array([[poly[i],poly[(i+1)%len(poly)]] for i in range(len(poly))])
    def dseg(p):
        a=seg[:,0];b=seg[:,1];ab=b-a;t=np.clip(((p-a)*ab).sum(1)/((ab*ab).sum(1)+1e-12),0,1); return np.min(np.linalg.norm(a+ab*t[:,None]-p,axis=1))
    G2=np.array([p for p in G2 if dseg(p)>SP*0.6]).reshape(-1,2)
    coords=[V2((p[0],p[1])) for p in poly]+[V2((p[0],p[1])) for p in G2]
    vo,eo,fo,ov,oe,of=delaunay_2d_cdt(coords,[],[list(range(len(poly)))],1,1e-9)
    # map output verts to bm verts
    nb_=len(poly); vmap={}
    newv=[]
    for oi,orig in enumerate(ov):
        orig=[q for q in orig]
        if orig and orig[0]<nb_: vmap[oi]=loop[orig[0]]
        else:
            vv=bm.verts.new((X0,vo[oi][0],vo[oi][1])); vmap[oi]=vv; newv.append(vv)
    fs=[]
    for f in fo:
        vs=[vmap[i] for i in f]
        if len(set(vs))<3: continue
        try: fs.append(bm.faces.new(vs))
        except ValueError: pass
    for f in fs: f[capL]=s; f.material_index=0
    bm.normal_update()
    # harmonic x for interior verts from the boundary x
    for it in range(400):
        for v in newv:
            nb=[e.other_vert(v) for e in v.link_edges]
            if nb: v.co.x=sum(w.co.x for w in nb)/len(nb)
    bm.normal_update()
    nx_=np.mean([f.normal.x for f in fs])
    if (nx_>0)==(s>0):
        for f in fs: f.normal_flip()
    print('CAPSIDE',s,'loop',len(loop),'interior',len(newv),'faces',len(fs),'of',len(fo))
# repair: cap faces on over-shared edges are removed and the resulting holes refilled
for it in range(3):
    bad=[e for e in bm.edges if len(e.link_faces)>2]
    kill=list(set(f for e in bad for f in e.link_faces if f[capL]!=0))
    if kill: bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
    bd_=[e for e in bm.edges if len(e.link_faces)==1]
    if not bd_ and not bad: break
    r=bmesh.ops.holes_fill(bm,edges=bd_,sides=8)
    for f in r['faces']:
        sd=[g[capL] for e in f.edges for g in e.link_faces if g!=f and g[capL]!=0]
        f[capL]=max(set(sd),key=sd.count) if sd else 1
    bmesh.ops.triangulate(bm,faces=r['faces'])
    print('REPAIR',it,len(bad),len(kill),len(bd_),len(r['faces']))
print('NONMAN after',sum(1 for e in bm.edges if len(e.link_faces)!=2))
capF=[f for f in bm.faces if f[capL]!=0]
capV=set(v for f in capF for v in f.verts)
interior=[v for v in capV if all(f[capL]!=0 for f in v.link_faces)]
print('CAP faces',len(capF),'verts',len(capV),'interior',len(interior))
bm.normal_update()
# per-vertex side
side={}; shared=set()
for v in bm.verts:
    ss_=set()
    for f in v.link_faces:
        if f[capL]!=0: ss_.add(f[capL])
        elif f in flab: ss_.add(flab[f])
    if len(ss_)==1: side[v.index]=ss_.pop()
    elif len(ss_)>1: shared.add(v.index)
bm.verts.index_update()
side={v.index:(list(set([f[capL] if f[capL] else flab.get(f,0) for f in v.link_faces])-{0}) or [0]) for v in bm.verts}
capIdx=np.array(sorted(v.index for v in capV)); capfaceidx=set(f.index for f in capF) if False else None
bm.faces.index_update(); capfaceidx=set(f.index for f in capF)
bm.to_mesh(me); bm.free(); me.update()
nv=len(me.vertices); print('VERTS',nv0,'->',nv)
sideV=np.zeros(nv); sharedM=np.zeros(nv,bool)
for i,s in side.items():
    if len(s)==1: sideV[i]=s[0]
    else: sharedM[i]=True
R=np.array([v.co[:] for v in me.vertices]); E=np.array([e.vertices[:] for e in me.edges]); NB=[[] for _ in range(nv)]
for a,b in E: NB[a].append(b); NB[b].append(a)
NB=[np.array(x) for x in NB]
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
# distance (graph) from the cut seam for pulling apart
seam=np.zeros(nv,bool); seam[capIdx]=True
Gn=coo_matrix((np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1),(E[:,0],E[:,1])),shape=(nv,nv)).tocsr(); Gn=Gn+Gn.T
dseam=dijkstra(Gn,indices=np.where(seam)[0],min_only=True,limit=0.08)
dseam[~np.isfinite(dseam)]=1
iscap=np.zeros(nv,bool); iscap[capIdx]=True
iscapint=iscap.copy()
for p in me.polygons:
    if p.index not in capfaceidx:
        for i in p.vertices: iscapint[i]=False
zt=ss((ZT-R[:,2])/0.07)
# side for all leg verts (geodesic label) where the face-based side is missing
lab0=np.zeros(nv); lab0[:nv0]=np.where(fv>0,1,-1)*(R0[:,2]<ZT)
sideV=np.where(sideV==0,lab0,sideV); sideV[sharedM]=0
g=(GAP/2)*zt*np.where(iscap,1.0,ss(1-dseam/0.05))*(R[:,2]<ZT+0.005)
# proximity pull: inner-thigh surfaces near the other leg, from the knees up to the apex
RAD=float(os.environ.get('RAD','0.05')); ZLO=float(os.environ.get('ZLO','0.47'))
for s_ in (1,-1):
    me_=np.where(sideV==s_)[0]; ot=np.where(sideV==-s_)[0]
    kt=cKDTree(R[ot]); dd,_=kt.query(R[me_])
    g2=(GAP/2)*ss(1-dd/RAD)*zt[me_]*ss((R[me_,2]-ZLO)/0.05)
    g[me_]=np.maximum(g[me_],g2)
g[sharedM]=0; g[sideV==0]=0
P=R.copy()
if os.environ.get('MODE','clamp')=='clamp':
    # soft clamp: each leg's inner surface may not come closer than h(z) to the plane x=X0 (on its own side)
    K=float(os.environ.get('SOFT','0.006')); ZLO=float(os.environ.get('ZLO','0.47'))
    tap=ss((ZT-R[:,2])/0.06)*ss((R[:,2]-ZLO)/0.04)
    HTOP=float(os.environ.get('HTOP','0.0015')); HMID=float(os.environ.get('HMID','0.005')); HLOW=float(os.environ.get('HLOW','0.002')); ZR=float(os.environ.get('ZR','0.06'))
    ZM=ZT-ZR; zz=R[:,2]
    h0=np.where(zz>ZM, HTOP+(HMID-HTOP)*ss((ZT-zz)/ZR), HLOW+(HMID-HLOW)*ss((zz-ZLO)/max(ZM-ZLO,1e-3)))
    cv=CURV*(R[:,1]-YC)**2*ss((ZT-zz)/0.04)
    tap=ss((ZT-zz)/0.015)*ss((zz-(ZLO-0.04))/0.04)
    h=(h0+cv)*tap; k=np.maximum(K*tap,1e-5)
    u=sideV*(R[:,0]-X0)
    up=h+k*np.logaddexp(0,(u-h)/k)
    act_=(sideV!=0)&(R[:,2]<ZT)&(np.abs(R[:,0]-X0)<0.08)
    wb=ss(tap/0.3); act_&=tap>1e-3
    up=u+wb*(up-u)
    g=np.where(act_,up-u,0)
    P[:,0]=np.where(act_,X0+sideV*up,R[:,0])
elif os.environ.get('MODE')=='push':
    # iterative proximity push: each side keeps >= 2h(z) from the other side's surface; light Taubin each round keeps it round
    HTOP=float(os.environ.get('HTOP','0.0015')); HMID=float(os.environ.get('HMID','0.005')); HLOW=float(os.environ.get('HLOW','0.002')); ZR=float(os.environ.get('ZR','0.06'))
    ZLO=float(os.environ.get('ZLO','0.50')); ZM=ZT-ZR; zz=R[:,2]
    _tp=np.clip((ZT-zz)/ZR,0,1); _pr=np.sqrt(np.clip(1-(1-_tp)**2,0,1)) if os.environ.get('HPROF')=='round' else ss((ZT-zz)/ZR)
    h=np.where(zz>ZM, HTOP+(HMID-HTOP)*_pr, HLOW+(HMID-HLOW)*ss((zz-ZLO)/max(ZM-ZLO,1e-3)))*ss((zz-(ZLO-0.05))/0.05)
    BUL0=float(os.environ.get('CAPBUL','0.006'))
    bd0=np.full(nv,99); bd0[iscap&~iscapint]=0
    for k_ in range(15):
        for i in np.where(iscapint&(bd0==99))[0]:
            if (bd0[NB[i]]==k_).any(): bd0[i]=k_+1
    P[:,0]-=np.where(iscapint,sideV*BUL0*ss(bd0/5.0)*ss((ZT-zz)/0.03),0)
    reg=(sideV!=0)&(zz<ZT+0.002)&(zz>ZLO-0.06)&(np.abs(R[:,0]-X0)<0.12)
    regi=np.where(reg)[0]; moved=np.zeros(nv,bool)
    Nn=np.array([v.normal[:] for v in me.vertices])
    facing=(-sideV*Nn[:,0])>float(os.environ.get('FACE','0.35'))
    facing|=iscap
    HP=float(os.environ.get('HPLANE','0.0')); CMAX=float(os.environ.get('CMAX','0.015'))
    hpl=np.where(zz>ZM, HTOP+(HP-HTOP)*_pr, HLOW+(HP-HLOW)*ss((zz-ZLO)/max(ZM-ZLO,1e-3)))*ss((zz-(ZLO-0.05))/0.05)
    hpl=hpl+np.where(facing,np.minimum(CURV*(R[:,1]-YC)**2,CMAX)*ss((ZT-zz)/0.04),0)*(HP>0)
    plane_i=regi if HP>0 else regi[:0]
    for it in range(int(os.environ.get('PUSHIT','40'))):
        tot=0
        for s_ in (1,-1):
            mi=regi[sideV[regi]==s_]; oi=regi[sideV[regi]==-s_]
            kt=cKDTree(P[oi]); dd,jj=kt.query(P[mi])
            need=2*h[mi]-dd
            m2=need>0
            if not m2.any(): continue
            v=P[mi[m2]]-P[oi[jj[m2]]]; v[:,2]*=0.2
            nrm=np.linalg.norm(v,axis=1,keepdims=True)
            dirv=np.where(nrm>1e-5,v/np.maximum(nrm,1e-9),np.array([1.0,0,0])*s_)
            # make sure the push points away from the plane side
            dirv[:,0]=np.where(dirv[:,0]*s_<0.2,0.2*s_,dirv[:,0]); dirv/=np.linalg.norm(dirv,axis=1,keepdims=True)
            P[mi[m2]]+=dirv*(0.5*need[m2]+0.0002)[:,None]; moved[mi[m2]]=True; tot+=m2.sum()
        if len(plane_i):
            u=sideV[plane_i]*(P[plane_i,0]-X0); nd=hpl[plane_i]-u; m3=nd>0
            P[plane_i[m3],0]+=sideV[plane_i[m3]]*(0.6*nd[m3]+0.0002); moved[plane_i[m3]]=True; tot+=m3.sum()
        # light Taubin on moved + 2 rings (rim stays connected)
        rr=moved.copy()
        for _ in range(2): rr|=np.array([rr[x].any() for x in NB]) if it%5==0 else rr
        jj2=np.where(rr&~sharedM&reg)[0]
        for lam in (0.4,-0.42):
            avg=np.array([P[NB[i]].mean(0) for i in jj2]); P[jj2]+=lam*(avg-P[jj2])
        if it%10==0: print('PUSH it',it,'violations',int(tot))
    g=np.linalg.norm(P-R,axis=1)
else:
    P[:,0]+=sideV*g
# cap bulge (rings from cap boundary)
bd=np.full(nv,99); bd[iscap&~iscapint]=0
for k_ in range(12):
    for i in np.where(iscapint&(bd==99))[0]:
        if (bd[NB[i]]==k_).any(): bd[i]=k_+1
P[:,0]-=np.where(iscapint,sideV*BUL*ss(bd/4.0)*zt,0)
ring=iscap.copy()
for _ in range(2): ring|=np.array([ring[x].any() for x in NB])
ii=np.where(ring&~sharedM)[0]
for it in range(8):
    for lam in (0.5,-0.53):
        avg=np.array([P[NB[i]].mean(0) for i in ii]); P[ii]+=lam*(avg-P[ii])
if os.environ.get('MODE','clamp')=='clamp':
    ring2=np.zeros(nv,bool); ring2[np.where(g>0.0005)[0]]=True
    for _ in range(1): ring2|=np.array([ring2[x].any() for x in NB])
    jj=np.where(ring2&~sharedM)[0]
    for it in range(int(os.environ.get('RELAX','10'))):
        for lam in (0.5,-0.53):
            avg=np.array([P[NB[i]].mean(0) for i in jj]); P[jj]+=lam*(avg-P[jj])
        u=sideV[jj]*(P[jj,0]-X0); hh=h[jj]; kk=k[jj]; cl=hh+kk*np.logaddexp(0,(u-hh)/kk); wj=ss(tap[jj]/0.3)*(tap[jj]>1e-3)
        P[jj,0]=X0+sideV[jj]*np.where(sideV[jj]!=0,u+wj*np.maximum(cl-u,0),u)
RIMIT=int(os.environ.get('RIMIT','0'))
if RIMIT:
    rim=iscap&~iscapint
    rr=rim.copy()
    for _ in range(int(os.environ.get('RIMR','3'))): rr|=np.array([rr[x].any() for x in NB])
    rr|=iscapint
    jj3=np.where(rr&(~sharedM if not os.environ.get("ROOFSM") else True))[0]
    for it in range(RIMIT):
        for lam in (0.5,-0.53):
            avg=np.array([P[NB[i]].mean(0) for i in jj3]); P[jj3]+=lam*(avg-P[jj3])
    print('RIM taubin verts',len(jj3))
FS=int(os.environ.get('FINALSM','0'))
if FS:
    zz_=P[:,2]; band=(np.abs(P[:,0]-X0)<float(os.environ.get('FSW','0.06')))&(zz_>0.49)&(zz_<ZT-0.005)&(sideV!=0)&~sharedM
    def ss2(t): t=np.clip(t,0,1); return t*t*(3-2*t)
    wfs=ss2((ZT-0.005-zz_)/0.02)*ss2((zz_-0.49)/0.03)*ss2(1-np.abs(P[:,0]-X0)/float(os.environ.get('FSW','0.06')))
    jj4=np.where(band)[0]
    for it in range(FS):
        for lam in ((0.5,) if os.environ.get('FSLAP') else (0.5,-0.53)):
            avg=np.array([P[NB[i]].mean(0) for i in jj4]); P[jj4]+=lam*wfs[jj4,None]*(avg-P[jj4])
    print('FINALSM verts',len(jj4))
me.vertices.foreach_set('co',P.ravel()); me.update()
# UVs: cap loops from nearest same-side non-cap loop
uv=me.uv_layers.active.data; src=[]; dst=[]
for p in me.polygons:
    for li,vi in zip(p.loop_indices,p.vertices):
        (dst if p.index in capfaceidx else src).append((li,vi))
sv=np.array([s[1] for s in src]); sl=np.array([s[0] for s in src]); UV=np.array([uv[l].uv[:] for l in sl])
for s in (1,-1):
    m_=sideV[sv]==s; kt=cKDTree(P[sv[m_]])
    for li,vi in dst:
        if sideV[vi]==s or (sideV[vi]==0 and s==1):
            uv[li].uv=UV[m_][kt.query(P[vi])[1]]
# weights
VG={g_.index:g_.name for g_ in o.vertex_groups}; GI={nm:i for i,nm in VG.items()}
W=np.zeros((nv,len(VG)))
for v in me.vertices:
    for gg in v.groups: W[v.index,gg.group]=gg.weight
tgt=np.where(iscapint|(np.arange(nv)>=nv0))[0]
for s in (1,-1):
    m_=(sideV==s)&~iscapint&(np.arange(nv)<nv0); idm=np.where(m_)[0]; kt=cKDTree(P[idm])
    t=tgt[sideV[tgt]==s]
    if len(t): W[t]=W[idm[kt.query(P[t])[1]]]
t0=tgt[sideV[tgt]==0]
if len(t0):
    idm=np.where(~iscapint&(np.arange(nv)<nv0))[0]; kt=cKDTree(P[idm]); dd,jj_=kt.query(P[t0],k=8)
    wq=1/(dd+1e-4); W[t0]=(W[idm[jj_]]*wq[...,None]).sum(1)/wq.sum(1)[:,None]
print('ROOF weights set',len(t0))
# harmonic weights over the cap interior + roof (boundary = original verts on the cap rim)
unk=np.where(iscapint|((np.arange(nv)>=nv0)))[0]
from scipy.sparse import csr_matrix
for it in range(400):
    W[unk]=np.array([W[NB[i]].mean(0) for i in unk])
print('HARMONIC weights',len(unk))
own=OWN*np.where(iscap,1.0,ss(1-dseam/0.06))*ss((ZT+0.005-R[:,2])/0.04); own[sharedM]=0; own[sideV==0]=0
def sw(nm): return nm.replace('Left','#').replace('Right','Left').replace('#','Right')
for i in np.where(own>1e-3)[0]:
    bad='Right' if sideV[i]>0 else 'Left'
    for gi,nm in VG.items():
        if nm.startswith(bad) and 'Leg' in nm or (nm.startswith(bad) and 'Foot' in nm):
            if W[i,gi]>0 and sw(nm) in GI:
                mv=W[i,gi]*own[i]; W[i,gi]-=mv; W[i,GI[sw(nm)]]+=mv
PEL=float(os.environ.get('PEL','0.6')); PZ=float(os.environ.get('PZ','0.05'))
hips=GI.get('mixamorig:Hips')
pw=PEL*ss((R[:,2]-(ZT-PZ))/PZ)*np.where(iscap,1.0,ss(1-dseam/0.04))*(R[:,2]<ZT+0.01)
pidx=np.where(pw>1e-3)[0]
for i in pidx:
    tot=W[i].sum(); W[i]*= (1-pw[i]); W[i,hips]+=pw[i]*tot
print('PELVIS blend verts',len(pidx))
W[W<0.005]=0; W/=np.maximum(W.sum(1,keepdims=True),1e-9)
chg=np.unique(np.concatenate([np.where(own>1e-3)[0],tgt,pidx]))
for i in chg:
    v=me.vertices[int(i)]
    for gg in list(v.groups): o.vertex_groups[gg.group].remove([int(i)])
    for gi in np.nonzero(W[i])[0]: o.vertex_groups[int(gi)].add([int(i)],float(W[i,gi]),'REPLACE')
if KD:
    o.shape_key_add(name='Basis',from_mix=False)
    for name,(dl,mn,mx) in KD.items():
        kb=o.shape_key_add(name=name,from_mix=False); C=P.copy(); C[:nv0]+=dl; kb.data.foreach_set('co',C.ravel()); kb.slider_min=mn; kb.slider_max=mx
        if name in drv:
            typ,expr,vars_=drv[name]; fc=kb.driver_add('value'); dr=fc.driver; dr.type=typ
            if typ=='SCRIPTED': dr.expression=expr
            for vn,vt,vid,vp in vars_:
                var=dr.variables.new(); var.name=vn; var.type=vt; var.targets[0].id=vid; var.targets[0].data_path=vp
at=me.attributes.get('split18') or me.attributes.new('split18','FLOAT','POINT'); at.data.foreach_set('value',(g*2/GAP).astype(np.float32))
print('GAP max mm',round(float(g.max()*2000),1),'own verts',int((own>1e-3).sum()),'shared',int(sharedM.sum()),'cap verts',len(capIdx),'side0',int((sideV==0).sum()))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
