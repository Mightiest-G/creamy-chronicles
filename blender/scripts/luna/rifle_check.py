# independent GLB-level check of the baked rifle (numpy LBS, no Blender). Penetration test = Visual Mastery r3 rule:
# a body vert is inside when it is <12 mm from the nearest rifle vert AND >2 mm behind that vert's normal.
import sys,json,numpy as np
sys.path.insert(0,'/workspace/project2/cast300k/scripts')
from luna_glblib import *
from scipy.spatial import cKDTree
res={}
for path in sys.argv[1:]:
    R=Rig(path); j=R.j; b=R.b
    ri=[i for i,n in enumerate(R.nodes) if n.get('name')=='prop_story_rifle'][0]; mi=[i for i,n in enumerate(R.nodes) if n.get('name')=='muzzle'][0]
    pr=j['meshes'][R.nodes[ri]['mesh']]['primitives'][0]
    RV=acc(j,b,pr['attributes']['POSITION']); RN=acc(j,b,pr['attributes']['NORMAL'])
    mloc=np.array(R.nodes[mi].get('translation',[0,0,0])); bx=RV[:,0].max() if mloc[0]<0 else RV[:,0].min()
    names=[n.replace('mixamorig:','') for n in R.names]; jn={n:R.joints[i] for i,n in enumerate(names)}; jidx={n:i for i,n in enumerate(names)}
    P=R.pos; dom=np.array([names[d] for d in R.J[np.arange(len(P)),np.argmax(R.W,axis=1)]])
    wl=lambda nm:(R.W*(R.J==jidx[nm])).sum(1)
    sets=dict(head_neck=np.flatnonzero(np.isin(dom,['Head','Neck'])&(P[:,1]>1.4)),torso=np.flatnonzero(np.isin(dom,['Spine2','Spine1','RightShoulder','LeftShoulder'])),
              torso_vm=np.flatnonzero(np.isin(dom,['Spine','Spine1','Spine2','RightShoulder','LeftShoulder','RightArm','LeftArm','Hips'])),
              lhand=np.flatnonzero(wl('LeftHand')>0.5),rhand=np.flatnonzero(wl('RightHand')>0.5))
    foot={'L':np.flatnonzero(np.isin(dom,['LeftFoot','LeftToeBase'])),'R':np.flatnonzero(np.isin(dom,['RightFoot','RightToeBase']))}
    print(path.split('/')[-1],'set sizes',{k:len(v) for k,v in sets.items()},flush=True)
    out={'rifle_parent':R.nodes[R.par[ri]]['name'],'rifle_tris':int(j['accessors'][pr['indices']]['count']//3)}
    for cn in ['idle','walk','run','aim','fire']:
        T=R.clip_tracks(cn); ts=list(T.values())[0][0]; recs=[]
        step=1 if cn in ('aim','fire','walk','run') else max(1,len(ts)//12)
        for t in ts[::step]:
            W=R.pose(T,float(t)); RW=W[ri]; RWv=RV@RW[:3,:3].T+RW[:3,3]; RNw=RN@RW[:3,:3].T
            mz=W[mi][:3,3]; bt=RWv[np.abs(RV[:,0]-bx)<0.05].mean(0); ax=(mz-bt)/np.linalg.norm(mz-bt)
            Sk=R.skinned(W); tr=cKDTree(RWv)
            rec=dict(yaw=float(np.degrees(np.arctan2(ax[0],ax[2]))),pitch=float(np.degrees(np.arcsin(ax[1]))),butt_sh_cm=float(np.linalg.norm(bt-W[jn['RightArm']][:3,3])*100))
            for k,ids in sets.items():
                if len(ids)==0: rec[k+'_in']=-1; rec[k+'_min_mm']=-1; continue
                d,ix=tr.query(Sk[ids]); sd=((Sk[ids]-RWv[ix])*RNw[ix]).sum(1)
                rec[k+'_in']=int(((d<0.012)&(sd<-0.002)).sum()); rec[k+'_min_mm']=float(d.min()*1000)
            for s_,ids in foot.items(): rec['foot'+s_+'_low_cm']=float(Sk[ids,1].min()*100)
            recs.append(rec)
        out[cn]={k:[round(min(r[k] for r in recs),2),round(max(r[k] for r in recs),2)] for k in recs[0]}
    res[path.split('/')[-1]]=out
    print(path.split('/')[-1],json.dumps(out))
json.dump(res,open(__import__('os').environ.get('OUTJSON','/workspace/project2/cast300k/logs/rifle_check_r4.json'),'w'),indent=1)
