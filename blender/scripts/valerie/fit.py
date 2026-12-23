# Build per-bone deform matrices D_b (rest world -> Tripo pose world) from targets.json.
import numpy as np, json
d=np.load("/workspace/project2/tripo_nude/work/dump.npz"); names=list(d['names']); ML=d['ML']; H=d['H']; Tt=d['T']; P=d['P']
TG=json.load(open("/workspace/project2/tripo_nude/work/targets.json")); TG.pop("_note",None)
def rotfrom(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=np.dot(a,b)
    if np.linalg.norm(v)<1e-9: return np.eye(3)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K*(1/(1+c))
mx=lambda n:"mixamorig:"+n
# (bone) -> (head target key, tail target key or None)
FIT={"Hips":("Hips","Spine"),"Spine":("Spine","Spine1"),"Spine1":("Spine1","Spine2"),"Spine2":("Spine2","Spine2_tail"),
     "Neck":("Neck","Head"),"Head":("Head",None)}
for s in ("Left","Right"):
    FIT.update({s+"Shoulder":(s+"Shoulder",s+"Arm"),s+"Arm":(s+"Arm",s+"ForeArm"),s+"ForeArm":(s+"ForeArm",s+"Hand"),
                s+"Hand":(s+"Hand",s+"HandMiddle1"),s+"UpLeg":(s+"UpLeg",s+"Leg"),s+"Leg":(s+"Leg",s+"Foot"),
                s+"Foot":(s+"Foot",s+"ToeBase"),s+"ToeBase":(s+"ToeBase",s+"ToeTip")})
REST_TAILPT={}  # rest point that tail target corresponds to (for scale)
for b,(h,t) in FIT.items():
    if t is None: continue
    if t=="Spine2_tail": REST_TAILPT[b]=Tt[names.index(mx("Spine2"))]
    elif t.endswith("ToeTip"): REST_TAILPT[b]=None   # keep length
    else: REST_TAILPT[b]=H[names.index(mx(t))]
D=np.zeros((len(names),4,4)); Rot=np.zeros((len(names),3,3))
for i,n in enumerate(names):   # bones are in hierarchy order
    p=P[i]; R=ML[i]; Rr=R[:3,:3]
    Rp=Rot[p] if p>=0 else np.eye(3)
    short=n.replace("mixamorig:","")
    if short in FIT:
        hk,tk=FIT[short]; h1=np.array(TG[hk])
        A=Rp@Rr
        if tk is None: Q=np.eye(3); s=1.0
        else:
            t1=np.array(TG[tk]); y0=A[:,1]; Q=rotfrom(y0,t1-h1)
            rp=REST_TAILPT[short]
            s=1.0 if rp is None else np.linalg.norm(t1-h1)/np.linalg.norm(rp-H[i])
        Pr=Q@A; Pm=np.eye(4); Pm[:3,:3]=Pr; Pm[:3,3]=h1
        S=np.diag([1,s,1,1.0])
        D[i]=Pm@S@np.linalg.inv(R); Rot[i]=Q@Rp
    else:
        D[i]=D[p] if p>=0 else np.eye(4); Rot[i]=Rp
    if short in FIT: print(f"{short:14s} s={s:.3f}")
np.save("/workspace/project2/tripo_nude/work/D.npy",D)
