# segment posed Tripo verts into torso/armL/armR/legL/legR using per-slice contour loops
import numpy as np, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def segment(TV,TF):
    M=trimesh.Trimesh(TV,TF,process=False)
    flab={}  # face -> label votes
    L=[];R=[]; EDGE={}
    zs=np.arange(0.004,1.285,0.0025)
    for z in zs:
        segs,fi=trimesh.intersections.mesh_plane(M,[0,0,1],[0,0,z],return_faces=True)
        if len(segs)==0: continue
        P=segs.reshape(-1,3); key=np.round(P[:,:2]*1e6).astype(np.int64)
        _,inv=np.unique(key[:,0]*10**8+key[:,1],return_inverse=True); n=inv.max()+1
        G=coo_matrix((np.ones(len(segs)),(inv[0::2],inv[1::2])),shape=(n,n)); k,lab=connected_components(G,directed=False)
        sl=lab[inv[0::2]]  # loop id per segment
        for l in range(k):
            m=sl==l
            if not m.any(): continue
            c=segs[m].reshape(-1,3).mean(0)
            if z>=0.84:
                if abs(c[0])>0.135 and c[1]>-0.13 and m.sum()<0.3*len(segs):
                    lab_="armL" if c[0]>0 else "armR"
                    P_=segs[m].reshape(-1,3); sg=np.sign(c[0])
                    if z<1.25 and np.ptp(P_[:,0])<0.12: EDGE.setdefault(lab_,[]).append((z,(sg*P_[:,0]).min()))
                else: lab_="torso"
            elif z<0.70:
                if z<0.10: lab_="legR" if c[1]>0.035 else "legL"
                else: lab_="legL" if c[0]>0.0 else "legR"   # refined below by polyline
                (L if lab_=="legL" else R).append(np.r_[c,z]) if z>=0.10 else None
            else: lab_="torso"
            for f in fi[m]: flab.setdefault(f,[]).append(lab_)
    lab=np.full(len(TV),"",dtype=object)
    votes={}
    for f,ls in flab.items():
        for v in TF[f]:
            votes.setdefault(v,[]).extend(ls)
    for v,ls in votes.items():
        u,c=np.unique(ls,return_counts=True); lab[v]=u[np.argmax(c)]
    lab[(lab=="")&(TV[:,2]>1.28)]="torso"
    for side,sg in (("armL",1),("armR",-1)):
        E=np.array(sorted(EDGE.get(side,[])))
        if len(E)<3: continue
        zz=TV[:,2]; band=(zz>E[0,0])&(zz<E[-1,0])
        thr=np.interp(zz,E[:,0],E[:,1])
        m=band&(lab=="torso")&(sg*TV[:,0]>thr-0.002); lab[m]=side; print(side,"edge-override",m.sum())
        m=(zz>0.80)&(zz<0.87)&(sg*TV[:,0]>(0.204 if sg>0 else 9))&(lab!=side); lab[m]=side; print(side,"finger-override",m.sum())
    # propagate to unlabeled
    n=len(TV); r=np.r_[TF[:,0],TF[:,1],TF[:,2]]; c=np.r_[TF[:,1],TF[:,2],TF[:,0]]
    nb=[[] for _ in range(n)]
    for a,b in zip(r,c): nb[a].append(b); nb[b].append(a)
    for it in range(50):
        un=np.where(lab=="")[0]
        if len(un)==0: break
        for v in un:
            ls=[lab[w] for w in nb[v] if lab[w]!=""]
            if ls: u,cn=np.unique(ls,return_counts=True); lab[v]=u[np.argmax(cn)]
    # keep only the largest connected island per limb label; small islands -> torso
    for L_ in ("armL","armR","legL","legR"):
        fm=np.all(lab[TF]==L_,axis=1); F=TF[fm]
        if len(F)==0: continue
        G=coo_matrix((np.ones(len(F)*3),(np.r_[F[:,0],F[:,1],F[:,2]],np.r_[F[:,1],F[:,2],F[:,0]])),shape=(n,n))
        k,cl=connected_components(G,directed=False)
        vm=lab==L_; cnt=np.bincount(cl[vm],minlength=k); big=np.argmax(cnt)
        m=vm&(cl!=big); lab[m]="torso"; print(L_,"islands->torso",m.sum())
    return lab
