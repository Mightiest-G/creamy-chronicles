# B17 step 4: right hip seam lines / aim vertical seam / back-of-thigh crease.
# Local Taubin smoothing (non-shrinking) of right hip + thigh body verts (arm/hand/eye excluded). Weight = band around the boundaries of the earlier
# hip-rebuild patches (vertex attrs regtag/hipfix/hipfix2, dilated BRINGS rings) + roughness (|normal Laplacian|/edge) smoothstep R0..R1, feathered at the box edge.
# The same rest delta is added to every shape key. Writes vertex attr hipsmooth17 (weight). Args: src out [iters] [R0] [R1]  env BOX, BAND, BRINGS
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]; IT=int(A[2]) if len(A)>2 else 30; R0=float(A[3]) if len(A)>3 else 0.2; R1=float(A[4]) if len(A)>4 else 0.45
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; nv=len(me.vertices); VG={g.index:g.name for g in o.vertex_groups}
R=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices])
E=np.array([e.vertices[:] for e in me.edges]); nbr=[[] for _ in range(nv)]
for a,b in E: nbr[a].append(b); nbr[b].append(a)
NB=[np.array(n) for n in nbr]
arm=np.array([sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','RightArm','LeftArm')))>0.01 for v in me.vertices])
eye=np.zeros(nv,bool)
for p in me.polygons:
    if p.material_index==1: eye[list(p.vertices)]=True
x0,x1,z0,z1=[float(x) for x in os.environ.get('BOX','-0.35,-0.03,0.5,1.06').split(',')]
reg=(R[:,0]>x0)&(R[:,0]<x1)&(R[:,2]>z0)&(R[:,2]<z1)&~arm&~eye
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def rough(P):
    L=np.array([P[n].mean(0)-P[i] if len(n) else np.zeros(3) for i,n in enumerate(NB)]); el=np.array([np.linalg.norm(P[n]-P[i],axis=1).mean() if len(n) else 1 for i,n in enumerate(NB)])
    return np.abs((L*N).sum(1))/el
r=rough(R); w=ss((r-R0)/(R1-R0))*reg
for _ in range(3): w=np.maximum(w,np.array([w[n].max()*0.7 if len(n) else 0 for n in NB]))*reg
band=np.zeros(nv)
for nm in [x for x in os.environ.get('BAND','regtag,hipfix,hipfix2').split(',') if x]:
    if nm not in me.attributes: continue
    v=np.zeros(nv); me.attributes[nm].data.foreach_get('value',v); m=v>0; x=m[E[:,0]]!=m[E[:,1]]; band[E[x].ravel()]=1.0
band*=reg
for _ in range(int(os.environ.get('BRINGS','3'))): band=np.maximum(band,np.array([band[n].max()*0.8 if len(n) else 0 for n in NB]))*reg
w=np.maximum(w,band)
ring=reg.astype(float)
for _ in range(4): ring=np.minimum(ring,np.array([ring[n].min() if len(n) else 0 for n in NB])+0.25)
w=w*ring
# fold-over fins (dihedral > FOLDDEG between body faces) = the thin seam lines: full-weight Laplacian relax of their verts + 2 rings first
import math
FD=float(os.environ.get('FOLDDEG','60')); polys=[list(p.vertices) for p in me.polygons]
def folds(P):
    FN=[]
    for p in polys:
        a,b,c=P[p[0]],P[p[1]],P[p[2]]; n=np.cross(b-a,c-a); FN.append(n/max(np.linalg.norm(n),1e-12))
    FN=np.array(FN); ef={}
    for fi,p in enumerate(polys):
        for k in range(len(p)):
            e=tuple(sorted((p[k],p[(k+1)%len(p)]))); ef.setdefault(e,[]).append(fi)
    bad=set()
    for e,fs in ef.items():
        if len(fs)==2 and reg[e[0]] and reg[e[1]] and np.degrees(np.arccos(np.clip(FN[fs[0]]@FN[fs[1]],-1,1)))>FD: bad.update(e)
    return np.array(sorted(bad),int)
fv=folds(R); print('FOLD verts before',len(fv))
P=R.copy()
for rnd in range(int(os.environ.get('FOLDROUNDS','4'))):
    fv=folds(P)
    if len(fv)==0: break
    m=np.zeros(nv,bool); m[fv]=True
    for _ in range(2): m=m|np.array([m[n].any() if len(n) else False for n in NB])
    m&=reg; ii=np.where(m)[0]
    for it in range(20):
        avg=np.array([P[NB[i]].mean(0) for i in ii]); P[ii]+=0.6*(avg-P[ii])
fv=folds(P); print('FOLD verts after',len(fv))
R_fold=P.copy()
IDX=np.where(w>1e-3)[0]; print('SMOOTH verts',len(IDX),'band verts',int((band>0.5).sum()),'rough p99 before',round(float(np.percentile(r[reg],99)),3))
P=R_fold.copy()
for it in range(IT):
    for lam in (0.55,-0.58):
        avg=np.array([P[NB[i]].mean(0) for i in IDX]); P[IDX]+=lam*w[IDX,None]*(avg-P[IDX])
# groove fill: shallow valleys left by the old patch boundary (height below the 15-30 mm ring mean along the normal) are lifted along the normal, valleys only
if os.environ.get('FILL','0')=='1':
    from scipy.spatial import cKDTree
    fx0,fx1,fz0,fz1=[float(x) for x in os.environ.get('FILLBOX','-0.35,-0.12,0.6,1.02').split(',')]
    freg=reg&(R[:,0]>fx0)&(R[:,0]<fx1)&(R[:,2]>fz0)&(R[:,2]<fz1); fid=np.where(freg)[0]
    for rnd in range(int(os.environ.get('FILLIT','4'))):
        T=cKDTree(P[fid]); h=np.zeros(nv)
        for i in fid:
            nb=fid[T.query_ball_point(P[i],0.03)]; nb=nb[(N[nb]@N[i])>0.5]; d=np.linalg.norm(P[nb]-P[i],axis=1); ring=nb[d>0.015]
            if len(ring)>5: h[i]=(P[i]-P[ring].mean(0))@N[i]
        lift=np.clip(-h-0.0003,0,0.004)*0.6
        for _ in range(2): lift[fid]=np.array([max(lift[i],0.5*np.mean(lift[NB[i]])) for i in fid])
        P[fid]+=N[fid]*lift[fid,None]
        print('FILL round',rnd,'min h mm',round(float(h[fid].min())*1000,2),'lifted verts',int((lift>1e-5).sum()))
# valley pass: broad shallow grooves along the old patch outline (height below the 15-30 mm ring mean) relaxed with plain Laplacian, valley verts only
if os.environ.get('VALLEY','1')=='1':
    from scipy.spatial import cKDTree
    tri=np.array([p[:3] for p in polys if len(p)==3]+[[p[0],p[2],p[3]] for p in polys if len(p)==4]+[p[:3] for p in polys if len(p)==4])
    def vnorm(P):
        fn=np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]]); vn=np.zeros_like(P)
        for k in range(3): np.add.at(vn,tri[:,k],fn)
        return vn/np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12)
    vx0,vx1,vz0,vz1=[float(x) for x in os.environ.get('VBOX','-0.35,-0.12,0.6,1.02').split(',')]
    vreg=reg&(R[:,0]>vx0)&(R[:,0]<vx1)&(R[:,2]>vz0)&(R[:,2]<vz1)&(w>0.05); fid=np.where(vreg)[0]
    for rnd in range(int(os.environ.get('VROUNDS','3'))):
        Nn=vnorm(P); T=cKDTree(P[fid]); h=np.zeros(nv)
        for i in fid:
            nb=fid[T.query_ball_point(P[i],0.03)]; nb=nb[(Nn[nb]@Nn[i])>0.5]; d=np.linalg.norm(P[nb]-P[i],axis=1); ring=nb[d>0.015]
            if len(ring)>5: h[i]=(P[i]-P[ring].mean(0))@Nn[i]
        vw=ss((-h-0.0005)/0.0015)*vreg
        for _ in range(2): vw=np.maximum(vw,np.array([vw[n].max()*0.6 if len(n) else 0 for n in NB]))*vreg
        ii=np.where(vw>1e-3)[0]
        for it in range(25):
            avg=np.array([P[NB[i]].mean(0) for i in ii]); P[ii]+=0.5*vw[ii,None]*(avg-P[ii])
        print('VALLEY round',rnd,'min h mm',round(float(h[fid].min())*1000,2),'verts',len(ii))
D=P-R; print('max move mm',round(float(np.linalg.norm(D,axis=1).max())*1000,2),'mean moved',round(float(np.linalg.norm(D[IDX],axis=1).mean())*1000,2))
r2=rough(P); print('rough p99 after',round(float(np.percentile(r2[reg],99)),3),'fold verts final',len(folds(P)))
me.vertices.foreach_set('co',P.ravel())
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        C=np.empty(nv*3); kb.data.foreach_get('co',C); C=C.reshape(-1,3)+D; kb.data.foreach_set('co',C.ravel())
at=me.attributes.get('hipsmooth17') or me.attributes.new('hipsmooth17','FLOAT','POINT'); at.data.foreach_set('value',w.astype(np.float32))
me.update(); bpy.ops.wm.save_as_mainfile(filepath=OUT)
