# B16g step 1: dump rest mesh + hand-imprint region (non-arm body verts within RAD of rest hand/forearm verts, hip/flank band) for a bi-Laplacian refill
import bpy,sys,json,numpy as np
from mathutils.kdtree import KDTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,PRE=A[0],A[1]; RAD=float(A[2]) if len(A)>2 else 0.03
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
isarm=lambda n: any(k in n for k in ('Hand','ForeArm','LeftArm','RightArm'))
aw=np.array([sum(g.weight for g in v.groups if isarm(VG[g.group])) for v in me.vertices])
eye=np.zeros(len(me.vertices),bool)
for p in me.polygons:
    if p.material_index==1: eye[list(p.vertices)]=True
P=np.array([v.co[:] for v in me.vertices]); E=np.array([e.vertices[:] for e in me.edges])
hv=np.where((aw>0.5)&(P[:,2]<1.05))[0]
kd=KDTree(len(hv))
for j,i in enumerate(hv): kd.insert(P[i],j)
kd.balance()
d=np.array([kd.find(P[i])[2] if (aw[i]<0.01 and not eye[i] and 0.6<P[i,2]<1.06 and abs(P[i,0])>0.08) else 9 for i in range(len(P))])
reg=d<RAD
import os
if os.environ.get('WITH_HIPFIX'):
    hf=np.array([x.value for x in me.attributes['hipfix'].data])>0.5
    reg=reg|(hf&(aw<0.01)&~eye)
    # grow one ring
    g=reg.copy(); g[E[:,0][reg[E[:,1]]]]=True; g[E[:,1][reg[E[:,0]]]]=True; reg=g&(aw<0.01)&~eye
# exclude verts the hand touches from the inside (perineum/pubis not in band anyway)
print('REGION',int(reg.sum()),'L',int((reg&(P[:,0]>0)).sum()),'R',int((reg&(P[:,0]<0)).sum()))
F=[list(p.vertices) for p in me.polygons]
uv=me.uv_layers.active.data; UVF=[[list(uv[li].uv) for li in p.loop_indices] for p in me.polygons]
np.save(PRE+'_P.npy',P); np.save(PRE+'_E.npy',E); np.save(PRE+'_reg.npy',reg); np.save(PRE+'_arm.npy',aw>0.01)
json.dump(dict(F=F,UV=UVF),open(PRE+'_FUV.json','w'))
