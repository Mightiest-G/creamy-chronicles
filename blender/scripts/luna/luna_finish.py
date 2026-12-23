# round 3 finish pass on a pipeline blend: baked rifle prop on a weapon_r bone (like Valerie/Bianca), muzzle node,
# loop-seam blend, per-clip ground offset, left-hand support IK bake onto the handguard. env: BLEND OUTBLEND STATE
import bpy, os, json, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; STATE=os.environ.get('STATE','x')
ROOT='/workspace/project2/cast300k'
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/') or OUT.startswith('/tmp/'), OUT
RIFLE_SRC=os.environ.get('RIFLE_SRC','/workspace/drive_nov24/ex/Creamy-Weapons/weapons/Luna-SMG-Game.glb')
TRI_TARGET=int(os.environ.get('RIFLE_TRIS','6000'))
P='mixamorig:'
t0=time.time()
def log(m): print('[%5.1fs] %s'%(time.time()-t0,m),flush=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
arm=bpy.data.objects['Armature']
scn=bpy.context.scene
REP={}
# ---------- 0. clean slate
for o in list(bpy.data.objects):
    if o.name.startswith(('prop_story_rifle','muzzle','lh_')): bpy.data.objects.remove(o,do_unlink=True)
def setact(c):
    arm.animation_data.action=bpy.data.actions[c] if c else None
    if not c:
        for pb in arm.pose.bones: pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
def frames(c):
    a=bpy.data.actions[c]; return list(range(int(a.frame_range[0]),int(a.frame_range[1])+1))
def verts_world():
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh(); n=len(m.vertices)
    a=np.empty(n*3,dtype=np.float32); m.vertices.foreach_get('co',a); e.to_mesh_clear()
    M=np.array(me.matrix_world); return a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def fc_map(act):
    d={}
    for fc in act.fcurves: d[(fc.data_path,fc.array_index)]=fc
    return d
def kp_at(fc,f):
    for kp in fc.keyframe_points:
        if abs(kp.co[0]-f)<1e-3: return kp
    return None
def qdp(n): return 'pose.bones["%s"].rotation_quaternion'%n
def ldp(n): return 'pose.bones["%s"].location'%n
log('arm scale %s'%str(tuple(round(x,4) for x in arm.matrix_world.to_scale())))
# ---------- 1. loop seam: blend the last N frames toward frame 1 (offset slerp, continuous)
LOOPS=['idle','walk','run','aim']
seam={}
for c in ['idle','walk','run','aim','fire']:
    setact(c); fr=frames(c); scn.frame_set(fr[0]); a0=verts_world(); scn.frame_set(fr[-1]); a1=verts_world()
    seam[c]={'before_cm':round(float(np.linalg.norm(a1-a0,axis=1).max())*100,2)}
for c in LOOPS:
    act=bpy.data.actions[c]; fm=fc_map(act); fr=frames(c); f0,f1=fr[0],fr[-1]; N=max(3,min(8,len(fr)//4))
    for b in arm.pose.bones:
        n=b.name
        fcs=[fm.get((qdp(n),i)) for i in range(4)]
        if all(fcs):
            q0=Quaternion([kp_at(fcs[i],f0).co[1] for i in range(4)]); qe=Quaternion([kp_at(fcs[i],f1).co[1] for i in range(4)])
            if q0.dot(qe)<0: q0.negate()
            corr=qe.inverted()@q0
            for k in range(N):
                f=f1-N+1+k; w=(k+1)/(N+1)
                kps=[kp_at(fcs[i],f) for i in range(4)]; q=Quaternion([kp.co[1] for kp in kps])
                qn=q@Quaternion((1,0,0,0)).slerp(corr,w); qn.normalize()
                if qn.dot(q)<0: qn.negate()
                for i in range(4): kps[i].co[1]=qn[i]; kps[i].handle_left[1]=qn[i]; kps[i].handle_right[1]=qn[i]
        lfc=[fm.get((ldp(n),i)) for i in range(3)]
        if all(lfc):
            for i in range(3):
                v0=kp_at(lfc[i],f0).co[1]; ve=kp_at(lfc[i],f1).co[1]
                for k in range(N):
                    f=f1-N+1+k; w=(k+1)/(N+1); kp=kp_at(lfc[i],f); kp.co[1]+=w*(v0-ve); kp.handle_left[1]=kp.co[1]; kp.handle_right[1]=kp.co[1]
    for fc in act.fcurves: fc.update()
    seam[c]['blend_frames']=N
# ---------- 2. per-clip ground offset (lowest mesh point -> floor, using the 25th percentile of per-frame minima,
#             limited so no frame sinks more than 1 cm)
hips=arm.data.bones[P+'Hips']; Rl=hips.matrix_local.to_3x3().inverted()
ground={}
for c in ['idle','walk','run','aim','fire']:
    setact(c); fr=frames(c); mz=[]
    for f in fr[::max(1,len(fr)//24)]:
        scn.frame_set(f); mz.append(float(verts_world()[:,2].min()))
    mz=np.array(mz); p25=float(np.percentile(mz,25)); target=min(p25,float(mz.min())+0.01); shift=-target
    act=bpy.data.actions[c]; fm=fc_map(act); dl=Rl@Vector((0,0,shift))
    for i in range(3):
        fc=fm.get((ldp(P+'Hips'),i))
        if fc is None: continue
        for kp in fc.keyframe_points: kp.co[1]+=dl[i]; kp.handle_left[1]+=dl[i]; kp.handle_right[1]+=dl[i]
        fc.update()
    ground[c]={'minz_before_cm':[round(float(mz.min())*100,2),round(p25*100,2),round(float(np.median(mz))*100,2)],'shift_cm':round(shift*100,2)}
log('ground %s'%ground)
# ---------- 3. weapon_r bone under RightHand (non-deform), like Valerie/Bianca
bpy.context.view_layer.objects.active=arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones
if 'weapon_r' in eb: eb.remove(eb['weapon_r'])
h=eb[P+'RightHand']; w=eb.new('weapon_r'); w.head=h.head.copy(); w.tail=h.tail.copy(); w.roll=h.roll; w.parent=h; w.use_connect=False; w.use_deform=False
bpy.ops.object.mode_set(mode='OBJECT')
arm.pose.bones['weapon_r'].rotation_mode='QUATERNION'
# ---------- 4. rifle prop
before=set(bpy.data.objects); bimgs=set(bpy.data.images)
bpy.ops.import_scene.gltf(filepath=RIFLE_SRC)
new=[o for o in bpy.data.objects if o not in before]
rm=[o for o in new if o.type=='MESH'][0]
for o in new:
    if o is not rm: bpy.data.objects.remove(o,do_unlink=True)
rm.parent=None
bpy.ops.object.select_all(action='DESELECT'); rm.select_set(True); bpy.context.view_layer.objects.active=rm
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
ntri0=sum(len(p.vertices)-2 for p in rm.data.polygons)
_V=[v.co for v in rm.data.vertices]
if (max(c.y for c in _V)-min(c.y for c in _V))>(max(c.x for c in _V)-min(c.x for c in _V)):
    rm.data.transform(Matrix.Rotation(math.radians(90),4,'Z')); log('rifle long axis was Y -> rotated to X')
md=rm.modifiers.new('dec','DECIMATE'); md.ratio=min(1.0,TRI_TARGET/ntri0); bpy.ops.object.modifier_apply(modifier='dec')
ntri=sum(len(p.vertices)-2 for p in rm.data.polygons)
rm.name='prop_story_rifle'; rm.data.name='prop_story_rifle'
for i,m in enumerate(rm.data.materials): m.name='luna_rifle_mat'
for im in bpy.data.images:
    if im not in bimgs:
        k='basecolor' if 'basecolor' in im.name else ('normal' if 'normal' in im.name else 'rm')
        im.name='luna_rifle_%s'%k
        if im.size[0]>512: im.scale(512,512)
        im.pack()
V=np.array([v.co[:] for v in rm.data.vertices])
xmin,xmax=V[:,0].min(),V[:,0].max()
def zext(sel): z=V[sel,2]; return z.max()-z.min()
lo=V[:,0]<xmin+0.04; hi=V[:,0]>xmax-0.04
sgn=-1.0 if zext(lo)<zext(hi) else 1.0
tip=lo if sgn<0 else hi; butt=hi if sgn<0 else lo
zb=float(np.median(V[tip,2])); yc=float(np.median(V[:,1]))
M_loc=Vector(((xmin if sgn<0 else xmax),yc,zb))
zmin=V[:,2].min()
xs=np.arange(xmin,xmax,0.01); prof=[]
for a in xs:
    m_=(V[:,0]>=a)&(V[:,0]<a+0.01); prof.append(V[m_,2].min() if m_.any() else np.nan)
prof=np.array(prof); zr=float(np.nanmedian(prof)); low=prof<zr-0.05
xbutt=(xmax if sgn<0 else xmin)
runs=[]; i=0
while i<len(xs):
    if low[i]:
        k=i
        while k+1<len(xs) and low[k+1]: k+=1
        runs.append((i,k)); i=k+1
    else: i+=1
runs=[(i,k) for i,k in runs if min(abs(xs[i]-xbutt),abs(xs[k]+0.01-xbutt))>0.10]
gi,gk=min(runs,key=lambda r:abs((xs[r[0]]+xs[r[1]])/2-xbutt))
xg=float((xs[gi]+xs[gk])/2+0.005); gz=float(np.nanmin(prof[gi:gk+1]))
G_loc=Vector((xg,yc,(gz+zr)/2+0.01))                 # middle of the pistol grip (protrusion nearest the stock)
log('rifle profile: receiver bottom %.3f, low runs %s, grip x %.3f z %.3f'%(zr,[(round(float(xs[i]),2),round(float(xs[k]),2)) for i,k in runs],xg,G_loc.z))
xb=(xmax if sgn<0 else xmin); B_loc=Vector((xb,yc,float(np.median(V[butt,2]))))
_hx=xg+sgn*0.55*abs(M_loc.x-xg); _hi=int(np.clip((_hx-xmin)/0.01,0,len(prof)-1)); _hz=float(np.nanmin(prof[max(0,_hi-1):_hi+2]))
H_loc=Vector((_hx,yc,_hz+0.012))   # handguard underside, between grip and muzzle
log('rifle tris %d->%d, len %.3f, muzzle at %s end, grip x %.3f, handguard x %.3f'%(ntri0,ntri,xmax-xmin,'-x' if sgn<0 else '+x',xg,H_loc.x))
# aim pose frame 62
FA=62
setact('aim'); scn.frame_set(FA); bpy.context.view_layer.update()
def bw(n): return arm.matrix_world@arm.pose.bones[n].matrix
Hm=bw(P+'RightHand'); hh=Hm.translation; hd=(Hm.to_3x3()@Vector((0,1,0))).normalized()
palm=hh+hd*0.055
D=Vector((0,-1,0)); U=Vector((0,0,1)); Rt=D.cross(U)
# local basis: muzzle dir (sgn,0,0)->D, up (0,0,1)->U, (0,-sgn,0)->Rt
Lm=Matrix(((sgn,0,0),(0,-sgn,0),(0,0,1))).transposed()   # columns = local axes muzzle,right,up
Wm=Matrix((D,Rt,U)).transposed()
Rot=Wm@Lm.inverted()
Mw=Matrix.Translation(palm-Rot@G_loc)@Rot.to_4x4()
pbw=arm.pose.bones['weapon_r']; blen=arm.data.bones['weapon_r'].length
rm.parent=arm; rm.parent_type='BONE'; rm.parent_bone='weapon_r'; rm.matrix_parent_inverse=Matrix.Identity(4)
PW=arm.matrix_world@pbw.matrix@Matrix.Translation((0,blen,0))
rm.matrix_basis=PW.inverted()@Mw
bpy.context.view_layer.update()
err=(rm.matrix_world.translation-Mw.translation).length
mz=bpy.data.objects.new('muzzle',None); scn.collection.objects.link(mz); mz.parent=rm; mz.matrix_parent_inverse=Matrix.Identity(4); mz.location=M_loc; mz.empty_display_size=0.03
bpy.context.view_layer.update()
sh=bw(P+'RightArm').translation; buttw=rm.matrix_world@B_loc; muzw=mz.matrix_world.translation
REP['rifle']=dict(src=os.path.basename(RIFLE_SRC),tris=ntri,len_m=round(float(xmax-xmin),3),place_err_mm=round(err*1000,2),
    aim_muzzle_dir=[round(x,3) for x in (muzw-palm).normalized()],butt_to_RshoulderJoint_cm=round((buttw-sh).length*100,1),
    butt_behind_shoulder_cm=round(float((buttw-sh).dot(D))*-100,1))
log('rifle %s'%REP['rifle'])
def rifle_world_h():
    return arm.matrix_world@pbw.matrix@Matrix.Translation((0,blen,0))@rm.matrix_basis
# ---------- 4b. aim/fire: stock seated in the right shoulder pocket. The rifle keeps the animated hand's rotation per
# frame (sway/recoil), its butt is placed at the shoulder pocket, and the right arm is IK-baked so the hand stays on the grip.
basis_r=rm.matrix_basis.copy()
def chest_fwd():
    return D
SHOULDER_IN=float(os.environ.get('SH_IN','0.035')); SHOULDER_FWD=float(os.environ.get('SH_FWD','0.07')); SHOULDER_UP=float(os.environ.get('SH_UP','0.03'))
rt=bpy.data.objects.new('lh_rtarget',None); scn.collection.objects.link(rt)
pbRF=arm.pose.bones[P+'RightForeArm']; pbRH=arm.pose.bones[P+'RightHand']
ikr=pbRF.constraints.new('IK'); ikr.target=rt; ikr.chain_count=2; ikr.use_tail=True; ikr.use_stretch=False
RB=[P+'RightArm',P+'RightForeArm',P+'RightHand']
anchor={}
for c in ['aim','fire']:
    setact(c); fr=frames(c); ikr.mute=True; want={}
    for f in fr:
        scn.frame_set(f); bpy.context.view_layer.update()
        RW=rifle_world_h()
        S=bw(P+'RightArm').translation+Vector((SHOULDER_IN,0,0))*1.0+D*SHOULDER_FWD+Vector((0,0,SHOULDER_UP))
        S.x=bw(P+'RightArm').translation.x+SHOULDER_IN   # inward = +x for the right shoulder (character's right is -x)
        RW2=Matrix.Translation(S-(RW.to_3x3()@B_loc))@RW.to_3x3().to_4x4()
        HW=RW2@basis_r.inverted()@Matrix.Translation((0,blen,0)).inverted()
        want[f]=HW
    ikr.mute=False; Q={}; dmax=0
    for f in fr:
        scn.frame_set(f); HWa=arm.matrix_world.inverted()@want[f]; rt.location=want[f].translation; bpy.context.view_layer.update()
        for n in RB[:2]:
            b=arm.data.bones[n]; Mb=arm.pose.bones[n].matrix; Mp=arm.pose.bones[b.parent.name].matrix
            rr=b.parent.matrix_local.inverted()@b.matrix_local; q=((Mp@rr).inverted()@Mb).to_quaternion(); q.normalize(); Q[(n,f)]=q
        b=arm.data.bones[RB[2]]; Mp=arm.pose.bones[RB[1]].matrix; rr=b.parent.matrix_local.inverted()@b.matrix_local
        Hd=HWa.copy(); Hd.translation=(Mp@rr).translation
        q=((Mp@rr).inverted()@Hd).to_quaternion(); q.normalize(); Q[(RB[2],f)]=q
        dmax=max(dmax,((arm.matrix_world@arm.pose.bones[RB[1]].tail)-want[f].translation).length)
    ikr.mute=True
    fm=fc_map(bpy.data.actions[c])
    for n in RB:
        prev=None
        for f in fr:
            q=Q[(n,f)]
            if prev is not None and prev.dot(q)<0: q.negate()
            prev=q
            for i in range(4):
                kp=kp_at(fm[(qdp(n),i)],f); kp.co[1]=q[i]; kp.handle_left[1]=q[i]; kp.handle_right[1]=q[i]
        for i in range(4): fm[(qdp(n),i)].update()
    # check: butt to pocket after bake
    bd=[]
    for f in fr:
        scn.frame_set(f); bpy.context.view_layer.update(); RW=rifle_world_h()
        S=bw(P+'RightArm').translation+D*SHOULDER_FWD+Vector((SHOULDER_IN,0,SHOULDER_UP))
        bd.append((RW@B_loc-S).length)
    anchor[c]=dict(ik_reach_err_cm=round(dmax*100,2),butt_to_pocket_cm=[round(float(np.median(bd))*100,2),round(float(max(bd))*100,2)])
pbRF.constraints.remove(ikr); bpy.data.objects.remove(rt,do_unlink=True)
REP['anchor']=anchor; log('anchor %s'%anchor)
# ---------- 5. left support hand: IK (2 bones, wrist to the handguard) + damped track across the handguard, baked
lt=bpy.data.objects.new('lh_target',None); scn.collection.objects.link(lt)
lw=bpy.data.objects.new('lh_wrap',None); scn.collection.objects.link(lw)
Rloc=Vector((0,-sgn,0)); Uloc=Vector((0,0,1))
WRIST_loc=H_loc-Rloc*0.075-Uloc*0.025; WRAP_loc=H_loc+Rloc*0.05-Uloc*0.005
pbF=arm.pose.bones[P+'LeftForeArm']; pbH=arm.pose.bones[P+'LeftHand']
ik=pbF.constraints.new('IK'); ik.target=lt; ik.chain_count=2; ik.use_tail=True; ik.use_stretch=False
dt=pbH.constraints.new('DAMPED_TRACK'); dt.target=lw; dt.track_axis='TRACK_Y'
LB=[P+'LeftArm',P+'LeftForeArm',P+'LeftHand']
def rifle_world():
    return arm.matrix_world@pbw.matrix@Matrix.Translation((0,blen,0))@rm.matrix_basis
support={}
for c in ['idle','walk','run','aim','fire']:
    setact(c); fr=frames(c)
    ik.mute=True; dt.mute=True
    d0=[]
    for f in fr:
        scn.frame_set(f); RW=rifle_world(); d0.append(((arm.matrix_world@arm.pose.bones[P+'LeftHand'].head)-(RW@WRIST_loc)).length)
    d0=np.array(d0); reach=(arm.data.bones[P+'LeftArm'].length+arm.data.bones[P+'LeftForeArm'].length)
    apply_=float(np.median(d0))<0.30
    rec=dict(wrist_to_handguard_before_cm=[round(float(np.median(d0))*100,1),round(float(d0.max())*100,1)],ik=apply_)
    if apply_:
        ik.mute=False; dt.mute=False; Q={}
        for f in fr:
            scn.frame_set(f); RW=rifle_world(); lt.location=RW@WRIST_loc; lw.location=RW@WRAP_loc
            bpy.context.view_layer.update()
            for n in LB:
                b=arm.data.bones[n]; Mb=arm.pose.bones[n].matrix; Mp=arm.pose.bones[b.parent.name].matrix
                rr=b.parent.matrix_local.inverted()@b.matrix_local
                q=((Mp@rr).inverted()@Mb).to_quaternion(); q.normalize(); Q[(n,f)]=q
        ik.mute=True; dt.mute=True
        fm=fc_map(bpy.data.actions[c])
        for n in LB:
            prev=None
            for f in fr:
                q=Q[(n,f)]
                if prev is not None and prev.dot(q)<0: q.negate()
                prev=q
                for i in range(4):
                    kp=kp_at(fm[(qdp(n),i)],f); kp.co[1]=q[i]; kp.handle_left[1]=q[i]; kp.handle_right[1]=q[i]
            for i in range(4): fm[(qdp(n),i)].update()
        d1=[]
        for f in fr:
            scn.frame_set(f); RW=rifle_world(); d1.append(((arm.matrix_world@arm.pose.bones[P+'LeftHand'].head)-(RW@WRIST_loc)).length)
        rec['wrist_to_handguard_after_cm']=[round(float(np.median(d1))*100,1),round(float(max(d1))*100,1)]
    support[c]=rec
pbF.constraints.remove(ik); pbH.constraints.remove(dt)
bpy.data.objects.remove(lt,do_unlink=True); bpy.data.objects.remove(lw,do_unlink=True)
log('support %s'%support)
# ---------- 6. measure: seam after, floating after, rifle yaw/pitch in aim
for c in ['idle','walk','run','aim','fire']:
    setact(c); fr=frames(c); scn.frame_set(fr[0]); a0=verts_world(); scn.frame_set(fr[-1]); a1=verts_world()
    seam[c]['after_cm']=round(float(np.linalg.norm(a1-a0,axis=1).max())*100,2)
    mz_=[]
    for f in fr[::max(1,len(fr)//24)]:
        scn.frame_set(f); mz_.append(float(verts_world()[:,2].min()))
    ground[c]['minz_after_cm']=[round(min(mz_)*100,2),round(float(np.median(mz_))*100,2),round(max(mz_)*100,2)]
setact('aim'); scn.frame_set(FA); bpy.context.view_layer.update()
dd=(mz.matrix_world.translation-(rm.matrix_world@G_loc)).normalized()
REP['rifle']['aim_yaw_deg']=round(math.degrees(math.atan2(dd.x,-dd.y)),1); REP['rifle']['aim_pitch_deg']=round(math.degrees(math.asin(max(-1,min(1,dd.z)))),1)
REP.update(seam=seam,ground=ground,support=support,state=STATE)
setact(None)
for c in ['idle','walk','run','aim','fire']: bpy.data.actions[c].use_fake_user=True
arm.animation_data.action=None
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
json.dump(REP,open(ROOT+'/logs/finish_%s.json'%STATE,'w'),indent=1)
print('FINISH',json.dumps(REP),flush=True)
