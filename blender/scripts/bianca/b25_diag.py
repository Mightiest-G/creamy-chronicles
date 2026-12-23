# B25 diagnosis: identify the 3 closed shells and test whether breasts / upper
# chest / armpit are a separate overlapping shell, or some other inner surface
# that opens in aim. Does not save the blend. Args: src. Writes /tmp/b25/diag/
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import defaultdict

A=sys.argv[sys.argv.index('--')+1:]; SRC=A[0]
OUT=os.environ.get('B25OUT','/tmp/b25/diag')
os.makedirs(OUT, exist_ok=True)
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices],np.float64)
print('MATS',[(i,m.name) for i,m in enumerate(me.materials)])
print('NVERTS',nv,'NPOLY',len(me.polygons))
mat_of=np.array([p.material_index for p in me.polygons],np.int32)
print('POLY_MATS', {int(k):int((mat_of==k).sum()) for k in np.unique(mat_of)})

# --- connected shells (edge-walk) ---
NB=[[] for _ in range(nv)]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)
lab=np.full(nv,-1,np.int32)
shells=[]
for s in range(nv):
    if lab[s]>=0: continue
    k=len(shells); st=[s]; vs=[]
    while st:
        i=st.pop()
        if lab[i]>=0: continue
        lab[i]=k; vs.append(i); st.extend(NB[i])
    shells.append(np.array(vs,np.int32))
print('NSHELLS',len(shells))

# faces per shell
face_shell=np.full(len(me.polygons),-1,np.int32)
for pi,p in enumerate(me.polygons):
    face_shell[pi]=lab[p.vertices[0]]

for k,vs in enumerate(shells):
    P=R[vs]
    mats={}
    for pi in np.where(face_shell==k)[0]:
        mats[int(mat_of[pi])]=mats.get(int(mat_of[pi]),0)+1
    print(f'SHELL {k}: verts {len(vs)} faces {int((face_shell==k).sum())} '
          f'bbox min {np.round(P.min(0),4)} max {np.round(P.max(0),4)} '
          f'centroid {np.round(P.mean(0),4)} extent_mm {np.round((P.max(0)-P.min(0))*1000,1)} '
          f'mats {mats}')
    # z band hint
    print(f'       z {P[:,2].min():.3f}-{P[:,2].max():.3f}  |x-X0| med {np.median(np.abs(P[:,0]-X0)):.4f}')

# save shell ids
np.savez(os.path.join(OUT,'shells.npz'), lab=lab, **{f'shell{k}':vs for k,vs in enumerate(shells)})

# --- overlap / interpenetration near breasts ---
# breast/chest/armpit box in rest
chest=(R[:,2]>1.05)&(R[:,2]<1.42)&(np.abs(R[:,0])<0.28)&(R[:,1]>-0.15)&(R[:,1]<0.12)
print('CHEST_BOX verts',int(chest.sum()),'by shell', {k:int((lab[chest]==k).sum()) for k in range(len(shells))})

# close vertex pairs that are not graph-neighbours (possible duplicate layers)
# only in chest box, same or different shells
chest_ids=np.where(chest)[0]
# grid hash
scale=250.0  # 4 mm bins
keys={}
for i in chest_ids:
    p=R[i]; key=tuple((p*scale).astype(int))
    keys.setdefault(key,[]).append(int(i))
# neighbor bins
pairs=[]  # (i,j,dist, graph? shell_i, shell_j)
seen=set()
ring1=[set(NB[i])|{i} for i in range(nv)]
# 3-ring for "same surface"
def grow(s, n=3):
    cur=set(s)
    for _ in range(n):
        nxt=set(cur)
        for i in cur:
            nxt.update(NB[i])
        cur=nxt
    return cur
# too expensive per vert; instead BFS distance cap
# use: if j not in 3-ring of i, count as non-local
rings3={}
for i in chest_ids:
    rings3[int(i)]=grow({int(i)},3)

for key,ids in keys.items():
    # include adjacent bins
    kx,ky,kz=key
    cand=[]
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            for dz in (-1,0,1):
                cand.extend(keys.get((kx+dx,ky+dy,kz+dz),[]))
    for a in ids:
        for b in cand:
            if b<=a: continue
            d=float(np.linalg.norm(R[a]-R[b]))
            if d>0.008: continue  # 8 mm
            if (a,b) in seen: continue
            seen.add((a,b))
            local=b in rings3[a]
            pairs.append((a,b,d,local,int(lab[a]),int(lab[b])))

nonlocal_pairs=[p for p in pairs if not p[3]]
print('CLOSE pairs in chest (<=8mm):',len(pairs),'non-local (outside 3-ring):',len(nonlocal_pairs))
if nonlocal_pairs:
    ds=np.array([p[2] for p in nonlocal_pairs])
    print('  non-local dist mm p10/p50/p90/min/max',[round(float(x)*1000,2) for x in list(np.percentile(ds,[10,50,90]))+[ds.min(),ds.max()]])
    # unique verts
    nl_verts=sorted(set([p[0] for p in nonlocal_pairs]+[p[1] for p in nonlocal_pairs]))
    print('  non-local unique verts',len(nl_verts),'shells', {k:int((lab[nl_verts]==k).sum()) for k in range(len(shells))})
    # show a few closest
    for a,b,d,loc,sa,sb in sorted(nonlocal_pairs, key=lambda t:t[2])[:15]:
        print(f'    v {a}–{b}  {d*1000:.2f} mm  shells {sa}/{sb}  rest {np.round(R[a],4)} / {np.round(R[b],4)}')

# --- self-intersection of chest faces: ray/BVH of breast region ---
# build BVH of all faces, then for chest faces check if they intersect non-neighbor faces
faces=[tuple(p.vertices) for p in me.polygons]
bvh=BVHTree.FromPolygons([tuple(p) for p in R], faces, epsilon=0.0)
# overlap test: for each chest face, Overlap with BVH? Blender BVH has overlap() between two trees.
# Instead: sample 4 points slightly along -N (inward) and +N (outward) from face centers;
# if a short inward ray immediately hits a *different* surface, there's a second layer.
Nface=np.zeros((len(me.polygons),3))
Cface=np.zeros((len(me.polygons),3))
for pi,p in enumerate(me.polygons):
    vs=list(p.vertices)
    Cface[pi]=R[vs].mean(0)
    n=np.cross(R[vs[1]]-R[vs[0]], R[vs[2]]-R[vs[0]])
    ln=np.linalg.norm(n); Nface[pi]= n/ln if ln>1e-12 else 0
# chest faces
chest_faces=np.where(np.array([any(chest[v] for v in p.vertices) for p in me.polygons]))[0]
print('CHEST faces',len(chest_faces))
inner_hits=[]; outer_hits=[]
face_verts=[set(p.vertices) for p in me.polygons]
for pi in chest_faces:
    n=Nface[pi]; c=Cface[pi]
    if np.linalg.norm(n)<0.5: continue
    # inward = -N (into the flesh)
    hit=bvh.ray_cast(Vector(c-n*0.0004), Vector(-n), 0.030)  # up to 30 mm inward
    if hit and hit[0] is not None:
        loc,hn,fi,dist=hit
        if fi is not None and fi!=pi and not (face_verts[fi] & face_verts[pi]):
            # not a shared-edge neighbor
            inner_hits.append((int(pi),int(fi),float(dist),int(face_shell[pi]),int(face_shell[fi])))
    hit=bvh.ray_cast(Vector(c+n*0.0004), Vector(n), 0.015)  # 15 mm outward
    if hit and hit[0] is not None:
        loc,hn,fi,dist=hit
        if fi is not None and fi!=pi and not (face_verts[fi] & face_verts[pi]):
            outer_hits.append((int(pi),int(fi),float(dist),int(face_shell[pi]),int(face_shell[fi])))
print('INWARD hits (other surface within 30mm)',len(inner_hits),
      'dist mm p50/p90/max', [round(float(x)*1000,1) for x in np.percentile([h[2] for h in inner_hits],[50,90,100])] if inner_hits else None,
      'cross-shell', sum(1 for h in inner_hits if h[3]!=h[4]))
print('OUTWARD hits (other surface within 15mm)',len(outer_hits),
      'dist mm p50/p90/max', [round(float(x)*1000,1) for x in np.percentile([h[2] for h in outer_hits],[50,90,100])] if outer_hits else None,
      'cross-shell', sum(1 for h in outer_hits if h[3]!=h[4]))
# cluster inward hits by location
if inner_hits:
    # print a few typical
    for h in sorted(inner_hits, key=lambda t:t[2])[:8]:
        pi,fi,d,sa,sb=h
        print(f'    inward face {pi}->{fi}  {d*1000:.1f} mm  shells {sa}/{sb}  mid {np.round(Cface[pi],4)}')

# --- doubleSided / materials ---
for i,m in enumerate(me.materials):
    print('MAT',i,m.name,'use_backface_culling',getattr(m,'use_backface_culling',None))
    if m.node_tree:
        # glTF extras / principled
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED':
                print('  principled', n.name)
    # blender 4 has m.use_backface_culling
    print('  blend',getattr(m,'blend_method',None),'shadow',getattr(m,'shadow_method',None))

# --- pose helpers ---
def rest_pose():
    if arm.animation_data:
        arm.animation_data.action=None
        for t in arm.animation_data.nla_tracks: t.mute=True
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    pb=arm.pose.bones['weapon_r']
    for k in list(pb.keys()):
        if str(k).startswith('corr'): pb[k]=0.0
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks: kb.value=0.0
    bpy.context.view_layer.update()
def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
    pb=arm.pose.bones['weapon_r']
    print(f'POSE {act} f{frame} corrs', {k:round(float(pb[k]),3) for k in pb.keys() if str(k).startswith('corr')})
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)

# In AIM, re-measure non-local close pairs and outward hits in the breast/armpit
pose_clip('aim', 34)
P=posed()
print('AIM posed chest bbox', np.round(P[chest].min(0),4), np.round(P[chest].max(0),4))

# close non-local pairs in aim
aim_nl=[]
for a,b,d0,loc,sa,sb in nonlocal_pairs:
    d=float(np.linalg.norm(P[a]-P[b]))
    aim_nl.append((a,b,d,d0,sa,sb))
if aim_nl:
    # how many opened (got farther) vs stayed
    opened=[t for t in aim_nl if t[2]>t[3]+0.002]
    print('AIM non-local pairs: n',len(aim_nl),
          'dist mm p50/p90/max rest', [round(float(x)*1000,1) for x in np.percentile([t[3] for t in aim_nl],[50,90,100])],
          'aim', [round(float(x)*1000,1) for x in np.percentile([t[2] for t in aim_nl],[50,90,100])],
          'opened >2mm',len(opened))
    for a,b,d,d0,sa,sb in sorted(opened, key=lambda t:-(t[2]-t[3]))[:10]:
        print(f'    OPEN v {a}–{b}  rest {d0*1000:.1f} -> aim {d*1000:.1f} mm  shells {sa}/{sb}  rest {np.round(R[a],4)}')

# weight comparison on non-local pairs (if they are two layers, weights may differ)
VG={g.index:g.name for g in o.vertex_groups}
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
# top bone per vert
top=np.argmax(Wgt,axis=1)
if nonlocal_pairs:
    diffs=[]
    for a,b,d,loc,sa,sb in nonlocal_pairs:
        # L1 weight difference
        diffs.append(float(np.abs(Wgt[a]-Wgt[b]).sum()*0.5))  # 0=identical, 1=disjoint
    print('weight TV (0=same,1=disjoint) on non-local pairs p50/p90/max',
          [round(float(x),3) for x in np.percentile(diffs,[50,90,100])])
    # if opened, their weight TV
    if aim_nl:
        op=opened if opened else []
        if op:
            tvs=[float(np.abs(Wgt[a]-Wgt[b]).sum()*0.5) for a,b,d,d0,sa,sb in op]
            print('  opened pairs weight TV p50/max', [round(float(x),3) for x in (np.median(tvs),max(tvs))])
            # bones
            for a,b,d,d0,sa,sb in op[:8]:
                ba,bb=bn[top[a]],bn[top[b]]
                print(f'    bones {a}:{ba}({Wgt[a,top[a]]:.2f}) vs {b}:{bb}({Wgt[b,top[b]]:.2f})')

# --- renders: each shell its own colour, rest + aim, body and chest cameras ---
# vertex color by shell
if 'shell_id' in me.color_attributes:
    me.color_attributes.remove(me.color_attributes['shell_id'])
ca=me.color_attributes.new(name='shell_id', type='FLOAT_COLOR', domain='POINT')
cols=np.zeros((nv,4),np.float32)
# distinct colours: main body khaki, shell1 red, shell2 blue (eyes likely)
palette=[(0.75,0.55,0.40,1),(0.95,0.15,0.10,1),(0.10,0.35,0.95,1),(0.10,0.85,0.25,1)]
for k,vs in enumerate(shells):
    cols[vs]=palette[k%len(palette)]
# also tint non-local chest verts bright yellow on the main shell so overlap is visible
if nonlocal_pairs:
    nl=np.array(sorted(set([p[0] for p in nonlocal_pairs]+[p[1] for p in nonlocal_pairs])))
    cols[nl]=(1.0,0.95,0.10,1)
ca.data.foreach_set('color', cols.ravel())
me.color_attributes.active_color=ca

# cameras
sc=bpy.context.scene
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)
cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sh.color_type='VERTEX'  # vertex colors
sc.render.resolution_x=800; sc.render.resolution_y=800

def shoot(target, offset, lens, path, color='VERTEX'):
    sh.color_type=color
    if color=='SINGLE':
        sh.single_color=(0.8,0.62,0.5)
    elif color=='TEXTURE':
        pass
    t=Vector(target); off=Vector(offset)
    cam.data.lens=float(lens)
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)

def shots(tag):
    # full body front + 3/4
    shoot((X0,0,0.90),(0,-2.2,0.15),50, os.path.join(OUT,f'{tag}_shell_front.png'))
    shoot((X0,0,0.90),(1.2,-1.8,0.2),50, os.path.join(OUT,f'{tag}_shell_34.png'))
    # chest close
    shoot((X0,-0.04,1.22),(0.0,-0.70,0.08),50, os.path.join(OUT,f'{tag}_shell_chestF.png'))
    shoot((-0.08,-0.04,1.22),(-0.25,-0.55,0.10),55, os.path.join(OUT,f'{tag}_shell_chestR.png'))
    shoot((0.05,-0.04,1.22),(0.25,-0.55,0.10),55, os.path.join(OUT,f'{tag}_shell_chestL.png'))
    # head (if shells are eyes)
    shoot((X0,0.0,1.52),(0.0,-0.45,0.05),70, os.path.join(OUT,f'{tag}_shell_head.png'))

rest_pose()
shots('rest')
pose_clip('aim',34)
shots('aim')
# also a textured aim chest for comparison
pose_clip('aim',34)
shoot((-0.08,-0.04,1.22),(-0.25,-0.55,0.10),55, os.path.join(OUT,'aim_tex_chestR.png'), color='TEXTURE')
shoot((X0,-0.04,1.22),(0.0,-0.70,0.08),50, os.path.join(OUT,'aim_tex_chestF.png'), color='TEXTURE')
# clay
shoot((-0.08,-0.04,1.22),(-0.25,-0.55,0.10),55, os.path.join(OUT,'aim_clay_chestR.png'), color='SINGLE')

# isolate-hide renders: show only each small shell over a dim body? already colored.
print('DIAG_DONE')
