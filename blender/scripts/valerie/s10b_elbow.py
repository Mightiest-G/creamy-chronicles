# Round-3 fix 1, stage A: nude-only "elbow flare" per frame. Both hands hold the rifle in every clip (wrist 4 cm from the
# rifle surface), so the arm chain may only swing about the shoulder->wrist axis (grip, rifle, bone tracks untouched).
# Per frame & arm: search the swing angle minimising arm<->torso/breast penetration (selfcol.py definitions) + 2 mm/deg penalty.
# -- blend out.json [step]      out: {clip:{frame:[thL,c0L,n0L,cL,nL, thR,c0R,n0R,cR,nR]}} (cost = summed depth mm)
import bpy,sys,os,math,json,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); OUT=a[1]; STEP=int(a[2]) if len(a)>2 else 1
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]; body=bpy.data.objects["state_nude"]; me=body.data
gname={g.index:g.name for g in body.vertex_groups}; N=len(me.vertices)
dom=[]; wsh=np.zeros(N); wch={"L":np.zeros(N),"R":np.zeros(N)}
for v in me.vertices:
    gs=[(g.weight,gname[g.group]) for g in v.groups]; dom.append(max(gs)[1] if gs else "")
    wsh[v.index]=sum(w for w,n in gs if ("Shoulder" in n or "Spine2" in n or "Neck" in n))
    tw=sum(w for w,n in gs) or 1
    for s,S in (("L","Left"),("R","Right")): wch[s][v.index]=sum(w for w,n in gs if n in (f"mixamorig:{S}Arm",f"mixamorig:{S}ForeArm"))/tw
ARM=np.array([any(k in d for k in ("LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand")) for d in dom])
TOR=np.array([any(k in d for k in ("Spine","Hips","jiggle_breast")) for d in dom])
SIDE=np.array(["L" if "Left" in d else ("R" if "Right" in d else "") for d in dom])
P0=np.array([v.co[:] for v in me.vertices])
kt=cKDTree(P0[TOR]); dA=kt.query(P0[ARM])[0]; armIds=np.where(ARM)[0][(dA>0.03)&(wsh[ARM]<0.05)]
ka=cKDTree(P0[ARM]); dT=ka.query(P0[TOR])[0]; torIds=np.where(TOR)[0][dT>0.03]
polys=[tuple(p.vertices) for p in me.polygons]
torP=[p for p in polys if all(TOR[i] for i in p)]
armPs={s:[p for p in polys if all(ARM[i] and SIDE[i]==s for i in p)] for s in "LR"}
def centres(names,extra=()):
    C=[]
    for b in names:
        pb=arm.pose.bones["mixamorig:"+b]; h,t=arm.matrix_world@pb.head,arm.matrix_world@pb.tail
        C+=[h.lerp(t,s) for s in (0.0,0.25,0.5,0.75,1.0)]
    for b in extra: C.append(arm.matrix_world@arm.pose.bones[b].head)
    return C
def inside(t,C,p,tol=0.001,rng=0.08):
    loc,n,_,d=t.find_nearest(p,rng)
    if loc is None or not (p-loc).dot(n)<-tol: return 0.0
    c=min(C,key=lambda c:(c-loc).length); no=n if n.dot(loc-c)>=0 else -n
    dep=-(p-loc).dot(no)
    return dep if (dep>tol and (p-c).length<(loc-c).length) else 0.0
def rot(Q,s,th,ax):
    o,u=ax; R=np.array(Matrix.Rotation(math.radians(th),3,Vector(u)))
    X=Q.copy(); m=wch[s]>0
    X[m]=Q[m]+wch[s][m,None]*(((Q[m]-o)@R.T+o)-Q[m]); return X
def cost(Q,s,tT,CT,CA):
    co=[Vector(x) for x in Q]; tA=BVHTree.FromPolygons(co,armPs[s])
    ids=armIds[SIDE[armIds]==s]; c=0.0; n=0
    for i in ids:
        d=inside(tT,CT,co[i])
        if d>0: c+=d; n+=1
    near=torIds[cKDTree(Q[ids]).query(Q[torIds],distance_upper_bound=0.07)[0]<0.07]
    for i in near:
        d=inside(tA,CA,co[i])
        if d>0: c+=d; n+=1
    return c*1000,n
CL=os.environ.get("CLIPS","idle,walk,run,aim,fire").split(","); R={}
THS=[float(x) for x in os.environ.get("THS","-8,8,-16,16,-24,24,-32,32,-40,40").split(",")]; PEN=float(os.environ.get("PEN","2.0"))
for clip in CL:
    act=bpy.data.actions[clip]; arm.animation_data.action=act; f0,f1=int(act.frame_range[0]),int(math.ceil(act.frame_range[1])); R[clip]={}
    fl=list(range(f0,f1+1,STEP)); fl+=[f1] if fl[-1]!=f1 else []
    for f in fl:
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
        Q0=np.array([v.co[:] for v in m.vertices]); be.to_mesh_clear()
        tT=BVHTree.FromPolygons([Vector(x) for x in Q0],torP); CT=centres(["Hips","Spine","Spine1","Spine2","LeftShoulder","RightShoulder"],("jiggle_breast_L","jiggle_breast_R"))
        res=[]
        for s,S in (("L","Left"),("R","Right")):
            sh=np.array((arm.matrix_world@arm.pose.bones[f"mixamorig:{S}Arm"].head)[:]); wr=np.array((arm.matrix_world@arm.pose.bones[f"mixamorig:{S}Hand"].head)[:])
            ax=(sh,(wr-sh)/np.linalg.norm(wr-sh))
            # swung arm: bone centres rotate too
            def CAof(th):
                R_=Matrix.Rotation(math.radians(th),3,Vector(ax[1])); o=Vector(ax[0])
                return [o+R_@(c-o) for c in centres([S+k for k in ("Arm","ForeArm")])]+centres([S+"Hand"])
            c0,n0=cost(Q0,s,tT,CT,CAof(0)); best=(c0,0.0,n0)
            if n0:
                tried={0.0:(c0,n0)}
                for th in THS:
                    tried[th]=cost(rot(Q0,s,th,ax),s,tT,CT,CAof(th))
                b=min(tried,key=lambda t:tried[t][0]+abs(t)*PEN)
                for th in (b-4,b+4):
                    if th not in tried: tried[th]=cost(rot(Q0,s,th,ax),s,tT,CT,CAof(th))
                b=min(tried,key=lambda t:tried[t][0]+abs(t)*PEN); best=(tried[b][0],b,tried[b][1])
            res+=[best[1],round(c0,1),n0,round(best[0],1),best[2]]
        R[clip][f]=res; print("ELB",clip,f,res,flush=True)
        json.dump(R,open(OUT,"w"))
