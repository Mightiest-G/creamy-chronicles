# B16 export: -- blend out.glb [rifle]   (rifle: keep prop_bianca_rifle bone-parented to weapon_r)
import bpy,sys
A=sys.argv[sys.argv.index('--')+1:]; WR=len(A)>2 and A[2]=='rifle'
bpy.ops.wm.open_mainfile(filepath=A[0])
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; rif=bpy.data.objects.get('prop_bianca_rifle')
keep=[arm,body]+([rif] if WR and rif else [])
arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=False
for pb in arm.pose.bones: pb.matrix_basis.identity()
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
for x in bpy.context.view_layer.objects: x.select_set(x in keep)
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=A[1],export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_tangents=False,export_skins=True,use_selection=True,export_yup=True)
print('EXPORTED',A[1],[o.name for o in keep],[a.name for a in bpy.data.actions])
