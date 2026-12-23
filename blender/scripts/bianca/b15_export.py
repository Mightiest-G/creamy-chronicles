import bpy,sys
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']
arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=False
for pb in arm.pose.bones: pb.matrix_basis.identity()
for o in list(bpy.data.objects):
    if o not in (arm,body): bpy.data.objects.remove(o,do_unlink=True)
for x in bpy.context.view_layer.objects: x.select_set(x in (arm,body))
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=A[1],export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_tangents=False,export_skins=True,use_selection=True,export_yup=True)
print('EXPORTED',A[1],[a.name for a in bpy.data.actions])
