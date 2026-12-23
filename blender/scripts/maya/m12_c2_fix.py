"""C2: paint matching soft areolae, tighten mons, dilate body fill to cover UV-seam leftover bake."""
import bpy, os, math
import numpy as np
from mathutils import Vector
from collections import defaultdict

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
WORK='/workspace/project2/maya_repair/work/m12'
SRC=os.path.join(WORK,'m12_c.blend')
TEX=os.path.join(WORK,'m12_c_basecolor.png')
OUT_BLEND=os.path.join(WORK,'m12_c.blend')
PRE=os.path.join(WORK,'preview')
SKIN=np.array([0.600, 0.369, 0.271], dtype=np.float32)
AREOLA=np.array([0.171, 0.059, 0.04], dtype=np.float32)
ARE=np.clip(SKIN*0.42 + AREOLA*0.58, 0, 1)

def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')
with open(LOG,'a') as f: f.write('\n--- M12.C2 areolae + mons tighten + seam dilate ---\n')

bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_maya']
arm=bpy.data.objects['Armature']
me=body.data
mw=body.matrix_world
img=None
for mat in me.materials:
    if not mat or not mat.use_nodes: continue
    for n in mat.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            img=n.image
            n.extension='EXTEND'
# reload from disk png we saved
img.unpack(method='WRITE_ORIGINAL') if img.packed_file else None
img.filepath=TEX
img.reload()
W,H=img.size
px=np.zeros(W*H*4, dtype=np.float32)
img.pixels.foreach_get(px)
tex=px.reshape(H,W,4).copy()
uv=me.uv_layers.active
log(f'tex {W}x{H} areola_col={tuple(round(float(x),3) for x in ARE)}')

part_idx={g.index:g.name for g in body.vertex_groups if g.name.startswith('_part')}
def face_part(p):
    votes=defaultdict(float)
    for vi in p.vertices:
        for g in me.vertices[vi].groups:
            if g.group in part_idx:
                votes[part_idx[g.group]]+=g.weight
    return max(votes, key=votes.get) if votes else '_part_body'

def raster_mask(faces):
    mask=np.zeros((H,W), dtype=np.uint8)
    for p in faces:
        uvs=[(uv.data[li].uv[0]*(W-1), uv.data[li].uv[1]*(H-1)) for li in p.loop_indices]
        if len(uvs)<3: continue
        for i in range(1,len(uvs)-1):
            tri=[uvs[0],uvs[i],uvs[i+1]]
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

head_faces=[]; body_faces=[]; crotch_faces=[]
for p in me.polygons:
    part=face_part(p)
    c=sum((mw@me.vertices[v].co for v in p.vertices), Vector())/len(p.vertices)
    if part=='_part_head':
        head_faces.append(p)
    elif part in ('_part_handL','_part_handR','_part_cuff'):
        pass
    else:
        body_faces.append(p)
        # tighter crotch: only the mons/vulva mound, not inner thighs
        if 0.495<=c.z<=0.555 and abs(c.x)<=0.035 and c.y>=-0.005:
            crotch_faces.append(p)
m_head=raster_mask(head_faces)
m_body=raster_mask(body_faces)
# dilate body 2 px, fill leftover seam texels that still hold old bake
from numpy import maximum
dil=m_body.copy()
dil[1:,:]|=m_body[:-1,:]; dil[:-1,:]|=m_body[1:,:]
dil[:,1:]|=m_body[:,:-1]; dil[:,:-1]|=m_body[:,1:]
dil[1:,1:]|=m_body[:-1,:-1]; dil[:-1,:-1]|=m_body[1:,1:]
dil[1:,:-1]|=m_body[:-1,1:]; dil[:-1,1:]|=m_body[1:,:-1]
seam=(dil==1)&(m_body==0)&(m_head==0)
# only overwrite if the leftover is darker than skin (old bake bands at seams)
lum=0.2126*tex[:,:,0]+0.7152*tex[:,:,1]+0.0722*tex[:,:,2]
skin_lum=float(0.2126*SKIN[0]+0.7152*SKIN[1]+0.0722*SKIN[2])
dark_seam=seam & (lum < skin_lum*0.85)
tex[dark_seam,:3]=SKIN
log(f'seam-dilate filled {int(dark_seam.sum())} leftover dark texels')

# ----- breast tips: most +Y vert per side in breast bbox -----
tips={'L':None,'R':None}; tipy={'L':-1e9,'R':-1e9}
# also collect verts
for v in me.vertices:
    p=mw@v.co
    if not (0.62<=p.z<=0.78 and 0.02<=abs(p.x)<=0.16 and p.y>0.04): continue
    side='L' if p.x<0 else 'R'
    if p.y>tipy[side]:
        tipy[side]=p.y; tips[side]=p.copy()
log(f"tips L={tuple(round(x,4) for x in tips['L']) if tips['L'] else None} "
    f"R={tuple(round(x,4) for x in tips['R']) if tips['R'] else None}")

# reset any previous failed/partial areola by filling breast-front texels near tips back to skin first? 
# current tex has no areola. just paint.
R_CORE=0.012; R_OUT=0.022
NIPPLE_R=0.0045
NIPPLE=np.clip(ARE*0.75 + np.array([0.05,0.01,0.01]),0,1)

def paint_disk(tip, sign):
    if tip is None: return 0
    n=0
    for p in body_faces:
        pts=[mw@me.vertices[v].co for v in p.vertices]
        c=sum(pts, Vector())/len(pts)
        if sign*c.x<=0: continue
        if (c-tip).length>R_OUT+0.04: continue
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
                    d=(pos-tip).length
                    if d>=R_OUT: continue
                    base=SKIN if not (0.2126*tex[y,x,0]+0.7152*tex[y,x,1]+0.0722*tex[y,x,2] < skin_lum*0.5) else tex[y,x,:3]
                    # prefer blending toward current (skin+noise)
                    base=tex[y,x,:3]
                    if d<=NIPPLE_R:
                        t=d/NIPPLE_R
                        t=t*t*(3-2*t)
                        col=(1-t)*NIPPLE + t*ARE
                    elif d<=R_CORE:
                        col=ARE
                    else:
                        t=(d-R_CORE)/(R_OUT-R_CORE)
                        t=t*t*(3-2*t)
                        col=(1-t)*ARE + t*base
                    tex[y,x,:3]=col
                    n+=1
    return n

nL=paint_disk(tips['L'], -1)
nR=paint_disk(tips['R'], +1)
log(f'painted areola texels L={nL} R={nR}')

# ----- mons: first reset previous wide paint to skin, then tight cleft only -----
# previous crotch used 0.48-0.57, |x|<=0.06 — reset that region to skin
old_crotch=[]
for p in body_faces:
    c=sum((mw@me.vertices[v].co for v in p.vertices), Vector())/len(p.vertices)
    if 0.47<=c.z<=0.57 and abs(c.x)<=0.07 and c.y>=-0.03:
        old_crotch.append(p)
m_old=raster_mask(old_crotch)
reset=(m_old==1)&(m_head==0)
tex[reset,:3]=SKIN
log(f'reset prior crotch texels={int(reset.sum())} tight faces={len(crotch_faces)}')

n_crotch=0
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
                ax=abs(pos.x)
                # tight 7 mm half-width, stronger only in the inner 3 mm
                if ax>0.009: 
                    tex[y,x,:3]=SKIN
                    continue
                t=1.0-ax/0.009
                t=t*t
                shade=1.0 - 0.16*t
                tex[y,x,:3]=SKIN*shade
                n_crotch+=1
log(f'tight crotch shaded texels={n_crotch}')

tex=np.clip(tex,0,1); tex[:,:,3]=1
img.pixels.foreach_set(tex.reshape(-1))
# save via numpy to avoid packed-path errors
try:
    import bpy_extras
except Exception:
    pass
# write raw png with image
# unpack first if packed
if img.packed_file:
    try: img.unpack(method='WRITE_ORIGINAL')
    except Exception as e: log(f'unpack warn {e}')
img.filepath_raw=TEX
img.file_format='PNG'
try:
    img.save()
except Exception as e:
    log(f'img.save warn {e}')
    # fallback PIL
    from PIL import Image
    # blender is bottom-up, PIL is top-down
    arr=(np.clip(tex[::-1,:,:3],0,1)*255).astype(np.uint8)
    Image.fromarray(arr,'RGB').save(TEX)
    log('saved via PIL')
# pack from disk
img.filepath=TEX
img.reload()
img.pack()
log(f'saved {TEX} size={os.path.getsize(TEX)}')

# previews
for o in list(bpy.data.objects):
    if o.type=='MESH' and o!=body: o.hide_render=True
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples=6
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
if sc.world is None:
    w=bpy.data.worlds.new('we'); sc.world=w
sc.world.color=(0.42,0.42,0.44)
# reuse lights/cam if present
cam=bpy.data.objects.get('m12cam')
if cam is None:
    cam=bpy.data.objects.new('m12cam', bpy.data.cameras.new('m12cam')); sc.collection.objects.link(cam)
sc.camera=cam
if 'm12L' not in bpy.data.objects:
    L=bpy.data.objects.new('m12L', bpy.data.lights.new('m12L','SUN')); L.data.energy=3.0; L.rotation_euler=(0.8,0,2.5); sc.collection.objects.link(L)
    L2=bpy.data.objects.new('m12L2', bpy.data.lights.new('m12L2','SUN')); L2.data.energy=1.1; L2.rotation_euler=(1.0,0,-0.8); sc.collection.objects.link(L2)

def clear_pose():
    for b in arm.pose.bones:
        b.rotation_mode='XYZ'; b.rotation_euler=(0,0,0); b.location=(0,0,0); b.scale=(1,1,1)
def shot(path, tgt, off, lens=70, resy=700, resx=600):
    sc.render.resolution_y=resy; sc.render.resolution_x=resx
    clear_pose(); bpy.context.view_layer.update()
    cam.data.lens=lens
    t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    log('  render '+os.path.basename(path))

shot(os.path.join(PRE,'c2_front.png'), (0,0,0.90),(0,2.55,0.12))
shot(os.path.join(PRE,'c2_chest.png'), (0,0.08,0.68),(0,0.70,0.10), lens=50, resy=600)
shot(os.path.join(PRE,'c2_crotch.png'), (0,-0.02,0.45),(0.08,0.34,-0.05), lens=50, resy=600)
# slightly lower chest to see areolae on the underside of the breasts too
shot(os.path.join(PRE,'c2_chest_low.png'), (0,0.10,0.64),(0,0.55,0.02), lens=50, resy=600)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
log(f'saved {OUT_BLEND}')
print('M12C2_DONE')
