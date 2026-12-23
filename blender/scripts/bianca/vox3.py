# B9: carve vulva (closed cleft + labia majora), anus dimple, eye sockets; write sdf4 + eye params
import numpy as np, json, sys
from scipy import ndimage as ndi
C='/workspace/project2/bianca_repair/work/cache'
g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']; n=tuple(g['n'])
P=json.load(open('carve_params.json'))
s=np.load(C+'/b_sdf3.npy')
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
def crop(p0,p1):
    a=np.maximum(idx(p0),0); b=np.minimum(idx(p1),np.array(n)); return tuple(slice(a[k],b[k]) for k in range(3))
def coords(sl):
    ii=[np.arange(n[k])[sl[k]] for k in range(3)]
    return np.meshgrid(*[lo[k]+(ii[k]+0.5)*h for k in range(3)],indexing='ij')
def smin(a,b,k): hh=np.clip(0.5+0.5*(b-a)/k,0,1); return b*(1-hh)+a*hh-k*hh*(1-hh)
def smax(a,b,k): return -smin(-a,-b,k)
def surf_y(x,z,y0=-0.25):  # first surface crossing along +y
    i,_,k=idx((x,0,z)); col=s[i,:,k]; j=np.argmax(col<=0); 
    a,b=col[j-1],col[j]; return lo[1]+(j-1+0.5+a/(a-b))*h
H=h  # sdf in voxel units -> metres: *h
# ---- vulva: polyline in the x=0 plane (y,z) from anterior to posterior commissure ----
path=np.array(P['vulva_path'])          # (m,2) y,z
L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]; Ltot=L[-1]
lo_c=np.r_[path.min(0)-0.03]; hi_c=np.r_[path.max(0)+0.03]
sl=crop((-0.04,lo_c[0],lo_c[1]),(0.04,hi_c[0],hi_c[1])); X,Y,Z=coords(sl)
sub=s[sl].astype(np.float64)*h
# nearest point on polyline (in y,z) -> u (arc), outward normal n (from sdf gradient at path pts)
q=np.stack([Y,Z],-1)
best=np.full(Y.shape,1e9); U=np.zeros(Y.shape); D=np.zeros(Y.shape)
for k in range(len(path)-1):
    a=path[k]; b=path[k+1]; ab=b-a; t=np.clip(((q-a)@ab)/(ab@ab),0,1)
    pr=a+t[...,None]*ab; d=np.linalg.norm(q-pr,axis=-1)
    m=d<best; best[m]=d[m]; U[m]=L[k]+t[m]*np.linalg.norm(ab)
u=U/Ltot
env=np.clip(np.sin(np.clip(u,0,1)*np.pi),0,1)**0.6
ends=(u>0)&(u<1)
# signed depth below surface ~ sdf itself (sub, metres, negative inside)
X_=np.abs(X)
# labia majora: soft bulges either side of midline (add <=2.5 mm)
lab_r=P.get('labia_offset',0.010)
bulge=0.0025*env*np.exp(-((X_-lab_r)/0.006)**2)*(best<0.012)
sub2=sub-bulge
# cleft: thin closed groove at the midline, depth <=5 mm, width ~1.3 mm
wc=0.0007+0.0006*env
groove=np.maximum(X_-wc, -(sub2+0.005*env))   # inside groove region where X_<wc and not deeper than depth
groove=np.where(ends&(best<0.006),groove,1.0)
sub3=smax(sub2,-groove,0.0012)
s[sl]=(sub3/h).astype(np.float32)
print('vulva length mm',round(Ltot*1000,1))
# ---- anus: small puckered dimple ----
A=np.array(P['anus']); An=np.array(P['anus_n']); An/=np.linalg.norm(An)
sl=crop(A-0.03,A+0.03); X,Y,Z=coords(sl); sub=s[sl].astype(np.float64)*h
cen=A-An*0.0018
d=np.sqrt((X-cen[0])**2+(Y-cen[1])**2+(Z-cen[2])**2)-0.0042
s[sl]=(smax(sub,-d,0.002)/h).astype(np.float32)
# ---- eyes: lens-shaped openings in the closed lids, deep enough for an eyeball ----
EY=[]
el=[np.array([P['eyeR'][0],0,P['eyeR'][1]]),np.array([P['eyeL'][0],0,P['eyeL'][1]])]
for e in el: e[1]=surf_y(e[0],e[2])
ex=el[1]-el[0]; ex/=np.linalg.norm(ex); f=np.array([ex[1],-ex[0],0.0]); f/=np.linalg.norm(f); up=np.cross(ex,f)*-1
if up[2]<0: up=-up
R=P.get('eye_r',0.0125); hw=P.get('eye_hw',0.0105); hh=P.get('eye_hh',0.0050)
for k,e in enumerate(el):
    surf=e.copy()
    cen=surf-f*(R-0.0018)+up*0.0008
    sl=crop(surf-0.04,surf+0.04); X,Y,Z=coords(sl); sub=s[sl].astype(np.float64)*h
    rel=np.stack([X-surf[0],Y-surf[1],Z-surf[2]],-1)
    uu=rel@ex; vv=rel@up-0.0008; ww=rel@f
    # lens: intersection of two circles through (+-hw,0) with half-height hh
    rc=(hw**2+hh**2)/(2*hh); off=rc-hh
    d1=np.sqrt(uu**2+(vv+off)**2)-rc; d2=np.sqrt(uu**2+(vv-off)**2)-rc
    lens=np.maximum(d1,d2)
    cut=np.maximum(lens, np.maximum(ww-0.01, -(ww+R*0.85)))
    s[sl]=(smax(sub,-cut,0.0010)/h).astype(np.float32)
    EY.append(dict(center=cen.tolist(),r=R,f=f.tolist(),up=up.tolist(),ex=ex.tolist(),surf=surf.tolist()))
json.dump(EY,open('eyes.json','w'),indent=1)
s=ndi.gaussian_filter(s,0.6)
np.save(C+'/b_sdf4.npy',s); print('vox3 done',EY)
