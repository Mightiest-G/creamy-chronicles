import bpy,numpy as np,bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b21_final.blend')
o=bpy.data.objects['char_bianca_nude']; me=o.data
log=open('/tmp/b22/ndiag.txt','w')
def P(*a):
    s=' '.join(str(x) for x in a); log.write(s+'\n'); log.flush(); print(s,flush=True)
P('has_custom', me.has_custom_normals, 'nverts', len(me.vertices), 'nloops', len(me.loops), 'nfaces', len(me.polygons))
# sharp_face
if 'sharp_face' in me.attributes:
    sf=np.zeros(len(me.polygons), dtype=np.int8)
    try:
        me.attributes['sharp_face'].data.foreach_get('value', sf)
    except Exception as e:
        P('sharp_face get', type(e), e)
        # maybe boolean
        sf=np.array([int(bool(i.value)) for i in me.attributes['sharp_face'].data], dtype=np.int8)
    P('sharp_face count', int(sf.sum()), 'of', len(sf))
else:
    sf=None; P('no sharp_face')
# face use_smooth
nflat=sum(1 for p in me.polygons if not p.use_smooth)
P('flat faces (not use_smooth)', nflat, 'of', len(me.polygons))
# region: rest |x-X0|<0.08, z 0.52-0.72, y<0.05
X0=-0.0195
R=np.array([v.co[:] for v in me.vertices],dtype=np.float32)
reg=(np.abs(R[:,0]-X0)<0.09)&(R[:,2]>0.52)&(R[:,2]<0.72)&(R[:,1]<0.05)
P('region verts', int(reg.sum()))
if sf is not None:
    # faces with 2+ region verts
    freg=np.array([sum(reg[v] for v in p.vertices)>=2 for p in me.polygons])
    P('region faces', int(freg.sum()), 'sharp_face in region', int((sf[freg]>0).sum()) if freg.any() else 0)
    P('flat in region', int((~np.array([p.use_smooth for p in me.polygons]) & freg).sum()))

kb=me.shape_keys.key_blocks['corr_idle_front']
basis=me.shape_keys.key_blocks['Basis']
for k in me.shape_keys.key_blocks: k.value=0
bN=np.array(basis.normals_split_get(),dtype=np.float32).reshape(-1,3)
kN=np.array(kb.normals_split_get(),dtype=np.float32).reshape(-1,3)
dN=kN-bN
mag=np.linalg.norm(dN,axis=1)
P('normals_split_get basis vs key: nz', int((mag>1e-5).sum()), 'max', float(mag.max()), 'med_nz', float(np.median(mag[mag>1e-5]) if (mag>1e-5).any() else 0))
# loops of region verts
loop_v=np.array([lp.vertex_index for lp in me.loops])
rmag=mag[np.isin(loop_v, np.where(reg)[0])]
P('region loops', rmag.size, 'dN nz', int((rmag>1e-5).sum()), 'max', float(rmag.max()) if rmag.size else 0)

# geometric loop normals on the SHAPE positions via bmesh (all faces smooth)
K=np.empty(len(me.vertices)*3,np.float32); kb.data.foreach_get('co',K); K=K.reshape(-1,3)
bm=bmesh.new(); bm.from_mesh(me)
for i,v in enumerate(bm.verts):
    v.co=Vector(K[i])
bm.normal_update()
# average face normals per loop vert, all smooth (no splits)
# also write face-normal (flat) and vertex-normal
vn=np.array([v.normal[:] for v in bm.verts],dtype=np.float32)
# loop geometric: use vert normal (fully smooth)
gN=vn[loop_v]
P('geo vert-normal on shape vs key.normals_split_get: max', float(np.max(np.linalg.norm(gN-kN,axis=1))), 'mean', float(np.mean(np.linalg.norm(gN-kN,axis=1))))
P('geo vert-normal on shape vs basis.split: region max', float(np.max(np.linalg.norm((gN-bN)[np.isin(loop_v,np.where(reg)[0])],axis=1))))
# are some key split normals nearly equal to FACE normals (flat)?
# face normals from bmesh
fn=np.zeros((len(me.polygons),3),np.float32)
for i,f in enumerate(bm.faces):
    fn[i]=f.normal
# loop -> poly
# polygons.loop_start / loop_total
# compare kN to face normal of its poly
poly_of_loop=np.empty(len(me.loops),np.int32)
for p in me.polygons:
    poly_of_loop[p.loop_start:p.loop_start+p.loop_total]=p.index
k_vs_face=np.einsum('ij,ij->i', kN, fn[poly_of_loop])  # cos if unit
g_vs_face=np.einsum('ij,ij->i', gN, fn[poly_of_loop])
sel=np.isin(loop_v, np.where(reg)[0])
P('region keyN·faceN p50/p10/min', [float(x) for x in np.percentile(k_vs_face[sel],[50,10,0])])
P('region geoN·faceN p50/p10/min', [float(x) for x in np.percentile(g_vs_face[sel],[50,10,0])])
# if key normals are closer to face normals than geo vertex normals, the key is exporting flatter shading
P('region |keyN-faceN| med', float(np.median(np.linalg.norm(kN[sel]-fn[poly_of_loop][sel],axis=1))),
  '|geoN-faceN| med', float(np.median(np.linalg.norm(gN[sel]-fn[poly_of_loop][sel],axis=1))))
bm.free()
# restore nothing, we didn't save
P('OK')
log.close()
