# region-aware weight transfer (closest point on source triangles, barycentric interp) + smoothing
import numpy as np, trimesh, sys, time
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
W="/workspace/project2/tripo_nude/work/"
IN=sys.argv[1] if len(sys.argv)>1 else W+"xfer_in.npz"; OUT=sys.argv[2] if len(sys.argv)>2 else W+"xfer_out.npz"
MODE=sys.argv[3] if len(sys.argv)>3 else 'pose'; POSE=MODE!='rest'
d=np.load(IN); SV,SF,SW,TV,TF=d['SV'],d['SF'],d['SW'],d['TV'],d['TF']; names=list(d['names'])
idx=lambda keys:[i for i,n in enumerate(names) if any(k in n for k in keys)]
def chain(side,parts): return [i for i,n in enumerate(names) if n.startswith("mixamorig:"+side) and any(p in n for p in parts)]
armL=chain("Left",["Arm","ForeArm","Hand"]); armR=chain("Right",["Arm","ForeArm","Hand"])
armL=[i for i in armL if "Shoulder" not in names[i]]; armR=[i for i in armR if "Shoulder" not in names[i]]
lowL=chain("Left",["ForeArm","Hand"]); lowR=chain("Right",["ForeArm","Hand"])
legL=chain("Left",["UpLeg","Leg","Foot","Toe"]); legR=chain("Right",["UpLeg","Leg","Foot","Toe"])
wr=[names.index("weapon_r")]
# --- Tripo regions (by connectivity of submeshes)
def comps(fmask):
    F=TF[fmask]; n=len(TV)
    r=np.r_[F[:,0],F[:,1],F[:,2]]; c=np.r_[F[:,1],F[:,2],F[:,0]]
    G=coo_matrix((np.ones(len(r)),(r,c)),shape=(n,n)); k,lab=connected_components(G,directed=False)
    used=np.zeros(n,bool); used[F.ravel()]=True; return lab,used
import seg
reg=seg.segment(TV,TF) if MODE=='pose' else (np.load(W+'reg.npy',allow_pickle=True).astype(object) if MODE=='restseg' else np.full(len(TV),'torso',dtype=object))
if MODE=='restseg': TV=d['TVrest']
print({r:int((reg==r).sum()) for r in set(reg)})
sw_sum=lambda ch: SW[:,ch].sum(1)
SRC={"armL":sw_sum(armL)>0.5,"armR":sw_sum(armR)>0.5,"legL":sw_sum(legL)>0.3,"legR":sw_sum(legR)>0.3,
     "torso":(sw_sum(lowL)<0.1)&(sw_sum(lowR)<0.1) if POSE else np.ones(len(SV),bool)}
OW=np.zeros((len(TV),len(names)),np.float32)
for r,sm in SRC.items():
    tm=(reg==r)
    if not tm.any(): continue
    fm=sm[SF].all(1); M=trimesh.Trimesh(SV,SF[fm],process=False)
    t=time.time(); cp,dist,tid=trimesh.proximity.closest_point(M,TV[tm])
    tri=SV[SF[fm][tid]]; bc=trimesh.triangles.points_to_barycentric(tri,cp); bc=np.nan_to_num(bc,nan=1/3,posinf=1/3,neginf=1/3); bc=np.clip(bc,0,1)+1e-9; bc/=bc.sum(1,keepdims=True)
    Wsrc=SW[SF[fm][tid]]  # n,3,B
    OW[tm]=np.einsum('nk,nkb->nb',bc,Wsrc); print(r,tm.sum(),"maxdist",dist.max().round(3),"t",round(time.time()-t,1))
# smoothing (Laplacian on Tripo mesh), few iterations
n=len(TV); r=np.r_[TF[:,0],TF[:,1],TF[:,2],TF[:,1],TF[:,2],TF[:,0]]; c=np.r_[TF[:,1],TF[:,2],TF[:,0],TF[:,0],TF[:,1],TF[:,2]]
ia=np.isin(reg,["armL","armR"]); zz=TV[:,2]
block=((ia[r]!=ia[c])&(np.minimum(zz[r],zz[c])<1.24)) | (((reg[r]=="legL")&(reg[c]=="legR"))|((reg[r]=="legR")&(reg[c]=="legL"))) | (((reg[r]=="armL")&(reg[c]=="armR"))|((reg[r]=="armR")&(reg[c]=="armL")))
same=~block; r,c=r[same],c[same]
A=coo_matrix((np.ones(len(r)),(r,c)),shape=(n,n)).tocsr(); A.data[:]=1; deg=np.maximum(np.array(A.sum(1)).ravel(),1)
IT=int(sys.argv[4]) if len(sys.argv)>4 else 4
for _ in range(IT): OW=np.where(deg[:,None]>0,0.5*OW+0.5*(A@OW)/deg[:,None],OW)
OW/=OW.sum(1,keepdims=True)
np.savez(OUT,W=OW,reg=reg.astype(str))
