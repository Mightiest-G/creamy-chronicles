# B24 diagnosis: locate the inner-thigh pit (geometry) and sample UVs/materials/normals
# of the lavender shoulder/armpit faces in rest, idle, and aim.
# Does not save the blend. Args: src. Writes /tmp/b24/diag/
import bpy,sys,os,numpy as np
from mathutils import Vector

A=sys.argv[sys.argv.index('--')+1:]; SRC=A[0]
OUT=os.environ.get('B24OUT','/tmp/b24/diag')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
print('MATS',[(i,m.name) for i,m in enumerate(me.materials)])
print('SLOTS', len(me.materials))
print('KEYS',[kb.name for kb in me.shape_keys.key_blocks])
print('VCOLS',[d.name for d in me.color_attributes])
print('UVLAYERS',[u.name for u in me.uv_layers])
# material per poly
me.calc_loop_triangles()
matc={}
for p in me.polygons:
    matc[p.material_index]=matc.get(p.material_index,0)+1
print('POLY_MATS',matc)
print('NVERTS',len(me.vertices),'NPOLY',len(me.polygons),'NTRIS',len(me.loop_triangles))

X0=-0.0195
R=np.array([v.co[:] for v in me.vertices],np.float64)
print('REST bbox', R.min(0), R.max(0))

# --- shape key deltas at inner thigh ---
if me.shape_keys:
    basis=np.array([v.co[:] for v in me.shape_keys.key_blocks['Basis'].data],np.float64)
    for kb in me.shape_keys.key_blocks:
        if kb.name=='Basis': continue
        D=np.array([v.co[:] for v in kb.data],np.float64)-basis
        mag=np.linalg.norm(D,axis=1)
        print('KEY',kb.name,'moved',int((mag>1e-5).sum()),'max mm',round(float(mag.max())*1000,2))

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
    print(f'POSE {act} f{frame} corrs', {k:round(float(pb[k]),3) for k in pb.keys() if str(k).startswith('corr')},
          'keys', {kb.name:round(kb.value,3) for kb in me.shape_keys.key_blocks if kb.value>1e-4})

def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(len(me.vertices)*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)

def get_cam():
    sc=bpy.context.scene
    cam=sc.camera
    if cam is None or cam.name!='b24c':
        for ob in list(bpy.data.objects):
            if ob.type=='CAMERA':
                bpy.data.objects.remove(ob, do_unlink=True)
        cam=bpy.data.objects.new('b24c', bpy.data.cameras.new('b24c'))
        sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
    return sc, cam

def setup_wb(tex=False, w=800, h=800):
    sc,cam=get_cam()
    sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading
    sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
    if tex: sh.color_type='TEXTURE'
    else:
        sh.color_type='SINGLE'; sh.single_color=(0.8,0.62,0.5)
    sc.render.resolution_x=w; sc.render.resolution_y=h
    return sc, cam

def shoot(cam, sc, target, offset, lens, path):
    t=Vector(target); off=Vector(offset)
    cam.data.lens=float(lens)
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER', path)

# neighbors
NB=[[] for _ in range(len(me.vertices))]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)

# --- PIT: concave inner-thigh verts ---
# inner thigh below groin: z 0.52-0.68, near midline, slightly front
# concavity: vert is deeper than one-ring mean along its normal
N=np.zeros((len(me.vertices),3),np.float64)
for p in me.polygons:
    n=np.array(p.normal)
    for v in p.vertices:
        N[v]+=n
N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
# laplacian residual (mean neighbor - vert); inward if dot with normal < 0
lap=np.zeros((len(R),3))
for i,nb in enumerate(NB):
    if nb: lap[i]=R[nb].mean(0)-R[i]
inward=-np.einsum('ij,ij->i', lap, N)  # positive = vert is outward of ring? 
# If neighbors average is outside (along +N) relative to vert, vert is concave (pit).
# lap = mean(nb)-vert; lap·N > 0 means neighbors are more along +N than vert, so vert is recessed (pit).
pitness=np.einsum('ij,ij->i', lap, N)

# region both inner thighs
reg=(np.abs(R[:,0]-X0)<0.08)&(R[:,2]>0.52)&(R[:,2]<0.70)&(R[:,1]<0.06)
print('THIGH_REG',int(reg.sum()),'pitness p50/p90/p99/max',
      [round(float(x)*1000,3) for x in np.percentile(pitness[reg],[50,90,99,100])])
# strongest pits
idx=np.where(reg)[0]
order=idx[np.argsort(-pitness[idx])]
print('TOP PIT verts (rest):')
for i in order[:20]:
    print('  v',int(i),'co',np.round(R[i],4),'pitness mm',round(float(pitness[i])*1000,2),
          'side', 'L' if R[i,0]>X0 else 'R')

# also check idle (corr_idle_front on)
rest_pose()
pose_clip('idle', 40)
P=posed()
# compute pitness in posed space too
Ntmp=N  # rest normals approx
lapP=np.zeros_like(P)
for i,nb in enumerate(NB):
    if nb: lapP[i]=P[nb].mean(0)-P[i]
# posed normals roughly from rest? better recompute later
pitP=np.einsum('ij,ij->i', lapP, N)
print('IDLE THIGH pitness p50/p90/p99/max',[round(float(x)*1000,3) for x in np.percentile(pitP[reg],[50,90,99,100])])
orderP=idx[np.argsort(-pitP[idx])]
print('TOP PIT verts (idle):')
for i in orderP[:20]:
    print('  v',int(i),'rest',np.round(R[i],4),'idle',np.round(P[i],4),'pitness mm',round(float(pitP[i])*1000,2),
          'side', 'L' if R[i,0]>X0 else 'R')

# corr_idle_front deltas in the region
kb=me.shape_keys.key_blocks['corr_idle_front']
D=np.array([v.co[:] for v in kb.data],np.float64)-basis
print('corr_idle_front in thigh reg: moved',int((np.linalg.norm(D[reg],axis=1)>1e-5).sum()),
      'max mm',round(float(np.linalg.norm(D[reg],axis=1).max())*1000,2))

# mid-thigh gap at several z (rest)
def gap_at(z, half=0.008):
    sl=(np.abs(R[:,2]-z)<half)
    L=R[sl&(R[:,0]>X0)]; Rr=R[sl&(R[:,0]<X0)]
    if not len(L) or not len(Rr): return None
    # min x distance across plane
    # simpler: min L.x - max R.x? not quite. closest pair in y-z
    d=1e9
    for p in L:
        dd=np.linalg.norm((Rr-p)[:,[0,1]],axis=1).min()  # x,y (ignore z)
        # actually use 3d
        dd=np.linalg.norm(Rr-p,axis=1).min()
        if dd<d: d=dd
    return d
print('REST gap mm at z 0.66/0.64/0.60/0.58/0.56',
      [None if gap_at(z) is None else round(gap_at(z)*1000,1) for z in (0.66,0.64,0.60,0.58,0.56)])

# --- LAVENDER / shoulder+chest UV diagnosis ---
# load albedo (blender pixels, v=0 at bottom)
img=None
mat=me.materials[0]
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name:
        img=n.image; break
print('ALBEDO', img.name if img else None, tuple(img.size) if img else None)
W_,H_=img.size
px=np.empty(W_*H_*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H_,W_,4)
lum=(px[...,:3]@np.array([0.3,0.59,0.11],np.float32))
# also hue-ish: grey if chroma low
chroma=px[...,:3].max(-1)-px[...,:3].min(-1)

uv=np.zeros(len(me.loops)*2,np.float32)
me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv=uv.reshape(-1,2)
loop_v=np.array([l.vertex_index for l in me.loops],np.int32)

def sample_uv(u,v):
    # blender: v=0 at bottom
    xs=np.clip((u*W_).astype(int),0,W_-1)
    ys=np.clip((v*H_).astype(int),0,H_-1)
    return lum[ys,xs], chroma[ys,xs], px[ys,xs,:3]

# faces in shoulder / upper chest / breast / armpit (rest)
# RightArm rest ~ [-0.113, 0.035, 1.291], chest z 1.10-1.38
sh_reg=(R[:,2]>1.05)&(R[:,2]<1.45)
# tighter: upper chest + shoulders + breast tops
sh_verts=np.where(sh_reg)[0]

# per-triangle: UV box, lum, material, flipped? area, rest normal
# also UV diameter (padding / atlas jumps)
print('--- face UV/albedo in shoulder-chest ---')
# classify faces whose 3 verts are in a broader box
rows=[]
for t in me.loop_triangles:
    vs=list(t.vertices)
    if not any(sh_reg[v] for v in vs):
        continue
    if sum(sh_reg[v] for v in vs)<2:
        continue
    uvs=uv[list(t.loops)]
    diam=float(np.linalg.norm(uvs.max(0)-uvs.min(0)))
    uc,vc=uvs.mean(0)
    sl,sc,col=sample_uv(np.array([uc]),np.array([vc]))
    # samples at 3 verts too
    sl3,sc3,col3=sample_uv(uvs[:,0],uvs[:,1])
    mid=R[vs].mean(0)
    n=np.array(t.normal)
    # backface-ish if normal points back (+Y in blender rest is back)
    rows.append((t.index, t.material_index, diam, float(sl[0]), float(sc[0]),
                 float(sl3.min()), mid, n, vs, uvs, float(t.area)))

# summarize
lums=np.array([r[3] for r in rows])
diams=np.array([r[2] for r in rows])
mats=np.array([r[1] for r in rows])
print('shoulder-chest tris',len(rows),'mat counts', {int(k):int((mats==k).sum()) for k in np.unique(mats)})
print('lum p0/p5/p50/p95/p100', [round(float(x),3) for x in np.percentile(lums,[0,5,50,95,100])])
print('diam p50/p95/p99/max', [round(float(x),4) for x in np.percentile(diams,[50,95,99,100])])
print('lum<0.30',int((lums<0.30).sum()),'lum<0.36',int((lums<0.36).sum()),'lum<0.40',int((lums<0.40).sum()),
      'chroma from mean will print below')

# list outlier faces: dark, grey, huge UV, or non-skin material
print('OUTLIER faces (dark or huge UV or wrong mat):')
nprint=0
for r in rows:
    ti,mi,diam,sl,sc,slmin,mid,n,vs,uvs,area=r
    bad=(sl<0.38) or (diam>0.08) or (mi!=0) or (slmin<0.30)
    if not bad: continue
    nprint+=1
    if nprint<=40:
        print('  tri',ti,'mat',mi,'diam',round(diam,4),'lum',round(sl,3),'lummin',round(slmin,3),
              'chroma',round(sc,3),'mid',np.round(mid,3),'n',np.round(n,3),'area',round(area,6),
              'uv',np.round(uvs,3))
print('  total outliers',nprint)

# also specifically: faces whose UV lands in a low-lum or low-chroma-but-not-skin region
# skin is ~0.427 lum, chroma around the brown (r>g>b)
# padding often black or a constant
# save a UV overlay of shoulder verts
# rest-space left vs right
print('--- left vs right shoulder lum ---')
for name,mask in [
    ('R_chest', (R[:,0]<X0)&(R[:,0]>X0-0.18)&(R[:,2]>1.12)&(R[:,2]<1.40)&(np.abs(R[:,1])<0.12)),
    ('L_chest', (R[:,0]>X0)&(R[:,0]<X0+0.18)&(R[:,2]>1.12)&(R[:,2]<1.40)&(np.abs(R[:,1])<0.12)),
    ('R_breast', (R[:,0]<X0)&(R[:,0]>X0-0.16)&(R[:,2]>1.14)&(R[:,2]<1.32)&(R[:,1]<0.02)),
    ('R_shoulder', (R[:,0]<X0-0.02)&(R[:,2]>1.28)&(R[:,2]<1.42)&(np.abs(R[:,1])<0.10)),
    ('L_shoulder', (R[:,0]>X0+0.02)&(R[:,2]>1.28)&(R[:,2]<1.42)&(np.abs(R[:,1])<0.10)),
]:
    ids=np.where(mask)[0]
    # loops of those verts
    sel=np.zeros(len(me.vertices),bool); sel[ids]=True
    loops=np.where(sel[loop_v])[0]
    if not len(loops):
        print(name,'no loops'); continue
    sl,sc,col=sample_uv(uv[loops,0],uv[loops,1])
    print(name,'verts',len(ids),'loops',len(loops),'lum min/p10/med/p90',
          [round(float(x),3) for x in np.percentile(sl,[0,10,50,90])],
          'n lum<0.36',int((sl<0.36).sum()),'uv box',uv[loops].min(0),uv[loops].max(0))

# inverted normals? compare face normal to area-weighted vertex or to neighbor
# Blender calc_normals vs face winding
flipped=0
for t in me.loop_triangles:
    vs=list(t.vertices)
    a,b,c=R[vs]
    cw=np.cross(b-a,c-a)
    if np.dot(cw, t.normal)<0:
        flipped+=1
print('winding vs stored normal flipped tris',flipped,'/',len(me.loop_triangles))

# shade-flat in shoulder/breast?
flat=0; flat_sh=0
for p in me.polygons:
    if not p.use_smooth:
        flat+=1
        mid=R[list(p.vertices)].mean(0)
        if mid[2]>1.05: flat_sh+=1
print('shade-flat polys',flat,'of which z>1.05',flat_sh)

# sharp edges
try:
    sharp=sum(1 for e in me.edges if e.use_edge_sharp)
except Exception:
    sharp=-1
print('sharp edges',sharp)

# --- renders: rest + idle + aim, shoulders and thigh pit ---
# first rest
rest_pose()
# pit centroid from top pit verts
pit_ids=order[:30]
pit_c=tuple(map(float, R[pit_ids].mean(0)))
print('PIT centroid rest',pit_c)
# also a centroid of the single worst cluster (same side as the worst vert)
worst=order[0]
side_sign=1 if R[worst,0]>X0 else -1
cluster=[i for i in order[:80] if (R[i,0]-X0)*side_sign>0 and abs(R[i,2]-R[worst,2])<0.06]
clus_c=tuple(map(float, R[cluster].mean(0)))
print('PIT cluster n',len(cluster),'centroid',clus_c,'side', 'L' if side_sign>0 else 'R','worst',int(worst),R[worst])

cams_pit=[
    ('pit_front', clus_c, (0.0, -0.35, 0.04), 90),
    ('pit_oblique', clus_c, (0.12*side_sign, -0.30, 0.03), 90),
    ('pit_tight', clus_c, (0.02*side_sign, -0.22, 0.02), 110),
    ('crease', (-0.02, 0.0, 0.64), (0, -0.55, 0.05), 70),
]
# shoulder cams in rest
sh_c= (-0.08, 0.0, 1.28)
cams_sh=[
    ('sh_front', (X0, -0.02, 1.26), (0.0, -0.70, 0.05), 70),
    ('sh_R', (-0.08, -0.02, 1.26), (-0.15, -0.50, 0.05), 80),
    ('sh_L', (0.05, -0.02, 1.26), (0.15, -0.50, 0.05), 80),
    ('breast_R', (-0.10, -0.06, 1.22), (0.05, -0.40, 0.02), 90),
]
for tag,tex in (('tex',True),('clay',False)):
    sc,cam=setup_wb(tex)
    for name,tgt,off,lens in cams_pit+cams_sh:
        shoot(cam,sc,tgt,off,lens,os.path.join(OUT,f'rest_{tag}_{name}.png'))

# idle already posed; re-pose to be sure
pose_clip('idle',40)
P=posed()
clus_c_i=tuple(map(float, P[cluster].mean(0)))
print('PIT cluster idle centroid',clus_c_i)
cams_pit_i=[
    ('pit_front', clus_c_i, (0.0, -0.35, 0.04), 90),
    ('pit_oblique', clus_c_i, (0.12*side_sign, -0.30, 0.03), 90),
    ('pit_tight', clus_c_i, (0.02*side_sign, -0.22, 0.02), 110),
    ('crease', (float(P[idx].mean(0)[0]), -0.02, 0.64), (0, -0.55, 0.05), 70),
]
# idle shoulders
sh_i=tuple(map(float, P[sh_reg].mean(0)))
cams_sh_i=[
    ('sh_front', (float(P[:,0].mean()), -0.02, 1.22), (0.0, -0.70, 0.08), 70),
    ('sh_R', (float(P[(R[:,0]<X0)&sh_reg].mean(0)[0]), -0.02, 1.22), (-0.20, -0.50, 0.08), 80),
    ('sh_L', (float(P[(R[:,0]>X0)&sh_reg].mean(0)[0]), -0.02, 1.22), (0.20, -0.50, 0.08), 80),
]
for tag,tex in (('tex',True),('clay',False)):
    sc,cam=setup_wb(tex)
    for name,tgt,off,lens in cams_pit_i+cams_sh_i:
        shoot(cam,sc,tgt,off,lens,os.path.join(OUT,f'idle_{tag}_{name}.png'))

# aim
pose_clip('aim',34)
P=posed()
# right breast / pit area posed
rsh=(R[:,0]<X0)&(R[:,2]>1.10)&(R[:,2]<1.40)
cR=tuple(map(float, P[rsh].mean(0)))
print('AIM right-chest centroid',cR)
cams_aim=[
    ('body', (cR[0], 0.0, 1.05), (0.35, -1.1, 0.15), 70),
    ('sh_R', cR, (0.25, -0.55, 0.08), 80),
    ('pit', cR, (0.20, -0.40, 0.05), 90),
    ('breast', tuple(map(float, P[(R[:,0]<X0)&(R[:,2]>1.14)&(R[:,2]<1.32)&(R[:,1]<0.0)].mean(0))),
     (0.10, -0.40, 0.02), 90),
]
for tag,tex in (('tex',True),('clay',False)):
    sc,cam=setup_wb(tex)
    for name,tgt,off,lens in cams_aim:
        shoot(cam,sc,tgt,off,lens,os.path.join(OUT,f'aim_{tag}_{name}.png'))

# dump a UV scatter of outlier loops onto albedo crop
np.savez(os.path.join(OUT,'pit_ids.npz'), order=order[:80], cluster=np.array(cluster), worst=worst, side_sign=side_sign, R=R)
print('DIAG_DONE')
