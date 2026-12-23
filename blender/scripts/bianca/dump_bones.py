import bpy,json
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b2_src_scaled.blend')
a=bpy.data.objects['Armature']
json.dump({b.name.replace('mixamorig:',''):[list(a.matrix_world@b.head_local),list(a.matrix_world@b.tail_local)] for b in a.data.bones},open('/workspace/project2/bianca_repair/work/bones.json','w'),indent=0)
