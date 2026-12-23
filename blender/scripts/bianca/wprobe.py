import bpy,numpy as np
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b2_src_scaled.blend')
b=bpy.data.objects['BiancaBody']; gn={g.index:g.name.replace('mixamorig:','') for g in b.vertex_groups}
import collections
out=collections.defaultdict(list)
for v in b.data.vertices:
    if v.co.z<1.15 or v.co.z>1.47: continue
    gs={gn[x.group]:x.weight for x in v.groups}
    hn=gs.get('Head',0)+gs.get('Neck',0)+gs.get('HeadTop_End',0)
    out[(round(v.co.z,2)//0.04*0.04, hn>0.5)].append(v.co[:])
for k in sorted(out):
    P=np.array(out[k]); print(round(k[0],2),k[1],len(P),np.round(P.min(0),3),np.round(P.max(0),3))
