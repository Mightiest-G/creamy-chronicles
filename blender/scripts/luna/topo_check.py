import sys,json,numpy as np
sys.path.insert(0,'/workspace/project2/cast300k/scripts')
from luna_glblib import *
import scipy.sparse as sp, scipy.sparse.csgraph as cg
from collections import Counter
for path in sys.argv[1:]:
    R=Rig(path); P=R.pos; F=R.idx
    q=np.round(P/1e-5).astype(np.int64); _,inv=np.unique(q,axis=0,return_inverse=True); inv=inv.reshape(-1); Fw=inv[F]
    e=np.sort(np.concatenate([Fw[:,[0,1]],Fw[:,[1,2]],Fw[:,[2,0]]]),1); ue,cnt=np.unique(e,axis=0,return_counts=True)
    n=inv.max()+1; A=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)); k,lbl=cg.connected_components(A,directed=False)
    tc=Counter(lbl[Fw[:,0]]); sizes=sorted(tc.values(),reverse=True)
    deg=(Fw[:,0]==Fw[:,1])|(Fw[:,1]==Fw[:,2])|(Fw[:,0]==Fw[:,2])
    print(path.split('/')[-1],json.dumps(dict(tris=len(F),verts=len(P),welded_verts=int(n),boundary_edges=int((cnt==1).sum()),nonmanifold_edges=int((cnt>2).sum()),islands=len(sizes),island_tris=sizes[:6],small_islands_lt200=int(sum(1 for s in sizes if s<200)),degenerate_tris=int(deg.sum()))))
