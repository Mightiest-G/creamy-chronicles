# B17 step 1c: key the per-clip constant rifle offset on weapon_r (matrix_basis = M from b17_stocksearch) in each action
import bpy,sys,json
from mathutils import Matrix
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); S=json.load(open(A[2]))
arm=bpy.data.objects['Bianca_Rig']; pb=arm.pose.bones['weapon_r']; pb.rotation_mode='QUATERNION'
for c,r in S.items():
    a=bpy.data.actions[c]
    for fc in [fc for fc in a.fcurves if fc.data_path.startswith('pose.bones["weapon_r"]')]: a.fcurves.remove(fc)
    arm.animation_data.action=a
    M=Matrix(r['M']); l,q,s=M.decompose()
    for f in (int(a.frame_range[0]),int(a.frame_range[1])):
        pb.location=l; pb.rotation_quaternion=q; pb.scale=(1,1,1)
        for p in ('location','rotation_quaternion','scale'): pb.keyframe_insert(p,frame=f,group='weapon_r')
    print('KEYED',c,[round(x,4) for x in l],[round(x,4) for x in q])
arm.animation_data.action=None
for b in arm.pose.bones: b.matrix_basis.identity()
bpy.ops.wm.save_as_mainfile(filepath=A[1])
