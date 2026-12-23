# Round-2 before/after sheet of the 4 fixes -> proof/fixes_before_after_r2.png (+_small)
from PIL import Image,ImageDraw,ImageFont
R="/workspace/project2/tripo_nude/"; P=R+"proof/"
F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",26); Fs=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",19)
def lab(im,t,sub=None,h=None,w=None):
    im=im.convert("RGB")
    if h: im=im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
    if w and im.width!=w:
        c=Image.new("RGB",(w,im.height),(255,255,255)); c.paste(im,((w-im.width)//2,0)); im=c
    d=ImageDraw.Draw(im); d.rectangle((0,0,im.width,36 if not sub else 62),fill=(30,32,36)); d.text((10,5),t,fill="white",font=F)
    if sub: d.text((10,36),sub,fill=(205,205,205),font=Fs)
    return im
def row(title,ims,H):
    ims=[lab(*x,h=H) for x in ims]; W=sum(i.width for i in ims)+10*(len(ims)-1)
    c=Image.new("RGB",(W,H+50),(245,245,245)); d=ImageDraw.Draw(c); d.text((10,8),title,fill=(20,20,20),font=F)
    x=0
    for i in ims: c.paste(i,(x,50)); x+=i.width+10
    return c
crop=lambda f,b: Image.open(f).crop(b)
rows=[]
# 1 skin
rows.append(row("1  SKIN TONE + ROUGHNESS  (in-engine = three.js r169 with the game's renderer + lights; temp copy, not the game)",[
 (crop(R+"ref_sheet.jpg",(0,0,256,512)),"Reference","skin midtone 173,102,74"),
 (crop("/tmp/eng_before_v12.png",(500,60,1100,900)),"BEFORE v12 — in-engine","hue 15.5  sat 0.69  rough 0.50"),
 (crop("/tmp/f_solo.png",(500,60,1100,900)),"AFTER v15 — in-engine","hue 16.9  sat 0.62  rough 0.70"),
 (crop(P+"round1_v12/panels/idle_f67_b.png",(100,60,700,940)),"BEFORE — Blender proof light","glossy, orange"),
 (crop(P+"panels/idle_f67_b.png",(100,60,700,940)),"AFTER — Blender proof light","matte, browner")],640))
# 2 hair
rows.append(row("2  HAIR reads black  (separate hair material: darker albedo, roughness 0.55, spec 0.5)",[
 (Image.open("/tmp/head_before_v12.png"),"BEFORE — engine front","hair mean RGB 13,10,10"),
 (Image.open("/tmp/f_head.png"),"AFTER — engine front","hair mean RGB 3,3,3"),
 (Image.open("/tmp/headb_before_v12.png"),"BEFORE — engine back",None),
 (Image.open("/tmp/f_headb.png"),"AFTER — engine back",None)],420))
# 3 calves
rows.append(row("3  CALVES / BACKS OF KNEES slimmer  (calf bulb x0.87 peak, posterior flattening; weights untouched)",[
 (crop(R+"back.png",(63,700,384,1536)),"Reference back",None),
 (crop(P+"round1_v12/panels/rest_back.png",(150,660,650,1180)),"BEFORE v12 — rest back","calf/ref 1.36 @hn .16"),
 (crop(P+"panels/rest_back.png",(150,660,650,1180)),"AFTER v15 — rest back","calf/ref 1.21 @hn .16"),
 (crop("/tmp/legs_v12.png",(150,100,650,900)),"BEFORE — engine back legs",None),
 (crop("/tmp/legs_v15.png",(150,100,650,900)),"AFTER — engine back legs",None)],560))
# 4 hip
rows.append(row("4  LEFT-HIP SMUDGE removed  (folded tris unfolded, own UV box repainted, normals reset, weights re-interpolated)",[
 (Image.open("/tmp/hip12_L.png"),"BEFORE v12 — Blender close-up",None),
 (Image.open("/tmp/hip15_L.png"),"AFTER v15 — Blender close-up",None),
 (Image.open("/tmp/hipz_before_v12.png"),"BEFORE — engine",None),
 (Image.open("/tmp/f_hip.png"),"AFTER — engine",None)],460))
W=max(r.width for r in rows); H=sum(r.height for r in rows)+20*len(rows)
c=Image.new("RGB",(W,H),(245,245,245)); y=0
for r in rows: c.paste(r,(0,y)); y+=r.height+20
c.save(P+"fixes_before_after_r2.png"); c.resize((c.width//2,c.height//2),Image.LANCZOS).save(P+"fixes_before_after_r2_small.png"); print("fixes sheet",c.size)
