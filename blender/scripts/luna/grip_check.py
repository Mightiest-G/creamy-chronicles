# right hand vs rifle grip: distance from right-hand verts (weight>0.5 on RightHand, or nearest verts to RightHand bone if none) to rifle; grip centre distance
import sys,json,numpy as np
sys.path.insert(0,'/workspace/project2/cast300k/scripts')
from luna_glblib import *
from scipy.spatial import cKDTree
for path in sys.argv[1:]:
    R=Rig(path); j=R.j; b=R.b
    ri=[i for i,n in enumerate(R.nodes) if n.get('name')=='prop_story_rifle'][0]
    pr=j['meshes'][R.nodes[ri]['mesh']]['primitives'][0]; RV=acc(j,b,pr['attributes']['POSITION'])
    names=[n.replace('mixamorig:','') for n in R.names]; jidx={n:i for i,n in enumerate(names)}; jn={n:R.joints[i] for i,n in enumerate(names)}
    P=R.pos; wr=(R.W*(R.J==jidx['RightHand'])).sum(1); ids=np.flatnonzero(wr>0.5); how='weight>0.5'
    dom=np.array([names[d] for d in R.J[np.arange(len(P)),np.argmax(R.W,axis=1)]])
    out={'rhand_verts_w05':int(len(ids)),'dom_RightHand':int((dom=='RightHand').sum()),'dom_RightForeArm':int((dom=='RightForeArm').sum())}
    for cn,fr in [('aim',None),('idle',None)]:
        T=R.clip_tracks(cn); ts=list(T.values())[0][0]; t=float(ts[len(ts)//2])
        W=R.pose(T,t); Sk=R.skinned(W); RW=W[ri]; RWv=RV@RW[:3,:3].T+RW[:3,3]
        hb=W[jn['RightHand']][:3,3]
        near=ids if len(ids) else np.argsort(np.linalg.norm(Sk-hb,axis=1))[:300]
        d=cKDTree(RWv).query(Sk[near])[0]
        out[cn]=dict(hand_bone=[round(float(x),3) for x in hb],min_hand_to_rifle_mm=round(float(d.min())*1000,1),hand_verts_within_15mm=int((d<0.015).sum()),n=len(near))
        # right hand verts near hip? distance of right hand verts to right thigh
    print(path.split('/')[-1],json.dumps(out))
