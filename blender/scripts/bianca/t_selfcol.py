# B17: hits are confirmed by ray parity from 0.5 mm outside the vertex along its own normal (= inside the OTHER part's volume) (t_selfcol_b16.py = previous version without confirmation)
# Round-3 body SELF-collision check: arm verts (upper arm, forearm, hand) inside the torso/breast surface AND
# torso/breast verts inside the arm surface, posed, per frame, all 5 clips.  check_tripo.py / check_all.py never saw this:
# v2: torso verts with >=0.05 arm-bone weight are treated as shoulder-junction seam (symmetric to the arm-side guard).
# their "core" region has no breast groups and only tests forearm/hand.
# -- blend out.json [step=1] [weights.json]   (weights.json: {clip: {frame: {shape_key: value}}} applied before evaluation)
import bpy,sys,json,math,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT=a[1]; STEP=int(a[2]) if len(a)>2 else 1
W=json.load(open(a[3])) if len(a)>3 and a[3]!="-" else {}
sc=bpy.context.scene; arm=bpy.data.objects["Bianca_Rig"]; body=bpy.data.objects[os.environ.get("MESH","char_bianca_nude")]
for _t in arm.animation_data.nla_tracks: _t.mute=True; me=body.data
gname={g.index:g.name for g in body.vertex_groups}
dom=[]; wsh=np.zeros(len(me.vertices)); wam=np.zeros(len(me.vertices))
for v in me.vertices:
    gs=[(g.weight,gname[g.group]) for g in v.groups]; dom.append(max(gs)[1] if gs else "")
    wsh[v.index]=sum(w for w,n in gs if ("Shoulder" in n or "Spine2" in n or "Neck" in n))
    wam[v.index]=sum(w for w,n in gs if any(k in n for k in ("LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand")))
side=lambda n:"L" if "Left" in n or n.endswith("_L") else ("R" if "Right" in n or n.endswith("_R") else "")
ARM=np.array([any(k in d for k in ("LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand")) for d in dom])
TOR=np.array([any(k in d for k in ("Spine","Hips","jiggle_breast")) for d in dom])
P0=np.array([v.co[:] for v in me.vertices])
# junction guard: arm verts that blend into shoulder/spine, or sit within 3 cm (rest) of the torso, are the armpit seam, not contact
from mathutils.kdtree import KDTree as _KD
class cKDTree:
    def __init__(s,P):
        s.k=_KD(len(P)); [s.k.insert(Vector(p),i) for i,p in enumerate(P)]; s.k.balance()
    def query(s,Q): return (np.array([s.k.find(Vector(q))[2] for q in Q]),None)
kt=cKDTree(P0[TOR]); dA=kt.query(P0[ARM])[0]
armIds=np.where(ARM)[0][(dA>0.03)&(wsh[ARM]<0.05)]
ka=cKDTree(P0[ARM]); dT=ka.query(P0[TOR])[0]; torIds=np.where(TOR)[0][(dT>0.03)&(wam[TOR]<0.05)]   # v2 (R3.6): symmetric seam guard, torso verts skinned >=5% to an arm bone = shoulder junction
polys=[tuple(p.vertices) for p in me.polygons]
torP=[p for p in polys if all(TOR[i] for i in p)]; armP=[p for p in polys if all(ARM[i] for i in p)]
BC_T=["Hips","Spine","Spine1","Spine2","LeftShoulder","RightShoulder"]; BC_A=["LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand"]
def centres(names,extra=()):
    C=[]
    for b in names:
        pb=arm.pose.bones["mixamorig:"+b]; h,t=arm.matrix_world@pb.head,arm.matrix_world@pb.tail
        C+=[h.lerp(t,s) for s in (0.0,0.25,0.5,0.75,1.0)]
    for b in extra:
        pb=arm.pose.bones[b]; C.append(arm.matrix_world@pb.head)
    return C
def inside(t,C,p,tol=0.001,rng=0.08):
    loc,n,_,d=t.find_nearest(p,rng)
    if loc is None or not (p-loc).dot(n)<-tol: return 0.0
    c=min(C,key=lambda c:(c-loc).length); no=n if n.dot(loc-c)>=0 else -n
    dep=-(p-loc).dot(no)
    return dep if (dep>tol and (p-c).length<(loc-c).length) else 0.0
sk=me.shape_keys
eyeset=set(i for p in me.polygons if p.material_index==1 for i in p.vertices)
allP=[tuple(p.vertices) for p in me.polygons if p.vertices[0] not in eyeset]
RD=[Vector((0,0,1)),Vector((0.3,1,0.2)).normalized(),Vector((-1,0.1,-0.3)).normalized()]
R={}; DETAIL={}
import os
CL=os.environ.get("CLIPS","idle,walk,run,aim,fire").split(",")
for clip in CL:
    if clip=="rest":
        arm.animation_data.action=None
        for pb in arm.pose.bones: pb.matrix_basis.identity()
        f0=f1=1
    else:
        act=bpy.data.actions[clip]; arm.animation_data.action=act
        f0,f1=int(act.frame_range[0]),int(math.ceil(act.frame_range[1]))
    tot=0; worst=(0,None); frames={}
    for f in range(f0,f1+1,STEP):
        if sk:
            for kb in sk.key_blocks[1:]: kb.value=float(W.get(clip,{}).get(str(f),{}).get(kb.name,0.0))
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
        co=[Vector(v.co) for v in m.vertices]; nrm=[Vector(v.normal) for v in m.vertices]; be.to_mesh_clear()
        tT=BVHTree.FromPolygons(co,torP); tA=BVHTree.FromPolygons(co,armP)
        CT=centres(BC_T); CA=centres(BC_A)
        hitA=[(int(i),inside(tT,CT,co[i])) for i in armIds]; hitA=[h for h in hitA if h[1]>0]
        hitT=[(int(i),inside(tA,CA,co[i])) for i in torIds]; hitT=[h for h in hitT if h[1]>0]
        # B17: confirm each hit by ray parity against the whole closed body shell (faces using the vertex ignored), 2 of 3 rays odd
        tF=BVHTree.FromPolygons(co,allP)
        def par(i):
            vt=0
            for dv in RD:
                o_=co[i]+nrm[i]*5e-4; k=0
                for _ in range(80):
                    l,nn,fi,dd=tF.ray_cast(o_,dv)
                    if l is None: break
                    k+=1
                    o_=l+dv*1e-5
                vt+=k%2
            return vt>=2
        hitA=[h for h in hitA if par(h[0])]; hitT=[h for h in hitT if par(h[0])]
        n=len(hitA)+len(hitT); tot+=n
        md=max([d for _,d in hitA+hitT] or [0])
        if md>worst[0]: worst=(md,f)
        frames[f]={"arm_in_torso":len(hitA),"torso_in_arm":len(hitT),"max_mm":round(md*1000,1)}
        DETAIL.setdefault(clip,{})[f]={"A":hitA,"T":hitT}
    R[clip]={"penetrating_vert_frames":tot,"bad_frames":sum(1 for v in frames.values() if v["arm_in_torso"]+v["torso_in_arm"]),
             "frames_checked":len(frames),"max_depth_mm":round(worst[0]*1000,1),"worst_frame":worst[1],"per_frame":frames}
    print("SELFCOL",clip,R[clip]["penetrating_vert_frames"],"bad",R[clip]["bad_frames"],"/",len(frames),"max mm",R[clip]["max_depth_mm"],"@",worst[1])
json.dump(R,open(OUT,"w"),indent=1)
json.dump(DETAIL,open(OUT.replace(".json","_detail.json"),"w"))
print("arm test verts",len(armIds),"torso test verts",len(torIds))
