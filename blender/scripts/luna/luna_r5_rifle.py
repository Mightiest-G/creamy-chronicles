# round 4 on a *_fin.blend: walk/run low-ready carry bake (RightHand) + support-hand rebake; optional L/R shoulder weight
# smoothing + corrective normals (skin states); optional texture swap. env: BLEND OUTBLEND STATE [SHOULDER=1 SH_R SH_IT SH_SIDES] [TEXDIR]
import bpy, os, json, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.kdtree import KDTree
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; STATE=os.environ.get('STATE','x'); TAG=os.environ.get('TAG',STATE)
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/')
ROOT='/workspace/project2/cast300k'; P='mixamorig:'
t0=time.time()
def log(m): print('[%5.1fs] %s'%(time.time()-t0,m),flush=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
arm=bpy.data.objects['Armature']; rm=bpy.data.objects['prop_story_rifle']; mz=bpy.data.objects['muzzle']
scn=bpy.context.scene; REP={'state':STATE,'tag':TAG}
def setact(c):
    arm.animation_data.action=bpy.data.actions[c] if c else None
    if not c:
        for pb in arm.pose.bones: pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
def frames(c):
    a=bpy.data.actions[c]; return list(range(int(a.frame_range[0]),int(a.frame_range[1])+1))
def fc_map(act): return {(fc.data_path,fc.array_index):fc for fc in act.fcurves}
def kp_at(fc,f):
    for kp in fc.keyframe_points:
        if abs(kp.co[0]-f)<1e-3: return kp
def qdp(n): return 'pose.bones["%s"].rotation_quaternion'%n
def write_q(c,Q,bones,fr):
    fm=fc_map(bpy.data.actions[c])
    for n in bones:
        prev=None
        for f in fr:
            q=Q[(n,f)]
            if prev is not None and prev.dot(q)<0: q.negate()
            prev=q
            for i in range(4):
                kp=kp_at(fm[(qdp(n),i)],f); kp.co[1]=q[i]; kp.handle_left[1]=q[i]; kp.handle_right[1]=q[i]
        for i in range(4): fm[(qdp(n),i)].update()
def basis_q(n,Mb):
    b=arm.data.bones[n]; Mp=arm.pose.bones[b.parent.name].matrix; rr=b.parent.matrix_local.inverted()@b.matrix_local
    q=((Mp@rr).inverted()@Mb).to_quaternion(); q.normalize(); return q
pbw=arm.pose.bones['weapon_r']; blen=arm.data.bones['weapon_r'].length
def rifle_world(): return arm.matrix_world@pbw.matrix@Matrix.Translation((0,blen,0))@rm.matrix_basis
sgn=-1.0 if mz.location.x<0 else 1.0
# rifle reference points (same detection as luna_finish.py)
V=np.array([v.co[:] for v in rm.data.vertices]); xmin,xmax=V[:,0].min(),V[:,0].max(); yc=float(np.median(V[:,1]))
M_loc=Vector(mz.location)
xs=np.arange(xmin,xmax,0.01); prof=[]
for a in xs:
    m_=(V[:,0]>=a)&(V[:,0]<a+0.01); prof.append(V[m_,2].min() if m_.any() else np.nan)
prof=np.array(prof); zr=float(np.nanmedian(prof)); low=prof<zr-0.05; xbutt=(xmax if sgn<0 else xmin)
runs=[]; i=0
while i<len(xs):
    if low[i]:
        k=i
        while k+1<len(xs) and low[k+1]: k+=1
        runs.append((i,k)); i=k+1
    else: i+=1
runs=[(i,k) for i,k in runs if min(abs(xs[i]-xbutt),abs(xs[k]+0.01-xbutt))>0.10]
gi,gk=min(runs,key=lambda r:abs((xs[r[0]]+xs[r[1]])/2-xbutt)); xg=float((xs[gi]+xs[gk])/2+0.005)
_hx=xg+sgn*0.55*abs(M_loc.x-xg); _hi=int(np.clip((_hx-xmin)/0.01,0,len(prof)-1)); _hz=float(np.nanmin(prof[max(0,_hi-1):_hi+2]))
H_loc=Vector((_hx,yc,_hz+0.012)); Rloc=Vector((0,-sgn,0)); Uloc=Vector((0,0,1))
WRIST_loc=H_loc-Rloc*0.075-Uloc*0.025; WRAP_loc=H_loc+Rloc*0.05-Uloc*0.005
B_loc=Vector((xbutt,yc,0)); B_loc.z=float(np.median(V[np.abs(V[:,0]-xbutt)<0.04,2]))
def axis_dir():
    RW=rifle_world(); return ((RW@M_loc)-(RW@B_loc)).normalized()
def yp(a): return (math.degrees(math.atan2(a.x,-a.y)), math.degrees(math.asin(max(-1,min(1,a.z)))))
def bw_t(n): return (arm.matrix_world@arm.pose.bones[n].matrix).translation
# ---------- A0. damaged: clamp the few sole verts that hang below the sole plane (they made the ground fit lift her ~1 cm)
from mathutils import Vector as _V
def mesh_world_np():
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh(); n=len(m.vertices); a=np.empty(n*3,'f4'); m.vertices.foreach_get('co',a); e.to_mesh_clear()
    M=np.array(me.matrix_world); return a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
if os.environ.get('SOLE_FIX','0')=='1':
    co_=np.array([v.co[:] for v in me.data.vertices]); z=co_[:,2]; low=np.flatnonzero(z<z.min()+0.03)
    zs=np.sort(z[low]); K=int(os.environ.get('SOLE_K','80')); zk=float(zs[min(K,len(zs)-1)])
    hang=low[z[low]<zk]
    for vi in hang: me.data.vertices[int(vi)].co.z=zk
    me.data.update()
    REP['sole_fix']=dict(verts=int(len(hang)),lifted_max_cm=round((zk-float(z.min()))*100,2))
    log('sole fix %s'%REP['sole_fix'])
# per-clip ground refit (min over sampled frames, never sink >0.3 cm; run/walk use 25th pct like r3)
if os.environ.get('GROUND','0')=='1':
    hips=arm.data.bones[P+'Hips']; Rl=hips.matrix_local.to_3x3().inverted(); gr={}
    for c in ['idle','walk','run','aim','fire']:
        setact(c); fr=frames(c); mz_=[]
        for f in fr[::max(1,len(fr)//24)]:
            scn.frame_set(f); mz_.append(float(mesh_world_np()[:,2].min()))
        mz_=np.array(mz_)
        target=float(mz_.min()) if c in ('idle','aim','fire') else min(float(np.percentile(mz_,25)),float(mz_.min())+0.01)
        shift=-target; dl=Rl@_V((0,0,shift)); fm=fc_map(bpy.data.actions[c])
        for i in range(3):
            fc=fm.get(('pose.bones["%s"].location'%(P+'Hips'),i))
            if fc is None: continue
            for kp in fc.keyframe_points: kp.co[1]+=dl[i]; kp.handle_left[1]+=dl[i]; kp.handle_right[1]+=dl[i]
            fc.update()
        gr[c]=dict(minz_before_cm=round(float(mz_.min())*100,2),shift_cm=round(shift*100,2))
    REP['ground_refit']=gr; log('ground refit %s'%gr)
# ---------- A1. rifle material: lift albedo, weaken normal map
if os.environ.get('RIFLE_MAT','0')=='1':
    rmat=rm.data.materials[0]; done=[]
    for nd in rmat.node_tree.nodes:
        if nd.type=='TEX_IMAGE' and nd.image and 'basecolor' in nd.image.name and not nd.image.get('lifted'):
            im=nd.image; px=np.empty(im.size[0]*im.size[1]*4,np.float32); im.pixels.foreach_get(px); px=px.reshape(-1,4)
            px[:,:3]=np.clip(px[:,:3]*1.55+0.03,0,1); im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); im['lifted']=1; done.append(im.name)
        if nd.type=='NORMAL_MAP': nd.inputs['Strength'].default_value=0.45; done.append('normal strength 0.45')
    REP['rifle_mat']=done; log('rifle mat %s'%done)
# ---------- A2. aim/fire re-anchor: search shoulder-pocket offsets/cant so no head/neck/torso vert is inside the rifle
if os.environ.get('REANCHOR','0')=='1':
    from scipy.spatial import cKDTree
    gn={g.index:g.name for g in me.vertex_groups}
    rest=np.array([v.co[:] for v in me.data.vertices])
    def dom_of(v):
        if not v.groups: return ''
        g=max(v.groups,key=lambda g:g.weight); return gn[g.group].replace(P,'')
    domn=np.array([dom_of(v) for v in me.data.vertices])
    headv=np.flatnonzero(np.isin(domn,['Head','Neck'])&(rest[:,2]>1.30))
    torsov=np.flatnonzero(np.isin(domn,['Spine','Spine1','Spine2','RightShoulder','LeftShoulder','RightArm','LeftArm','Hips']))
    RV=np.array([v.co[:] for v in rm.data.vertices]); RN=np.array([v.normal[:] for v in rm.data.vertices])
    basis_r=rm.matrix_basis.copy(); D=Vector((0,-1,0))
    lenA=arm.data.bones[P+'RightArm'].length+arm.data.bones[P+'RightForeArm'].length
    samp={}
    for c in ['aim','fire']:
        setact(c); fr=frames(c)
        for f in fr[::max(1,len(fr)//10)]+[fr[-1]]:
            scn.frame_set(f); bpy.context.view_layer.update(); Wv=mesh_world_np()
            samp[(c,f)]=(rifle_world().to_3x3(),Vector(bw_t(P+'RightArm')),Wv[headv],Wv[torsov])
    def place(R3,Sj,up,inn,fwd,roll):
        Rr=R3@Matrix.Rotation(math.radians(roll),3,Vector((sgn,0,0)))
        S=Sj+D*fwd+Vector((inn,0,up))
        return Matrix.Translation(S-(Rr@B_loc))@Rr.to_4x4()
    def score(up,inn,fwd,roll):
        hin=0; tin=0; dmin=9; reach=0
        for k,(R3,Sj,H,T) in samp.items():
            M=place(R3,Sj,up,inn,fwd,roll); Mn=np.array(M.to_3x3()); Mt=np.array(M.translation)
            RW=RV@Mn.T+Mt; RNW=RN@Mn.T; tr=cKDTree(RW)
            for X,cnt in ((H,'h'),(T,'t')):
                d,ix=tr.query(X); sd=((X-RW[ix])*RNW[ix]).sum(1); n_=int(((d<0.012)&(sd<-0.002)).sum())
                if cnt=='h': hin=max(hin,n_); dmin=min(dmin,float(d.min()))
                else: tin=max(tin,n_)
            HW=M@basis_r.inverted()@Matrix.Translation((0,blen,0)).inverted()
            reach=max(reach,(HW.translation-Sj).length/lenA)
        return hin,tin,dmin,reach
    RB_=os.environ.get('RE_BASE')
    cands=[]
    if RB_:
        u0,i0,f0=[float(x) for x in RB_.split(',')]
        for dfw in (-0.01,-0.015,-0.02):
            for dup in (0,-0.005,-0.01,-0.015,-0.02,-0.03,-0.04):
                for din in (0,0.01,-0.01,0.02,-0.02,0.03,-0.03):
                    cands.append((abs(dfw+0.015)+abs(dup+0.01)+abs(din)*0.5,u0+dup,i0+din,f0+dfw,0))
    else:
     for up in (0.03,0.0,-0.02,-0.04,-0.06,-0.08):
          for inn in (0.035,0.0,-0.03,-0.06):
              for fwd in (0.07,0.10,0.13):
                  for roll in (0,-12,-25):
                      cost=abs(up-0.03)+abs(inn-0.035)+abs(fwd-0.07)*0.7+abs(roll)*0.0015
                      cands.append((cost,up,inn,fwd,roll))
    cands.sort(); best=None; tried=0
    pool=[]
    for cost,up,inn,fwd,roll in cands:
        hin,tin,dmin,reach=score(up,inn,fwd,roll); tried+=1
        if hin==0 and dmin>=float(os.environ.get('HEAD_CLEAR','0.006')) and reach<0.97:
            if tin==0: best=(up,inn,fwd,roll,hin,tin,dmin,reach); break
            pool.append((tin,cost,(up,inn,fwd,roll,hin,tin,dmin,reach)))
    if best is None and pool: best=min(pool,key=lambda x:(x[0],x[1]))[2]
    if os.environ.get('FORCE_OFF'):
        fu,fi,ff=[float(x) for x in os.environ['FORCE_OFF'].split(',')]
        sc_=score(fu,fi,ff,0); best=(fu,fi,ff,0)+tuple(sc_); log('forced offset %s score %s'%(os.environ['FORCE_OFF'],sc_))
    base_sc=score(0.03,0.035,0.07,0)
    REP['reanchor_search']=dict(tried=tried,before=dict(head_in=base_sc[0],torso_in=base_sc[1],head_min_mm=round(base_sc[2]*1000,1)),chosen=None if best is None else dict(up=best[0],inn=best[1],fwd=best[2],roll=best[3],head_in=best[4],torso_in=best[5],head_min_mm=round(best[6]*1000,1),reach=round(best[7],3)))
    log('reanchor %s'%REP['reanchor_search'])
    assert best is not None, 'no clean pocket found'
    up,inn,fwd,roll=best[:4]
    rt=bpy.data.objects.new('lh_rtarget',None); scn.collection.objects.link(rt)
    pbRF=arm.pose.bones[P+'RightForeArm']
    ikr=pbRF.constraints.new('IK'); ikr.target=rt; ikr.chain_count=2; ikr.use_tail=True; ikr.use_stretch=False; ikr.iterations=5000
    RB=[P+'RightArm',P+'RightForeArm',P+'RightHand']
    for c in ['aim','fire']:
        setact(c); fr=frames(c); ikr.mute=True; want={}
        for f in fr:
            scn.frame_set(f); bpy.context.view_layer.update()
            M=place(rifle_world().to_3x3(),Vector(bw_t(P+'RightArm')),up,inn,fwd,roll)
            want[f]=M@basis_r.inverted()@Matrix.Translation((0,blen,0)).inverted()
        ikr.mute=False; Q={}
        for f in fr:
            scn.frame_set(f); rt.location=want[f].translation; bpy.context.view_layer.update()
            for n in RB[:2]: Q[(n,f)]=basis_q(n,arm.pose.bones[n].matrix.copy())
            b=arm.data.bones[RB[2]]; Mp=arm.pose.bones[RB[1]].matrix; rr=b.parent.matrix_local.inverted()@b.matrix_local
            Hd=(arm.matrix_world.inverted()@want[f]).copy(); Hd.translation=(Mp@rr).translation
            Q[(RB[2],f)]=basis_q(RB[2],Hd)
        ikr.mute=True; write_q(c,Q,RB,fr)
    pbRF.constraints.remove(ikr); bpy.data.objects.remove(rt,do_unlink=True)
    # support hand rebake on aim/fire (handguard target slightly lower so the palm sits under it, less sinking)
    LOW=float(os.environ.get('SUPPORT_LOW','0.012'))
    lt=bpy.data.objects.new('lh_target',None); scn.collection.objects.link(lt); lw=bpy.data.objects.new('lh_wrap',None); scn.collection.objects.link(lw)
    pbF=arm.pose.bones[P+'LeftForeArm']; pbH=arm.pose.bones[P+'LeftHand']
    ik=pbF.constraints.new('IK'); ik.target=lt; ik.chain_count=2; ik.use_tail=True; ik.use_stretch=False; ik.iterations=5000
    dt=pbH.constraints.new('DAMPED_TRACK'); dt.target=lw; dt.track_axis='TRACK_Y'
    LB=[P+'LeftArm',P+'LeftForeArm',P+'LeftHand']; sup={}
    for c in ['aim','fire']:
        setact(c); fr=frames(c); Q={}
        for f in fr:
            scn.frame_set(f); RW=rifle_world(); lt.location=RW@(WRIST_loc-Uloc*LOW); lw.location=RW@(WRAP_loc-Uloc*LOW); bpy.context.view_layer.update()
            for n in LB: Q[(n,f)]=basis_q(n,arm.pose.bones[n].matrix.copy())
        ik.mute=True; dt.mute=True; write_q(c,Q,LB,fr)
        d1=[]
        for f in fr: scn.frame_set(f); d1.append(((arm.matrix_world@arm.pose.bones[P+'LeftHand'].head)-(rifle_world()@(WRIST_loc-Uloc*LOW))).length)
        ik.mute=False; dt.mute=False; sup[c]=round(float(max(d1))*100,2)
    pbF.constraints.remove(ik); pbH.constraints.remove(dt); bpy.data.objects.remove(lt,do_unlink=True); bpy.data.objects.remove(lw,do_unlink=True)
    after=score_after=None
    REP['reanchor_support_wrist_err_cm']=sup
# ---------- A. walk/run low-ready carry
PITCH=float(os.environ.get('CARRY_PITCH','-38'))
carry={}
if os.environ.get('CARRY','1')=='1':
    t0v=Vector((0,-math.cos(math.radians(PITCH)),math.sin(math.radians(PITCH))))
    CCL=os.environ.get('CARRY_CLIPS','walk,run').split(',')
    for c in (os.environ.get('ROT_CLIPS',','.join(CCL)).split(',') if os.environ.get('CARRY_ROT','1')=='1' and os.environ.get('ROT_CLIPS','x')!='' else []):
        setact(c); fr=frames(c); A={}; HM={}
        for f in fr:
            scn.frame_set(f); A[f]=axis_dir(); HM[f]=arm.pose.bones[P+'RightHand'].matrix.copy()
        am=sum((A[f] for f in fr),Vector()).normalized()
        before=[yp(A[f]) for f in fr]
        Q={}; angs=[]
        for f in fr:
            t=(t0v+0.5*(A[f]-am)).normalized(); d=A[f].rotation_difference(t); angs.append(math.degrees(d.angle))
            Mh=HM[f]; Rn=(d.to_matrix()@Mh.to_3x3()).to_4x4(); Rn.translation=Mh.translation
            scn.frame_set(f); Q[(P+'RightHand',f)]=basis_q(P+'RightHand',Rn)
        write_q(c,Q,[P+'RightHand'],fr)
        after=[]
        for f in fr: scn.frame_set(f); after.append(yp(axis_dir()))
        rng=lambda L,i:[round(min(x[i] for x in L),1),round(max(x[i] for x in L),1)]
        carry[c]=dict(yaw_before=rng(before,0),pitch_before=rng(before,1),yaw_after=rng(after,0),pitch_after=rng(after,1),wrist_rot_deg=[round(min(angs),1),round(max(angs),1)])
    LIFT=os.environ.get('LIFT_CLIPS','')
    if LIFT:
        from scipy.spatial import cKDTree
        gn_={g.index:g.name for g in me.vertex_groups}; rest_=np.array([v.co[:] for v in me.data.vertices])
        dom_=np.array([(gn_[max(v.groups,key=lambda g:g.weight).group].replace(P,'') if v.groups else '') for v in me.data.vertices])
        TV=np.flatnonzero(np.isin(dom_,['Spine','Spine1','Spine2','RightShoulder','LeftShoulder','RightArm','LeftArm','Hips'])); HV=np.flatnonzero(np.isin(dom_,['Head','Neck'])&(rest_[:,2]>1.30))
        RV_=np.array([v.co[:] for v in rm.data.vertices]); RN_=np.array([v.normal[:] for v in rm.data.vertices]); bas=rm.matrix_basis.copy()
        rt=bpy.data.objects.new('lh_rtarget',None); scn.collection.objects.link(rt)
        pbRF=arm.pose.bones[P+'RightForeArm']; ikr=pbRF.constraints.new('IK'); ikr.target=rt; ikr.chain_count=2; ikr.use_tail=True; ikr.use_stretch=False; ikr.iterations=5000
        RB=[P+'RightArm',P+'RightForeArm',P+'RightHand']
        for c in LIFT.split(','):
            setact(c); fr=frames(c); ikr.mute=True; pre={}
            for f in fr:
                scn.frame_set(f); bpy.context.view_layer.update(); Wv=mesh_world_np(); R=rifle_world(); Mn=np.array(R.to_3x3()); Mt=np.array(R.translation)
                pre[f]=(R.copy(),RV_@Mn.T+Mt,RN_@Mn.T,Wv[TV],Wv[HV])
            def ov(o):
                n=0;h=0;dm=9
                for f,(R,RW,RNW,T,H) in pre.items():
                    tr=cKDTree(RW+np.array(o))
                    d,ix=tr.query(T); sd=((T-RW[ix]-np.array(o))*RNW[ix]).sum(1); n=max(n,int(((d<0.012)&(sd<-0.002)).sum()))
                    d,ix=tr.query(H); sd=((H-RW[ix]-np.array(o))*RNW[ix]).sum(1); h=max(h,int(((d<0.012)&(sd<-0.002)).sum())); dm=min(dm,float(d.min()))
                return n,h,dm
            # near-rifle torso/head verts only (any frame, within 8 cm of the rifle verts)
            allR=np.concatenate([v_[1] for v_ in pre.values()]); kR=cKDTree(allR)
            keepT=np.zeros(len(TV),bool); keepH=np.zeros(len(HV),bool)
            for f,(R,RW,RNW,T,H) in pre.items():
                keepT|=kR.query(T)[0]<0.08; keepH|=kR.query(H)[0]<0.08
            pre2={f:(v_[0],v_[1],v_[2],v_[3][keepT],v_[4][keepH],cKDTree(v_[1])) for f,v_ in pre.items()}
            def ov(o):
                n=0;h=0;dm=9; oa=np.array(o)
                for f,(R,RW,RNW,T,H,tr) in pre2.items():
                    if len(T):
                        Ts=T-oa; d,ix=tr.query(Ts); sd=((Ts-RW[ix])*RNW[ix]).sum(1); n=max(n,int(((d<0.012)&(sd<-0.002)).sum()))
                    if len(H):
                        Hs=H-oa; d,ix=tr.query(Hs); sd=((Hs-RW[ix])*RNW[ix]).sum(1); h=max(h,int(((d<0.012)&(sd<-0.002)).sum())); dm=min(dm,float(d.min()))
                return n,h,dm
            LF=float(os.environ.get('LIFT_MAG','0.015')); LMAX=float(os.environ.get('LIFT_MAX','0.035'))
            base=ov((0,0,0)); log('lift %s base overlap torso %d head %d (near verts %d/%d)'%(c,base[0],base[1],int(keepT.sum()),int(keepH.sum())))
            _ls=float(os.environ.get('LIFT_STEP','0.005'))
            grid=[(dx,dy,dz) for dx in np.arange(-0.04,0.0401,_ls) for dy in np.arange(-0.05,0.0201,_ls) for dz in np.arange(-0.02,0.0401,_ls)]
            grid=[g for g in grid if 0<np.linalg.norm(g)<=LMAX]; grid.sort(key=lambda g:np.linalg.norm(g)+0.002*abs(g[0]))
            best_=None; res_=[]
            for g in grid:
                n_,h_,dm_=ov(g)
                if h_==0 and dm_>=0.015 and n_==0: best_=(0,np.linalg.norm(g),g,n_,h_,dm_); break
                res_.append((n_+h_*5,np.linalg.norm(g),g,n_,h_,dm_))
            if best_ is None: best_=min(res_,key=lambda r_:(r_[0],r_[1]))
            o=best_[2]
            carry.setdefault(c,{})['lift']=dict(offset_cm=[round(x*100,2) for x in o],torso_before=base[0],torso_after=best_[3],head_after=best_[4],head_min_mm=round(best_[5]*1000,1))
            log('lift %s -> %s'%(c,carry[c]['lift']))
            ikr.mute=True; want={}
            for f in fr:
                R=pre[f][0]; M=Matrix.Translation(Vector(o))@R@bas.inverted().inverted() if False else Matrix.Translation(Vector(o))@R
                want[f]=M@bas.inverted()@Matrix.Translation((0,blen,0)).inverted()
            ikr.mute=False; Q={}
            for f in fr:
                scn.frame_set(f); rt.location=want[f].translation; bpy.context.view_layer.update()
                for n in RB[:2]: Q[(n,f)]=basis_q(n,arm.pose.bones[n].matrix.copy())
                b=arm.data.bones[RB[2]]; Mp=arm.pose.bones[RB[1]].matrix; rr=b.parent.matrix_local.inverted()@b.matrix_local
                Hd=(arm.matrix_world.inverted()@want[f]).copy(); Hd.translation=(Mp@rr).translation
                Q[(RB[2],f)]=basis_q(RB[2],Hd)
            ikr.mute=True; write_q(c,Q,RB,fr)
        pbRF.constraints.remove(ikr); bpy.data.objects.remove(rt,do_unlink=True)
        for c in LIFT.split(','):
            if c not in CCL: CCL.append(c)
    # support hand rebake for walk/run
    lt=bpy.data.objects.new('lh_target',None); scn.collection.objects.link(lt); lw=bpy.data.objects.new('lh_wrap',None); scn.collection.objects.link(lw)
    pbF=arm.pose.bones[P+'LeftForeArm']; pbH=arm.pose.bones[P+'LeftHand']
    ik=pbF.constraints.new('IK'); ik.target=lt; ik.chain_count=2; ik.use_tail=True; ik.use_stretch=False; ik.iterations=5000
    dt=pbH.constraints.new('DAMPED_TRACK'); dt.target=lw; dt.track_axis='TRACK_Y'
    LB=[P+'LeftArm',P+'LeftForeArm',P+'LeftHand']
    for c in CCL:
        setact(c); fr=frames(c); Q={}
        for f in fr:
            scn.frame_set(f); RW=rifle_world(); lt.location=RW@WRIST_loc; lw.location=RW@WRAP_loc; bpy.context.view_layer.update()
            for n in LB: Q[(n,f)]=basis_q(n,arm.pose.bones[n].matrix.copy())
        ik.mute=True; dt.mute=True; write_q(c,Q,LB,fr); ik.mute=False; dt.mute=False
        d1=[]
        ik.mute=True; dt.mute=True
        for f in fr:
            scn.frame_set(f); d1.append(((arm.matrix_world@arm.pose.bones[P+'LeftHand'].head)-(rifle_world()@WRIST_loc)).length)
        ik.mute=False; dt.mute=False
        carry.setdefault(c,{})['support_wrist_to_target_cm']=[round(float(np.median(d1))*100,2),round(float(max(d1))*100,2)]
    pbF.constraints.remove(ik); pbH.constraints.remove(dt); bpy.data.objects.remove(lt,do_unlink=True); bpy.data.objects.remove(lw,do_unlink=True)
    log('carry %s'%carry)
REP['carry']=carry
# ---------- B. shoulder/armpit band: weight smoothing across the cut (position-welded) + corrective normals
def seam_gap(clip,f):
    setact(clip); scn.frame_set(f); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh(); n=len(m.vertices); a=np.empty(n*3,'f4'); m.vertices.foreach_get('co',a); e.to_mesh_clear()
    a=a.reshape(-1,3); return a
co=np.array([v.co[:] for v in me.data.vertices]); nv=len(co)
kd=KDTree(nv)
for i,c in enumerate(co): kd.insert(c,i)
kd.balance()
twin={}
for i,c in enumerate(co):
    for (_,j,d) in kd.find_range(c,1e-5):
        if j!=i: twin.setdefault(i,[]).append(j)
tw_i=np.array([i for i in twin for j in twin[i] if i<j]); tw_j=np.array([j for i in twin for j in twin[i] if i<j])
def band_metrics(sides):
    out={}
    for sd in sides:
        h=Vector(arm.data.bones[P+sd+'Arm'].head_local); bandv=np.flatnonzero(np.linalg.norm(co-np.array(h[:]),axis=1)<0.14)
        bs=set(bandv.tolist()); pm=np.array([i in bs for i in tw_i]) if len(tw_i) else np.zeros(0,bool)
        a=seam_gap('aim',62)
        gap=np.linalg.norm(a[tw_i[pm]]-a[tw_j[pm]],axis=1) if pm.any() else np.zeros(1)
        # local edge stretch in the band at aim 62 vs rest
        out[sd]=dict(seam_pairs=int(pm.sum()),seam_gap_max_mm=round(float(gap.max())*1000,2),seam_gap_p95_mm=round(float(np.percentile(gap,95))*1000,2))
        ev=np.array([e.vertices[:] for e in me.data.edges]); m_=np.isin(ev[:,0],bandv)
        rl=np.linalg.norm(co[ev[m_,0]]-co[ev[m_,1]],axis=1); pl=np.linalg.norm(a[ev[m_,0]]-a[ev[m_,1]],axis=1)
        ok=rl>1e-6; out[sd]['band_edge_stretch_max_mm']=round(float((pl-rl)[ok].max())*1000,2); out[sd]['band_edge_ratio_p99']=round(float(np.percentile(pl[ok]/rl[ok],99)),3)
    return out
if os.environ.get('SHOULDER','0')=='1':
    SIDES=os.environ.get('SH_SIDES','Left').split(','); R_=float(os.environ.get('SH_R','0.11')); IT=int(os.environ.get('SH_IT','20')); CORE=float(os.environ.get('SH_CORE','0.6'))
    REP['shoulder_before']=band_metrics(SIDES)
    gnames=[g.name for g in me.vertex_groups]; G=len(gnames)
    Wm=np.zeros((nv,G),np.float32)
    for v in me.data.vertices:
        for g in v.groups: Wm[v.index,g.group]=g.weight
    # adjacency incl. twins across the cut
    ev=np.array([e.vertices[:] for e in me.data.edges])
    if len(tw_i): ev=np.vstack([ev,np.c_[tw_i,tw_j]])
    import scipy.sparse as sp
    Aj=sp.coo_matrix((np.ones(len(ev)*2),(np.r_[ev[:,0],ev[:,1]],np.r_[ev[:,1],ev[:,0]])),shape=(nv,nv)).tocsr()
    deg=np.asarray(Aj.sum(1)).ravel(); deg[deg==0]=1
    fall=np.zeros(nv,np.float32)
    for sd in SIDES:
        h=np.array(arm.data.bones[P+sd+'Arm'].head_local[:]); d=np.linalg.norm(co-h,axis=1)
        f_=np.clip((R_-d)/(R_*(1-CORE)),0,1); fall=np.maximum(fall,f_)
    band=fall>0
    W0=Wm.copy()
    MODE=os.environ.get('SH_MODE','smooth')
    if MODE=='rigidflank':
        # body-part flank/armpit verts below the shoulder joint follow the torso: arm-chain weights faded out with the
        # falloff; arm part and caps untouched; then a light smooth among torso weights only.
        import scipy.sparse.csgraph as cg
        ev0=np.array([e.vertices[:] for e in me.data.edges]); A0=sp.coo_matrix((np.ones(len(ev0)),(ev0[:,0],ev0[:,1])),shape=(nv,nv))
        ncomp,lab=cg.connected_components(A0,directed=False); body_lab=np.bincount(lab).argmax(); isbody=lab==body_lab
        capv=np.zeros(nv,bool)
        if 'capf' in me.data.attributes:
            cf=me.data.attributes['capf'].data
            for pl in me.data.polygons:
                if cf[pl.index].value==1: capv[list(pl.vertices)]=True
        armg=[gi for gi,nm in enumerate(gnames) if any(nm.endswith(sd+b) for sd in SIDES for b in ('Arm','ForeArm','Hand'))]
        torg=[gi for gi,nm in enumerate(gnames) if any(nm.endswith(x) for x in ['Spine2','Spine1']+[sd+'Shoulder' for sd in SIDES])]
        sel=np.zeros(nv,bool)
        for sd in SIDES:
            h=np.array(arm.data.bones[P+sd+'Arm'].head_local[:]); sel|=band&isbody&~capv&(co[:,2]<h[2]-float(os.environ.get('SH_ZOFF','0.02')))
        if os.environ.get('SH_CAPS','0')=='1':
            # caps on the body part (they close the flank hole left by the arm cut) follow the torso fully; caps on the
            # arm part follow the arm fully. Their ring stays as is.
            capbody=capv&isbody; caparm=capv&~isbody
            ringv=np.zeros(nv,bool)
            for pl in me.data.polygons:
                if not (cf[pl.index].value==1): ringv[list(pl.vertices)]=True if False else ringv[list(pl.vertices)]
            noncap=np.zeros(nv,bool)
            for pl in me.data.polygons:
                if cf[pl.index].value!=1: noncap[list(pl.vertices)]=True
            capin=capv&~noncap
            near=np.zeros(nv,bool)
            for sd in SIDES:
                h=np.array(arm.data.bones[P+sd+'Arm'].head_local[:]); near|=np.linalg.norm(co-h,axis=1)<float(os.environ.get('SH_CAPR','0.30'))
            sel|=capin&isbody&near
            fall=np.where(capin&isbody&near,1.0,fall)
            # arm caps: drop torso weights
            sel_arm=capin&~isbody&near
            nontorso=[gi for gi in range(G) if gi not in armg]
            for vi in np.flatnonzero(sel_arm):
                lostw=Wm[vi,nontorso].sum(); Wm[vi,nontorso]=0
                aw=Wm[vi,armg]
                if aw.sum()>1e-4: Wm[vi,armg]+=lostw*aw/aw.sum()
                else: Wm[vi,[gi for gi in armg if gnames[gi].endswith(SIDES[0]+'Arm')][0]]=1.0
            REP['capfix']=dict(body_cap_verts=int((capin&isbody&near).sum()),arm_cap_verts=int(sel_arm.sum()))
            CAPN=capin&near
        f2=np.where(sel,fall,0)
        for gi in armg: Wm[:,gi]*=(1-f2)
        lost=1-Wm.sum(1)
        sp2=[gi for gi in torg if gnames[gi].endswith('Shoulder')] or torg
        for vi in np.flatnonzero(sel&(lost>1e-4)):
            tw=Wm[vi,torg]; 
            if tw.sum()>1e-4: Wm[vi,torg]+=lost[vi]*tw/tw.sum()
            else: Wm[vi,sp2[0]]+=lost[vi]
        band=sel; fall=f2
        mask=np.zeros(G,bool); mask[armg]=True
        for it in range(IT):
            L=(Aj@Wm)/deg[:,None]
            upd=Wm+0.5*fall[:,None]*(L-Wm); upd[:,mask]=Wm[:,mask]
            Wm=np.where(band[:,None],upd,Wm)
        IT=0
        REP['rigidflank_verts']=int(sel.sum())
    for it in range(IT):
        L=(Aj@Wm)/deg[:,None]
        Wm=np.where(band[:,None],Wm+0.5*fall[:,None]*(L-Wm),Wm)
    # twins identical
    if len(tw_i) and MODE=='smooth':
        avg=(Wm[tw_i]+Wm[tw_j])/2; mb=band[tw_i]|band[tw_j]; Wm[tw_i[mb]]=avg[mb]; Wm[tw_j[mb]]=avg[mb]
    # top-4 + normalise for changed verts
    ch=np.flatnonzero(band)
    for vi in ch:
        w=Wm[vi]; idx=np.argsort(-w)[:4]; k=np.zeros_like(w); k[idx]=np.maximum(w[idx],0); s=k.sum()
        Wm[vi]=k/s if s>0 else W0[vi]
    for vi in ch:
        for gi in np.flatnonzero((W0[vi]>0)|(Wm[vi]>0)):
            vg=me.vertex_groups[gi]
            if Wm[vi,gi]>1e-4: vg.add([int(vi)],float(Wm[vi,gi]),'REPLACE')
            else: vg.remove([int(vi)])
    # corrective normals: smooth, area-weighted, shared by coincident verts in the band (no crease along the cut)
    me.data.update()
    vn=np.array([v.normal[:] for v in me.data.vertices])
    acc=vn.copy()
    if len(tw_i):
        s_=vn.copy(); np.add.at(s_,tw_i,vn[tw_j]); np.add.at(s_,tw_j,vn[tw_i]); acc=s_
    # plus one ring of neighbour averaging inside the band
    nb=(Aj@acc)/deg[:,None]; acc=np.where(band[:,None],acc*0.5+nb*0.5,vn)
    acc/=np.maximum(np.linalg.norm(acc,axis=1,keepdims=True),1e-9)
    if 'CAPN' in dir() or 'CAPN' in globals():
        cn=globals().get('CAPN')
        if cn is not None and cn.any():
            for it in range(40):
                nb=(Aj@acc)/deg[:,None]; acc=np.where(cn[:,None],nb,acc); acc/=np.maximum(np.linalg.norm(acc,axis=1,keepdims=True),1e-9)
    me.data.normals_split_custom_set_from_vertices([tuple(x) for x in acc])
    REP['shoulder_params']=dict(sides=SIDES,R=R_,it=IT,core=CORE,verts=int(band.sum()))
    REP['shoulder_after']=band_metrics(SIDES)
    log('shoulder %s -> %s'%(REP['shoulder_before'],REP['shoulder_after']))
# ---------- C. texture swap (Blender working file matches the game texture)
TD=os.environ.get('TEXDIR')
if TD:
    mat=me.data.materials[0]; sw=[]
    for nd in mat.node_tree.nodes:
        if nd.type=='TEX_IMAGE' and nd.image:
            nm=nd.image.name; k='basecolor' if 'basecolor' in nm else ('normal' if 'normal' in nm else ('rm' if ('rm' in nm or 'rough' in nm or 'metal' in nm) else None))
            if k and os.path.exists(os.path.join(TD,k+'.png')):
                cs=nd.image.colorspace_settings.name; old=nd.image
                im=bpy.data.images.load(os.path.join(TD,k+'.png')); im.colorspace_settings.name=cs; im.pack(); nd.image=im
                old.name=nm+'_old'; im.name=nm; sw.append((nm,tuple(im.size),cs))
                if old.users==0: bpy.data.images.remove(old)
    REP['tex_swap']=sw; log('tex swap %s'%sw)
setact(None); arm.animation_data.action=None
for c in ['idle','walk','run','aim','fire']: bpy.data.actions[c].use_fake_user=True
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
json.dump(REP,open(ROOT+'/logs/r4_%s.json'%TAG,'w'),indent=1)
print('R4',json.dumps(REP),flush=True)

