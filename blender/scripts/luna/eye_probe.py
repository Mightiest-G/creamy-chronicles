import sys,io,numpy as np
sys.path.insert(0,'/workspace/project2/cast300k/scripts')
from luna_glblib import *
from PIL import Image, ImageDraw
def load_state(path):
    R=Rig(path); j=R.j; b=R.b
    im=[i for i in j['images'] if 'basecolor' in i.get('name','')][0]
    bv=j['bufferViews'][im['bufferView']]; base=Image.open(io.BytesIO(b[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB')
    uv=np.concatenate([acc(j,b,p['attributes']['TEXCOORD_0']) for p in R.prims]); return R,base,uv
def eye_tris(R):
    P=R.pos; F=R.idx; top=P[:,1].max()
    head=P[:,1]>top-0.25
    zf=P[head,2].max()
    c=P[F].mean(1)
    sel=(c[:,1]>top-0.16)&(c[:,1]<top-0.08)&(np.abs(c[:,0])>0.012)&(np.abs(c[:,0])<0.06)&(c[:,2]>zf-0.035)
    return np.flatnonzero(sel),top,zf
if __name__=='__main__':
    out=[]
    for path in sys.argv[1:]:
        R,base,uv=load_state(path); t,top,zf=eye_tris(R)
        W,H=base.size; m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
        for f in t:
            pts=[(uv[k,0]*W,uv[k,1]*H) for k in R.idx[f]]; d.polygon(pts,fill=255)
        bb=m.getbbox(); print(path.split('/')[-1],'eye tris',len(t),'top',round(top,3),'zf',round(zf,3),'uv bbox',bb)
        crop=base.crop(bb).resize((300,int(300*(bb[3]-bb[1])/max(1,bb[2]-bb[0])))) if bb else None
        if crop: out.append(crop)
    w=sum(c.width for c in out); h=max(c.height for c in out); o=Image.new('RGB',(w,h)); x=0
    for c in out: o.paste(c,(x,0)); x+=c.width
    o.save('/tmp/eye_crops.jpg')
