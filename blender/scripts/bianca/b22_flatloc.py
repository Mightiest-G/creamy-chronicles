import bpy,numpy as np
from pathlib import Path
import json
def analyze(path, tag):
    bpy.ops.wm.open_mainfile(filepath=path)
    o=bpy.data.objects['char_bianca_nude']; me=o.data
    R=np.array([v.co[:] for v in me.vertices],dtype=np.float32)
    X0=-0.0195
    flats=[]
    for p in me.polygons:
        if p.use_smooth: continue
        vs=R[list(p.vertices)]
        c=vs.mean(0)
        flats.append(c)
    F=np.array(flats) if flats else np.zeros((0,3))
    print(f'{tag} flat {len(F)}')
    if len(F):
        print(f'  x {F[:,0].min():.3f}..{F[:,0].max():.3f}  y {F[:,1].min():.3f}..{F[:,1].max():.3f}  z {F[:,2].min():.3f}..{F[:,2].max():.3f}')
        # bins by z
        for z0,z1,lab in [(0.0,0.45,'below_knee'),(0.45,0.55,'low_thigh'),(0.55,0.65,'mid_inner'),(0.65,0.75,'crease'),(0.75,0.95,'hips'),(0.95,2,'upper')]:
            n=int(((F[:,2]>=z0)&(F[:,2]<z1)).sum())
            if n: print(f'  {lab} {n}')
        # material
        mats={}
        for p in me.polygons:
            if p.use_smooth: continue
            mats[p.material_index]=mats.get(p.material_index,0)+1
        print('  mats', mats, [m.name for m in me.materials])
analyze('/workspace/project2/bianca_repair/work/b21_final.blend','B21')
analyze('/workspace/project2/bianca_repair/work/b20_final.blend','B20')
# b19 if present
from pathlib import Path
if Path('/workspace/project2/bianca_repair/work/b19_final.blend').exists():
    analyze('/workspace/project2/bianca_repair/work/b19_final.blend','B19')
print('LOC_DONE')
