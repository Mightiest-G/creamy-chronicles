import bpy, bmesh, numpy as np
b=bpy.data.objects['char_maya']; me=b.data
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
MW=np.array(b.matrix_world)
bm=bmesh.new(); bm.from_mesh(me)
def bf(v):
    c=MW[:3,:3]@np.array(v.co)+MW[:3,3]; d=c-cr; return d@f*1000,d@u*1000,(c[2]-cr[2]+0.529)*1000
for e in bm.edges:
    if not e.is_manifold:
        a,c=e.verts; print('NM edge',a.index,c.index,'faces',len(e.link_faces),'len %.2f'%(e.calc_length()*1000*abs(MW[0,0])),'at fw %.0f sd %.0f z %.0f'%bf(a), [fc.index for fc in e.link_faces], [[v.index for v in fc.verts] for fc in e.link_faces])
for v in bm.verts:
    if not v.is_manifold: print('NM vert',v.index,'fw %.0f sd %.0f z %.0f'%bf(v),'edges',len(v.link_edges),'faces',len(v.link_faces))
