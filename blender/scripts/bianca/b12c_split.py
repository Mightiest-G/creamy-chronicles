# B12c: split fused legs/feet (delete faces bridging left/right leg labels below z=0.70, fill + smooth patches); smooth hand dents on hips
import bpy,bmesh,sys,json,collections
from mathutils import Vector
from mathutils.geometry import intersect_point_line as ipl
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; ZC=float(A[2]) if len(A)>2 else 0.70
W='/workspace/project2/bianca_repair/work/'; BN=json.load(open(W+'bones.json'))
H=lambda n:Vector(BN[n][0]); T=lambda n:Vector(BN[n][1])
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_bianca_nude']; me=body.data
def segs(s): return [(H(s+'UpLeg'),H(s+'Leg')),(H(s+'Leg'),H(s+'Foot')),(H(s+'Foot'),H(s+'ToeBase')),(H(s+'ToeBase'),T(s+'ToeBase'))]
SL,SR=segs('Left'),segs('Right')
def sd(p,S): return min((p-(a+(b-a)*min(1,max(0,ipl(p,a,b)[1])))).length for a,b in S)
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
dl=bm.verts.layers.deform.verify()
lab={}
for v in bm.verts:
    if v.co.z<ZC: lab[v.index]='L' if sd(v.co,SL)<sd(v.co,SR) else 'R'
mixed=[f for f in bm.faces if len(set(lab.get(v.index,'X') for v in f.verts))>1 and all(v.index in lab for v in f.verts)]
print('mixed faces',len(mixed),'z range',min((f.calc_center_median().z for f in mixed),default=0),max((f.calc_center_median().z for f in mixed),default=0))
import collections as _c; print('zhist',sorted(_c.Counter(round(f.calc_center_median().z,2) for f in mixed).items()))
bmesh.ops.delete(bm,geom=mixed,context='FACES_ONLY')
# remove loose verts/edges
bmesh.ops.delete(bm,geom=[e for e in bm.edges if not e.link_faces],context='EDGES')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
# split bowtie verts (more than 2 boundary edges)
for v in [v for v in bm.verts if sum(1 for e in v.link_edges if e.is_boundary)>2]:
    bmesh.utils.vert_separate(v,[e for e in v.link_edges])
bm.verts.ensure_lookup_table()
# re-weld only verts that are still manifold-safe is skipped; loose bits removed
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
be=[e for e in bm.edges if e.is_boundary]; print('boundary edges',len(be),'bowtie left',sum(1 for v in bm.verts if sum(1 for e in v.link_edges if e.is_boundary)>2))
res=bmesh.ops.holes_fill(bm,edges=be,sides=0); nf=res['faces']
tri=bmesh.ops.triangulate(bm,faces=nf); nf=list(tri['faces'])
# fan-fill any loop holes_fill skipped
def loops():
    be=set(e for e in bm.edges if e.is_boundary); out=[]
    while be:
        e=be.pop(); lp=[e]; v=e.verts[1]; start=e.verts[0]
        while v!=start:
            nx=[x for x in v.link_edges if x in be]
            if not nx: break
            x=nx[0]; be.discard(x); lp.append(x); v=x.other_vert(v)
        out.append(lp)
    return out
for lp in loops():
    vs=set(v for e in lp for v in e.verts); c=sum((v.co for v in vs),Vector())/len(vs)
    cv=bm.verts.new(c)
    for e in lp:
        f=e.link_faces[0]
        # orientation of e inside f
        a,b=e.verts
        fv=list(f.verts); i=fv.index(a)
        if fv[(i+1)%len(fv)]==b: a,b=b,a
        try: nf.append(bm.faces.new((a,b,cv)))
        except ValueError: pass
    # copy weights from nearest loop vert
    near=min(vs,key=lambda v:(v.co-c).length); cv[dl]=near[dl]
print('fan loops done')
# subdivide patch a bit is overkill; smooth patch + ring
patch=set(v for f in nf for v in f.verts)
ring=set(patch)
for _ in range(3): ring|=set(e.other_vert(v) for v in list(ring) for e in v.link_edges)
for i in range(25): bmesh.ops.smooth_vert(bm,verts=list(ring-patch if i%2 else ring),factor=0.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
nb=sum(1 for e in bm.edges if e.is_boundary); nm=sum(1 for e in bm.edges if not e.is_manifold)
print('patch verts',len(patch),'bound',nb,'nonman',nm)
bm.to_mesh(me); bm.free()
print('SPLIT',json.dumps(dict(mixed=len(mixed),bound=nb,nonman=nm,tris=sum(len(p.vertices)-2 for p in me.polygons))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
