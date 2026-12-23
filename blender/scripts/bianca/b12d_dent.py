# B12d: Taubin-smooth the hand imprints on the hips (body verts near the rest hand/forearm that carry no arm weights)
import bpy,bmesh,sys,json
from mathutils import Vector
from mathutils.kdtree import KDTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_bianca_nude']; me=body.data; VG={g.index:g.name for g in body.vertex_groups}
def armw(v): return sum(g.weight for g in v.groups if 'Hand' in VG[g.group])
def anyarm(v): return sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','RightArm','LeftArm')))
import numpy as np
P=np.load('/workspace/project2/bianca_repair/work/cache/b_srcP.npy'); L=np.load('/workspace/project2/bianca_repair/work/cache/b_srcL.npy')
HP=P[L>0][::3]
kd=KDTree(len(HP)); [kd.insert(Vector(c),i) for i,c in enumerate(HP)]; kd.balance()
reg={}
for v in me.vertices:
    if anyarm(v)>0.01 or v.co.z<0.5 or v.co.z>1.0: continue
    d=kd.find(v.co)[2]
    if d<0.04: reg[v.index]=min(1.0,(0.04-d)/0.02)
print('src hand pts',len(HP))
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
orig={i:bm.verts[i].co.copy() for i in reg}
nonarm=np.array([tuple(v.co) for v in me.vertices if anyarm(v)<0.01])
def hull(pts):
    pts=sorted(set(map(tuple,pts)))
    if len(pts)<3: return pts
    cr=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];up=[]
    for p in pts:
        while len(lo)>=2 and cr(lo[-2],lo[-1],p)<=0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up)>=2 and cr(up[-2],up[-1],p)<=0: up.pop()
        up.append(p)
    return lo[:-1]+up[:-1]
def ray_poly(c,dvec,poly):
    best=None
    for k in range(len(poly)):
        p=np.array(poly[k]); q=np.array(poly[(k+1)%len(poly)]); e=q-p
        M=np.array([[dvec[0],-e[0]],[dvec[1],-e[1]]])
        if abs(np.linalg.det(M))<1e-12: continue
        t,u=np.linalg.solve(M,p-c)
        if t>0 and -1e-9<=u<=1+1e-9: best=t if best is None else max(best,t)
    return best
pushed=0; maxp=0
for i,w in reg.items():
    v=bm.verts[i]; z=v.co.z
    sl=nonarm[np.abs(nonarm[:,2]-z)<0.004][:,:2]
    # only the same body side half (pelvis blob) - keep all, centroid of slice
    if len(sl)<10: continue
    c=sl.mean(0); H2=hull(sl); p=np.array([v.co.x,v.co.y]); dv=p-c; r=np.linalg.norm(dv)
    if r<1e-6: continue
    t=ray_poly(c,dv/r,H2)
    if t and t>r:
        nr=r+(t-r)*w*0.95; np2=c+dv/r*nr; v.co.x,v.co.y=np2; pushed+=1; maxp=max(maxp,t-r)
print('hull pushed',pushed,'max gap mm',round(maxp*1000,1))
nb={i:[e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges] for i in reg}
for it in range(int(A[2]) if len(A)>2 else 20):
    lam=0.5 if it%2==0 else -0.53
    new={}
    for i,w in reg.items():
        v=bm.verts[i]; c=sum((bm.verts[j].co for j in nb[i]),Vector())/len(nb[i])
        new[i]=v.co+(c-v.co)*lam*w
    for i,c in new.items(): bm.verts[i].co=c
mv=max((bm.verts[i].co-orig[i]).length for i in reg)
bm.to_mesh(me); bm.free()
print('DENT',json.dumps(dict(region=len(reg),max_move_mm=round(mv*1000,2))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
