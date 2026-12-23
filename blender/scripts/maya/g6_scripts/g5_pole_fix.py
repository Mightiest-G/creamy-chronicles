# Replace the valence-59/65 hip pole fans (long sliver triangles -> dark slashes in-game) with an even fill that is
# snapped to the original surface. Weights/UVs/corner normals for new geometry are barycentric from the original faces.
import bpy, bmesh, numpy as np, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform, intersect_point_tri
b=bpy.data.objects['char_maya']; me=b.data; OUT=os.environ['OUT']; MINVAL=int(os.environ.get('MINVAL','40')); SUBS=int(os.environ.get('SUBS','2')); RIT=int(os.environ.get('RIT','6'))
n=len(me.loops); cn=np.zeros(n*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
keyN={}
for p in me.polygons:
    c=tuple(round(x,6) for x in p.center)
    for li in range(p.loop_start,p.loop_start+p.loop_total): keyN[(tuple(round(x,6) for x in me.vertices[me.loops[li].vertex_index].co),c)]=cn[li]
orig=bmesh.new(); orig.from_mesh(me); orig.faces.ensure_lookup_table(); orig.verts.ensure_lookup_table()
odl=orig.verts.layers.deform.active; ouv=orig.loops.layers.uv.active
# BVH only over the original pole-fan faces (the right thumb touches the hip at rest; a global BVH snapped onto it)
fan=[f for v in orig.verts if len(v.link_edges)>=MINVAL for f in v.link_faces]
fanidx=[f.index for f in fan]
bvh=BVHTree.FromPolygons([tuple(x.co) for x in orig.verts],[[x.index for x in f.verts] for f in fan])
print('fan faces',len(fan))
_fn=bvh.find_nearest
def _fn2(c):
    loc,nrm,fi,d=_fn(c); return loc,nrm,fanidx[fi],d
class _B: pass
bvh2=_B(); bvh2.find_nearest=_fn2; bvh=bvh2
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
dl=bm.verts.layers.deform.active; uvl=bm.loops.layers.uv.active
poles=[v.co.copy() for v in bm.verts if len(v.link_edges)>=MINVAL]
print('poles',len(poles))
newfaces=set()
for pco in poles:
    pv=min(bm.verts,key=lambda v:(v.co-pco).length)
    old=set(bm.faces)
    ring=[e.other_vert(pv) for e in pv.link_edges]
    bmesh.ops.delete(bm,geom=[pv],context='VERTS')
    bnd=[e for e in bm.edges if e.is_boundary and e.verts[0] in ring and e.verts[1] in ring]
    bmesh.ops.holes_fill(bm,edges=bnd,sides=200)
    nf=[f for f in bm.faces if f not in old]
    r=bmesh.ops.triangulate(bm,faces=nf,quad_method='BEAUTY',ngon_method='BEAUTY'); nf=r['faces']
    bmesh.ops.beautify_fill(bm,faces=nf,edges=list({e for f in nf for e in f.edges if all(g in nf for g in e.link_faces)}))
    nf=[f for f in bm.faces if f not in old]
    for s in range(SUBS):
        inner=list({e for f in nf for e in f.edges if len(e.link_faces)==2 and all(g in nf for g in e.link_faces)})
        bmesh.ops.subdivide_edges(bm,edges=inner,cuts=1,use_grid_fill=False)
        nf=[f for f in bm.faces if f not in old]
        r=bmesh.ops.triangulate(bm,faces=[f for f in nf if len(f.verts)>3],quad_method='BEAUTY',ngon_method='BEAUTY')
        nf=[f for f in bm.faces if f not in old]
    ringset=set(ring)
    newv={v for f in nf for v in f.verts if v not in ringset}
    # relax tangentially + snap to original surface
    for it in range(RIT):
        nc={}
        for v in newv:
            nb=[e.other_vert(v) for e in v.link_edges]; nc[v]=v.co.lerp(sum((x.co for x in nb),Vector())/len(nb),0.5)
        for v,c in nc.items():
            loc,nrm,fi,d=bvh.find_nearest(c); v.co=loc
    newfaces|=set(nf)
    print('pole',tuple(round(x,3) for x in pco),'ring',len(ring),'new faces',len(nf),'new verts',len(newv))
    # weights for new verts
    for v in newv:
        loc,nrm,fi,d=bvh.find_nearest(v.co); of=orig.faces[fi]; tri=[x.co for x in of.verts[:3]]
        # barycentric over the face's verts (triangles)
        A,B,C=tri; v0=B-A; v1=C-A; v2=loc-A; d00=v0.dot(v0); d01=v0.dot(v1); d11=v1.dot(v1); d20=v2.dot(v0); d21=v2.dot(v1); den=d00*d11-d01*d01 or 1e-12
        bb=(d11*d20-d01*d21)/den; cc=(d00*d21-d01*d20)/den; aa=1-bb-cc; bc=[max(0,aa),max(0,bb),max(0,cc)]; s=sum(bc) or 1; bc=[x/s for x in bc]
        mix={}
        for w,ov in zip(bc,of.verts[:3]):
            for g,x in ov[odl].items(): mix[g]=mix.get(g,0)+w*x
        for g in list(v[dl].keys()): del v[dl][g]
        for g,x in mix.items():
            if x>1e-4: v[dl][g]=x
# UVs for all loops of new faces + store normals by barycentric of original faces
newN={}
for f in newfaces:
    f.smooth=True
    for l in f.loops:
        loc,nrm,fi,d=bvh.find_nearest(l.vert.co); of=orig.faces[fi]
        A,B,C=[x.co for x in of.verts[:3]]; v0=B-A; v1=C-A; v2=loc-A; d00=v0.dot(v0); d01=v0.dot(v1); d11=v1.dot(v1); d20=v2.dot(v0); d21=v2.dot(v1); den=d00*d11-d01*d01 or 1e-12
        bb=(d11*d20-d01*d21)/den; cc=(d00*d21-d01*d20)/den; aa=1-bb-cc
        ol=of.loops[:3]; l[uvl].uv=ol[0][ouv].uv*aa+ol[1][ouv].uv*bb+ol[2][ouv].uv*cc
        nn=Vector(cn[ol[0].index])*aa+Vector(cn[ol[1].index])*bb+Vector(cn[ol[2].index])*cc; nn.normalize()
        newN[(tuple(round(x,6) for x in l.vert.co),tuple(round(x,6) for x in f.calc_center_median()))]=tuple(nn)
bmesh.ops.recalc_face_normals(bm,faces=list(newfaces))
print('GLOBAL bnd',sum(1 for e in bm.edges if e.is_boundary),'nonman',sum(1 for e in bm.edges if not e.is_manifold),'V',len(bm.verts),'F',len(bm.faces))
bm.to_mesh(me); me.update()
cl=[]; miss=0
for p in me.polygons:
    c=tuple(round(x,6) for x in p.center)
    for li in range(p.loop_start,p.loop_start+p.loop_total):
        k=(tuple(round(x,6) for x in me.vertices[me.loops[li].vertex_index].co),c)
        if k in newN: cl.append(newN[k])
        elif k in keyN: cl.append(tuple(keyN[k]))
        else: miss+=1; cl.append(tuple(me.vertices[me.loops[li].vertex_index].normal))
me.normals_split_custom_set(cl); print('normals missing keys',miss)
bpy.ops.wm.save_as_mainfile(filepath=OUT); print('SAVED')
