import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
for c in ['idle','walk','run','aim','fire']:
    n0=set(bpy.data.objects); a0=set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=f'/workspace/project2/mixamo/anims/rifle_{c}.fbx')
    new=[o for o in bpy.data.objects if o not in n0]; acts=[a for a in bpy.data.actions if a not in a0]
    arm=[o for o in new if o.type=='ARMATURE'][0]
    print(c,[ (o.name,o.type) for o in new][:4], [(a.name,tuple(a.frame_range),len(a.fcurves)) for a in acts], 'mw scale',arm.matrix_world.to_scale(),'rot',arm.matrix_world.to_euler())
    if c=='idle':
        print([b.name for b in arm.data.bones][:30])
        for bn in ['mixamorig:Hips','mixamorig:LeftHand','mixamorig:Head','mixamorig:LeftFoot']:
            b=arm.data.bones[bn]; print(bn, arm.matrix_world@b.head_local)
        hips=arm.pose.bones['mixamorig:Hips']
        for f in [1,20,40,60]:
            bpy.context.scene.frame_set(f); print('hips f',f, arm.matrix_world@hips.head)
