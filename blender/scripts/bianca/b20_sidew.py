# B20 step 1d: own-side leg weights on the reopened gap walls/caps. Some cap verts on one wall carried the OTHER leg's weights,
# so in idle/walk they peel off as a sliver/flap that follows the other leg. For verts with |x-X0|<XW, Y0<y<Y1, z<ZHI,
# side = sign(x-X0) (walls are >=5 cm apart now), the other side's leg-chain weights (UpLeg/Leg/Foot/ToeBase) are moved
# onto the own-side bone (only between ZLO-0.03 and ZHI: below that, knees/shins are left alone), factor f = 1 below ZHI-ZF tapering to 0 at ZHI (the roof keeps its pelvis blend). Args: src out
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
X0=-0.0195; XW=float(os.environ.get('XW','0.09')); ZHI=float(os.environ.get('ZHI','0.655')); ZF=float(os.environ.get('ZF','0.03'))
Y0,Y1=-0.12,0.16; ZLO=float(os.environ.get('ZLO','0.50')); HIPS=float(os.environ.get('HIPS','0.0')); STR=float(os.environ.get('STR','1.0'))
o=bpy.data.objects['char_bianca_nude']; me=o.data
gi={g.name:g.index for g in o.vertex_groups}
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
pairs=[(f'mixamorig:Left{b}',f'mixamorig:Right{b}') for b in ('UpLeg','Leg','Foot','ToeBase')]
n=0; mx=0
for v in me.vertices:
    x,y,z=v.co
    if abs(x-X0)>=XW or not(Y0<y<Y1) or z>=ZHI or z<=ZLO-0.03: continue
    f=float(ss((ZHI-z)/ZF)*ss((z-(ZLO-0.03))/0.03)); s=1 if x>X0 else -1
    W={o.vertex_groups[g.group].name:g.weight for g in v.groups}
    ch=False
    for L,Rr in pairs:
        own,oth=(L,Rr) if s>0 else (Rr,L)
        if W.get(oth,0)>1e-4 and own in gi:
            mv=W[oth]*f*STR; W[oth]-=mv; W[own]=W.get(own,0)+mv; mx=max(mx,mv); ch=True
    if HIPS>0:
        ownU='mixamorig:LeftUpLeg' if s>0 else 'mixamorig:RightUpLeg'
        if W.get('mixamorig:Hips',0)>1e-4 and ownU in gi:
            mv=W['mixamorig:Hips']*HIPS*f*STR; W['mixamorig:Hips']-=mv; W[ownU]=W.get(ownU,0)+mv; mx=max(mx,mv); ch=True
    if ch:
        n+=1
        for nm,w in W.items():
            if w>1e-4: o.vertex_groups[gi[nm]].add([v.index],w,'REPLACE')
            else: o.vertex_groups[gi[nm]].remove([v.index])
print('SIDEW verts changed',n,'max weight moved',round(mx,3))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
