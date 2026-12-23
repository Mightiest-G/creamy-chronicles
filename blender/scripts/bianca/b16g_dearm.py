# B16g: torso-dominant verts below z 1.1 lose their small arm weights (renormalised) - they stretched the flank at z~1.05 when the arms lift
import bpy,sys
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
isarm=lambda n: any(k in n for k in ('Hand','ForeArm','LeftArm','RightArm'))
k=0
for v in me.vertices:
    if not v.groups or v.co.z>1.1: continue
    top=max(v.groups,key=lambda g:g.weight)
    if isarm(VG[top.group]): continue
    arms=[g.group for g in v.groups if isarm(VG[g.group]) and g.weight>0]
    if not arms: continue
    for gi in arms: o.vertex_groups[gi].remove([v.index])
    tot=sum(g.weight for g in v.groups)
    for g in v.groups: g.weight=g.weight/max(tot,1e-6)
    k+=1
print('DEARM',k,'unweighted',sum(1 for v in me.vertices if not v.groups))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
