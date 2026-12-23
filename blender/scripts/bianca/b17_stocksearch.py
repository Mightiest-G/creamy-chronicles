# B17 step 1b (meshenv): per clip constant rigid offset B (yaw/pitch about the right palm + slide along the barrel) for the rifle in the weapon_r frame.
# Goals: no rifle point >2 mm inside the body; aim/fire stock within 3 mm of the shoulder; right palm on the grip; left palm on the handguard.
import numpy as np,json,sys,itertools
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot
D=sys.argv[1]; meta=json.load(open(D+'_meta.json')); RV=np.load(D+'_rifle.npy')
c0=RV.mean(0); U,S,Vt=np.linalg.svd(RV-c0,full_matrices=False); ax=Vt[0]; up=Vt[1]; lat=Vt[2]
rk=cKDTree(RV); sub=RV[::12]
res={}
ONLY=sys.argv[2].split(',') if len(sys.argv)>2 else list(meta)
for c in ONLY:
    FA=[np.load(f'{D}_{c}_{f}.npz') for f in meta[c]]
    F=FA[::max(1,len(FA)//8)]
    T=[cKDTree(x['co']) for x in F]
    piv=np.mean([x['pr'] for x in F],0)
    # stock = rifle points on the far side of the right palm from the rifle centre
    sgn=np.sign((piv-c0)@ax); proj=(sub-piv)@ax*sgn; stock=proj>0.04
    def ev(yaw,pitch,slide,lx=0.0):
        R=Rot.from_rotvec(np.radians(yaw)*up).as_matrix()@Rot.from_rotvec(np.radians(pitch)*lat).as_matrix()
        t=piv+slide*ax+lx*lat-R@piv
        P=sub@R.T+t; dep=0; gaps=[]; dR=[]; dL=[]
        Ri=R.T
        for x,tr in zip(F,T):
            d,i=tr.query(P,distance_upper_bound=0.08); ok=np.isfinite(d)
            s=np.zeros(len(P)); s[ok]=np.einsum('ij,ij->i',P[ok]-x['co'][i[ok]],x['no'][i[ok]])
            inside=ok&(s<-0.0005); dep=max(dep,float(d[inside].max()) if inside.any() else 0.0)
            gs=d[stock]; gaps.append(float(gs.min()) if np.isfinite(gs).any() else 0.08)
            for pc,L in ((x['pr'],dR),(x['pl'],dL)):
                q=Ri@(pc-t); L.append(rk.query(q)[0])
        return dep,float(np.mean(gaps)),float(np.max(dR)),float(np.max(dL))
    base=ev(0,0,0)
    def cost(p):
        dep,gap,dR,dL=ev(*p)
        return 100*max(0,dep-0.002)+(30*max(0,gap-0.003) if c in ('aim','fire') else 0)+20*max(0,dR-0.016)+(60 if c in ('aim','fire','run') else 10)*max(0,dL-0.015)+0.002*(abs(p[0])+abs(p[1]))+0.05*(abs(p[2])+abs(p[3])),(dep,gap,dR,dL)
    cand=list(itertools.product(range(-16,17,4),range(-16,17,4),(-0.02,0.0,0.02),(-0.01,0.0,0.01)))
    sc_=[(cost(p)[0],p) for p in cand]; sc_.sort(key=lambda x:x[0])
    for _,p0 in sc_[:3]:
        for p in itertools.product(range(p0[0]-2,p0[0]+3,1),range(p0[1]-2,p0[1]+3,1),(p0[2]-0.01,p0[2],p0[2]+0.01),(p0[3]-0.005,p0[3],p0[3]+0.005)):
            sc_.append((cost(p)[0],p))
    sc_.sort(key=lambda x:x[0]); p=sc_[0][1]
    F=FA; T=[cKDTree(x['co']) for x in F]   # full-frame check of the winner
    cst,(dep,gap,dR,dL)=cost(p); best=(cst,p[0],p[1],p[2],dep,gap,dR,dL,p[3])
    R=Rot.from_rotvec(np.radians(best[1])*up).as_matrix()@Rot.from_rotvec(np.radians(best[2])*lat).as_matrix(); t=piv+best[3]*ax+best[8]*lat-R@piv
    M=np.eye(4); M[:3,:3]=R; M[:3,3]=t
    res[c]=dict(yaw=best[1],pitch=best[2],slide=best[3],lateral=best[8],cost=round(best[0],4),depth_mm=round(best[4]*1000,1),stock_gap_mm=round(best[5]*1000,1),palmR_mm=round(best[6]*1000,1),palmL_mm=round(best[7]*1000,1),
                base=dict(depth_mm=round(base[0]*1000,1),stock_gap_mm=round(base[1]*1000,1),palmR_mm=round(base[2]*1000,1),palmL_mm=round(base[3]*1000,1)),M=M.tolist())
    print('STOCK',c,{k:v for k,v in res[c].items() if k!='M'},flush=True)
json.dump(res,open(D+'_stock.json','w'),indent=1)
