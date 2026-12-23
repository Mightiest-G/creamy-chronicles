# apply transferred pose-weights: cut arm<->body contact bridges, inverse LBS posed Tripo -> rest; save blend
import bpy,bmesh,numpy as np,sys
W="/workspace/project2/tripo_nude/work/"
OUTB=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.open_mainfile(filepath=W+"s3_rest.blend")
x=np.load(W+"xfer_out.npz"); Wt=x['W']; reg=x['reg']; D=np.load(W+"D.npy")
t=bpy.data.objects["tripo_rest"]; TV=np.load(W+"Vtripo_posed.npy")
t.data.vertices.foreach_set("co",TV.ravel().astype(np.float32)); t.data.update()
isarm=np.isin(reg,["armL","armR"])
bm=bmesh.new(); bm.from_mesh(t.data); bm.verts.ensure_lookup_table()
bad=[]
for f in bm.faces:
    ids=[v.index for v in f.verts]; a=isarm[ids]; labs=set(reg[ids])
    if TV[ids,2].max()<1.25 and (a.any() and not a.all()): bad.append(f)
    elif TV[ids,2].max()<1.25 and len(labs & {"armL","armR"})==2: bad.append(f)
print("bridge faces",len(bad))
bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
bnd=[e for e in bm.edges if e.is_boundary]
r=bmesh.ops.holes_fill(bm,edges=bnd,sides=3000); print("filled",len(r['faces']))
tr=bmesh.ops.triangulate(bm,faces=r['faces']); fill=set(tr['faces'])|set(f for f in r['faces'] if f.is_valid)
uvl=bm.loops.layers.uv.active
for f in fill:
    for l in f.loops:
        src=[l2 for l2 in l.vert.link_loops if l2.face not in fill]
        if src: l[uvl].uv=src[0][uvl].uv.copy()
print("fill faces uv-fixed",len(fill))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
lone=[v for v in bm.verts if not v.link_faces]; print("lone verts",len(lone))
bm.to_mesh(t.data); bm.free()
M=np.einsum('vb,bij->vij',Wt,D); Mi=np.linalg.inv(M)
Vr=np.einsum('vij,vj->vi',Mi,np.c_[TV,np.ones(len(TV))])[:,:3]
t.data.vertices.foreach_set("co",Vr.ravel().astype(np.float32)); t.data.update()
col={"torso":(0.8,0.8,0.8),"armL":(1,0.2,0.2),"armR":(0.2,1,0.2),"legL":(0.2,0.4,1),"legR":(1,1,0.2)}
ca=t.data.color_attributes.get("seg") or t.data.color_attributes.new("seg",'FLOAT_COLOR','POINT')
ca.data.foreach_set("color",np.array([list(col[r])+[1] for r in reg],np.float32).ravel())
np.save(W+"reg.npy",reg)
print("bounds",Vr.min(0),Vr.max(0))
bpy.ops.wm.save_as_mainfile(filepath=OUTB)
