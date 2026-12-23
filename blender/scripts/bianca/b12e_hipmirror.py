# B12e: restore flattened lateral hip (source hand contact) by pushing each side out to the mirrored opposite side where it is deficient
import bpy,bmesh,sys,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; Z0,Z1=0.58,0.98
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
def anyarm(v): return sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','RightArm','LeftArm')))
isarm=[anyarm(v)>0.01 for v in me.vertices]
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
# mirrored BVH of non-arm faces
vs=[Vector((-v.co.x,v.co.y,v.co.z)) for v in bm.verts]
polys=[[v.index for v in f.verts][::-1] for f in bm.faces if not any(isarm[v.index] for v in f.verts)]
mb=BVHTree.FromPolygons(vs,polys)
# slice centroids
import collections
cen={}
for v in bm.verts:
    if Z0-0.02<v.co.z<Z1+0.02 and not isarm[v.index]:
        k=round(v.co.z*100); cen.setdefault(k,[]).append(v.co.y)
cy={k:sum(a)/len(a) for k,a in cen.items()}
tgt={}
for v in bm.verts:
    if isarm[v.index] or not (Z0<v.co.z<Z1) or abs(v.co.x)<0.06: continue
    c=Vector((0,cy[round(v.co.z*100)],v.co.z)); d=v.co-c; d.z=0; r=d.length; d.normalize()
    hit=mb.ray_cast(c+d*0.02,d,0.5)
    if hit[0] is None: continue
    # take the outermost hit along the ray (in case of folds)
    p=hit[0]; q=p
    for _ in range(4):
        h2=mb.ray_cast(q+d*0.0005,d,0.3)
        if h2[0] is None: break
        q=h2[0]
    rr=(p-c).length
    gap=rr-r
    if 0.0015<gap<0.035:
        zf=min(1,(v.co.z-Z0)/0.06,(Z1-v.co.z)/0.06); zf=zf*zf*(3-2*zf)
        tgt[v.index]=(c+d*rr, zf)
for i,(p,w) in tgt.items():
    v=bm.verts[i]; v.co=v.co.lerp(Vector((p.x,p.y,v.co.z)),w)
reg=set(tgt); ring=set(reg)
for _ in range(2): ring|=set(e.other_vert(bm.verts[i]).index for i in list(ring) for e in bm.verts[i].link_edges)
ring={i for i in ring if not isarm[i]}
nb={i:[e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges] for i in ring}
for it in range(16):
    lam=0.5 if it%2==0 else -0.53; new={}
    for i in ring:
        v=bm.verts[i]; c=sum((bm.verts[j].co for j in nb[i]),Vector())/len(nb[i]); new[i]=v.co+(c-v.co)*lam
    for i,c in new.items(): bm.verts[i].co=c
side=collections.Counter('R' if bm.verts[i].co.x<0 else 'L' for i in reg)
gaps=sorted(((tgt[i][0]-Vector((0,0,0))).length for i in reg))
bm.to_mesh(me); bm.free()
print('HIPMIR',json.dumps(dict(pushed=len(reg),sides=dict(side))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
