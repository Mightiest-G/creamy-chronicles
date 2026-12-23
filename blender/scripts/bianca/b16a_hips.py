# B16a: rebuild both outer hips. Per 8 mm slice: polar contour around slice centre; fit r(theta) (quadratic) to the
# intact rings on both sides of a lateral window; replace the window with the fitted convex continuation (outward only),
# blend at edges, fair in z, Taubin-smooth the patch. Reports per-side deficits.
import bpy,bmesh,sys,json,math,collections
import numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
Z0,Z1=float(A[2]) if len(A)>2 else 0.60, float(A[3]) if len(A)>3 else 0.97
WIN=float(A[4]) if len(A)>4 else 0.055
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
armw=np.array([sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','LeftArm','RightArm'))) for v in me.vertices])
CO=np.array([v.co[:] for v in me.vertices])
shell0=np.zeros(len(CO),bool)
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
st=[bm.verts[0]]; seen=set()
while st:
    v=st.pop()
    if v.index in seen: continue
    seen.add(v.index); st.extend(e.other_vert(v) for e in v.link_edges)
shell0[list(seen)]=True
ok=shell0&(armw<0.01)
BS=0.008
def hull2(pts):
    pts=sorted(set(map(tuple,pts.tolist())))
    cr=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];up=[]
    for p in pts:
        while len(lo)>=2 and cr(lo[-2],lo[-1],p)<=0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up)>=2 and cr(up[-2],up[-1],p)<=0: up.pop()
        up.append(p)
    return lo[:-1]+up[:-1]
# hand rest directions -> window centres (per side), from hand bone heads
BN=json.load(open('/workspace/project2/bianca_repair/work/bones.json'))
centre_dir={}
newco=CO.copy(); wgt=np.zeros(len(CO)); log=collections.defaultdict(list)
zs=np.arange(Z0,Z1,BS)
for z in zs:
    m=ok&(np.abs(CO[:,2]-z)<0.006)
    idx=np.where(m)[0]
    if len(idx)<30: continue
    c=(CO[idx,:2].min(0)+CO[idx,:2].max(0))/2
    d=CO[idx,:2]-c; th=np.arctan2(d[:,1],d[:,0]); r=np.hypot(d[:,0],d[:,1])
    P2=CO[idx,:2]; half=(P2[:,0].max()-P2[:,0].min())/2
    H=hull2(P2)
    inb=np.abs(CO[idx,2]-z)<BS/2
    for side in ('R','L'):
        sg=-1 if side=='R' else 1
        for k in range(len(H)):
            p=np.array(H[k]); q=np.array(H[(k+1)%len(H)]); ch=q-p; Lc=np.linalg.norm(ch)
            if Lc<0.03: continue
            mid=(p+q)/2
            if sg*(mid[0]-c[0])<0.6*half: continue
            if abs(ch[0])>0.6*Lc: continue          # lateral chords run roughly front-back
            n=np.array([ch[1],-ch[0]])/Lc
            if n.dot(mid-c)<0: n=-n
            t=((P2-p)@ch)/(Lc*Lc); dist=(P2-p)@n   # dist<0 inside
            under=(t>0)&(t<1)&(dist<-0.002)&(sg*(P2[:,0]-c[0])>0.45*half)
            if under.sum()==0: continue
            sag=min(0.10*Lc,0.012)
            for kk in np.where(under&inb)[0]:
                tt=t[kk]; off=4*tt*(1-tt)*sag
                tgt=p+ch*tt+n*off
                i=idx[kk]
                zf=min(1,(z-Z0)/0.05,(Z1-z)/0.05); zf=max(0,zf); zf=zf*zf*(3-2*zf)
                d=(tgt-P2[kk])
                if d@n<=0: continue
                newco[i,:2]=P2[kk]+d*zf; wgt[i]=max(wgt[i],zf)
            log[side].append((round(float(z),3),round(float(-dist[under].min())*1000,1),round(float(Lc),3),int((under&inb).sum())))
# apply, then fair: Taubin restricted to the patch (+1 ring), z-direction too
for i in np.where(wgt>0)[0]: bm.verts[i].co=Vector(newco[i])
reg=set(np.where(wgt>0)[0].tolist())
ring=set(reg)
for _ in range(2): ring|={e.other_vert(bm.verts[i]).index for i in list(ring) for e in bm.verts[i].link_edges if ok[e.other_vert(bm.verts[i]).index]}
nbh={i:[e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges] for i in ring}
for it in range(30):
    lam=0.55 if it%2==0 else -0.58; new={}
    for i in ring:
        v=bm.verts[i]; cc=sum((bm.verts[j].co for j in nbh[i]),Vector())/len(nbh[i]); new[i]=v.co+(cc-v.co)*lam
    for i,cc in new.items(): bm.verts[i].co=cc
mv=max(((bm.verts[i].co-Vector(CO[i])).length for i in ring),default=0)
bm.to_mesh(me); bm.free()
json.dump(sorted(ring),open('/workspace/project2/bianca_repair/work/b16a_patch_verts.json','w'))
print('HIPS',json.dumps(dict(patch=len(reg),ring=len(ring),max_move_mm=round(mv*1000,1),R=log['R'][::3],L=log['L'][::3])))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
