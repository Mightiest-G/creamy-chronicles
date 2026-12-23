# B9c: fill the oval vestibule depression so the labia majora meet, re-cut a closed cleft through the centre
import numpy as np, json
from scipy import ndimage as ndi
C='/workspace/project2/bianca_repair/work/cache'
g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']; n=tuple(g['n'])
s=np.load(C+'/b_sdf5.npy')
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
p0=np.array([-0.04,-0.12,0.69]); p1=np.array([0.04,-0.03,0.84])
a=idx(p0); b=idx(p1)
X,Y,Z=np.meshgrid(*[lo[k]+(np.arange(a[k],b[k])+0.5)*h for k in range(3)],indexing='ij')
sub=s[a[0]:b[0],a[1]:b[1],a[2]:b[2]].astype(np.float64)*h
def smin(a,b,k): hh=np.clip(0.5+0.5*(b-a)/k,0,1); return b*(1-hh)+a*hh-k*hh*(1-hh)
def smax(a,b,k): return -smin(-a,-b,k)
# filler: ellipsoid in the valley
c=np.array([0.0,-0.071,0.778]); r=np.array([0.0115,0.0105,0.030])
q=np.sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2)
blob=(q-1)*min(r)
sub=smin(sub,blob,0.004)
# cleft along z 0.722..0.806 at the midline
u=np.clip((Z-0.722)/(0.806-0.722),0,1); inz=(Z>0.722)&(Z<0.806)
env=np.sin(u*np.pi)**0.6
wc=0.0007+0.0007*env; dep=0.0055*env
groove=np.maximum(np.abs(X)-wc,-(sub+dep)); groove=np.where(inz&(np.abs(X)<0.006),groove,1.0)
sub=smax(sub,-groove,0.0011)
s[a[0]:b[0],a[1]:b[1],a[2]:b[2]]=(sub/h).astype(np.float32)
np.save(C+'/b_sdf6.npy',s); print('vulva v2 done')
