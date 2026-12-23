# VM-equivalent check (vm_an_tex.py): skin-coloured tris whose verts are dominated by body bones (hand shards on hips/thighs)
import sys,io,numpy as np
sys.path.insert(0,'/workspace/project2/cast300k/scripts')
from luna_glblib import *
from PIL import Image
from collections import Counter
for path in sys.argv[1:]:
    R=Rig(path); j=R.j; b=R.b
    im=[i for i in j['images'] if 'basecolor' in i.get('name','') or 'base' in i.get('name','').lower()][0]
    bv=j['bufferViews'][im['bufferView']]; base=np.array(Image.open(io.BytesIO(b[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB')).astype(float)
    uv=np.concatenate([acc(j,b,p['attributes']['TEXCOORD_0']) for p in R.prims]); H,W,_=base.shape
    col=base[np.clip((uv[:,1]*H).astype(int),0,H-1),np.clip((uv[:,0]*W).astype(int),0,W-1)]
    skin=(col[:,0]>150)&(col[:,0]>col[:,1]+10)&(col[:,1]>col[:,2]+5)&(col[:,0]-col[:,2]>40)
    P=R.pos; names=[n.replace('mixamorig:','') for n in R.names]
    domn=np.array([names[d] for d in R.J[np.arange(len(P)),np.argmax(R.W,axis=1)]])
    F=R.idx; body={'Hips','Spine','Spine1','Spine2','LeftUpLeg','RightUpLeg','LeftLeg','RightLeg','LeftShoulder','RightShoulder'}
    sh=skin[F].all(1)&np.isin(domn[F[:,0]],list(body))
    lowsh=sh&(P[F[:,0],1]<1.15)
    print(path.split('/')[-1],'skin tris on body bones',int(sh.sum()),'of which below y1.15 (hip/thigh)',int(lowsh.sum()),Counter(domn[F[lowsh,0]]).most_common(4))
