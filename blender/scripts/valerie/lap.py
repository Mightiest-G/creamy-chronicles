# cotangent Laplacian helpers (numpy/scipy) for band-pass "definition" smoothing on irregular Tripo meshes
import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
def cot_lap(P,T):
    n=len(P); I=[];J=[];W=[]
    for k in range(3):
        i,j,l=T[:,k],T[:,(k+1)%3],T[:,(k+2)%3]
        u=P[i]-P[l]; v=P[j]-P[l]
        c=(u*v).sum(1)/np.maximum(np.linalg.norm(np.cross(u,v),axis=1),1e-12)
        c=np.clip(c,0,10)   # clamp obtuse/degenerate
        I+= [i,j]; J+=[j,i]; W+=[0.5*c,0.5*c]
    Wm=sp.coo_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J))),shape=(n,n)).tocsr()
    d=np.asarray(Wm.sum(1)).ravel(); d[d==0]=1
    return sp.diags(d)-Wm, d      # L (positive semidef), weighted degree
def bandpass_normal(P,N,T,t1,ratio=16):
    L,d=cot_lap(P,T); n=len(P); M=sp.diags(d)   # (M + t L) S = M P   (t in edge-units^2, M normalises)
    lu=spl.splu((M+t1*L).tocsc()); S=np.stack([lu.solve(d*P[:,k]) for k in range(3)],1)
    D0=((S-P)*N).sum(1)
    lu2=spl.splu((M+ratio*t1*L).tocsc()); D=D0-lu2.solve(d*D0)
    return D
