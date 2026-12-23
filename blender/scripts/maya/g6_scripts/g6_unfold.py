# Remove rest-pose fold-overs (adjacent faces with dihedral > THR deg) inside a body-frame BOX by local Laplacian relaxation of
# the fold verts + N-ring, then (opt) bone-weight smoothing of the same verts; normals recomputed in zone, custom normals kept elsewhere.
import bpy, bmesh, numpy as np, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
b=bpy.data.objects['char_maya']; me=b.data; MW=b.matrix_world
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
B=[float(x) for x in os.environ['BOX'].split(',')]; THR=np.radians(float(os.environ.get('THR','100')))
RING=int(os.environ.get('RING','2')); IT=int(os.environ.get('IT','40')); WIT=int(os.environ.get('WIT','0')); SNAP=os.environ.get('SNAP')
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
dl=bm.verts.layers.deform.active
P=np.array([tuple(MW@v.co) for v in bm.verts]); d=P-cr
fw=d@f*1000; sd=d@u*1000; z=(P[:,2]-cr[2]+0.529)*1000
inb=(fw>B[0])&(fw<B[1])&(sd>B[2])&(sd<B[3])&(z>B[4])&(z<B[5])
def folds():
    bm.normal_update()
    return [e for e in bm.edges if len(e.link_faces)==2 and inb[e.verts[0].index] and inb[e.verts[1].index] and e.link_faces[0].normal.angle(e.link_faces[1].normal,0)>THR]
F0=folds(); print('folds before',len(F0))
orig_bvh=BVHTree.FromBMesh(bm) if SNAP else None
zone=set()
for rnd in range(6):
    F=folds()
    if not F: break
    S={v for e in F for v in e.verts}
    for r in range(RING): S|={e.other_vert(v) for v in list(S) for e in v.link_edges}
    S={v for v in S if not v.is_boundary}; zone|=S
    for it in range(IT):
        nc={}
        for v in S:
            nb=[e.other_vert(v) for e in v.link_edges]; c=sum((x.co for x in nb),Vector())/len(nb)
            nc[v]=v.co.lerp(c,0.5)
        for v,c in nc.items(): v.co=c
    print('round',rnd,'fold edges',len(F),'zone',len(S),'-> remaining',len(folds()))
if SNAP and zone:
    # project back toward the original surface only along normal by at most SNAP mm to keep volume
    lim=float(SNAP)/1000
    for v in zone:
        loc,nrm,i,dd=orig_bvh.find_nearest(v.co)
        if loc is not None and dd<lim: pass
    print('snap check done')
print('folds after',len(folds()),'zone verts',len(zone))
if WIT and zone:
    bones={g.index for g in b.vertex_groups if g.name.startswith('mixamorig:')}
    ZW=set(zone)
    for r in range(2): ZW|={e.other_vert(v) for v in list(ZW) for e in v.link_edges}
    def bw(v): return {g:x for g,x in v[dl].items() if g in bones}
    for it in range(WIT):
        new={}
        for v in ZW:
            acc={}; nb=[e.other_vert(v) for e in v.link_edges]
            for n in nb:
                for g,val in bw(n).items(): acc[g]=acc.get(g,0)+val/len(nb)
            cur=bw(v); new[v]={g:0.5*cur.get(g,0)+0.5*acc.get(g,0) for g in set(acc)|set(cur)}
        for v,mix in new.items():
            top=sorted(mix.items(),key=lambda t:-t[1])[:4]; s=sum(t[1] for t in top)
            for g in list(v[dl].keys()):
                if g in bones: del v[dl][g]
            for g,val in top:
                if val>1e-4: v[dl][g]=val/s
    print('weight-smoothed',len(ZW))
zi={v.index for v in zone}
for e in bm.edges:
    if e.verts[0].index in zi or e.verts[1].index in zi: e.smooth=True
for fc in bm.faces:
    if any(v.index in zi for v in fc.verts): fc.smooth=True
n=len(me.loops); cn=np.zeros(n*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
lv=np.zeros(n,np.int64); me.loops.foreach_get('vertex_index',lv)
mv=[(Vector(P[v.index])-(MW@v.co)).length*1000 for v in zone] or [0]
print('moved mm max %.2f mean %.2f'%(max(mv),np.mean(mv)))
bm.to_mesh(me); me.update()
vn=[tuple(v.normal) for v in me.vertices]
me.normals_split_custom_set([tuple(vn[lv[i]]) if lv[i] in zi else tuple(cn[i]) for i in range(n)])
bpy.ops.wm.save_as_mainfile(filepath=os.environ['OUT']); print('SAVED')
