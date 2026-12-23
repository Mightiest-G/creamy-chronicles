# B25 diag 2: the 3 shells are body + two eyeballs, not breasts.
# Look for aim-pose backfaces, camera-ray misses, weight jumps, and whether
# single-sided (backface culling) hides the triangles without opening holes.
# Does not save the blend. Args: src. Writes /tmp/b25/diag2/
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A=sys.argv[sys.argv.index('--')+1:]; SRC=A[0]
OUT=os.environ.get('B25OUT','/tmp/b25/diag2')
os.makedirs(OUT, exist_ok=True)
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices],np.float64)
NB=[[] for _ in range(nv)]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)

# region: breasts, upper chest, armpits, shoulders
reg=(R[:,2]>1.08)&(R[:,2]<1.40)&(np.abs(R[:,0])<0.28)&(R[:,1]>-0.12)
print('REG verts',int(reg.sum()))

VG={g.index:g.name for g in o.vertex_groups}
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
top=np.argmax(Wgt,axis=1)

# weight jumps on region edges
jumps=[]
for e in me.edges:
    a,b=e.vertices
    if not (reg[a] or reg[b]): continue
    tv=float(np.abs(Wgt[a]-Wgt[b]).sum()*0.5)
    if tv>=0.25:
        jumps.append((int(a),int(b),tv,bn[top[a]],bn[top[b]],float(np.linalg.norm(R[a]-R[b]))))
print('weight-jump edges TV>=0.25 in region',len(jumps))
if jumps:
    tvs=[t[2] for t in jumps]
    print('  TV p50/p90/max',[round(float(x),3) for x in np.percentile(tvs,[50,90,100])])
    # group by bone pair
    from collections import Counter
    c=Counter((min(t[3],t[4]), max(t[3],t[4])) for t in jumps)
    print('  top bone-pairs', c.most_common(8))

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
    print('POSE',act,'f',frame)
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)

def face_normals(P):
    N=np.zeros((len(me.polygons),3)); C=np.zeros((len(me.polygons),3)); area=np.zeros(len(me.polygons))
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        C[pi]=P[vs].mean(0)
        n=np.cross(P[vs[1]]-P[vs[0]], P[vs[2]]-P[vs[0]])
        ln=np.linalg.norm(n)
        area[pi]=0.5*ln
        N[pi]=n/ln if ln>1e-12 else 0
    return N,C,area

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
sc.render.resolution_x=800; sc.render.resolution_y=800

def place(target, offset, lens=55):
    t=Vector(target); off=Vector(offset)
    cam.data.lens=float(lens)
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()

def shoot(path, color='TEXTURE', cull=False):
    sh.color_type='TEXTURE' if color=='TEXTURE' else ('VERTEX' if color=='VERTEX' else 'SINGLE')
    if color=='SINGLE': sh.single_color=(0.8,0.62,0.5)
    sh.show_backface_culling=bool(cull)
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path,'cull',cull)

# vertex color: later
if 'bfcol' in me.color_attributes:
    me.color_attributes.remove(me.color_attributes['bfcol'])
ca=me.color_attributes.new(name='bfcol', type='FLOAT_COLOR', domain='POINT')

# camera-ray helper
faces=[tuple(p.vertices) for p in me.polygons]
def ray_grid(P, W=80, H=80):
    bvh=BVHTree.FromPolygons([tuple(p) for p in P], faces, epsilon=0.0)
    tr,tl,bl,br=cam.data.view_frame(scene=sc)
    origin=np.array(cam.location)
    N,C,area=face_normals(P)
    front=back=miss=0
    back_faces=set(); miss_px=[]
    for py in range(H):
        for px in range(W):
            su=(px+0.5)/W; sv=1.0-(py+0.5)/H
            vec=bl+(br-bl)*su+(tl-bl)*sv
            world=np.array(cam.matrix_world @ vec)
            direc=world-origin; nrm=np.linalg.norm(direc)
            if nrm<1e-12: continue
            direc=direc/nrm
            hit=bvh.ray_cast(Vector(origin), Vector(direc), 8.0)
            if not hit or hit[0] is None:
                miss+=1; miss_px.append((px,py)); continue
            loc,hn,fi,dist=hit
            if fi is None:
                miss+=1; continue
            # front if face normal points toward camera (dot(N, -direc) > 0)
            nd=float(np.dot(N[fi], -direc))
            if nd>=0:
                front+=1
            else:
                back+=1; back_faces.add(int(fi))
    return dict(front=front,back=back,miss=miss,back_faces=back_faces,miss_n=len(miss_px),n=W*H)

CAMS={
    'chestR': ((-0.08,-0.04,1.22),(-0.25,-0.55,0.10),55),
    'chestF': ((X0,-0.04,1.22),(0.0,-0.70,0.08),50),
    # game-like 3/4 (glTF cam (1.6,1.45,3.0) -> blender (1.6,-3.0,1.45) looking at hips+0.9)
    'camp': ((0.0,0.0,0.90),(1.6,-3.0,0.55),35),
}

clips={'rest':None,'idle':('idle',40),'aim':('aim',34),'fire':('fire',4),'walk':('walk',10),'run':('run',7)}

# analyse aim first in detail, then all clips with culling shots
for name,spec in clips.items():
    if spec is None: rest_pose()
    else: pose_clip(*spec)
    P=posed()
    # stretch of region faces
    N,C,area=face_normals(P)
    area0=face_normals(R)[2]
    chest_f=np.array([any(reg[v] for v in p.vertices) for p in me.polygons])
    ratio=np.divide(area, np.maximum(area0,1e-12))
    r=ratio[chest_f]
    print(f'{name} chest face area ratio p50/p90/p99/max',
          [round(float(x),2) for x in np.percentile(r,[50,90,99,100])],
          'faces <0.15 (slivers)',int((r<0.15).sum()),'faces >4x',int((r>4).sum()))

    # place chestR cam and ray grid
    place(*CAMS['chestR'])
    st=ray_grid(P, 100, 100)
    print(f'{name} chestR rays front/back/miss {st["front"]}/{st["back"]}/{st["miss"]}  of {st["n"]}  unique backfaces {len(st["back_faces"])}')
    place(*CAMS['camp'])
    stc=ray_grid(P, 80, 80)
    print(f'{name} camp   rays front/back/miss {stc["front"]}/{stc["back"]}/{stc["miss"]}  of {stc["n"]}  unique backfaces {len(stc["back_faces"])}')

    if name in ('aim','fire','idle','rest'):
        # color backfaces (from chestR) magenta, front khaki, rest grey
        cols=np.full((nv,4), (0.7,0.7,0.7,1.0), np.float32)
        # all region verts khaki
        cols[reg]=(0.75,0.55,0.40,1)
        for fi in st['back_faces']:
            for v in me.polygons[fi].vertices:
                cols[v]=(1.0,0.15,0.85,1)  # magenta backfaces
        ca.data.foreach_set('color', cols.ravel())
        me.color_attributes.active_color=ca
        place(*CAMS['chestR'])
        shoot(os.path.join(OUT,f'{name}_bfcol_chestR.png'), color='VERTEX', cull=False)
        shoot(os.path.join(OUT,f'{name}_tex_ds_chestR.png'), color='TEXTURE', cull=False)
        shoot(os.path.join(OUT,f'{name}_tex_ss_chestR.png'), color='TEXTURE', cull=True)
        shoot(os.path.join(OUT,f'{name}_clay_ds_chestR.png'), color='SINGLE', cull=False)
        shoot(os.path.join(OUT,f'{name}_clay_ss_chestR.png'), color='SINGLE', cull=True)
        place(*CAMS['chestF'])
        shoot(os.path.join(OUT,f'{name}_tex_ds_chestF.png'), color='TEXTURE', cull=False)
        shoot(os.path.join(OUT,f'{name}_tex_ss_chestF.png'), color='TEXTURE', cull=True)
        place(*CAMS['camp'])
        shoot(os.path.join(OUT,f'{name}_tex_ds_camp.png'), color='TEXTURE', cull=False)
        shoot(os.path.join(OUT,f'{name}_tex_ss_camp.png'), color='TEXTURE', cull=True)

print('DIAG2_DONE')
