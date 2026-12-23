# B9b: mirror the clean left crotch half (x>0) onto the lumpy right half (x<0) inside an ellipsoid
import numpy as np, json
from scipy import ndimage as ndi
C='/workspace/project2/bianca_repair/work/cache'
g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']; n=tuple(g['n'])
s=np.load(C+'/b_sdf4.npy')
C0=np.array([0.0,-0.08,0.775]); R=np.array([0.045,0.065,0.07])
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
a=np.maximum(idx(C0-R*1.2),0); b=np.minimum(idx(C0+R*1.2),np.array(n))
I,J,K=np.meshgrid(*[np.arange(a[k],b[k]) for k in range(3)],indexing='ij')
X=lo[0]+(I+0.5)*h; Y=lo[1]+(J+0.5)*h; Z=lo[2]+(K+0.5)*h
e=np.sqrt(((X-C0[0])/R[0])**2+((Y-C0[1])/R[1])**2+((Z-C0[2])/R[2])**2)
t=np.clip((e-0.7)/0.4,0,1); w=(1-t*t*(3-2*t))*(X<0)
im=(-X-lo[0])/h-0.5
mir=ndi.map_coordinates(s,[im.ravel(),J.ravel().astype(float),K.ravel().astype(float)],order=1).reshape(X.shape)
sub=s[a[0]:b[0],a[1]:b[1],a[2]:b[2]]
s[a[0]:b[0],a[1]:b[1],a[2]:b[2]]=w*mir+(1-w)*sub
np.save(C+'/b_sdf5.npy',s); print('mirror done, changed sign',int(((sub<=0)!=((w*mir+(1-w)*sub)<=0)).sum()))
