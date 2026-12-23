# export candidate GLB with the same selection/options as mixamo/build_all.py: -- in.blend out.glb
import bpy,sys,json
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]; arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
for x in bpy.context.view_layer.objects: x.select_set(False)
keep=[arm]+[o for o in bpy.data.objects if o.parent==arm and o.name!="state_nude_old"]+[bpy.data.objects[n] for n in ("muzzle","handguard") if n in bpy.data.objects]
for x in keep: x.hide_set(False); x.hide_viewport=False; x.select_set(True)
print("EXPORT",[x.name for x in keep])
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=a[1],export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_tangents=True,export_skins=True,use_selection=True,export_vertex_color='MATERIAL')
