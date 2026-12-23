import bpy,bmesh,json,sys
V=float(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b2_src_scaled.blend')
src=bpy.data.objects['BiancaBody']
o=src.copy(); o.data=src.data.copy(); o.name='remesh'; bpy.context.collection.objects.link(o)
o.parent=None; o.matrix_world=src.matrix_world.copy()
while o.modifiers: o.modifiers.remove(o.modifiers[0])
o.vertex_groups.clear()
# weld first
bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bm.to_mesh(o.data); bm.free()
m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=V; m.adaptivity=0; m.use_smooth_shade=True
bpy.context.view_layer.objects.active=o
for x in bpy.context.scene.objects: x.select_set(x==o)
bpy.ops.object.modifier_apply(modifier='r')
bm=bmesh.new(); bm.from_mesh(o.data)
bound=sum(1 for e in bm.edges if e.is_boundary); nonman=sum(1 for e in bm.edges if not e.is_manifold)
# islands
bm.verts.ensure_lookup_table(); seen=set(); isl=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; seen.add(v.index); n=0
    while st:
        x=st.pop(); n+=1
        for e in x.link_edges:
            y=e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    isl.append(n)
isl.sort(reverse=True)
R=dict(V=V,v=len(bm.verts),f=len(bm.faces),bound=bound,nonman=nonman,vol=bm.calc_volume(signed=True),islands=isl[:10],nisl=len(isl))
bm.free()
# keep source too for bake/weights
bpy.ops.wm.save_as_mainfile(filepath=f'/workspace/project2/bianca_repair/work/b4_remesh_{int(V*10000)}.blend')
json.dump(R,open(f'/workspace/project2/bianca_repair/work/b4_remesh_{int(V*10000)}.json','w'))
print(R)
