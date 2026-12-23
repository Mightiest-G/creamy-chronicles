# B19 step 1a: the inner thighs of the original mesh are low-poly (triangles up to 6 cm^2, ~3 cm edges) - once the legs are separated these read as flat faces.
# Subdivide long edges (> LMAX) in the inner-thigh box (smooth=SMOOTH, 2 passes), triangulate, then a light Taubin on the new verts.
# Shape keys are carried by bmesh shape layers (the corr_clear keys don't touch the legs). Args: src out
import bpy,bmesh,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195; LMAX=float(os.environ.get('LMAX','0.011')); SM=float(os.environ.get('SMOOTH','1.0')); PASSES=int(os.environ.get('PASSES','2'))
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; nv0=len(me.vertices); nf0=len(me.polygons)
def inbox(c): return abs(c.x-X0)<0.09 and -0.13<c.y<0.15 and 0.47<c.z<0.72
bm=bmesh.new(); bm.from_mesh(me)
dl=bm.verts.layers.deform.active
for p in range(PASSES):
    es=[e for e in bm.edges if e.calc_length()>LMAX and all(inbox(v.co) for v in e.verts) and all(f.material_index==0 for f in e.link_faces)]
    r=bmesh.ops.subdivide_edges(bm,edges=es,cuts=1,smooth=SM,use_grid_fill=True,use_smooth_even=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    print('SUBDIV pass',p,'edges',len(es))
bm.verts.ensure_lookup_table()
new=[v for v in bm.verts if v.index>=nv0 or v.index<0]
bm.verts.index_update()
newi=set(v.index for v in bm.verts[nv0:])
for it in range(6):
    for lam in (0.5,-0.53):
        P={v:sum((e.other_vert(v).co for e in v.link_edges),v.co*0)/len(v.link_edges) for v in bm.verts[nv0:]}
        for v,q in P.items(): v.co=v.co+lam*(q-v.co)
bm.to_mesh(me); bm.free(); me.update()
# make shape keys consistent for the new verts: key = basis (+ nothing; the corr keys are chest-only)
if me.shape_keys:
    B0=np.array([v.co[:] for v in me.vertices])
    for kb in me.shape_keys.key_blocks:
        C=np.empty(len(B0)*3); kb.data.foreach_get('co',C); C=C.reshape(-1,3)
        C[nv0:]=B0[nv0:]
        if kb.name=='Basis': C=B0
        kb.data.foreach_set('co',C.ravel())
print('SUBDIV verts',nv0,'->',len(me.vertices),'faces',nf0,'->',len(me.polygons))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
