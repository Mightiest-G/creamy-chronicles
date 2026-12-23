# B26: Corrective Smooth bake from b24_final. Bind weights unchanged.
# Masked CS (ORCO, Length Weighted) at aim and fire, inverse-skin into
# corr_aim_breast / corr_fire_breast (or one shared key if close).
# Driven 1 on aim/fire only. Args: src out.
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195
VGNAME='b26_cs_breast'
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
    sc.frame_set(int(frame)); bpy.context.view_layer.update()

def in_front_chest(c):
    return (1.08<c[2]<1.34) and (0.06<abs(c[0]-X0)<0.23) and (-0.12<c[1]<0.10)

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

def edge_stats(P, tag):
    rs=[]
    for a,b in edges:
        mid=0.5*(R[a]+R[b])
        if not in_front_chest(mid): continue
        if w_arm[a]>0.88 and w_arm[b]>0.88: continue
        l0=np.linalg.norm(R[a]-R[b])
        if l0<1e-6 or l0>0.016: continue
        rs.append(np.linalg.norm(P[a]-P[b])/l0)
    rs=np.array(rs) if rs else np.array([0.0])
    print(tag,'sail-edge p90/p99/max',[round(float(x),2) for x in np.percentile(rs,[90,99,100])],
          '>2.5x',int((rs>2.5).sum()),'>4x',int((rs>4).sum()),
          'e27388-27781', end=' ')
    # always print the smoking-gun edge
    a,b=27388,27781
    l0=np.linalg.norm(R[a]-R[b]); l1=np.linalg.norm(P[a]-P[b])
    print(f'r={l1/l0:.2f} posed={l1*1000:.1f}mm')
    return rs

# landmark: most-forward (min y) vert of each breast mound — watch flattening
def breast_landmarks():
    out={}
    for side,sign in (('L',1),('R',-1)):
        ids=[i for i in range(nv)
             if 1.16<R[i,2]<1.28 and 0.06<sign*(R[i,0]-X0)<0.18 and R[i,1]<0.0]
        if not ids: continue
        i=min(ids, key=lambda i: R[i,1])  # most front in rest
        out[side]=i
    return out
LM=breast_landmarks()
print('LANDMARKS', {k:(int(v), np.round(R[v],4).tolist()) for k,v in LM.items()})

# --- pose aim, identify core ---
pose_clip('aim',34)
Paim=posed()
print('BEFORE aim (no CS)')
edge_stats(Paim,'BEFORE aim')
ratio=np.divide(face_area(Paim),np.maximum(A0,1e-12))
core=set()
for a,b,r,l0,l1 in sail_edges_of(Paim, rmin=2.3, rest_max=0.016):
    core.add(a); core.add(b)
for pi,p in enumerate(me.polygons):
    vs=list(map(int,p.vertices))
    c=R[vs].mean(0)
    if in_front_chest(c) and ratio[pi]>=3.0:
        core.update(vs)
# one-ring grow still in the region, skip pure arm
ring=set(core)
for i in list(core):
    for j in NB[i]:
        if in_front_chest(R[j]) and not (w_arm[j]>0.90 and abs(R[j,0]-X0)>0.16):
            ring.add(j)
core=ring
print('CORE verts',len(core))

# feather by rest-space distance to core, 22 mm falloff
if core:
    C=R[list(core)]
    dmin=np.full(nv, 1e9)
    # chunked min dist
    ids=np.arange(nv)
    # only consider nearby bbox
    bb0=C.min(0)-0.03; bb1=C.max(0)+0.03
    cand=ids[(R[:,0]>=bb0[0])&(R[:,0]<=bb1[0])&(R[:,1]>=bb0[1])&(R[:,1]<=bb1[1])&(R[:,2]>=bb0[2])&(R[:,2]<=bb1[2])]
    for i in cand:
        dmin[i]=np.linalg.norm(R[i]-C,axis=1).min()
    for i in core: dmin[i]=0.0
else:
    dmin=np.full(nv,1e9)
FALLOFF=0.030
def smoothstep(t):
    t=np.clip(t,0,1); return t*t*(3-2*t)
wmask=np.zeros(nv)
inside=dmin<FALLOFF
wmask[inside]=1.0-smoothstep(dmin[inside]/FALLOFF)
wmask[list(core)]=1.0
# zero out obvious arm-only verts far from the chest midline
for i in range(nv):
    if w_arm[i]>0.92 and abs(R[i,0]-X0)>0.18:
        wmask[i]=0.0
print('MASK verts>0.05',int((wmask>0.05).sum()),'>0.5',int((wmask>0.5).sum()),'max',float(wmask.max()))

# write vertex group (replace if present)
if VGNAME in o.vertex_groups:
    o.vertex_groups.remove(o.vertex_groups[VGNAME])
g=o.vertex_groups.new(name=VGNAME)
for i,w in enumerate(wmask):
    if w>1e-4:
        g.add([int(i)], float(w), 'REPLACE')

# --- add Corrective Smooth after Armature ---
# remove leftover if any
for m in list(o.modifiers):
    if m.type=='CORRECTIVE_SMOOTH' or m.name.startswith('b26_'):
        o.modifiers.remove(m)
# find armature modifier
arm_mod=None
for m in o.modifiers:
    if m.type=='ARMATURE':
        arm_mod=m; break
print('MODS before',[m.name+':'+m.type for m in o.modifiers],'arm',arm_mod.name if arm_mod else None)
cs=o.modifiers.new('b26_cs','CORRECTIVE_SMOOTH')
# move to end (after armature)
# In Blender 4.2: modifier_move_to_index
try:
    while o.modifiers[-1] != cs:
        bpy.ops.object.modifier_move_down(modifier=cs.name)
except Exception as e:
    print('move_down',e)
# ensure after armature by to_index
try:
    bpy.context.view_layer.objects.active=o
    idx_cs=list(o.modifiers).index(cs)
    if arm_mod:
        idx_arm=list(o.modifiers).index(arm_mod)
        if idx_cs<idx_arm:
            o.modifiers.move(idx_cs, idx_arm+1)
except Exception as e:
    print('move',e)
print('MODS after',[m.name+':'+m.type for m in o.modifiers])
# print RNA in case names differ
print('CS dir', [p for p in dir(cs) if not p.startswith('_')])
cs.rest_source='ORCO'
cs.smooth_type='LENGTH_WEIGHTED'
cs.factor=1.0
cs.scale=1.0
cs.use_only_smooth=True
try: cs.use_pin_boundary=False
except Exception: pass
cs.vertex_group=VGNAME

def set_cs(on, iterations=20):
    cs.show_viewport=bool(on); cs.show_render=bool(on)
    if on: cs.iterations=int(iterations)
    bpy.context.view_layer.update()

# --- sweep iterations at aim ---
os.makedirs('/tmp/b26/cs',exist_ok=True)
# camera
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        try: bpy.data.objects.remove(ob, do_unlink=True)
        except: pass
cam=bpy.data.objects.new('b26c', bpy.data.cameras.new('b26c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
if sc.world is None: sc.world=bpy.data.worlds.new('b26w')
sc.world.color=(0.22,0.22,0.22)
try: sh.background_type='WORLD'
except Exception: pass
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

# before shots (CS off)
set_cs(False)
shoot('aim',34,'game34','/tmp/b26/cs2/before_aim_game34.png')
shoot('aim',34,'zoomL','/tmp/b26/cs2/before_aim_zoomL.png')
shoot('fire',4,'game34','/tmp/b26/cs2/before_fire_game34.png')
shoot('fire',4,'zoomL','/tmp/b26/cs2/before_fire_zoomL.png')
shoot('idle',40,'game34','/tmp/b26/cs2/before_idle_game34.png')

sweep=[]
for it in (10,20,40,60,80,120):
    pose_clip('aim',34)
    set_cs(True, it)
    P=posed()
    print(f'SWEEP aim iter={it}')
    rs=edge_stats(P, f'  CS{it}')
    # landmark movement vs raw aim
    lm={}
    for side,i in LM.items():
        d=np.linalg.norm(P[i]-Paim[i])*1000
        lm[side]=dict(i=int(i), move_mm=round(float(d),2),
                      dy_mm=round(float((P[i,1]-Paim[i,1])*1000),2))
    print('  landmarks vs raw aim', lm)
    sweep.append((it, float(np.percentile(rs,100)), lm))
    if it in (20,60,120):
        shoot('aim',34,'zoomL',f'/tmp/b26/cs2/sweep_aim_it{it}_zoomL.png')
        shoot('aim',34,'game34',f'/tmp/b26/cs2/sweep_aim_it{it}_game34.png')

# pick: smallest iter that gets smoking-gun edge r<=2.5 and max sail<=3.0;
# else the iter with lowest max that doesn't move a landmark > 12 mm.
def gun_r(P):
    a,b=27388,27781
    return np.linalg.norm(P[a]-P[b])/np.linalg.norm(R[a]-R[b])

chosen=None
for it,mx,lm in sweep:
    pose_clip('aim',34); set_cs(True,it); P=posed()
    r=gun_r(P)
    lm_max=max(v['move_mm'] for v in lm.values()) if lm else 0
    print('PICK consider',it,'max',round(mx,2),'gun',round(r,2),'lm_max',lm_max)
    if r<=2.5 and mx<=3.0 and lm_max<=12:
        chosen=it; break
if chosen is None:
    # fall back: best gun r among those with lm_max<=15, else 40
    ok=[(it,mx,lm) for it,mx,lm in sweep if max((v['move_mm'] for v in lm.values()), default=0)<=15]
    if ok:
        # recompute gun — use last printed; prefer higher iter if still safe
        chosen=ok[-1][0]
    else:
        chosen=80
print('CHOSEN iterations',chosen)

# --- bake aim and fire ---
def bake(act, fr, rawP=None):
    pose_clip(act,fr)
    set_cs(False)
    P0=posed() if rawP is None else rawP
    set_cs(True, chosen)
    P1=posed()
    print(f'BAKE {act} f{fr} with CS{chosen}')
    edge_stats(P1, f'  CSed {act}')
    Dp=P1-P0
    d=np.linalg.norm(Dp,axis=1)
    moved=np.where(d>1e-6)[0]
    Dr=np.zeros((nv,3))
    if len(moved):
        M3=skin3(moved)
        try:
            Dr[moved]=np.linalg.solve(M3,Dp[moved][...,None])[...,0]
        except np.linalg.LinAlgError:
            for k,i in enumerate(moved):
                try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
                except np.linalg.LinAlgError: pass
    # cap rest 30 mm (CS can move more than our old springs; still guard explosions)
    nrm=np.linalg.norm(Dr,axis=1)
    cap=0.050
    over=nrm>cap
    if over.any():
        Dr[over]*=(cap/nrm[over])[:,None]
        print('  CAPPED',int(over.sum()),'to 50 mm rest')
    print('  rest mm max/mean',round(float(np.linalg.norm(Dr,axis=1).max())*1000,2),
          round(float(nrm[moved].mean())*1000,2) if len(moved) else 0,
          'verts',int((np.linalg.norm(Dr,axis=1)>1e-5).sum()))
    return Dr, P0, P1

Dr_aim, Paim0, Paim1 = bake('aim',34, Paim)
Dr_fire, Pf0, Pf1 = bake('fire',4)

# how close are the two rest deltas?
diff=np.linalg.norm(Dr_aim-Dr_fire,axis=1)
mask=(np.linalg.norm(Dr_aim,axis=1)>0.0005)|(np.linalg.norm(Dr_fire,axis=1)>0.0005)
print('AIM vs FIRE rest-delta diff mm p50/p90/max',
      [round(float(x)*1000,2) for x in np.percentile(diff[mask] if mask.any() else [0],[50,90,100])],
      'verts compared',int(mask.sum()))
SHARE = (not mask.any()) or (float(diff[mask].max()) < 0.008)  # <8 mm
print('SHARED key?' , SHARE)

def add_key(name, Dr):
    if not me.shape_keys:
        o.shape_key_add(name='Basis', from_mix=False)
    kb=me.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name, from_mix=False)
    B=np.array([v.co[:] for v in me.shape_keys.key_blocks['Basis'].data],np.float64)
    kb.data.foreach_set('co', (B+Dr).ravel())
    kb.value=0.0
    return kb

def drive_key(name, on_acts):
    kb=me.shape_keys.key_blocks[name]
    PB=arm.pose.bones['weapon_r']
    try:
        PB[name]=0.0
        try: PB.id_properties_ui(name).update(min=0,max=1,default=0)
        except Exception: pass
    except Exception as e:
        print('prop',e)
    path=f'pose.bones["weapon_r"]["{name}"]'
    for act in bpy.data.actions:
        if act.name not in ('idle','walk','run','aim','fire'): continue
        fc=act.fcurves.find(path)
        if fc: act.fcurves.remove(fc)
        f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
        val=1.0 if act.name in on_acts else 0.0
        fc=act.fcurves.new(path,action_group='weapon_r'); fc.keyframe_points.add(2)
        for k,f in enumerate((f0,f1)):
            kp=fc.keyframe_points[k]; kp.co=(f,val); kp.interpolation='LINEAR'
        print('KEYS',name,act.name,'val',val)
    if me.shape_keys.animation_data:
        for d in list(me.shape_keys.animation_data.drivers):
            if d.data_path==kb.path_from_id('value'):
                me.shape_keys.animation_data.drivers.remove(d)
    fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'
    var.targets[0].id=arm; var.targets[0].data_path=path
    print('driver',name)

# remove CS modifier before adding keys (export shouldn't keep it)
set_cs(False)
o.modifiers.remove(cs)
print('CS modifier removed; mods',[m.name for m in o.modifiers])

if SHARE:
    # mean, slightly favor aim (the worse pose)
    Dr=0.6*Dr_aim+0.4*Dr_fire
    add_key('corr_aim_breast', Dr)
    drive_key('corr_aim_breast', ('aim','fire'))
    keys_used=['corr_aim_breast']
else:
    add_key('corr_aim_breast', Dr_aim)
    add_key('corr_fire_breast', Dr_fire)
    drive_key('corr_aim_breast', ('aim',))
    drive_key('corr_fire_breast', ('fire',))
    keys_used=['corr_aim_breast','corr_fire_breast']

# leave corr_aim_armpit as-is (already 1 on aim, 0 on fire)

# --- re-measure after keys ---
for act,fr in (('aim',34),('fire',4),('idle',40),('walk',12),('run',8)):
    pose_clip(act,fr)
    P=posed()
    print(f'AFTER keys {act} driver_aim_breast={me.shape_keys.key_blocks["corr_aim_breast"].value:.3f}',
          ('fire_breast='+str(round(me.shape_keys.key_blocks['corr_fire_breast'].value,3))) if 'corr_fire_breast' in me.shape_keys.key_blocks else '',
          'idle_front',round(me.shape_keys.key_blocks['corr_idle_front'].value,3),
          'aim_armpit',round(me.shape_keys.key_blocks['corr_aim_armpit'].value,3))
    edge_stats(P, f'AFTER {act}')
    if act in ('aim','fire'):
        # vs raw
        raw = Paim if act=='aim' else Pf0
        for side,i in LM.items():
            print(f'  landmark {side} move vs raw {act} mm',round(float(np.linalg.norm(P[i]-raw[i])*1000),2))

print('VERT',nv,'faces',len(me.polygons),'keys',list(me.shape_keys.key_blocks.keys()))

# after renders
for act,fr in (('aim',34),('fire',4),('idle',40)):
    shoot(act,fr,'game34',f'/tmp/b26/cs2/after_{act}_game34.png')
shoot('aim',34,'zoomL','/tmp/b26/cs2/after_aim_zoomL.png')
shoot('fire',4,'zoomL','/tmp/b26/cs2/after_fire_zoomL.png')
shoot('aim',34,'campR','/tmp/b26/cs2/after_aim_campR.png')
shoot('fire',4,'campR','/tmp/b26/cs2/after_fire_campR.png')
shoot('walk',12,'game34','/tmp/b26/cs2/after_walk_game34.png')
shoot('run',8,'game34','/tmp/b26/cs2/after_run_game34.png')
shoot('idle',40,'zoomL','/tmp/b26/cs2/after_idle_zoomL.png')

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT,'keys',keys_used,'iter',chosen)
