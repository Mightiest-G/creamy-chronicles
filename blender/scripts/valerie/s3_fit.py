# Step 3: weight transfer in Tripo pose -> inverse LBS to v17 rest pose.
import bpy,bmesh,numpy as np,sys
W="/workspace/project2/tripo_nude/work/"
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
arm=bpy.data.objects["Valerie_Rig"]; arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
names=[b.name for b in arm.data.bones]
D=np.load(W+"D.npy")
bpy.ops.wm.append(filename="tripo_lo",directory=W+"s2_lo.blend/Object/")
t=bpy.data.objects["tripo_lo"]; t.scale=(1.931,)*3
for o in bpy.context.selected_objects: o.select_set(False)
t.select_set(True); bpy.context.view_layer.objects.active=t; bpy.ops.object.transform_apply(scale=True)
nude=bpy.data.objects["state_nude"]
def skin_copy(name):
    src=nude.copy(); src.data=nude.data.copy(); src.name=name; bpy.context.scene.collection.objects.link(src)
    src.modifiers.clear(); src.parent=None
    if src.data.shape_keys: print('shape keys',[k.name for k in src.data.shape_keys.key_blocks]); src.shape_key_clear()
    bm=bmesh.new(); bm.from_mesh(src.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index>3],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(src.data); bm.free(); return src
def weights(o):
    gi={g.index:g.name for g in o.vertex_groups}; Wt=np.zeros((len(o.data.vertices),len(names)),np.float32)
    for v in o.data.vertices:
        for g in v.groups:
            n=gi[g.group]
            if n in names: Wt[v.index,names.index(n)]=g.weight
    s=Wt.sum(1,keepdims=True); s[s==0]=1; return Wt/s
def lbs(Vr,Wt,D):
    M=np.einsum('vb,bij->vij',Wt,D); Vh=np.c_[Vr,np.ones(len(Vr))]; return np.einsum('vij,vj->vi',M,Vh)[:,:3],M
src=skin_copy("v17_posed")
Vr=np.array([v.co[:] for v in src.data.vertices]); Ws=weights(src)
Vp,_=lbs(Vr,Ws,D)
src.data.vertices.foreach_set("co",Vp.ravel().astype(np.float32)); src.data.update()
def transfer(dst,srcobj):
    for g in list(dst.vertex_groups): dst.vertex_groups.remove(g)
    for g in srcobj.vertex_groups: dst.vertex_groups.new(name=g.name)
    m=dst.modifiers.new("dt",'DATA_TRANSFER'); m.object=srcobj; m.use_vert_data=True
    m.data_types_verts={'VGROUP_WEIGHTS'}; m.vert_mapping='POLYINTERP_NEAREST'
    m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'
    bpy.context.view_layer.objects.active=dst; bpy.ops.object.modifier_apply(modifier="dt")
transfer(t,src)
Wt=weights(t); Vt=np.array([v.co[:] for v in t.data.vertices])
M=np.einsum('vb,bij->vij',Wt,D); Mi=np.linalg.inv(M)
Vrest=np.einsum('vij,vj->vi',Mi,np.c_[Vt,np.ones(len(Vt))])[:,:3]
t.data.vertices.foreach_set("co",Vrest.ravel().astype(np.float32)); t.data.update()
t.name="tripo_rest"
print("rest bounds",Vrest.min(0),Vrest.max(0))
np.save(W+"Vtripo_posed.npy",Vt)
# keep only what's needed in this work blend
bpy.ops.wm.save_as_mainfile(filepath=W+"s3_rest.blend")
