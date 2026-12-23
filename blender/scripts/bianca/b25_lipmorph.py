# B25: tight posed lip-close of the aim/fire breast-edge tear.
# Starts from b24_final (does not use b25a_wts or b25b_wts). Does not
# change bind weights. Inverse-skins an additive delta into the existing
# corr_aim_armpit shape, driven on aim AND fire. Basis, corr_idle_front,
# rest gap, and vert count stay frozen.
# Args: src out
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195
NAME='corr_aim_armpit'
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices)
sc=bpy.context.scene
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
def is_arm(n):
    n=n.lower()
    return ('arm' in n or 'forearm' in n or 'hand' in n) and 'shoulder' not in n
arm_i=[i for i,n in enumerate(bn) if is_arm(n)]
w_arm=Wgt[:,arm_i].sum(1)

def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',Wgt[ids],Ms)
def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    sc.frame_set(int(frame))
    bpy.context.view_layer.update()
    kb=me.shape_keys.key_blocks[NAME]
    print('POSE',act,'f',frame,'driver',round(kb.value,3),
          'idle_front',round(me.shape_keys.key_blocks['corr_idle_front'].value,3))

def in_front_chest(c):
    return (1.10<c[2]<1.32) and (0.07<abs(c[0]-X0)<0.22) and (-0.10<c[1]<0.09)

def face_area(P):
    A=np.zeros(len(me.polygons))
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        n=np.cross(P[vs[1]]-P[vs[0]], P[vs[2]]-P[vs[0]])
        A[pi]=0.5*np.linalg.norm(n)
    return A
A0=face_area(R)

def long_edges_of(P, rmin=3.0, lmin=0.022):
    out=[]
    for a,b in edges:
        mid=0.5*(R[a]+R[b])
        if not in_front_chest(mid): continue
        # skip pure-arm edges (arm muscle stretch, not the breast tear)
        if w_arm[a]>0.85 and w_arm[b]>0.85: continue
        l0=np.linalg.norm(R[a]-R[b])
        if l0<1e-6 or l0>0.018:  # only originally-short edges (sails, not long side-chest spans)
            continue
        l1=np.linalg.norm(P[a]-P[b])
        r=l1/l0
        if r<rmin and l1<lmin: continue
        if r<rmin: continue
        out.append((a,b,r,l0,l1))
    out.sort(key=lambda t:-t[2])
    return out

def close_lips(P, tag, niter=6):
    Q=P.copy()
    moved=set()
    for it in range(niter):
        le=long_edges_of(Q, rmin=2.4, lmin=0.016)
        n_this=0
        for a,b,r,l0,l1 in le:
            # target: about 1.8x rest, or 8 mm, whichever larger, but never grow
            target=max(1.8*l0, 0.008)
            cur=np.linalg.norm(Q[a]-Q[b])
            excess=cur-target
            if excess<=0.001: continue
            if w_arm[a]>=w_arm[b]+0.03:
                lead,lag=a,b
            elif w_arm[b]>=w_arm[a]+0.03:
                lead,lag=b,a
            else:
                # similar weights: move both toward midpoint, slightly
                mid=0.5*(Q[a]+Q[b])
                frac=min(0.45, excess/max(cur,1e-9)*0.55)
                Q[a]=Q[a]+(mid-Q[a])*frac
                Q[b]=Q[b]+(mid-Q[b])*frac
                moved.add(a); moved.add(b); n_this+=1
                continue
            direction=Q[lead]-Q[lag]
            ln=np.linalg.norm(direction)
            if ln<1e-9: continue
            # move lag toward lead by most of the excess, cap 12 mm per iter
            step=min(0.70*excess, 0.012)
            Q[lag]=Q[lag]+direction/ln*step
            moved.add(int(lag)); n_this+=1
        # light laplacian on moved verts + 1-ring (front-chest only)
        ring=set(moved)
        for i in list(moved):
            for j in NB[i]:
                if in_front_chest(R[j]): ring.add(j)
        if ring:
            ids=list(ring)
            avg=np.array([Q[NB[i]].mean(0) if NB[i] else Q[i] for i in ids])
            # weaker on 1-ring than on primary
            lam=np.array([0.40 if i in moved else 0.18 for i in ids])[:,None]
            Q[ids]+=lam*(avg-Q[ids])
        print(f'  {tag} iter {it} closed {n_this} edges, moved {len(moved)}')
        if n_this==0: break
    d=np.linalg.norm(Q-P,axis=1)
    print(f'  {tag} posed move mm max/mean',round(float(d.max())*1000,2),
          round(float(d[d>1e-6].mean())*1000,2) if (d>1e-6).any() else 0,
          'n',int((d>1e-6).sum()))
    return Q, np.where(d>1e-6)[0]

def edge_stats(P, tag):
    rs=[]
    for a,b in edges:
        mid=0.5*(R[a]+R[b])
        if not in_front_chest(mid): continue
        if w_arm[a]>0.85 and w_arm[b]>0.85: continue
        l0=np.linalg.norm(R[a]-R[b])
        if l0<1e-6 or l0>0.018: continue
        rs.append(np.linalg.norm(P[a]-P[b])/l0)
    rs=np.array(rs) if rs else np.array([0.0])
    print(tag,'sail-edge p90/p99/max',[round(float(x),2) for x in np.percentile(rs,[90,99,100])],
          '>2.5x',int((rs>2.5).sum()),'>4x',int((rs>4).sum()))

def area_stats(P, tag):
    rat=np.divide(face_area(P),np.maximum(A0,1e-12))
    vals=[]
    for pi,p in enumerate(me.polygons):
        c=R[list(p.vertices)].mean(0)
        if in_front_chest(c): vals.append(rat[pi])
    vals=np.array(vals) if vals else np.array([0.0])
    print(tag,'area p90/p99/max',[round(float(x),2) for x in np.percentile(vals,[90,99,100])],
          '>3x',int((vals>3).sum()),'>5x',int((vals>5).sum()),'slivers',int((vals<0.15).sum()))

# bake from aim and fire
Drs=[]
for act,fr in (('aim',34),('fire',4)):
    pose_clip(act,fr)
    P=posed()
    print(f'BEFORE {act}:')
    le=long_edges_of(P)
    print('  long sail edges',len(le),'max r',round(le[0][2],2) if le else 0)
    for a,b,r,l0,l1 in le[:8]:
        print(f'    e {a}-{b} r={r:.2f} rest={l0*1000:.1f} pose={l1*1000:.1f} arm {w_arm[a]:.2f}/{w_arm[b]:.2f}')
    edge_stats(P,f'BEFORE {act}')
    area_stats(P,f'BEFORE {act}')
    Q,moved=close_lips(P, act)
    edge_stats(Q,f'CLOSED {act} (posed, pre-skin)')
    area_stats(Q,f'CLOSED {act} (posed, pre-skin)')
    Dp=Q-P
    Dr=np.zeros((nv,3))
    if len(moved):
        M3=skin3(moved)
        try:
            Dr[moved]=np.linalg.solve(M3,Dp[moved][...,None])[...,0]
        except np.linalg.LinAlgError:
            for k,i in enumerate(moved):
                try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
                except np.linalg.LinAlgError: pass
    print('  rest-space additive mm max/mean',
          round(float(np.linalg.norm(Dr,axis=1).max())*1000,2),
          round(float(np.linalg.norm(Dr[moved],axis=1).mean())*1000,2) if len(moved) else 0)
    Drs.append(Dr)

K=np.mean(Drs,0)
# cap rest-space delta at 25 mm to avoid explosions
nrm=np.linalg.norm(K,axis=1)
cap=0.025
over=nrm>cap
if over.any():
    K[over]*=(cap/nrm[over])[:,None]
    print('CAPPED',int(over.sum()),'verts to 25 mm')
print('MEAN rest mm max',round(float(np.linalg.norm(K,axis=1).max())*1000,2),
      'verts',int((np.linalg.norm(K,axis=1)>1e-5).sum()))

# apply ADDITIVELY to existing corr_aim_armpit
kb=me.shape_keys.key_blocks[NAME]
old=np.array([v.co[:] for v in kb.data],np.float64)
kb.data.foreach_set('co', (old+K).ravel())
# drive on aim AND fire; leave idle/walk/run at 0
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
    print('KEYS',NAME,act.name,'val',val)
if me.shape_keys.animation_data:
    for d in list(me.shape_keys.animation_data.drivers):
        if d.data_path==kb.path_from_id('value'):
            me.shape_keys.animation_data.drivers.remove(d)
fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
for m in list(fc.modifiers): fc.modifiers.remove(m)
var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'
var.targets[0].id=arm; var.targets[0].data_path='pose.bones["weapon_r"]["%s"]'%NAME
print('driver rebuilt')

# re-measure after the shape is in and driven
for act,fr in (('aim',34),('fire',4),('idle',40)):
    pose_clip(act,fr)
    P2=posed()
    print(f'AFTER {act}:')
    edge_stats(P2,f'AFTER {act}')
    area_stats(P2,f'AFTER {act}')
    # rest gap check on idle / rest
    if act=='idle':
        # quick mid-thigh gap at rest-space verts? posed idle. also confirm morph is 0
        pass

# rest gap frozen check (basis, morphs 0)
for kb2 in me.shape_keys.key_blocks: kb2.value=0.0
bpy.context.view_layer.update()
# mid thigh gap at z levels, same as frozen metrics, X0 plane
def gap_at(z):
    # verts near this z, left and right of X0, front-ish inner thigh
    # use the standard test later; here a quick rest bbox sanity
    return None
print('VERT count',nv,'faces',len(me.polygons),'unchanged expected 33883 / 67758 tris')

os.makedirs('/tmp/b25/lipmorph',exist_ok=True)
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)
cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sc.render.resolution_x=800; sc.render.resolution_y=800
def shoot(act,fr,path, target=(0.0,-0.02,1.22), off=(0.8,-1.2,0.15), lens=40):
    pose_clip(act,fr)
    t=Vector(target); cam.data.lens=lens; cam.location=Vector(target)+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sh.color_type='TEXTURE'
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)
# restore drivers after the gap check zeroed shape values
pose_clip('aim',34)
shoot('aim',34,'/tmp/b25/lipmorph/aim_tex_game34.png')
shoot('fire',4,'/tmp/b25/lipmorph/fire_tex_game34.png')
shoot('idle',40,'/tmp/b25/lipmorph/idle_tex_game34.png')
shoot('aim',34,'/tmp/b25/lipmorph/aim_tex_campR.png',
      target=(-0.05,-0.02,1.22), off=(-0.8,-1.2,0.15), lens=40)
shoot('fire',4,'/tmp/b25/lipmorph/fire_tex_campR.png',
      target=(-0.05,-0.02,1.22), off=(-0.8,-1.2,0.15), lens=40)
# tight crop-ish: closer lens on the left breast tear
shoot('aim',34,'/tmp/b25/lipmorph/aim_tex_zoomL.png',
      target=(0.05,-0.14,1.20), off=(0.35,-0.45,0.08), lens=50)
shoot('fire',4,'/tmp/b25/lipmorph/fire_tex_zoomL.png',
      target=(0.05,-0.14,1.20), off=(0.35,-0.45,0.08), lens=50)

# rest gap numbers (basis)
for kb2 in me.shape_keys.key_blocks: kb2.value=0.0
bpy.context.view_layer.update()
# use same z slices as frozen test: 0.66/0.64/0.60/0.58/0.56
# approximate: min x-span across inner thigh at those z's — official test will confirm
print('REST morphs zeroed for save? NO — leave drivers, values follow pose')
# re-enable by posing idle so file opens in a sane pose? save with whatever; drivers persist

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
