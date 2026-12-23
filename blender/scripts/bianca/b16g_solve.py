# B16g step 2 (meshenv): bi-Laplacian (uniform) refill of the region with 2 fixed rings outside; reports displacement
import sys,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl
PRE=sys.argv[1]; P=np.load(PRE+'_P.npy'); E=np.load(PRE+'_E.npy'); reg=np.load(PRE+'_reg.npy'); n=len(P)
A=sp.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); A.data[:]=1
deg=np.asarray(A.sum(1)).ravel(); L=sp.diags(1/np.maximum(deg,1))@A-sp.eye(n)
# active set = region; neighbourhood for L2 needs 2 rings
r1=reg|(A@reg.astype(float)>0); r2=r1|(A@r1.astype(float)>0)
import os
L2=(L@L).tocsr() if os.environ.get("ORDER","2")=="2" else L.tocsr()
I=np.where(reg)[0]; B=np.where(~reg)[0]
M=L2[I][:,I]; rhs=-(L2[I][:,B]@P[B])
X=np.column_stack([sl.spsolve(M.tocsc(),rhs[:,k]) for k in range(3)])
d=np.linalg.norm(X-P[I],axis=1)
print('SOLVE n',len(I),'disp mm max',round(d.max()*1000,1),'mean',round(d.mean()*1000,1),'p90',round(np.percentile(d,90)*1000,1))
Pn=P.copy(); Pn[I]=X
# signed: outward along radial from body axis (x,y)
c=np.array([P[I,0].mean()*0.45,P[I,1].mean()])
rad=np.linalg.norm(X[:,:2]-c,axis=1)-np.linalg.norm(P[I,:2]-c,axis=1)
print('radial change mm: max out',round(rad.max()*1000,1),'max in',round(rad.min()*1000,1))
np.save(PRE+'_Pnew.npy',Pn)
