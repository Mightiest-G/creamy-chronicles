import bpy, os
exec(open('/workspace/project2/maya_repair/work/g1/scripts/g1_gates_lib.py').read())
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
import_game_clips(); clear_pose(arm)
keep={'idle','walk','run','aim','fire'}
for a in list(bpy.data.actions):
    if a.name not in keep: bpy.data.actions.remove(a)
print('actions',sorted(a.name for a in bpy.data.actions))
for o in bpy.data.objects: o.select_set(False)
body.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active=arm
out=os.environ['OUTGLB']
assert os.path.realpath(out).startswith('/workspace/project2/maya_repair/work/g6/'), out
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
    export_animations=True, export_animation_mode='ACTIONS', export_skins=True, export_morph=True,
    export_cameras=False, export_lights=False, export_apply=False)
print('EXPORTED', out)
