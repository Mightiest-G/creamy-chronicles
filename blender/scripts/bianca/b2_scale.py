# B2: clean import, remove Icosphere, apply transforms, scale to lore 1.651 m, save source blend
import bpy,bmesh,json
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/workspace/bianca/ex/Bianca-Martinez-Retopo-Final.glb")
ico=bpy.data.objects["Icosphere"]; bpy.data.objects.remove(ico,do_unlink=True)
arm=bpy.data.objects["Armature"]; body=bpy.data.objects["BiancaBody"]
for o in bpy.context.scene.objects: o.select_set(o in (arm,body))
bpy.context.view_layer.objects.active=arm
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# also any glTF parent empties?
zs=[ (body.matrix_world@v.co).z for v in body.data.vertices]
h=max(zs)-min(zs); S=1.651/h
arm.scale=(S,S,S); bpy.context.view_layer.update()
for o in bpy.context.scene.objects: o.select_set(o in (arm,body))
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.context.view_layer.update()
zs=[ (body.matrix_world@v.co).z for v in body.data.vertices]
R=dict(S=S,h_before=h,h_after=max(zs)-min(zs),zmin=min(zs),arm_mw=[list(r) for r in arm.matrix_world],body_mw=[list(r) for r in body.matrix_world])
# check bind: evaluated vs raw
dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
R["bind_err"]=max((m.vertices[i].co-body.data.vertices[i].co).length for i in range(0,len(m.vertices),97))
be.to_mesh_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/bianca_repair/work/b2_src_scaled.blend")
json.dump(R,open("/workspace/project2/bianca_repair/work/b2.json","w"),indent=0)
