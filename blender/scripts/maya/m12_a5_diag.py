"""Diagnose hanging-only web faces and their attachment loops (no flood)."""
import bpy, bmesh, os, math
from mathutils import Vector, kdtree
from collections import defaultdict, Counter

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

with open(LOG,'a') as f: f.write('\n--- M12.A5 hanging-loop diagnostic ---\n')
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/maya_repair/work/m12/m12_src.blend')
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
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
            pb=a.pose.bones[bn]; pb.rotation_mode='XYZ'; pb.rotation_euler=[math.radians(x) for x in eu]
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
mw=body.matrix_world
for v in body.data.vertices:
    w=mw@v.co
    p=''
    for g in v.groups:
        if g.group in part_idx: p=part_idx[g.group]; break
    if w.z>=0.845 or any(k in p for k in ('head','hand','cuff')):
        PROTECTED.add(v.index)

# bone groups for side classification
gidx={g.name:g.index for g in body.vertex_groups}
ARM={'L':[gidx[n] for n in gidx if n.startswith('mixamorig:LeftArm') or n.startswith('mixamorig:LeftForeArm') or n=='mixamorig:LeftShoulder'],
     'R':[gidx[n] for n in gidx if n.startswith('mixamorig:RightArm') or n.startswith('mixamorig:RightForeArm') or n=='mixamorig:RightShoulder']}
TORSO=[gidx[n] for n in gidx if any(n.endswith(s) for s in (':Spine',':Spine1',':Spine2',':Hips',':Neck'))]

def weights(i):
    armw=0; tor=0; sh=0
    for g in body.data.vertices[i].groups:
        nm=body.vertex_groups[g.group].name
        if 'Arm' in nm and 'Hand' not in nm: armw+=g.weight
        elif 'Shoulder' in nm: sh+=g.weight
        elif any(s in nm for s in ('Spine','Hips','Neck','Chest')): tor+=g.weight
    return armw, sh, tor

def in_shoulder(w):
    x,y,z=w
    if z<0.655 or z>0.845: return False
    if y>0.085 and abs(x)<0.10 and z<0.755: return False
    return not (abs(x)<0.035 and y>0.02)

faces_del=set()
for p in body.data.polygons:
    vs=list(p.vertices)
    if any(v in PROTECTED for v in vs): continue
    cr=sum((rest[v] for v in vs), Vector())/len(vs)
    if not in_shoulder(cr): continue
    cu=sum((up[v] for v in vs), Vector())/len(vs)
    if kdu.find(cu)[2]>=0.016:
        faces_del.add(p.index)
log(f'hanging-only faces d_up>=16mm: {len(faces_del)}')

# connected components of hanging faces
e2f=defaultdict(list)
for p in body.data.polygons:
    vs=list(p.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        e2f[(min(a,b),max(a,b))].append(p.index)
fadj=defaultdict(set)
for e,fs in e2f.items():
    for a in fs:
        for b in fs:
            if a!=b: fadj[a].add(b)
seen=set(); comps=[]
for f in faces_del:
    if f in seen: continue
    st=[f]; seen.add(f); c=[]
    while st:
        u=st.pop(); c.append(u)
        for v in fadj[u]:
            if v in faces_del and v not in seen:
                seen.add(v); st.append(v)
    comps.append(c)
comps.sort(key=len, reverse=True)
log(f'hanging face comps: {len(comps)} sizes={[len(c) for c in comps[:15]]}')

# for each comp, describe and compute border loops
bm=bmesh.new(); bm.from_mesh(body.data)
bm.faces.ensure_lookup_table()
for ci,comp in enumerate(comps[:8]):
    del_faces=set(bm.faces[i] for i in comp)
    pts=[sum((rest[v] for v in body.data.polygons[i].vertices), Vector())/3 for i in comp]
    cx=sum(p.x for p in pts)/len(pts); cy=sum(p.y for p in pts)/len(pts); cz=sum(p.z for p in pts)/len(pts)
    dmax=max(kdu.find(sum((up[v] for v in body.data.polygons[i].vertices), Vector())/len(body.data.polygons[i].vertices))[2] for i in comp)
    log(f'  H{ci} n={len(comp)} center=({cx:.3f},{cy:.3f},{cz:.3f}) d_up_max={dmax*1000:.1f}mm')
    border=set()
    for f in del_faces:
        for e in f.edges:
            n_keep=sum(1 for lf in e.link_faces if lf not in del_faces)
            n_del=sum(1 for lf in e.link_faces if lf in del_faces)
            if n_keep and n_del: border.add(e)
    v2e=defaultdict(list)
    for e in border:
        v2e[e.verts[0]].append(e); v2e[e.verts[1]].append(e)
    deg=Counter(len(v2e[v]) for v in v2e)
    log(f'    border edges={len(border)} deg={dict(deg)} odd={sum(1 for v,es in v2e.items() if len(es)%2)}')
    # simple cycles
    def split_simple(verts):
        out=[]; stack=[]; pos={}
        for v in verts:
            if v in pos:
                i=pos[v]; cyc=stack[i:]
                if len(cyc)>=3: out.append(cyc[:])
                for u in stack[i+1:]: pos.pop(u, None)
                stack=stack[:i+1]
            else:
                pos[v]=len(stack); stack.append(v)
        return out
    unused=set(border); cycles=[]
    while unused:
        e0=next(iter(unused)); unused.remove(e0)
        walk=[e0.verts[0], e0.verts[1]]; cur=e0.verts[1]
        for _ in range(100000):
            cands=[e for e in v2e[cur] if e in unused]
            if not cands: break
            e=cands[0]; unused.remove(e)
            cur=e.other_vert(cur); walk.append(cur)
            if cur==walk[0]: break
        cycles.extend(split_simple(walk))
    log(f'    simple cycles: {len(cycles)} sizes={[len(c) for c in cycles]}')
    for li,cyc in enumerate(cycles):
        # classify verts
        arm=sh=tor=0
        for v in cyc:
            a,s,t=weights(v.index)
            if a>=s and a>=t: arm+=1
            elif s>=a and s>=t: sh+=1
            else: tor+=1
        pts=[mw@v.co for v in cyc]
        c=sum(pts, Vector())/len(pts)
        rad=max((p-c).length for p in pts)
        dn=kdr.find(c)[2]
        log(f'      L{li} n={len(cyc)} class arm={arm} sh={sh} tor={tor} centroid=({c.x:.3f},{c.y:.3f},{c.z:.3f}) rad={rad*1000:.1f}mm d_nude={dn*1000:.1f}mm')
bm.free()
print('DIAG_DONE')
