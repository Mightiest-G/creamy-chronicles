import bpy, os, numpy as np
from collections import defaultdict
from mathutils import Vector
OUT='/workspace/project2/maya_repair/work/m12/uv_dump.npz'
LOG='/workspace/project2/maya_repair/work/m12_log.txt'
def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/maya_repair/work/m12/m12_c_src.blend')
body=bpy.data.objects['char_maya']
me=body.data
uv=me.uv_layers.active
mw=body.matrix_world
part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
log('groups '+str(list(part_idx.values())))
# per-part UV bbox
bboxes=defaultdict(lambda: [1,1,0,0,0])  # umin,vmin,umax,vmax,n
# collect triangles: u,v *3, x,y,z *3, part id
# too big? 60k faces * 3 = fine
rows=[]
part_ids={'_part_body':0,'_part_head':1,'_part_handL':2,'_part_handR':3,'_part_cuff':4}
def face_part(p):
    votes=defaultdict(float)
    for vi in p.vertices:
        for g in me.vertices[vi].groups:
            if g.group in part_idx:
                votes[part_idx[g.group]]+=g.weight
    return max(votes, key=votes.get) if votes else '_part_body'
for p in me.polygons:
    part=face_part(p)
    uvs=[tuple(uv.data[li].uv) for li in p.loop_indices]
    pts=[tuple(mw@me.vertices[v].co) for v in p.vertices]
    for u,v in uvs:
        b=bboxes[part]
        b[0]=min(b[0],u); b[1]=min(b[1],v); b[2]=max(b[2],u); b[3]=max(b[3],v); b[4]+=1
    pid=part_ids.get(part,0)
    # fan
    for i in range(1,len(uvs)-1):
        rec=list(uvs[0]+uvs[i]+uvs[i+1]+pts[0]+pts[i]+pts[i+1]+(pid,))
        rows.append(rec)
arr=np.array(rows, dtype=np.float32)
np.savez_compressed(OUT, tris=arr)
log(f'dumped {len(arr)} tris -> {OUT}')
for k,v in bboxes.items():
    log(f'  {k} uv=({v[0]:.4f},{v[1]:.4f})-({v[2]:.4f},{v[3]:.4f}) loops={v[4]}')
print('DUMP_DONE')
