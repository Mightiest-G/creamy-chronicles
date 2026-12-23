# B25 combo: from b24_final. (1) lag→lead weight transfer on front-chest
# sail edges only (the weights2 direction). (2) 18 mm spring close of
# remaining short-rest sail edges, inverse-skinned into corr_aim_armpit,
# driven on aim AND fire. Do not use earlier failed blends as source.
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195
NAME='corr_aim_armpit'
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices); sc=bpy.context.scene
R=np.array([v.co[:] for v in me.vertices],np.float64)
NB=[[] for _ in range(nv)]
edges=[]
for e in me.edges:
    a,b=int(e.vertices[0]),int(e.vertices[1])
    NB[a].append(b); NB[b].append(a)
    edges.append((a,b))
VG={g.index:g.name for g in o.vertex_groups}
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
top=np.argmax(Wgt,axis=1)
def is_arm(n):
    n=n.lower()
    return ('arm' in n or 'forearm' in n or 'hand' in n) and 'shoulder' not in n
def is_torso(n):
    n=n.lower()
    return any(s in n for s in ('spine','chest','torso','hips','pelvis','neck','shoulder'))
arm_i=[i for i,n in enumerate(bn) if is_arm(n)]
torso_i=[i for i,n in enumerate(bn) if is_torso(n)]
w_arm=Wgt[:,arm_i].sum(1)
w_torso=Wgt[:,torso_i].sum(1)

def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',Wgt[ids],Ms)
def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    sc.frame_set(int(frame)); bpy.context.view_layer.update()
    print('POSE',act,'f',frame,'aimcorr',round(me.shape_keys.key_blocks[NAME].value,3),
          'idle_front',round(me.shape_keys.key_blocks['corr_idle_front'].value,3))

def in_front_chest(c):
    return (1.10<c[2]<1.32) and (0.07<abs(c[0]-X0)<0.22) and (-0.10<c[1]<0.085)

def face_area(P):
    A=np.zeros(len(me.polygons))
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        n=np.cross(P[vs[1]]-P[vs[0]], P[vs[2]]-P[vs[0]])
        A[pi]=0.5*np.linalg.norm(n)
    return A
A0=face_area(R)

def sail_edges_of(P, rmin=2.3, rest_max=0.016):
    out=[]
    for a,b in edges:
        mid=0.5*(R[a]+R[b])
        if not in_front_chest(mid): continue
        if w_arm[a]>0.88 and w_arm[b]>0.88: continue
        l0=np.linalg.norm(R[a]-R[b])
        if l0<1e-6 or l0>rest_max: continue
        l1=np.linalg.norm(P[a]-P[b])
        r=l1/l0
        if r<rmin: continue
        out.append((a,b,r,l0,l1))
    out.sort(key=lambda t:-t[2])
    return out

def edge_stats(P, tag, rest_max=0.016):
    rs=[]
    for a,b in edges:
        mid=0.5*(R[a]+R[b])
        if not in_front_chest(mid): continue
        if w_arm[a]>0.88 and w_arm[b]>0.88: continue
        l0=np.linalg.norm(R[a]-R[b])
        if l0<1e-6 or l0>rest_max: continue
        rs.append(np.linalg.norm(P[a]-P[b])/l0)
    rs=np.array(rs) if rs else np.array([0.0])
    print(tag,'sail-edge p90/p99/max',[round(float(x),2) for x in np.percentile(rs,[90,99,100])],
          '>2.5x',int((rs>2.5).sum()),'>4x',int((rs>4).sum()))

# ---------- pose aim on the ORIGINAL weights for baseline ----------
pose_clip('aim',34)
P0=posed()
print('BEFORE weights aim')
edge_stats(P0,'BEFORE weights aim')

# ---------- 1) lag→lead weight transfer (weights2) ----------
# use a slightly longer rest_max so we also catch 10–18 mm rest edges that
# still open the tear (the 13.34 edge is 3.4 mm; some 10 mm edges also sail)
le0=sail_edges_of(P0, rmin=2.5, rest_max=0.018)
# also high-area faces in the tight region
ratio0=np.divide(face_area(P0),np.maximum(A0,1e-12))
Wnew=Wgt.copy()
touched=set()
def blend_lag_to_lead(lag, lead, t, why):
    t=float(np.clip(t,0,0.70))
    if lag==lead or t<0.05: return
    if w_arm[lag]>0.85 and w_torso[lag]<0.12: return
    Wnew[lag]=(1-t)*Wnew[lag] + t*Wgt[lead]
    s=Wnew[lag].sum()
    if s>1e-9: Wnew[lag]/=s
    touched.add(int(lag))

for a,b,r,l0,l1 in le0:
    if w_arm[a]>=w_arm[b]+0.05:
        lead,lag=a,b
    elif w_arm[b]>=w_arm[a]+0.05:
        lead,lag=b,a
    else:
        mean=0.5*(Wgt[a]+Wgt[b])
        t=float(np.clip((r-2.5)/6.0,0.20,0.45))
        for v in (a,b):
            if w_arm[v]>0.85 and w_torso[v]<0.12: continue
            Wnew[v]=(1-t)*Wnew[v]+t*mean
            s=Wnew[v].sum()
            if s>1e-9: Wnew[v]/=s
            touched.add(int(v))
        continue
    t=0.30+0.35*np.clip((r-2.5)/6.0,0,1)
    blend_lag_to_lead(lag, lead, t, f'edge r={r:.2f}')

for pi,p in enumerate(me.polygons):
    vs=list(map(int,p.vertices))
    c=R[vs].mean(0)
    if not in_front_chest(c) or ratio0[pi]<3.5: continue
    arms=w_arm[vs]
    lead=vs[int(np.argmax(arms))]
    lag_t=0.25+0.30*np.clip((ratio0[pi]-3.5)/8.0,0,1)
    for v in vs:
        if v==lead: continue
        if w_arm[v]+0.04>=w_arm[lead] and ratio0[pi]<8: continue
        blend_lag_to_lead(int(v), int(lead), lag_t, f'face {pi}')

print('WEIGHT touched',len(touched),'mean L1',
      round(float(np.abs(Wnew-Wgt).sum(1)[list(touched)].mean()*0.5),3) if touched else 0,
      'max',round(float(np.abs(Wnew-Wgt).sum(1).max()*0.5),3))

for i in sorted(touched):
    if np.allclose(Wnew[i], Wgt[i]): continue
    have={VG[g.group]:g for g in me.vertices[i].groups}
    for bi,name in enumerate(bn):
        w=float(Wnew[i,bi])
        if w<1e-5:
            if name in have:
                try: o.vertex_groups[name].remove([int(i)])
                except RuntimeError: pass
            continue
        if name in have:
            have[name].weight=w
        else:
            o.vertex_groups[name].add([int(i)], w, 'REPLACE')

# refresh weight tables used by skin3 / w_arm (skin3 uses Wgt!)
Wgt[:,:]=Wnew
w_arm=Wgt[:,arm_i].sum(1)
w_torso=Wgt[:,torso_i].sum(1)
bpy.context.view_layer.update()
pose_clip('aim',34)
P1=posed()
print('AFTER weights aim')
edge_stats(P1,'AFTER weights aim')

# ---------- 2) spring close on the reweighted posed mesh ----------
def spring_close(P, tag, niter=20, total_cap=0.018):
    Q=P.copy()
    springs=sail_edges_of(P, rmin=2.3, rest_max=0.016)
    print(f'  {tag} springs {len(springs)} max r {springs[0][2]:.2f}' if springs else f'  {tag} no springs')
    for a,b,r,l0,l1 in springs[:8]:
        print(f'    e {a}-{b} r={r:.2f} rest={l0*1000:.1f} pose={l1*1000:.1f} arm {w_arm[a]:.2f}/{w_arm[b]:.2f}')
    involved=set()
    for a,b,r,l0,l1 in springs:
        involved.add(a); involved.add(b)
    for it in range(niter):
        disp=np.zeros_like(Q)
        n_active=0
        for a,b,r,l0,l1 in springs:
            cur=np.linalg.norm(Q[a]-Q[b])
            target=max(1.35*l0, 0.007)
            excess=cur-target
            if excess<=0.0006: continue
            nrm=Q[b]-Q[a]
            ln=np.linalg.norm(nrm)
            if ln<1e-9: continue
            nrm=nrm/ln
            if w_arm[a]>=w_arm[b]+0.03:
                disp[b]+=-0.80*0.55*excess*nrm
                disp[a]+= 0.20*0.55*excess*nrm
            elif w_arm[b]>=w_arm[a]+0.03:
                disp[a]+= 0.80*0.55*excess*nrm
                disp[b]+=-0.20*0.55*excess*nrm
            else:
                disp[a]+= 0.50*0.55*excess*nrm
                disp[b]+=-0.50*0.55*excess*nrm
            n_active+=1
        ring=set(involved)
        for i in list(involved):
            for j in NB[i]:
                if in_front_chest(R[j]): ring.add(j)
        for i in ring:
            if not NB[i]: continue
            avg=Q[NB[i]].mean(0)
            lam=0.12 if i in involved else 0.05
            disp[i]+=lam*(avg-Q[i])
        dn=np.linalg.norm(disp,axis=1)
        over=dn>0.0025
        if over.any():
            disp[over]*=(0.0025/dn[over])[:,None]
        Q+=disp
        tot=np.linalg.norm(Q-P,axis=1)
        big=tot>total_cap
        if big.any():
            Q[big]=P[big]+(Q[big]-P[big])*(total_cap/tot[big])[:,None]
        if it in (0,4,9,14,19) or n_active==0:
            print(f'  {tag} iter {it} active {n_active}')
        if n_active==0: break
    d=np.linalg.norm(Q-P,axis=1)
    print(f'  {tag} posed move mm max/mean',round(float(d.max())*1000,2),
          round(float(d[d>1e-6].mean())*1000,2) if (d>1e-6).any() else 0,
          'n',int((d>1e-6).sum()))
    edge_stats(Q, f'  CLOSED {tag} pre-skin')
    return Q, np.where(d>1e-6)[0]

Q,moved=spring_close(P1,'aim')
Dp=Q-P1
Dr=np.zeros((nv,3))
if len(moved):
    M3=skin3(moved)
    try:
        Dr[moved]=np.linalg.solve(M3,Dp[moved][...,None])[...,0]
    except np.linalg.LinAlgError:
        for k,i in enumerate(moved):
            try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
            except np.linalg.LinAlgError: pass
nrm=np.linalg.norm(Dr,axis=1)
cap=0.022
over=nrm>cap
if over.any():
    Dr[over]*=(cap/nrm[over])[:,None]
    print('CAPPED',int(over.sum()),'to 22 mm rest')
print('REST mm max/mean',round(float(np.linalg.norm(Dr,axis=1).max())*1000,2),
      round(float(nrm[moved].mean())*1000,2) if len(moved) else 0,
      'verts',int((np.linalg.norm(Dr,axis=1)>1e-5).sum()))

# drive aim+fire
path='pose.bones["weapon_r"]["%s"]'%NAME
for act in bpy.data.actions:
    if act.name not in ('idle','walk','run','aim','fire'): continue
    fc=act.fcurves.find(path)
    if fc: act.fcurves.remove(fc)
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
    val=1.0 if act.name in ('aim','fire') else 0.0
    fc=act.fcurves.new(path,action_group='weapon_r'); fc.keyframe_points.add(2)
    for k,f in enumerate((f0,f1)):
        kp=fc.keyframe_points[k]; kp.co=(f,val); kp.interpolation='LINEAR'
kb=me.shape_keys.key_blocks[NAME]
old=np.array([v.co[:] for v in kb.data],np.float64)
kb.data.foreach_set('co', (old+Dr).ravel())
if me.shape_keys.animation_data:
    for d in list(me.shape_keys.animation_data.drivers):
        if d.data_path==kb.path_from_id('value'):
            me.shape_keys.animation_data.drivers.remove(d)
fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
for m in list(fc.modifiers): fc.modifiers.remove(m)
var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'
var.targets[0].id=arm; var.targets[0].data_path='pose.bones["weapon_r"]["%s"]'%NAME
print('applied weights + additive morph + driver')

for act,fr in (('aim',34),('fire',4),('idle',40),('walk',12),('run',8)):
    pose_clip(act,fr)
    P2=posed()
    print(f'AFTER combo {act}')
    edge_stats(P2,f'AFTER combo {act}')

print('VERT',nv,'faces',len(me.polygons))

os.makedirs('/tmp/b25/combo',exist_ok=True)
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        try: bpy.data.objects.remove(ob, do_unlink=True)
        except: pass
cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
# restore a mid-grey world so holes read as grey (easier to judge)
if sc.world is None:
    sc.world=bpy.data.worlds.new('b25w')
sc.world.color=(0.22,0.22,0.22)
try:
    sh.background_type='WORLD'
except Exception:
    pass
sc.render.film_transparent=False
sc.render.resolution_x=800; sc.render.resolution_y=800
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
def place(which):
    if which=='game34':
        t=Vector((0.0,-0.02,1.22)); off=Vector((0.8,-1.2,0.15)); cam.data.lens=40
    elif which=='campR':
        t=Vector((-0.05,-0.02,1.22)); off=Vector((-0.8,-1.2,0.15)); cam.data.lens=40
    else:
        t=Vector((0.05,-0.14,1.20)); off=Vector((0.35,-0.45,0.08)); cam.data.lens=50
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
def shoot(act,fr,which,path):
    pose_clip(act,fr); place(which)
    sh.color_type='TEXTURE'
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)
for act,fr in (('aim',34),('fire',4),('idle',40),('walk',12),('run',8)):
    shoot(act,fr,'game34',f'/tmp/b25/combo/{act}_tex_game34.png')
shoot('aim',34,'zoomL','/tmp/b25/combo/aim_tex_zoomL.png')
shoot('fire',4,'zoomL','/tmp/b25/combo/fire_tex_zoomL.png')
shoot('aim',34,'campR','/tmp/b25/combo/aim_tex_campR.png')
shoot('fire',4,'campR','/tmp/b25/combo/fire_tex_campR.png')
shoot('idle',40,'zoomL','/tmp/b25/combo/idle_tex_zoomL.png')

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
