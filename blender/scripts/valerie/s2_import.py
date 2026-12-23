import bpy,bmesh,time,json
t=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/workspace/project2/tripo_nude/14021063-ffce-4cc1-98fc-f4151c18978c.glb")
o=[x for x in bpy.data.objects if x.type=='MESH'][0]; o.name="tripo_hi"
bpy.context.view_layer.objects.active=o; o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bm=bmesh.new(); bm.from_mesh(o.data)
nv=len(bm.verts); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6); print("merged",nv,"->",len(bm.verts))
bm.to_mesh(o.data); bm.free()
import numpy as np
V=np.array([v.co[:] for v in o.data.vertices])
print("bounds",V.min(0),V.max(0))
# loose parts
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
seen=np.zeros(len(bm.verts),bool); parts=[]
for v in bm.verts:
    if seen[v.index]: continue
    st=[v]; seen[v.index]=True; c=0
    while st:
        x=st.pop(); c+=1
        for e in x.link_edges:
            y=e.other_vert(x)
            if not seen[y.index]: seen[y.index]=True; st.append(y)
    parts.append(c)
print("parts",len(parts),sorted(parts)[-10:])
print("nonmanifold edges",sum(1 for e in bm.edges if not e.is_manifold))
bm.free()
print("tris",len(o.data.polygons),"time",time.time()-t)
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/tripo_nude/work/s2_hi.blend")
