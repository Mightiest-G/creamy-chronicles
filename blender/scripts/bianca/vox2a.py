import numpy as np, json
from scipy import ndimage as ndi
occ=np.load('/workspace/project2/bianca_repair/work/cache/b_occ.npy'); BAND=24
def edt_chunked(mask,margin=30,step=96):
    out=np.empty(mask.shape,np.float32)
    for x0 in range(0,mask.shape[0],step):
        a=max(0,x0-margin); b=min(mask.shape[0],x0+step+margin)
        d=ndi.distance_transform_edt(mask[a:b]).astype(np.float32)
        out[x0:min(x0+step,mask.shape[0])]=d[x0-a:x0-a+min(step,mask.shape[0]-x0)]
    return out
din=edt_chunked(occ); dout=edt_chunked(~occ)
s=np.where(occ,-(din-0.5),dout-0.5).astype(np.float32); del din,dout
np.clip(s,-BAND,BAND,out=s); np.save('/workspace/project2/bianca_repair/work/cache/b_s0.npy',s)
band=np.flatnonzero(np.abs(s)<4.0).astype(np.int64); np.save('/workspace/project2/bianca_repair/work/cache/b_band.npy',band); print('band',len(band))
