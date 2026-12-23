# Local mesh audit around GLB-space points (Y-up): boundary/non-manifold edges, near-duplicate verts, rest-pose flipped faces,
# custom split-normal deviation, sharp edges. Env PTS="x,y,z;..." (GLB coords), R (mm)
import bpy, bmesh, numpy as np, os
from mathutils import Vector
from mathutils.kdtree import KDTree
b=bpy.data.objects['char_maya']; me=b.data; MW=b.matrix_world
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
def frame(co): d=np.array(co)-cr; return round(d@f*1000),round(d@u*1000),round((co[2]-cr[2]+0.529)*1000)
R=float(os.environ.get('R','25'))/1000
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
kd=KDTree(len(bm.verts))
for v in bm.verts: kd.insert(MW@v.co,v.index)
kd.balance()
n=len(me.loops); cn=np.zeros(n*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
for s in os.environ['PTS'].split(';'):
    x,y,z=map(float,s.split(',')); p=Vector((x,-z,y))
    co,vi,d=kd.find(p)
    near=[i for (_,i,_) in kd.find_range(co,R)]; S=set(near)
    vs=[bm.verts[i] for i in near]
    edges={e for v in vs for e in v.link_edges if all(w.index in S for w in e.verts)}
    faces={fc for v in vs for fc in v.link_faces if all(w.index in S for w in fc.verts)}
    bnd=[e for e in edges if e.is_boundary]; nm=[e for e in edges if not e.is_manifold]
    dup=0
    for v in vs:
        for (c2,j,dd) in kd.find_range(MW@v.co,0.0005):
            if j!=v.index and not any(e.other_vert(v).index==j for e in v.link_edges): dup+=1
    flip=0; maxang=0
    for e in edges:
        if len(e.link_faces)==2:
            a=e.link_faces[0].normal.angle(e.link_faces[1].normal); maxang=max(maxang,a)
            if a>2.0: flip+=1
    sharp=sum(1 for e in edges if not e.smooth)
    dev=[]
    for fc in faces:
        for l in fc.loops:
            dev.append(np.degrees(Vector(cn[l.index]).angle(l.vert.normal,0)))
    dev=np.array(dev) if dev else np.zeros(1)
    split=0
    for v in vs:
        ns=[Vector(cn[l.index]) for l in v.link_loops]
        if ns and max(a.angle(ns[0],0) for a in ns)>np.radians(5): split+=1
    print('AUDIT pt',s,'-> v',vi,'d %.1fmm'%(d*1000),'frame',frame(co),'| verts',len(vs),'faces',len(faces),'bnd',len(bnd),'nonman',len(nm),'dupNear',dup,
          'restFoldEdges>115deg',flip,'maxDih %.0f'%np.degrees(maxang),'sharpEdges',sharp,'customNdev p95 %.0f max %.0f'%(np.percentile(dev,95),dev.max()),'splitVerts',split)
