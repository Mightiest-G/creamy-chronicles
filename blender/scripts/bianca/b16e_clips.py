# B16e: retarget 5 rifle clips with per-clip additive upper-arm offsets (abduction + forward flexion, in the Spine2 frame),
# found by grid search against arm<->torso self-collision and hand-inside-body; left hand IK keeps the original right->left hand
# relation (rifle grip) so a rifle on weapon_r still meets both hands. Writes actions + NLA tracks. Args: src out [step]
import bpy,sys,json,math,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; STEP=int(A[2]) if len(A)>2 else 3
FIX=json.loads(A[3]) if len(A)>3 else None    # optional fixed params {clip:[abd,flx]}
bpy.ops.wm.open_mainfile(filepath=SRC)
tgt=bpy.data.objects['Bianca_Rig']; tmw=tgt.matrix_world.copy()
if not tgt.animation_data: tgt.animation_data_create()
for t in list(tgt.animation_data.nla_tracks): tgt.animation_data.nla_tracks.remove(t)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
body=bpy.data.objects['char_bianca_nude']; me=body.data
order=[]
def walk(b): order.append(b.name); [walk(c) for c in b.children]
for b in tgt.data.bones:
    if b.parent is None: walk(b)
bones=tgt.data.bones
trest={b.name:(tmw@b.matrix_local) for b in bones}
Lrel={b.name:(b.parent.matrix_local.inverted()@b.matrix_local) for b in bones if b.parent}
hn='mixamorig:Hips'
# ---------- mesh test sets (same logic as selfcol.py) ----------
gname={g.index:g.name for g in body.vertex_groups}
eyev=set(i for p in me.polygons if p.material_index==1 for i in p.vertices)
dom=[];wsh=np.zeros(len(me.vertices));wam=np.zeros(len(me.vertices))
AK=("LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand")
for v in me.vertices:
    gs=[(g.weight,gname[g.group]) for g in v.groups]; dom.append(max(gs)[1] if gs else "")
    wsh[v.index]=sum(w for w,n in gs if ("Shoulder" in n or "Spine2" in n or "Neck" in n))
    wam[v.index]=sum(w for w,n in gs if any(k in n for k in AK))
ARM=np.array([any(k in d for k in AK) for d in dom]); TOR=np.array([any(k in d for k in ("Spine","Hips")) for d in dom])
LEG=np.array([any(k in d for k in ("UpLeg","LeftLeg","RightLeg")) for d in dom])
HAND=np.array([("Hand" in d) for d in dom])
for i in eyev: ARM[i]=TOR[i]=LEG[i]=HAND[i]=False
P0=np.array([v.co[:] for v in me.vertices])
def kd(ids):
    k=KDTree(len(ids)); [k.insert(Vector(P0[i]),j) for j,i in enumerate(ids)]; k.balance(); return k
tor_i=np.where(TOR)[0]; arm_i=np.where(ARM)[0]
kt=kd(tor_i); ka=kd(arm_i)
armIds=[i for i in arm_i if kt.find(Vector(P0[i]))[2]>0.03 and wsh[i]<0.05]
torIds=[i for i in tor_i if ka.find(Vector(P0[i]))[2]>0.03 and wam[i]<0.05]
handIds=[i for i in np.where(HAND)[0] if kt.find(Vector(P0[i]))[2]>0.02]
polys=[tuple(p.vertices) for p in me.polygons if p.material_index==0]
torP=[p for p in polys if all(TOR[i] for i in p)]; armP=[p for p in polys if all(ARM[i] for i in p)]
bodP=[p for p in polys if all(TOR[i] or LEG[i] for i in p)]
BC_T=["Hips","Spine","Spine1","Spine2","LeftShoulder","RightShoulder"]; BC_A=list(AK)
BC_B=["Hips","Spine","Spine1","Spine2","LeftUpLeg","RightUpLeg","LeftLeg","RightLeg"]
def centres(names):
    C=[]
    for b in names:
        pb=tgt.pose.bones["mixamorig:"+b]; h,t=tmw@pb.head,tmw@pb.tail
        C+=[h.lerp(t,s) for s in (0.0,0.25,0.5,0.75,1.0)]
    return C
def inside(t,C,p,tol=0.001,rng=0.08):
    loc,n,_,d=t.find_nearest(p,rng)
    if loc is None or not (p-loc).dot(n)<-tol: return 0.0
    c=min(C,key=lambda c:(c-loc).length); no=n if n.dot(loc-c)>=0 else -n
    dep=-(p-loc).dot(no)
    return dep if (dep>tol and (p-c).length<(loc-c).length) else 0.0
def evaluate():
    dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
    co=[Vector(v.co) for v in m.vertices]; be.to_mesh_clear()
    tT=BVHTree.FromPolygons(co,torP); tA=BVHTree.FromPolygons(co,armP); tB=BVHTree.FromPolygons(co,bodP)
    CT=centres(BC_T); CA=centres(BC_A); CB=centres(BC_B)
    a=max([inside(tT,CT,co[i]) for i in armIds]+[0]); t=max([inside(tA,CA,co[i]) for i in torIds]+[0])
    h=max([inside(tB,CB,co[i],rng=0.15) for i in handIds]+[0])
    na=sum(1 for i in armIds if inside(tT,CT,co[i])>0.005)
    return a,t,h,na
# ---------- retarget core ----------
def sample(fb):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f'/workspace/project2/mixamo/anims/{fb}.fbx',automatic_bone_orientation=False)
    new=[o for o in bpy.data.objects if o not in before]
    sa=[o for o in new if o.type=='ARMATURE'][0]; act=sa.animation_data.action
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1]); smw=sa.matrix_world.copy()
    srest={b.name:(smw@b.matrix_local) for b in sa.data.bones}; S={}
    for f in range(f0,f1+1):
        bpy.context.scene.frame_set(f); S[f]={pb.name:(smw@pb.matrix).copy() for pb in sa.pose.bones}
    for o in new: bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.actions.remove(act)
    return f0,f1,srest,S
def src_rot(srest,Sf):
    R={}
    for n in order:
        if n in Sf:
            d=Sf[n].to_quaternion()@srest[n].to_quaternion().inverted()
            ty=trest[n].to_3x3().normalized()@Vector((0,1,0)); sy=srest[n].to_3x3().normalized()@Vector((0,1,0))
            R[n]=d@ty.rotation_difference(sy)@trest[n].to_quaternion()
        else: R[n]=None
    return R
def compute(R,off):
    P={};B={}
    for n in order:
        bone=bones[n]
        if bone.parent is None:
            Pa=Matrix.LocRotScale(trest[n].translation+off,R[n] or trest[n].to_quaternion(),None); basis=bone.matrix_local.inverted()@Pa
        else:
            pp=P[bone.parent.name]; L=Lrel[n]
            if R[n] is None: basis=Matrix.Identity(4); Pa=pp@L
            else:
                Pa=Matrix.LocRotScale((pp@L).translation,R[n],None); basis=L.inverted()@pp.inverted()@Pa
        P[n]=Pa; B[n]=basis
    return P,B
def arm_offset(R,P0,abd,flx):
    R=dict(R); sp=P0['mixamorig:Spine2']; q=sp.to_quaternion()
    up=(q@Vector((0,1,0))).normalized()
    for side,sg in (('Left',1),('Right',-1)):
        n='mixamorig:'+side+'Arm'; head=P0[n].translation; Ln=bones[n].length
        def tip(rq): return head+(rq@Vector((0,1,0)))*Ln
        # lateral axis of the chest (towards this side) and forward axis
        lat=(P0['mixamorig:'+side+'Shoulder'].translation-P0['mixamorig:Spine2'].translation); lat-=lat.dot(up)*up; lat.normalize()
        fwd=up.cross(lat).normalized()
        if (fwd.dot(q@Vector((0,0,1))))<0: fwd=-fwd      # Spine2 local +z ~ body front for Mixamo
        rq=R[n]
        if abd:
            ax=fwd.copy(); c1=Quaternion(ax,abd)@rq; c2=Quaternion(ax,-abd)@rq
            rq=c1 if (tip(c1)-head).dot(lat)>(tip(c2)-head).dot(lat) else c2
        if flx:
            ax=lat.copy(); c1=Quaternion(ax,flx)@rq; c2=Quaternion(ax,-flx)@rq
            rq=c1 if (tip(c1)-head).dot(fwd)>(tip(c2)-head).dot(fwd) else c2
        R[n]=rq
    return R
def left_ik(R,P1,T,pk=0.0):
    R=dict(R); a_n,f_n,h_n='mixamorig:LeftArm','mixamorig:LeftForeArm','mixamorig:LeftHand'
    S=P1[a_n].translation; E1=P1[f_n].translation; W1=P1[h_n].translation
    la=(trest[f_n].translation-trest[a_n].translation).length; lb=(trest[h_n].translation-trest[f_n].translation).length
    Tp=T.translation; d=Tp-S; dist=min(d.length,la+lb-1e-4); dn=d.normalized()
    pole=(E1-S)-(E1-S).dot(dn)*dn
    if pole.length<1e-6: pole=Vector((0,0,-1))
    pole.normalize()
    if pk:
        q=P1['mixamorig:Spine2'].to_quaternion(); up=(q@Vector((0,1,0))).normalized()
        lat=P1['mixamorig:LeftShoulder'].translation-P1['mixamorig:Spine2'].translation; lat-=lat.dot(up)*up; lat.normalize()
        pd=lat-0.5*up; pd-=pd.dot(dn)*dn
        if pd.length>1e-6: pole=(pole*(1-pk)+pd.normalized()*pk).normalized()
    ca=max(-1,min(1,(la*la+dist*dist-lb*lb)/(2*la*dist))); ang=math.acos(ca)
    E=S+dn*(la*ca)+pole*(la*math.sin(ang)); W=S+dn*dist
    cur=R[a_n]@Vector((0,1,0)); R[a_n]=cur.rotation_difference((E-S).normalized())@R[a_n]
    cur=R[f_n]@Vector((0,1,0)); R[f_n]=cur.rotation_difference((W-E).normalized())@R[f_n]
    R[h_n]=T.to_quaternion()
    # fingers keep their world rotation relative to the hand
    dq=T.to_quaternion()@P1[h_n].to_quaternion().inverted()
    for n in order:
        if n.startswith('mixamorig:LeftHand') and n!=h_n and R[n] is not None: R[n]=dq@R[n]
    return R,(W-Tp).length
def frame_pose(srest,Sf,off,abd,flx,grip,pk=0.0,sl=0.0):
    R0=src_rot(srest,Sf); P0,B0=compute(R0,off)
    if not abd and not flx: return B0,0.0
    R1=arm_offset(R0,P0,abd,flx); P1,B1=compute(R1,off); miss=0.0
    if grip:
        X=P1['mixamorig:RightHand']@P0['mixamorig:RightHand'].inverted()
        T=X@P0['mixamorig:LeftHand']
        if sl:
            dv=(P0['mixamorig:LeftHand'].translation-P0['mixamorig:RightHand'].translation).normalized()
            dv=X.to_quaternion()@dv; T=Matrix.Translation(dv*sl)@T
        R2,miss=left_ik(R1,P1,T,pk); P2,B1=compute(R2,off)
    return B1,miss
def apply(B):
    for n,b in B.items(): tgt.pose.bones[n].matrix_basis=b
CL=[('idle','rifle_idle'),('walk','rifle_walk'),('run','rifle_run'),('aim','rifle_aim'),('fire','rifle_fire')]
GRID=[(a,f) for a in (0,6,12,18,24) for f in (0,8,16,24)]
rep={}
sc=bpy.context.scene
for name,fb in CL:
    f0,f1,srest,S=sample(fb)
    sh=srest[hn].translation.z; ratio=trest[hn].translation.z/sh
    frames=list(range(f0,f1+1))
    off={f:(S[f][hn].translation-srest[hn].translation)*ratio for f in frames}
    if name in ('walk','run'):
        a,b=off[f0],off[f1]
        for i,f in enumerate(frames):
            u=i/max(1,len(frames)-1); lin=a.lerp(b,u); off[f]=Vector((off[f].x-lin.x,off[f].y-lin.y,off[f].z))
    grip=True
    GR=[(ab,fl,pk,sl) for ab in (0,8,16,24,32,40) for fl in (0,10,20,30,40,50) for pk in (0.0,0.7) for sl in (0.0,)]
    SF=frames[::STEP]
    if SF[-1]!=frames[-1]: SF.append(frames[-1])
    import os
    RE=json.load(open(os.environ['REUSE'])) if os.environ.get('REUSE') else {}
    ONLY=os.environ.get('ONLY','').split(',') if os.environ.get('ONLY') else None
    if os.environ.get('GRID_'+name): GR=[tuple(x) for x in json.loads(os.environ['GRID_'+name])]
    if ONLY is not None and name not in ONLY and name in RE:
        path={int(k):tuple(v) for k,v in RE[name]['path'].items()}
    elif FIX and name in FIX:
        path={f:tuple(FIX[name]) for f in SF}
    else:
        C=np.zeros((len(SF),len(GR))); W=[[None]*len(GR) for _ in SF]
        for i,f in enumerate(SF):
            for j,g in enumerate(GR):
                ab,fl,pk,sl=(tuple(g)+(0.0,))[:4]
                B,miss=frame_pose(srest,S[f],off[f],math.radians(ab),math.radians(fl),grip,pk,sl); apply(B)
                a_,t_,h_,na=evaluate(); W[i][j]=(a_,t_,h_,miss)
                C[i,j]=10*(max(0,a_-0.004)+max(0,t_-0.004))+30*h_+2*max(0,miss-0.003)+0.0003*(ab+fl)+0.002*pk+0.03*sl
        # Viterbi smooth path
        G=np.array([(tuple(g)+(0.0,))[:4] for g in GR],float)*np.array([1,1,20.0,200.0]); T=0.004*np.abs(G[:,None,:]-G[None,:,:]).sum(-1)
        D=C[0].copy(); BP=np.zeros((len(SF),len(GR)),int)
        for i in range(1,len(SF)):
            M=D[:,None]+T; BP[i]=M.argmin(0); D=M.min(0)+C[i]
        js=[int(D.argmin())]
        for i in range(len(SF)-1,0,-1): js.append(int(BP[i][js[-1]]))
        js=js[::-1]; path={f:GR[j] for f,j in zip(SF,js)}
        wa=max(W[i][j][0] for i,j in enumerate(js)); wt=max(W[i][j][1] for i,j in enumerate(js)); wh=max(W[i][j][2] for i,j in enumerate(js)); wm=max(W[i][j][3] for i,j in enumerate(js))
        print('PATH',name,[path[f] for f in SF],'worst a/t/h/miss mm',round(wa*1000,1),round(wt*1000,1),round(wh*1000,1),round(wm*1000,1),flush=True)
    def prm(f):
        ks=sorted(path); 
        if f<=ks[0]: return (tuple(path[ks[0]])+(0.0,))[:4]
        for k0,k1 in zip(ks,ks[1:]):
            if k0<=f<=k1:
                u=(f-k0)/max(1,k1-k0); a0=(tuple(path[k0])+(0.0,))[:4]; a1=(tuple(path[k1])+(0.0,))[:4]; return tuple(a0[q]*(1-u)+a1[q]*u for q in range(4))
        return (tuple(path[ks[-1]])+(0.0,))[:4]
    # key final action
    ta=bpy.data.actions.new(name); ta.use_fake_user=True; tgt.animation_data.action=ta
    sc.frame_start=f0; sc.frame_end=f1; maxmiss=0
    for f in frames:
        abd,flx,pk,sl=prm(f); B,miss=frame_pose(srest,S[f],off[f],math.radians(abd),math.radians(flx),grip,pk,sl); maxmiss=max(maxmiss,miss)
        for n,b in B.items():
            pb=tgt.pose.bones[n]; l,r,s=b.decompose(); pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=r
            pb.keyframe_insert('rotation_quaternion',frame=f,group=n)
            if bones[n].parent is None: pb.location=l; pb.keyframe_insert('location',frame=f,group=n)
    tr=tgt.animation_data.nla_tracks.new(); tr.name=name; tr.strips.new(name,f0,ta); tr.mute=True
    tgt.animation_data.action=None
    rep[name]=dict(path={str(k):v for k,v in path.items()},grip_ik_miss_mm=round(maxmiss*1000,2),frames=[f0,f1])
    print('CLIP',name,rep[name],flush=True)
for pb in tgt.pose.bones: pb.matrix_basis.identity()
print('CLIPS',json.dumps(rep))
json.dump(rep,open(OUT.replace('.blend','_params.json'),'w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
