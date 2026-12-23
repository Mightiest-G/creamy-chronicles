"""Probe A8 left hanging tongue vs Nude: face counts, loops, bbox."""
import bpy, bmesh, os, math
from mathutils import Vector, kdtree
from collections import defaultdict, Counter

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.B probe A8 left tongue ---\n')

bpy.ops.wm.open_mainfile(filepath='/workspace/project2/maya_repair/work/m12/m12_a8.blend')
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
log(f'A8 v={len(body.data.vertices)} f={len(body.data.polygons)}')
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath='/workspace/drive_nov15/ex/Maya-Nude.glb')
nude=nude_arm=None
for o in list(bpy.data.objects):
    if o in before: continue
    o.name='NUDE_'+o.name
    if o.type=='MESH' and 'retopo' in o.name.lower(): nude=o
    elif o.type=='ARMATURE': nude_arm=o

AU=[('LeftArm',(-80,0,0)),('RightArm',(80,0,0)),('LeftShoulder',(-10,0,0)),('RightShoulder',(10,0,0))]
def clear_pose(a):
    for b in a.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
def apply_keys(a, keys):
    clear_pose(a)
    for n,eu in keys:
        bn='mixamorig:'+n
        if bn in a.pose.bones:
            pb=a.pose.bones[bn]; pb.rotation_mode='XYZ'
            pb.rotation_euler=[math.radians(x) for x in eu]
    bpy.context.view_layer.update()
def eval_world_co(obj):
    dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg); mw=ev.matrix_world
    return [mw@v.co.copy() for v in ev.data.vertices]
def build_kd(cs):
    kd=kdtree.KDTree(len(cs))
    for i,c in enumerate(cs): kd.insert(c,i)
    kd.balance(); return kd

clear_pose(arm); clear_pose(nude_arm); bpy.context.view_layer.update()
rest=eval_world_co(body); nrest=eval_world_co(nude); kdr=build_kd(nrest)
apply_keys(arm,AU); apply_keys(nude_arm,AU)
up=eval_world_co(body); nup=eval_world_co(nude); kdu=build_kd(nup)
clear_pose(arm); clear_pose(nude_arm)

part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
PROTECTED=set()
for v in body.data.vertices:
    best=''; bw=-1
    for g in v.groups:
        if g.group in part_idx and g.weight>bw:
            bw=g.weight; best=part_idx[g.group]
    w=rest[v.index]
    if w.z>=0.845 or any(k in best for k in ('head','hand','cuff','braid')):
        PROTECTED.add(v.index)

def in_sh(w, left_only=False):
    x,y,z=w
    if z<0.640 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False
    if left_only and x> -0.02: return False
    return True

# hanging faces at several thresholds, left only and both
for thr, left in ((0.012, True),(0.014, True),(0.016, True),(0.018, True),(0.020, True),(0.016, False)):
    faces=set()
    for p in body.data.polygons:
        vs=list(p.vertices)
        if any(v in PROTECTED for v in vs): continue
        cr=sum((rest[v] for v in vs), Vector())/len(vs)
        if not in_sh(cr, left_only=left): continue
        cu=sum((up[v] for v in vs), Vector())/len(vs)
        if kdu.find(cu)[2]>=thr:
            faces.add(p.index)
    # comps
    e2f=defaultdict(list)
    for p in body.data.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs, vs[1:]+vs[:1]):
            e2f[(min(a,b),max(a,b))].append(p.index)
    fadj=defaultdict(set)
    for e,fs in e2f.items():
        for a in fs:
            for b in fs:
                if a!=b: fadj[a].add(b)
    seen=set(); comps=[]
    for f in faces:
        if f in seen: continue
        st=[f]; seen.add(f); c=[]
        while st:
            u=st.pop(); c.append(u)
            for v in fadj[u]:
                if v in faces and v not in seen:
                    seen.add(v); st.append(v)
        comps.append(c)
    comps.sort(key=len, reverse=True)
    tag='L' if left else 'both'
    log(f'thr={thr*1000:.0f}mm {tag}: faces={len(faces)} comps={[len(c) for c in comps[:8]]}')
    # for largest left comp, loop size
    if comps:
        comp=comps[0]
        bm=bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
        delf=set(bm.faces[i] for i in comp)
        border=set()
        for f in delf:
            for e in f.edges:
                n_keep=sum(1 for lf in e.link_faces if lf not in delf)
                if n_keep and any(lf in delf for lf in e.link_faces):
                    border.add(e)
        log(f'  largest border_edges={len(border)} center={tuple(round(x,3) for x in (sum((sum((rest[v] for v in body.data.polygons[i].vertices),Vector())/len(body.data.polygons[i].vertices) for i in comp), Vector())/len(comp)))}')
        bm.free()

# M11-equivalent stretch on A8 already known 31.0; print bbox of left hanging at 16mm
print('PROBE_DONE')
