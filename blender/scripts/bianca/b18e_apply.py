# B18 step 5: key the new idle rifle offset (M from b18e_idlesearch json) on weapon_r in the idle action only.
# Unlike b17_stockapply, only the location/rotation/scale curves are replaced; the corr_clear_* property curves are kept.
import bpy,sys,json
from mathutils import Matrix
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); S=json.load(open(A[2])); CL=A[3]
arm=bpy.data.objects['Bianca_Rig']; pb=arm.pose.bones['weapon_r']; pb.rotation_mode='QUATERNION'
a=bpy.data.actions[CL]
keep=[fc.data_path for fc in a.fcurves if 'corr_clear' in fc.data_path]
for fc in [fc for fc in a.fcurves if fc.data_path in ('pose.bones["weapon_r"].location','pose.bones["weapon_r"].rotation_quaternion','pose.bones["weapon_r"].scale')]: a.fcurves.remove(fc)
arm.animation_data.action=a
M=Matrix(S[CL]['M']); l,q,s=M.decompose()
for f in (int(a.frame_range[0]),int(a.frame_range[1])):
    pb.location=l; pb.rotation_quaternion=q; pb.scale=(1,1,1)
    for p in ('location','rotation_quaternion','scale'): pb.keyframe_insert(p,frame=f,group='weapon_r')
print('KEYED',CL,[round(x,4) for x in l],[round(x,4) for x in q],'kept',keep,'now',len([fc for fc in a.fcurves if 'weapon_r' in fc.data_path]))
arm.animation_data.action=None
for b in arm.pose.bones: b.matrix_basis.identity()
bpy.ops.wm.save_as_mainfile(filepath=A[1])
