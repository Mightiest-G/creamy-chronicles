# B13 paint: dark hair (scalp + braids), brows, lash line, lips, vulva/anus tones, hand fill; eye texture. numpy, texel positions from pos.npy
import numpy as np, json, sys
from PIL import Image, ImageFilter
W='/workspace/project2/bianca_repair/work/'; TX=W+'tex/'
bc=np.asarray(Image.open(TX+'bc_raw.png').convert('RGB')).astype(np.float32)/255
P=np.load(TX+'pos.npy')[...,:3]; hw=np.asarray(Image.open(TX+'handw.png').convert('L')).astype(np.float32)/255
cov=(np.abs(P).sum(-1)>1e-6)
EY=json.load(open(W+'eyes.json'))
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
X,Y,Z=P[...,0],P[...,1],P[...,2]
# inpaint source-black texels (old nose/mouth holes, hand-contact on hips) by normalized convolution over covered texels
lum0=bc.mean(-1)
pub=(Z>0.70)&(Z<0.86)&(np.abs(X)<0.07)&(Y<0)
holes=cov&(lum0<0.17)&~pub
from scipy.ndimage import gaussian_filter, binary_dilation
holes=binary_dilation(holes,iterations=3)&cov
good=(cov&~holes).astype(np.float32)
fill=bc.copy(); todo=holes.copy()
for sg in (2,4,8,16,32):
    num=np.stack([gaussian_filter(bc[...,k]*good,sg) for k in range(3)],-1); den=gaussian_filter(good,sg)[...,None]
    ok=todo&(den[...,0]>0.05)
    fill[ok]=(num/np.maximum(den,1e-6))[ok]; todo&=~ok
bc=bc*(1-holes[...,None])+fill*holes[...,None]
print('inpainted texels',int(holes.sum()),'left',int(todo.sum()))
# B16d: face speckle cleanup: texels on the head (below hairline) much darker than their local surround
lumb=bc.mean(-1)
headm=cov&(Z>1.38)&(np.hypot(X-0.018,Y-0.02)<0.13)
loc=gaussian_filter(lumb*cov,6)/np.maximum(gaussian_filter(cov.astype(np.float32),6),1e-6)
spk=headm&(lumb<loc-0.05)
spk=binary_dilation(spk,iterations=2)&cov
good2=(cov&~spk).astype(np.float32); fill2=bc.copy(); todo2=spk.copy()
for sg in (2,4,8,16):
    num=np.stack([gaussian_filter(bc[...,k]*good2,sg) for k in range(3)],-1); den=gaussian_filter(good2,sg)[...,None]
    ok2=todo2&(den[...,0]>0.05); fill2[ok2]=(num/np.maximum(den,1e-6))[ok2]; todo2&=~ok2
bc=bc*(1-spk[...,None])+fill2*spk[...,None]
print('speckle texels',int(spk.sum()))
out=bc.copy()
Hc=np.array([0.018,0.02,1.53]); f=np.array([0.372,-0.928,0.0]); f/=np.linalg.norm(f); side=np.array([-f[1],f[0],0])
dx,dy=X-Hc[0],Y-Hc[1]; hr=np.hypot(dx,dy)+1e-9
cth=(dx*f[0]+dy*f[1])/hr; th=np.degrees(np.arccos(np.clip(cth,-1,1)))
sgn=np.sign(dx*side[0]+dy*side[1])
face=(th<62)&(Z<1.585-0.085*(th/62)**2)
ear=(th>68)&(th<115)&(Z>1.465)&(Z<1.55)&(hr<0.095)
hairline_back=1.44+0.0*th
scalp=cov&(Z>1.40)&~face&~ear&(hr<0.16)
scalp&=~((th>62)&(Z<1.47))            # sides below temple: skin (sideburn region off)
scalp|=cov&(Z>1.585)&(hr<0.16)        # crown always hair
# braids
paths=[[(0.06,0.04,1.47),(0.085,0.005,1.40),(0.10,-0.04,1.33),(0.125,-0.055,1.28),(0.146,-0.058,1.245)],
       [(0.01,0.10,1.45),(0.01,0.125,1.38),(0.005,0.134,1.30),(0.0,0.135,1.22),(-0.01,0.13,1.17)]]
def segdist(Pts,a,b):
    a=np.array(a);b=np.array(b);ab=b-a;t=np.clip(((Pts-a)@ab)/(ab@ab),0,1); return np.linalg.norm(Pts-(a+t[...,None]*ab),axis=-1)
braid=np.zeros_like(Z,bool); bd=np.full(Z.shape,9.0,np.float32)
for pth in paths:
    for i in range(len(pth)-1): bd=np.minimum(bd,segdist(P,pth[i],pth[i+1]))
braid=cov&(bd<0.024)&(hw<0.2)
hair=(scalp|braid).astype(np.float32)
# soften mask edge in texture space a little
hm=np.asarray(Image.fromarray((hair*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)/255
lum=bc.mean(-1); ml=np.median(lum[hair>0.5]) if (hair>0.5).any() else 0.6
dark=np.array([0.095,0.062,0.042]); hl=np.array([0.20,0.13,0.08])
var=np.clip(lum/ml,0.6,1.4)[...,None]
haircol=dark*(0.7+0.3*var)+hl*0.25*np.clip(var-1,0,1)
out=out*(1-hm[...,None])+haircol*hm[...,None]
# brows + lash line + lips in each eye frame
browm=np.zeros_like(Z); lash=np.zeros_like(Z)
for e in EY:
    c=np.array(e['center']); fe=np.array(e['f'],float); fe/=np.linalg.norm(fe); up=np.array(e['up'],float)
    ex=np.cross(fe,up); ex/=np.linalg.norm(ex); up=np.cross(ex,fe)
    d=P-c; lx=d@ex; ly=d@up; lz=d@fe
    front=ss((lz+0.004)/0.006)
    # brow: arched band
    yc=0.020+0.004*(1-(lx/0.024)**2)
    bm=ss(1-np.abs(ly-yc)/0.0035)*ss(1-(np.abs(lx)-0.020)/0.006)*front
    browm=np.maximum(browm,bm)
    rho=np.hypot(lx,ly*1.35)
    lm=ss(1-np.abs(rho-0.0125)/0.0022)*front*np.where(ly>-0.002,1.0,0.45)
    lash=np.maximum(lash,lm)
browm*=cov; lash*=cov
out=out*(1-0.85*browm[...,None])+np.array([0.11,0.07,0.05])*0.85*browm[...,None]
out=out*(1-0.8*lash[...,None])+np.array([0.05,0.035,0.03])*0.8*lash[...,None]
# lips
c0=(np.array(EY[0]['center'])+np.array(EY[1]['center']))/2
mouth=c0+np.array([0,0,-0.060])+f*0.012+np.array([side[0],side[1],0])*0.010
ex=np.array([side[0],side[1],0])
d=P-mouth; lx=d@ex; lz=d[...,2]; ly=d@f
lipm=ss(1-np.hypot(lx/0.024,lz/0.0095))*ss((ly+0.03)/0.01)*cov
lipm=np.minimum(1,lipm*1.6)
out=out*(1-0.55*lipm[...,None])+out*np.array([0.95,0.52,0.52])*0.55*lipm[...,None]
# vulva / anus tones
vul=ss(1-np.hypot(np.hypot(X/0.014,(Y+0.071)/0.016),(Z-0.764)/0.045))*cov
anu=ss(1-np.hypot(np.hypot(X/0.012,(Y-0.035)/0.012),(Z-0.5705)/0.012))*cov
for m,t in ((vul,np.array([0.90,0.66,0.64])),(anu,np.array([0.80,0.58,0.55]))):
    out=out*(1-0.6*m[...,None])+out*t*0.6*m[...,None]
# hands: source projection there is unreliable -> forearm skin tone with mild source luminance variation
arm_skin=np.median(bc[(hw<0.05)&cov&(Z>0.7)&(Z<1.0)&(np.abs(X)>0.2)],axis=0) if ((hw<0.05)&cov&(np.abs(X)>0.2)).any() else np.array([0.85,0.65,0.55])
hwm=ss((hw-0.2)/0.5)[...,None]
out=out*(1-hwm)+arm_skin*hwm
out=np.clip(out,0,1)
# B16d: rebuild UV-island margins from the painted texels (old margins carried the source's black hole colours)
cf=cov.astype(np.float32); fillm=out.copy(); todo3=~cov
for sg in (1,2,4,8):
    num=np.stack([gaussian_filter(out[...,k]*cf,sg) for k in range(3)],-1); den=gaussian_filter(cf,sg)[...,None]
    ok3=todo3&(den[...,0]>0.02); fillm[ok3]=(num/np.maximum(den,1e-6))[ok3]; todo3&=~ok3
out=np.where(cov[...,None],out,fillm)
Image.fromarray((out*255+0.5).astype(np.uint8)).save(TX+'b16_basecolor_2k.png')
for n,m in (('hair',hair),('brow',browm),('lash',lash),('lip',lipm),('vul',vul)):
    print(n,int((m>0.5).sum()))
print('arm skin',arm_skin)
# eye texture
N=512; yy,xx=np.mgrid[0:N,0:N]; u=(xx+0.5)/N-0.5; v=0.5-(yy+0.5)/N; r=np.hypot(u,v)
eye=np.ones((N,N,3))*np.array([0.92,0.90,0.87])
iris=ss(1-(r-0.215)/0.01)
ang=np.arctan2(v,u); fib=0.85+0.15*np.sin(ang*48)*np.cos(ang*17)
ic=np.array([0.36,0.22,0.11])*fib[...,None]*(0.75+0.5*ss(r/0.2))[...,None]
eye=eye*(1-iris[...,None])+ic*iris[...,None]
limb=ss(1-np.abs(r-0.215)/0.02); eye*=1-0.45*limb[...,None]
pup=ss(1-(r-0.085)/0.008); eye=eye*(1-pup[...,None])+0.02*pup[...,None]
hl=ss(1-np.hypot(u-0.06,v-0.07)/0.03); eye=eye*(1-hl[...,None])+hl[...,None]
# B16d: narrow the eyes: painted upper/lower lids on the eyeball (skin tone sampled near the eyes), lash edge on the upper lid
eyeskin=np.median(out[cov&(Z>1.47)&(Z<1.53)&(lash<0.05)&(browm<0.05)&(hair<0.5)&(np.hypot(X-0.035,Y+0.06)<0.06)],axis=0)
UL=float(sys.argv[1]) if len(sys.argv)>1 else 0.15; LL=float(sys.argv[2]) if len(sys.argv)>2 else -0.20
ulm=ss((v-UL)/0.012); llm=ss((LL-v)/0.012)
lidc=eyeskin*0.82
eye=eye*(1-ulm[...,None])+lidc*ulm[...,None]
eye=eye*(1-llm[...,None])+eyeskin*0.9*llm[...,None]
le=ss(1-np.abs(v-UL)/0.018)*ss(1-(np.abs(u)-0.40)/0.05); eye=eye*(1-0.85*le[...,None])+0.04*0.85*le[...,None]
lo=ss(1-np.abs(v-LL)/0.010)*ss(1-(np.abs(u)-0.38)/0.05); eye=eye*(1-0.35*lo[...,None])+0.12*0.35*lo[...,None]
Image.fromarray((np.clip(eye,0,1)*255).astype(np.uint8)).save(TX+'b16_eye_512.png')
print('PAINT_OK')
