# B23 step 2 (retune 3): aim-only corr_aim_armpit.
# Pull the posed pit-floor / inferolateral sail toward an interior chest attractor
# (out of the camera-facing plane) and light-smooth. Inverse-skin to rest.
# Tight region — do not melt the breast or arm barrel. Args: src out.
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
PULL=float(os.environ.get('PULL','0.70'))
CAP=float(os.environ.get('CAP','0.020'))
IT=int(os.environ.get('IT','8'))
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; o=bpy.data.objects['char_bianca_nude']; me=o.data
sc=bpy.context.scene; nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices],np.float64)
VG={g.index:g.name for g in o.vertex_groups}
NB=[[] for _ in range(nv)]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
def wbone(name):
    return Wgt[:,bidx[name]] if name in bidx else np.zeros(nv)
arm_w=wbone('mixamorig:RightForeArm')+wbone('mixamorig:RightHand')+0.4*wbone('mixamorig:RightArm')

def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',Wgt[ids],Ms)

for t in arm.animation_data.nla_tracks: t.mute=True
arm.animation_data.action=bpy.data.actions['aim']
sc.frame_set(34); bpy.context.view_layer.update()
P0=posed()
# tight posed boxes: cavity under the arm + downward spike by the breast
pit=(P0[:,0]>-0.20)&(P0[:,0]<-0.05)&(P0[:,1]>-0.04)&(P0[:,1]<0.12)&(P0[:,2]>1.20)&(P0[:,2]<1.33)
sail=(P0[:,0]>-0.16)&(P0[:,0]<-0.05)&(P0[:,1]>-0.08)&(P0[:,1]<0.06)&(P0[:,2]>1.08)&(P0[:,2]<1.22)
w=np.zeros(nv)
w[pit]=0.95; w[sail]=np.maximum(w[sail],0.85)
# falloff by arm barrel and by distance to the boxes' "core"
w=w*ss((0.70-arm_w)/0.30)
# protect nipple / breast front
nip=(R[:,1]<-0.07)&(R[:,2]>1.14)&(R[:,2]<1.32)&(R[:,0]<X0)&(R[:,0]>X0-0.13)
w=np.where(nip, w*0.05, w)
reg=np.where(w>1e-3)[0]
print('AIMCORR region',len(reg),'pit',int(pit.sum()),'sail',int(sail.sum()),'wmax',round(float(w.max()),3))

# attractor: inside the right chest, slightly back and medial of the pit
att=np.array([-0.055, 0.045, 1.22],np.float64)
print('attractor',att,'mean pit',P0[pit].mean(0) if pit.any() else None,'mean sail',P0[sail].mean(0) if sail.any() else None)

f0,f1=int(bpy.data.actions['aim'].frame_range[0]), int(bpy.data.actions['aim'].frame_range[1])
frames=sorted(set(f for f in (16,34,50,70,90) if f0<=f<=f1))
Drs=[]
for f in frames:
    sc.frame_set(int(f)); bpy.context.view_layer.update()
    P=posed(); Q=P.copy()
    # pull toward attractor (not all the way)
    vec=att-Q[reg]
    Q[reg]=Q[reg]+PULL*w[reg,None]*vec
    for _ in range(IT):
        avg=np.array([Q[NB[i]].mean(0) if NB[i] else Q[i] for i in reg])
        Q[reg]+=0.4*(avg-Q[reg])*(w[reg,None])
    mag=np.linalg.norm(Q-P,axis=1)
    scale=np.ones(nv); hit=mag>CAP
    scale[hit]=CAP/mag[hit]
    Q=P+(Q-P)*scale[:,None]
    Dp=Q-P
    M3=skin3(reg)
    Dr=np.zeros((nv,3))
    try:
        Dr[reg]=np.linalg.solve(M3,Dp[reg][...,None])[...,0]
    except np.linalg.LinAlgError:
        for k,i in enumerate(reg):
            try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
            except np.linalg.LinAlgError: pass
    Drs.append(Dr)
    print('  f',f,'posed move mm',round(float(np.linalg.norm(Dp,axis=1).max())*1000,2),
          'rest mm',round(float(np.linalg.norm(Dr,axis=1).max())*1000,2),
          'moved',int((np.linalg.norm(Dp,axis=1)>1e-4).sum()),
          'mean mm',round(float(np.linalg.norm(Dp[reg],axis=1).mean())*1000,2) if len(reg) else 0)

K=np.mean(Drs,0); K[w<=1e-3]=0
if not me.shape_keys: o.shape_key_add(name='Basis',from_mix=False)
NAME='corr_aim_armpit'
kb=me.shape_keys.key_blocks.get(NAME) or o.shape_key_add(name=NAME,from_mix=False)
kb.data.foreach_set('co',(R+K).ravel()); kb.slider_min=0; kb.slider_max=1; kb.value=0
PB=arm.pose.bones['weapon_r']
try:
    PB[NAME]=0.0
    try: arm.pose.bones['weapon_r'].id_properties_ui(NAME).update(min=0,max=1,default=0)
    except Exception: pass
except Exception as e:
    print('PROP',e); PB[NAME]=0.0
path='pose.bones["weapon_r"]["%s"]'%NAME
for act in bpy.data.actions:
    if act.name not in ('idle','walk','run','aim','fire'): continue
    fc=act.fcurves.find(path)
    if fc: act.fcurves.remove(fc)
    fa,fb=int(act.frame_range[0]),int(act.frame_range[1])
    val=1.0 if act.name=='aim' else 0.0
    fc=act.fcurves.new(path,action_group='weapon_r'); fc.keyframe_points.add(2)
    for k,fr in enumerate((fa,fb)):
        kp=fc.keyframe_points[k]; kp.co=(fr,val); kp.interpolation='LINEAR'
    print('KEYS',NAME,act.name,'val',val)
if me.shape_keys.animation_data:
    for d in list(me.shape_keys.animation_data.drivers):
        if d.data_path==kb.path_from_id('value'): me.shape_keys.animation_data.drivers.remove(d)
fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
for m in list(fc.modifiers): fc.modifiers.remove(m)
var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'; var.targets[0].id_type='OBJECT'; var.targets[0].id=arm; var.targets[0].data_path=path
print('KEY',NAME,'max rest mm',round(float(np.linalg.norm(K,axis=1).max())*1000,2),'verts',int((np.linalg.norm(K,axis=1)>1e-5).sum()))
arm.animation_data.action=bpy.data.actions['aim']; sc.frame_set(34); bpy.context.view_layer.update()
print('driver aim 34',round(kb.value,3),'idle_front',me.shape_keys.key_blocks['corr_idle_front'].value)
arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=True
for pb in arm.pose.bones: pb.matrix_basis.identity()
for k in list(PB.keys()):
    if str(k).startswith('corr'): PB[k]=0.0
for kb2 in me.shape_keys.key_blocks: kb2.value=0.0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
