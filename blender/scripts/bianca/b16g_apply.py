# B16g step 3: write refilled coords (same topology -> UVs, weights, clips kept); tag 'hipfix2' attribute for the normal-map flatten
import bpy,sys,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,PRE,OUT=A[0],A[1],A[2]
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
Pn=np.load(PRE+'_Pnew.npy'); reg=np.load(PRE+'_reg.npy')
assert len(Pn)==len(me.vertices)
me.vertices.foreach_set('co',Pn.ravel())
at=me.attributes.get('hipfix2') or me.attributes.new('hipfix2','FLOAT','POINT')
at.data.foreach_set('value',reg.astype(np.float32))
# also remove arm weights from torso-dominant flank verts (they stretched the left/right flank at z~1.05)
VG={g.index:g.name for g in o.vertex_groups}; isarm=lambda n: any(k in n for k in ('Hand','ForeArm','LeftArm','RightArm'))
k=0
for v in me.vertices:
    if not v.groups: continue
    top=max(v.groups,key=lambda g:g.weight)
    if isarm(VG[top.group]) or v.co.z>1.1: continue
    arms=[g for g in v.groups if isarm(VG[g.group]) and g.weight>0]
    if arms:
        tot=sum(g.weight for g in v.groups); rem=sum(g.weight for g in arms)
        for g in arms: o.vertex_groups[g.group].remove([v.index])
        for g in v.groups: g.weight=g.weight*tot/max(tot-rem,1e-6)
        k+=1
me.update(); print('APPLIED region',int(reg.sum()),'flank verts de-armed',k)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
