# Round-3 fix 1: per-frame soft-tissue "yield" field for state_nude (breast/torso pressed in behind the arm), all 5 clips.
# For torso verts near an arm: direction d_in = from the arm axis toward the spine chain, perpendicular to the arm axis.
# A ray along d_in through the vertex finds the arm's entry/exit; if the vertex is inside the arm, in front of it (breast poking
# through) or the arm is sunk into the torso just behind it, the vertex goes to exit+MARGIN. Constraints spread by a mesh-harmonic
# field over torso verts within SPREAD (boundary fixed), 4 passes, cumulative. Arm verts, bones, rifle never move.
# Posed deltas -> rest space via inverse blended LBS 3x3.  -- blend out.npz [margin] [spread] [step]
import bpy,sys,os,math,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT=a[1]
MARG=float(a[2]) if len(a)>2 else 0.004; SPR=float(a[3]) if len(a)>3 else 0.08; STEP=int(a[4]) if len(a)>4 else 1
MODE=os.environ.get("MODE","dir1"); SMOOTH=int(os.environ.get("SMOOTH","0")); DEEP=float(os.environ.get("DEEP","0.10")); CAP=float(os.environ.get("CAP","0.12"))
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]; body=bpy.data.objects["state_nude"]; me=body.data
if me.shape_keys:
    for kb in me.shape_keys.key_blocks[1:]: kb.value=0
gname={g.index:g.name for g in body.vertex_groups}; N=len(me.vertices)
bones=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bones)}
dom=[]; rows=[];cols=[];vals=[]; wam=np.zeros(N); wshd=np.zeros(N)
for v in me.vertices:
    gs=[(g.weight,gname[g.group]) for g in v.groups]; dom.append(max(gs)[1] if gs else "")
    wam[v.index]=sum(w for w,n in gs if any(k in n for k in ("LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand")))
    wshd[v.index]=sum(w for w,n in gs if 'Shoulder' in n)
    s=sum(w for w,n in gs if n in bidx) or 1
    for w,n in gs:
        if n in bidx and w>0: rows.append(v.index); cols.append(bidx[n]); vals.append(w/s)
Wm=sp.csr_matrix((vals,(rows,cols)),shape=(N,len(bones)))
ARM=np.array([any(k in d for k in ("LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand")) for d in dom])
TOR=np.array([any(k in d for k in ("Spine","Hips","jiggle_breast")) for d in dom])
SIDE=np.array(["L" if "Left" in d else ("R" if "Right" in d else "") for d in dom])
P0=np.array([v.co[:] for v in me.vertices])
ka=cKDTree(P0[ARM]); dT=ka.query(P0[TOR])[0]; torIds=np.where(TOR)[0][(dT>0.03)&(wam[TOR]<0.05)]   # armpit seam excluded (as selfcol)
polys=[tuple(p.vertices) for p in me.polygons]
armPs={s:[p for p in polys if all(ARM[i] and SIDE[i]==s for i in p)] for s in "LR"}
# spread set (R3.8b): torso + clavicle/shoulder-dominant skin, so the field has no fixed islands inside the breast/trap (checkerboard spikes)
SPS=TOR|np.array([("Shoulder" in d) for d in dom])
nb=[[] for _ in range(N)]
for e in me.edges:
    x,y=e.vertices
    if SPS[x] and SPS[y]: nb[x].append(y); nb[y].append(x)
kT0=cKDTree(P0)
anb=[[] for _ in range(N)]
for e in me.edges:
    x,y=e.vertices
    if ARM[x] and ARM[y]: anb[x].append(y); anb[y].append(x)
torP=[p for p in polys if all(TOR[i] for i in p)]
wsh=np.zeros(N)
for v in me.vertices: wsh[v.index]=sum(x.weight for x in v.groups if any(k in gname[x.group] for k in ("Shoulder","Spine2","Neck")))
kt_=cKDTree(P0[TOR]); dA_=kt_.query(P0[ARM])[0]; armIds=np.where(ARM)[0][(dA_>0.03)&(wsh[ARM]<0.05)]
def centres_T():
    C=[]
    for b in ["Hips","Spine","Spine1","Spine2","LeftShoulder","RightShoulder"]:
        pb=arm.pose.bones["mixamorig:"+b]; h,t=np.array((arm.matrix_world@pb.head)[:]),np.array((arm.matrix_world@pb.tail)[:])
        C+=[h+(t-h)*s for s in (0.0,0.25,0.5,0.75,1.0)]
    for b in ("jiggle_breast_L","jiggle_breast_R"): C.append(np.array((arm.matrix_world@arm.pose.bones[b].head)[:]))
    return C
def seg_pts(names):
    out=[]
    for b in names:
        pb=arm.pose.bones["mixamorig:"+b]; out.append((np.array((arm.matrix_world@pb.head)[:]),np.array((arm.matrix_world@pb.tail)[:])))
    return out
def closest_on(segs,p):
    best=None
    for h,t in segs:
        u=t-h; L=u@u; s=np.clip(((p-h)@u)/L,0,1); c=h+s*u; d=np.linalg.norm(p-c)
        if best is None or d<best[0]: best=(d,c,u/np.sqrt(L))
    return best
def harmonic(cons):
    ids=np.array(list(cons.keys())); kc=cKDTree(P0[ids])
    reg=np.unique(np.concatenate([np.array(r,int) for r in kT0.query_ball_point(P0[ids],SPR)])); reg=reg[SPS[reg]]
    dC=kc.query(P0[reg])[0]
    unk=[int(i) for i,dc in zip(reg,dC) if int(i) not in cons and dc<SPR*0.98]; ui={v:k for k,v in enumerate(unk)}
    out=dict(cons)
    if unk:
        r=[];c=[];v=[]; B=np.zeros((len(unk),3))
        for k,i in enumerate(unk):
            nn=nb[i]; r.append(k);c.append(k);v.append(max(len(nn),1))
            for j in nn:
                if j in ui: r.append(k);c.append(ui[j]);v.append(-1)
                elif j in cons: B[k]+=cons[j]
        X=spl.splu(sp.csc_matrix((v,(r,c)),shape=(len(unk),)*2)).solve(B)
        for k,i in enumerate(unk): out[i]=X[k]
    return out
CL=os.environ.get("CLIPS","idle,walk,run,aim,fire").split(",")
frames=[]; Ds=[]
for clip in CL:
    act=bpy.data.actions[clip]; arm.animation_data.action=act; f0,f1=int(act.frame_range[0]),int(math.ceil(act.frame_range[1]))
    fl=list(range(f0,f1+1,STEP)); fl+=[f1] if fl[-1]!=f1 else []
    for f in fl:
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
        Q0=np.array([v.co[:] for v in m.vertices]); be.to_mesh_clear()
        Ms=np.array([[(arm.matrix_world@arm.pose.bones[b].matrix@arm.data.bones[b].matrix_local.inverted())[i][j] for i in range(3) for j in range(3)] for b in bones])
        A=(Wm@Ms).reshape(N,3,3)
        spine=seg_pts(["Hips","Spine","Spine1","Spine2","Neck"])
        co=[Vector(x) for x in Q0]
        sides={}
        for s,S in (("L","Left"),("R","Right")):
            ids=np.where(ARM&(SIDE==s))[0]
            cand=torIds[cKDTree(Q0[ids]).query(Q0[torIds],distance_upper_bound=0.08)[0]<0.08]
            sides[s]=(BVHTree.FromPolygons(co,armPs[s]),seg_pts([S+"Arm",S+"ForeArm",S+"Hand"]),cand)
        Dside={}
        for s_,(tA_,segs_,cand_) in sides.items():
            acc_=np.zeros(3)
            for i in cand_:
                _,c,u=closest_on(segs_,Q0[i]); _,bsp,_=closest_on(spine,c); d=bsp-c; d-=(d@u)*u
                if np.linalg.norm(d)>1e-6: acc_+=d/np.linalg.norm(d)
            Dside[s_]=acc_/max(np.linalg.norm(acc_),1e-9)
        Dp=np.zeros((N,3)); need={}; log=[]
        for it in range(int(os.environ.get('ITERS','6'))):
            Q=Q0+Dp; cons={}
            for s,(tA,segs,cand) in sides.items():
                for i in cand:
                    if MODE=="radial" or wshd[i]>=0.2:   # shoulder-junction skin: push straight out of the deltoid
                        p=Q[i]; _,c,u=closest_on(segs,p); r=p-c; r-=(r@u)*u; L=np.linalg.norm(r)
                        if L<1e-6 or L>0.09: continue
                        rd=r/L; loc,nn,fi,dd=tA.ray_cast(Vector(c),Vector(rd),0.12)
                        if loc is None: continue
                        if L<dd+MARG:
                            v=rd*min(dd+MARG-L,CAP)
                            if i not in cons or np.linalg.norm(v)>np.linalg.norm(cons[i]): cons[i]=v
                        continue
                    p=Q0[i]
                    if MODE=="dir1": d=Dside[s]
                    else:
                        _,c,u=closest_on(segs,p); _,bsp,_=closest_on(spine,c)
                        d=bsp-c; d-= (d@u)*u; L=np.linalg.norm(d)
                        if L<1e-6: continue
                        d/=L
                    dv=Vector(d); q=Vector(Q[i]); o=q-dv*0.15; t=0.0; hits=[]
                    while t<0.15+DEEP+0.1:
                        loc,nn,fi,dd=tA.ray_cast(o+dv*t,dv,0.5)
                        if loc is None: break
                        t+=dd; hits.append((t-0.15,nn.dot(dv)<0)); t+=1e-5
                    best=None; k=0
                    while k<len(hits):
                        if hits[k][1]:
                            j=next((j for j in range(k+1,len(hits)) if not hits[j][1]),None)
                            if j is None: break
                            tin,tout=hits[k][0],hits[j][0]
                            if tout>-MARG and tin<DEEP: best=max(best if best is not None else -1,tout)
                            k=j+1
                        else: k+=1
                    if best is not None:
                        v=d*min(best+MARG,CAP)
                        if i not in cons or np.linalg.norm(v)>np.linalg.norm(cons[i]): cons[i]=v
            if not cons: log.append(0); break
            for i,v in cons.items(): need[i]=Dp[i]+v
            mm=np.array([np.linalg.norm(v) for v in cons.values()])*1000; log.append((len(cons),round(float(np.median(mm)),1),round(float(mm.max()),1)))
            H=harmonic(need); Dp[:]=0
            for i,v in H.items(): Dp[i]=v
            # extra smoothing of the field (removes shear between neighbours), then restore each constraint's clearance along its push direction
            for _ in range(SMOOTH):
                act=np.array(list(H.keys())); Dn=Dp.copy()
                for i in act:
                    nn=nb[i]
                    if nn: Dn[i]=0.5*Dp[i]+0.5*Dp[nn].mean(0)
                Dp=Dn
                for i,v in need.items():
                    dn_=v/max(np.linalg.norm(v),1e-9); short=np.linalg.norm(v)-Dp[i]@dn_
                    if short>0: Dp[i]+=dn_*short
        # final: inner-arm verts still poking into the (moved) torso side are lifted out along the torso normal (+3 mm), 1-ring half
        CT=[Vector(x) for x in centres_T()]
        for it2 in range(3):
            Q=Q0+Dp; tT=BVHTree.FromPolygons([Vector(x) for x in Q],torP); nfix=0
            for i in armIds:
                p=Vector(Q[i]); loc,n,_,dd=tT.find_nearest(p,0.08)
                if loc is None or not (p-loc).dot(n)<-0.0005: continue
                c=min(CT,key=lambda c:(c-loc).length); no=n if n.dot(loc-c)>=0 else -n; dep=-(p-loc).dot(no)
                if dep>0.0005 and (p-c).length<(loc-c).length:
                    v=np.array(no[:])*(dep+0.003); Dp[i]+=v; nfix+=1
                    for j in anb[i]: Dp[j]+=0.5*v
            if not nfix: break
            log.append(("arm",nfix))
        nzi=np.where(np.abs(Dp).sum(1)>0)[0]
        Dr=np.zeros((N,3),np.float32)
        if len(nzi): Dr[nzi]=np.linalg.solve(A[nzi],Dp[nzi][:,:,None])[:,:,0]
        frames.append(f"{clip}:{f}"); Ds.append(Dr)
        print("SOLVE",clip,f,log,"max mm",round(float(np.linalg.norm(Dp,axis=1).max())*1000,1),flush=True)
D=np.stack(Ds); used=np.where(np.abs(D).sum((0,2))>0)[0]
np.savez_compressed(OUT,ids=used,D=D[:,used],frames=np.array(frames),margin=MARG,spread=SPR)
print("DONE frames",len(frames),"verts touched",len(used))
