import bpy,json,numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b10_lo.blend')
o=bpy.data.objects['body_lo']; BN=json.load(open('bones.json'))
P=np.array([v.co[:] for v in o.data.vertices])
for side in ('Left','Right'):
    hh=np.array(BN[side+'Hand'][0]); fa=np.array(BN[side+'ForeArm'][0]); d=(hh-fa)/np.linalg.norm(hh-fa)
    t=(P-hh)@d; rad=np.linalg.norm((P-hh)-np.outer(t,d),axis=1)
    m=(rad<0.05)&(t>-0.25)&(t<0.15)
    print(side,'hand head',hh.round(3),'forearm verts t max',t[m].max().round(4),'n',m.sum())
    for tt in (-0.10,-0.06,-0.03,-0.01):
        mm=m&(np.abs(t-tt)<0.004); print('  t',tt,'radius mean',rad[mm].mean().round(4) if mm.any() else None)
