from PIL import Image,ImageDraw,ImageFont,ImageOps
import os
R="/workspace/project2/tripo_nude/"; P=R+"proof/"; S=P+"panels/"
try: F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",26); Fs=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",20)
except: F=Fs=ImageFont.load_default()
def label(im,t,sub=None):
    im=im.convert("RGB"); d=ImageDraw.Draw(im); d.rectangle((0,0,im.width,40 if not sub else 66),fill=(30,32,36)); d.text((12,6),t,fill="white",font=F)
    if sub: d.text((12,38),sub,fill=(200,200,200),font=Fs)
    return im
def fit(im,h,bg=(255,255,255)):
    im=im.convert("RGB"); w=int(im.width*h/im.height); return im.resize((w,h),Image.LANCZOS)
def pad(im,w,bg):
    c=Image.new("RGB",(w,im.height),bg); c.paste(im,((w-im.width)//2,0)); return c
H=1200
rf=pad(fit(Image.open(R+"front.png").crop((0,0,386,1536)),H),800,(255,255,255)); rb=pad(fit(Image.open(R+"back.png").crop((63,0,384,1536)),H),800,(255,255,255))
mf=Image.open(S+"rest_front.png"); mb=Image.open(S+"rest_back.png")
c=Image.new("RGB",(3200+30,H),(255,255,255))
c.paste(label(rf,"Reference — front"),(0,0)); c.paste(label(mf,"Model (GLB, rest pose) — front"),(800,0))
c.paste(label(rb,"Reference — back"),(1630,0)); c.paste(label(mb,"Model (GLB, rest pose) — back"),(2430,0))
c.save(P+"ref_vs_model_front_back.png"); print("ref sheet",c.size)
FR=[("idle",67),("walk",25),("run",8),("aim",60),("fire",4)]
W,Hh=800,1000; c=Image.new("RGB",(W*5,Hh*2),(0,0,0))
for i,(k,f) in enumerate(FR):
    c.paste(label(Image.open(f"{S}{k}_f{f}_q.png"),f"{k}  f{f}  — 3/4 front"),(W*i,0))
    c.paste(label(Image.open(f"{S}{k}_f{f}_b.png"),f"{k}  f{f}  — back"),(W*i,Hh))
c.save(P+"clips_5x2_sheet.png"); c.resize((c.width//2,c.height//2),Image.LANCZOS).save(P+"clips_5x2_sheet_small.png"); print("clip sheet",c.size)
import sys
if not os.path.exists("/tmp/cl8_side.png"): sys.exit(0)
c=Image.new("RGB",(1400,1400))
for r,(v,t) in enumerate((("8","BEFORE v8: stock 13.6mm in"),("12","AFTER GLB v12: >=6mm gap"))):
    for i,n in enumerate(("side","top")): c.paste(label(Image.open(f"/tmp/cl{v}_{n}.png"),f"{t} — {n}"),(700*i,700*r))
c.save(P+"idle_stock_clearance_before_after.png"); print("closeup ok")
