"""M12.C — body albedo de-lit fill from restored flat skin, keep head island,
mild pore/noise to match head, matching soft areolae, mons/vulva repaint,
remove upper-chest specks, tone-match hands/wrist.
"""
import bpy, os, math, random
import numpy as np
from mathutils import Vector
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_c_src.blend')
TEX=os.path.join(WORK,'m12_c_basecolor.png')
OUT_TEX=os.path.join(WORK,'m12_c_basecolor.png')
OUT_BLEND=os.path.join(WORK,'m12_c.blend')
PRE=os.path.join(WORK,'preview')
os.makedirs(PRE, exist_ok=True)
SKIN=np.array([0.600, 0.369, 0.271], dtype=np.float32)
AREOLA=np.array([0.171, 0.059, 0.04], dtype=np.float32)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.C albedo / areolae / mons from A8 ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
me=body.data
# point the material image at our working tex (copy of M11)
img=None
for mat in me.materials:
    if not mat or not mat.use_nodes: continue
    for n in mat.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            img=n.image
            n.extension='EXTEND'
# load our png into that image
if img:
    img.filepath=TEX
    img.reload()
    img.pack()
    log(f'tex {img.name} {tuple(img.size)}')
else:
    log('WARNING no image node')

# classify faces by part
part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
def face_part(p):
    votes=defaultdict(float)
    for vi in p.vertices:
        v=me.vertices[vi]
        for g in v.groups:
            if g.group in part_idx:
                votes[part_idx[g.group]]+=g.weight
    return max(votes, key=votes.get) if votes else '_part_body'

# UV raster helpers (direct loop access, no foreach)
uv=me.uv_layers.active
W=H=2048
# load current pixels
# blender pixels are float 0-1, bottom-left origin, RGBA
px=np.zeros(W*H*4, dtype=np.float32)
img.pixels.foreach_get(px)
tex=px.reshape(H,W,4).copy()  # v=0 at bottom = row 0 if foreach is bottom-up
# In Blender, pixels are stored starting at bottom-left, so tex[0] is v=0. Good.
orig=tex.copy()
log(f'loaded tex shape={tex.shape}')

def uv_to_px(u,v):
    x=u*(W-1); y=v*(H-1)
    return x,y

def raster_mask(faces):
    mask=np.zeros((H,W), dtype=np.uint8)
    for p in faces:
        uvs=[]
        for li in p.loop_indices:
            uu,vv=uv.data[li].uv
            uvs.append((uu*(W-1), vv*(H-1)))
        if len(uvs)<3: continue
        # fan if n-gon
        for i in range(1, len(uvs)-1):
            tri=[uvs[0], uvs[i], uvs[i+1]]
            xs=[t[0] for t in tri]; ys=[t[1] for t in tri]
            x0=max(0,int(math.floor(min(xs)))); x1=min(W-1,int(math.ceil(max(xs))))
            y0=max(0,int(math.floor(min(ys)))); y1=min(H-1,int(math.ceil(max(ys))))
            if x1<x0 or y1<y0: continue
            (xA,yA),(xB,yB),(xC,yC)=tri
            den=(yB-yC)*(xA-xC)+(xC-xB)*(yA-yC)
            if abs(den)<1e-8: continue
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    wA=((yB-yC)*(x-xC)+(xC-xB)*(y-yC))/den
                    wB=((yC-yA)*(x-xC)+(xA-xC)*(y-yC))/den
                    wC=1-wA-wB
                    if wA>=-0.01 and wB>=-0.01 and wC>=-0.01:
                        mask[y,x]=1
    return mask

head_faces=[]; body_faces=[]; hand_faces=[]; cuff_faces=[]; crotch_faces=[]; breast_faces=[]
mw=body.matrix_world
for p in me.polygons:
    part=face_part(p)
    c=sum((mw@me.vertices[v].co for v in p.vertices), Vector())/len(p.vertices)
    if part=='_part_head':
        head_faces.append(p)
    elif part in ('_part_handL','_part_handR'):
        hand_faces.append(p)
    elif part=='_part_cuff':
        cuff_faces.append(p)
    else:
        body_faces.append(p)
        # crotch: mons/vulva
        if 0.48<=c.z<=0.57 and abs(c.x)<=0.06 and c.y> -0.02:
            crotch_faces.append(p)
        # breasts
        if 0.64<=c.z<=0.76 and abs(c.x)<=0.12 and c.y>0.04:
            breast_faces.append(p)
log(f'faces head={len(head_faces)} body={len(body_faces)} hand={len(hand_faces)} cuff={len(cuff_faces)} crotch={len(crotch_faces)} breast={len(breast_faces)}')

log('rasterizing head mask...')
m_head=raster_mask(head_faces)
log(f'  head texels={int(m_head.sum())}')
log('rasterizing body mask...')
m_body=raster_mask(body_faces)
log(f'  body texels={int(m_body.sum())}')
log('rasterizing hand+cuff mask...')
m_hand=raster_mask(hand_faces+cuff_faces)
log(f'  hand/cuff texels={int(m_hand.sum())}')
m_crotch=raster_mask(crotch_faces)
log(f'  crotch texels={int(m_crotch.sum())}')

# head skin stats (exclude very dark hair / very saturated lips)
head_pix=orig[:,:,:3][m_head.astype(bool)]
lum=0.2126*head_pix[:,0]+0.7152*head_pix[:,1]+0.0722*head_pix[:,2]
# mid skin: lum 0.20-0.55
skinish=head_pix[(lum>0.20)&(lum<0.55)]
if len(skinish)<100:
    skinish=head_pix
med=np.median(skinish, axis=0)
# high-pass std via 5x5 neighborhood on head region
# extract bbox
ys,xs=np.where(m_head)
if len(ys):
    sub=orig[max(0,ys.min()):ys.max()+1, max(0,xs.min()):xs.max()+1,:3]
    # box blur
    k=5
    ker=np.ones((k,k),dtype=np.float32)/(k*k)
    # simple separable blur with pad
    def blur3(a):
        from numpy.lib.stride_tricks import sliding_window_view
        # fallback manual
        out=a.copy()
        pad=np.pad(a, ((2,2),(2,2),(0,0)), mode='edge')
        acc=np.zeros_like(a)
        for dy in range(5):
            for dx in range(5):
                acc += pad[dy:dy+a.shape[0], dx:dx+a.shape[1]]
        return acc/25.0
    hp=sub-blur3(sub)
    # only skinish pixels in sub
    # std of highpass
    hp_std=float(np.std(hp))
else:
    hp_std=0.015
log(f'head skin median={tuple(round(float(x),3) for x in med)} hp_std={hp_std:.4f} n_skinish={len(skinish)}')
# use a slightly milder noise than head (pores subtle on body)
noise_std=min(0.025, max(0.008, hp_std*0.85))

# fill body texels (not head) with skin + noise
# deterministic noise from coordinates
rng_y,rng_x=np.indices((H,W))
# two-scale noise
def hash_noise(y,x,s):
    # value noise-ish
    n=np.sin(x*12.9898/s + y*78.233/s)*43758.5453
    return (n-np.floor(n)).astype(np.float32)
n1=(hash_noise(rng_y,rng_x,3.0)-0.5)
n2=(hash_noise(rng_y,rng_x,7.0)-0.5)
n3=(hash_noise(rng_y+17,rng_x+9,2.0)-0.5)
# slight channel independence
noise=np.stack([
    n1*1.0 + n2*0.5 + n3*0.3,
    n1*0.9 + n2*0.55 + n3*0.25,
    n1*0.8 + n2*0.5 + n3*0.2,
], axis=2).astype(np.float32)
noise *= noise_std
# slight warm variation
body_col = SKIN[None,None,:] + noise
body_col=np.clip(body_col, 0, 1)
# only write body & not head
write= (m_body==1) & (m_head==0)
# also fill unused body-adjacent? no, only used body texels
tex[write,:3]=body_col[write]
# cuff/hand: tone-match to same skin, keep slight existing if already skin-like; else fill
# hands were filled with wrist skin already; re-fill with same SKIN+softer noise so they match the new body
hand_write=(m_hand==1)&(m_head==0)
tex[hand_write,:3]=(SKIN[None,None,:]+noise*0.5)[hand_write]
n_write=int(write.sum())
log(f'filled body texels={n_write} hand/cuff={int(hand_write.sum())}')

# ----- areolae: matching pair, soft round -----
# find left/right breast tips (most +Y in each half)
def breast_tip(sign):
    best=None; by=-1e9
    for p in breast_faces:
        pts=[mw@me.vertices[v].co for v in p.vertices]
        c=sum(pts, Vector())/len(pts)
        if sign*c.x <= 0.01:  # left sign=-1 wants x<0
            if sign<0 and c.x> -0.01: continue
            if sign>0 and c.x<  0.01: continue
            if c.y>by:
                by=c.y; best=c
    return best
tipL=breast_tip(-1); tipR=breast_tip(1)
log(f'tips L={tuple(round(x,4) for x in tipL) if tipL else None} R={tuple(round(x,4) for x in tipR) if tipR else None}')
# equal radius ~ 20mm core, 32mm soft falloff (adult, not over-enlarged)
R_CORE=0.018; R_OUT=0.030
# areola color: blend MayaAreola toward skin so it's a soft brown, not a black stamp
# use a mid tone that still reads as areola
ARE=SKIN*0.42 + AREOLA*0.58
ARE=np.clip(ARE,0,1)
log(f'areola color={tuple(round(float(x),3) for x in ARE)}')

# rasterize breast faces, paint by 3D distance to the matching tip
# build a list of (pixel, 3d bary pos) for breast faces — could be heavy but breast face count is small
def paint_disk(faces, tip, color, r_core, r_out):
    if tip is None: return 0
    n=0
    for p in faces:
        pts=[mw@me.vertices[v].co for v in p.vertices]
        uvs=[tuple(uv.data[li].uv) for li in p.loop_indices]
        # only faces near this breast
        c=sum(pts, Vector())/len(pts)
        if (c-tip).length>r_out+0.03: continue
        # fan
        for i in range(1, len(pts)-1):
            tri_p=[pts[0], pts[i], pts[i+1]]
            tri_u=[uvs[0], uvs[i], uvs[i+1]]
            xs=[u*(W-1) for u,_ in tri_u]; ys=[v*(H-1) for _,v in tri_u]
            x0=max(0,int(math.floor(min(xs)))); x1=min(W-1,int(math.ceil(max(xs))))
            y0=max(0,int(math.floor(min(ys)))); y1=min(H-1,int(math.ceil(max(ys))))
            (xA,yA),(xB,yB),(xC,yC)=[(u*(W-1),v*(H-1)) for u,v in tri_u]
            den=(yB-yC)*(xA-xC)+(xC-xB)*(yA-yC)
            if abs(den)<1e-8: continue
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    if m_head[y,x]: continue
                    wA=((yB-yC)*(x-xC)+(xC-xB)*(y-yC))/den
                    wB=((yC-yA)*(x-xC)+(xA-xC)*(y-yC))/den
                    wC=1-wA-wB
                    if wA<-0.01 or wB<-0.01 or wC<-0.01: continue
                    pos=tri_p[0]*wA + tri_p[1]*wB + tri_p[2]*wC
                    d=(pos-tip).length
                    if d>=r_out: continue
                    if d<=r_core:
                        t=0.0
                    else:
                        t=(d-r_core)/(r_out-r_core)
                        t=t*t*(3-2*t)  # smoothstep
                    # mix areola -> current (already skin-filled) body color
                    base=tex[y,x,:3]
                    tex[y,x,:3]=(1-t)*color + t*base
                    n+=1
    return n

# only breast faces on each side
bfL=[p for p in breast_faces if (sum((mw@me.vertices[v].co for v in p.vertices),Vector())/len(p.vertices)).x<0]
bfR=[p for p in breast_faces if (sum((mw@me.vertices[v].co for v in p.vertices),Vector())/len(p.vertices)).x>0]
nL=paint_disk(bfL, tipL, ARE, R_CORE, R_OUT)
nR=paint_disk(bfR, tipR, ARE, R_CORE, R_OUT)
log(f'painted areola texels L={nL} R={nR}')

# ----- mons/vulva: clean skin, soft cleft, no purple-grey -----
# already filled with body skin; add a soft slightly darker midline cleft and ensure no leftover dark/purple
n_crotch=0
if crotch_faces:
    # midline is x=0, a shallow darker band
    for p in crotch_faces:
        pts=[mw@me.vertices[v].co for v in p.vertices]
        uvs=[tuple(uv.data[li].uv) for li in p.loop_indices]
        for i in range(1,len(pts)-1):
            tri_p=[pts[0],pts[i],pts[i+1]]
            tri_u=[uvs[0],uvs[i],uvs[i+1]]
            xs=[u*(W-1) for u,_ in tri_u]; ys=[v*(H-1) for _,v in tri_u]
            x0=max(0,int(math.floor(min(xs)))); x1=min(W-1,int(math.ceil(max(xs))))
            y0=max(0,int(math.floor(min(ys)))); y1=min(H-1,int(math.ceil(max(ys))))
            (xA,yA),(xB,yB),(xC,yC)=[(u*(W-1),v*(H-1)) for u,v in tri_u]
            den=(yB-yC)*(xA-xC)+(xC-xB)*(yA-yC)
            if abs(den)<1e-8: continue
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    if m_head[y,x]: continue
                    wA=((yB-yC)*(x-xC)+(xC-xB)*(y-yC))/den
                    wB=((yC-yA)*(x-xC)+(xA-xC)*(y-yC))/den
                    wC=1-wA-wB
                    if wA<-0.01 or wB<-0.01 or wC<-0.01: continue
                    pos=tri_p[0]*wA+tri_p[1]*wB+tri_p[2]*wC
                    # soft darker toward midline and slightly recessed (smaller y)
                    ax=abs(pos.x)
                    mid=max(0.0, 1.0-ax/0.018)
                    mid=mid*mid
                    # keep it a soft brown, not purple: scale skin uniformly
                    shade=1.0 - 0.18*mid
                    col=SKIN*shade
                    tex[y,x,:3]=col
                    n_crotch+=1
log(f'painted crotch texels={n_crotch}')

# ----- upper-chest dark specks: on body chest pixels, replace isolated dark -----
# chest region 3D: z 0.70-0.80, |x|<0.10, y>0
chest_faces=[p for p in body_faces if all(True for _ in [0]) and (
    (lambda c: 0.70<=c.z<=0.82 and abs(c.x)<=0.10 and c.y>0.00)(sum((mw@me.vertices[v].co for v in p.vertices),Vector())/len(p.vertices))
)]
m_chest=raster_mask(chest_faces)
# don't un-paint areolae: exclude pixels much darker than skin that form the areola disks — those are already painted
# specks are isolated dark pixels on the upper chest, not in the areola (areola is lower, z 0.66-0.73)
speck=0
ys,xs=np.where(m_chest==1)
lum=0.2126*tex[:,:,0]+0.7152*tex[:,:,1]+0.0722*tex[:,:,2]
skin_lum=float(0.2126*SKIN[0]+0.7152*SKIN[1]+0.0722*SKIN[2])
for y,x in zip(ys,xs):
    if m_head[y,x]: continue
    L=lum[y,x]
    if L > skin_lum*0.75: continue  # not dark
    # 5x5 neighborhood median lum
    y0,y1=max(0,y-2),min(H,y+3); x0,x1=max(0,x-2),min(W,x+3)
    neigh=lum[y0:y1,x0:x1]
    medL=float(np.median(neigh))
    if L < medL-0.08 or L < skin_lum*0.55:
        tex[y,x,:3]=SKIN
        speck+=1
log(f'replaced upper-chest dark specks={speck}')

# write back — blender pixels, v=0 at bottom, matches our tex[0]
tex=np.clip(tex,0,1)
# keep alpha 1
tex[:,:,3]=1
img.pixels.foreach_set(tex.reshape(-1))
img.filepath_raw=OUT_TEX
img.file_format='PNG'
img.save()
img.pack()
log(f'saved {OUT_TEX} size={os.path.getsize(OUT_TEX)}')

# previews textured
for o in list(bpy.data.objects):
    if o.type=='MESH' and o!=body: o.hide_render=True
    if o.type in {'LIGHT','CAMERA'} and o.name.startswith('m12'):
        bpy.data.objects.remove(o, do_unlink=True)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples=6
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=False
if sc.world is None:
    w=bpy.data.worlds.new('we'); sc.world=w
sc.world.color=(0.42,0.42,0.44)
L=bpy.data.objects.new('m12L', bpy.data.lights.new('m12L','SUN')); L.data.energy=3.0; L.rotation_euler=(0.8,0,2.5); sc.collection.objects.link(L)
L2=bpy.data.objects.new('m12L2', bpy.data.lights.new('m12L2','SUN')); L2.data.energy=1.1; L2.rotation_euler=(1.0,0,-0.8); sc.collection.objects.link(L2)
cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam')); sc.collection.objects.link(cam); sc.camera=cam

def clear_pose():
    for b in arm.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
def shot(path, tgt, off, lens=70, resy=700):
    sc.render.resolution_y=resy; sc.render.resolution_x=600 if resy==700 else resy
    clear_pose()
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log('  render '+os.path.basename(path))

shot(os.path.join(PRE,'c_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'c_chest.png'), (0,0.08,0.68),(0,0.70,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'c_crotch.png'), (0,-0.02,0.45),(0.08,0.34,-0.05), lens=50, resy=600)
shot(os.path.join(PRE,'c_side.png'), (0,0,0.90),(2.2,0.3,0.12))
shot(os.path.join(PRE,'c_back.png'), (0,0,0.90),(0,-2.55,0.12))

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
log(f'saved {OUT_BLEND}')
print('M12C_DONE')
