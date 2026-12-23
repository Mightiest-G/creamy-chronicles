# B21 step 1: idle-only corrective shape key (corr_idle_front).
# In the idle pose (frame 40, also checked on frames 1 and 86), Laplacian-smooth the front inner-thigh
# and groin-side region in posed space (same-side neighbours only, so the 32 mm gap is not pulled shut),
# pull the posed deltas back to rest through the inverse skinning 3x3, and store them as a shape key.
# Driven by weapon_r["corr_idle_front"] (SUM / SINGLE_PROP, same as corr_clear_*), keyed to 1 on every
# idle frame and 0 on walk/run/aim/fire so the glTF exporter bakes a morph-target weight channel.
# Does not pin weights and does not edit the rest gap. Args: src out. Env IT, FZ0, FZ1, FX, FY, ALPHA
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
IT=int(os.environ.get('IT','25')); ALPHA=float(os.environ.get('ALPHA','1.0'))
FZ0=float(os.environ.get('FZ0','0.52')); FZ1=float(os.environ.get('FZ1','0.78'))
FX=float(os.environ.get('FX','0.095')); FY=float(os.environ.get('FY','0.035'))
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; o=bpy.data.objects['char_bianca_nude']; me=o.data
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices]); VG={g.index:g.name for g in o.vertex_groups}
NB=[[] for _ in range(nv)]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)
side=np.sign(R[:,0]-X0); side[side==0]=1
SN=[[j for j in NB[i] if side[j]==side[i] or side[i]==0] for i in range(nv)]
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
# rest-space region: front/inner thigh + groin sides, not the back shelf, not the far outer hip
w=ss((FX-np.abs(R[:,0]-X0))/0.04)*ss((R[:,2]-FZ0)/0.05)*ss((FZ1-R[:,2])/0.05)*ss((FY-R[:,1])/0.04)
# weaken the vulva slit and the gap roof (do not flatten the mons or close the apex)
vul=(np.abs(R[:,0]-X0)<0.025)&(R[:,2]>0.69)
roof=(np.abs(R[:,0]-X0)<0.03)&(R[:,2]>0.655)&(R[:,2]<0.70)
w=np.where(vul,w*0.08,w)
w=np.where(roof,w*0.25,w)
reg=np.where(w>1e-3)[0]
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',Wgt[ids],Ms)
# bake from idle frames (rifle idle is nearly static; use 1, 40, 86 and take the mean)
arm.animation_data.action=bpy.data.actions['idle']
Drs=[]
for f in (1,40,86):
    sc.frame_set(f); P=posed(); Q=P.copy()
    for _ in range(IT):
        avg=np.array([Q[SN[i]].mean(0) if SN[i] else Q[i] for i in reg])
        Q[reg]+=ALPHA*(avg-Q[reg])*(w[reg,None])
    # keep only mid/high-frequency residuals (lumps and the flap); leave the thigh's overall volume
    res=Q-P; mag=np.linalg.norm(res,axis=1)
    THR=float(os.environ.get('THR','0.002')); WID=float(os.environ.get('WID','0.005'))
    keep=ss((mag-THR)/WID); Q=P+res*keep[:,None]
    # don't let a side's verts cross or close the gap: clamp motion toward the other side
    mid=(P[reg,0].copy())
    # if a left-side (+x) vert moved to a smaller x (toward the plane) by more than 2 mm past its original, ease it
    toward=np.sign(X0- (R[reg,0]))  # direction toward the symmetry plane in rest x... use posed x vs original posed x
    # posed: movement toward the other thigh = -side * (Q-P).x  > 0 means moving inward
    inward=-side[reg]*(Q[reg,0]-P[reg,0])
    cap=0.0025
    over=inward>cap
    if over.any():
        Q[reg[over],0]=P[reg[over],0]+(-side[reg[over]])*cap
    Dp=Q-P
    ids=reg
    M3=skin3(ids)
    Dr=np.zeros((nv,3))
    # solve, with a tiny ridge if singular
    try:
        Dr[ids]=np.linalg.solve(M3,Dp[ids][...,None])[...,0]
    except np.linalg.LinAlgError:
        for k,i in enumerate(ids):
            try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
            except np.linalg.LinAlgError: pass
    Drs.append(Dr)
    print('FRAME',f,'posed move mm',round(float(np.linalg.norm(Dp,axis=1).max())*1000,2),'rest mm',round(float(np.linalg.norm(Dr,axis=1).max())*1000,2),'inward clamped',int(over.sum()))
K=np.mean(Drs,0)
# create / replace key
if not me.shape_keys: o.shape_key_add(name='Basis',from_mix=False)
NAME='corr_idle_front'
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
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
    val=1.0 if act.name=='idle' else 0.0
    fc=act.fcurves.new(path,action_group='weapon_r'); fc.keyframe_points.add(2)
    for k,f in enumerate((f0,f1)):
        kp=fc.keyframe_points[k]; kp.co=(f,val); kp.interpolation='LINEAR'
    print('KEYS',NAME,act.name,'val',val,'fcurves now',len([c for c in act.fcurves if 'corr' in c.data_path]))
if me.shape_keys.animation_data:
    for d in list(me.shape_keys.animation_data.drivers):
        if d.data_path==kb.path_from_id('value'): me.shape_keys.animation_data.drivers.remove(d)
fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
for m in list(fc.modifiers): fc.modifiers.remove(m)
var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'; var.targets[0].id_type='OBJECT'; var.targets[0].id=arm; var.targets[0].data_path=path
print('KEY',NAME,'max rest mm',round(float(np.linalg.norm(K,axis=1).max())*1000,2),'verts',int((np.linalg.norm(K,axis=1)>1e-5).sum()),'region',len(reg))
# verify posed error after enabling the key on idle f40
arm.animation_data.action=bpy.data.actions['idle']; sc.frame_set(40); bpy.context.view_layer.update()
print('driver value at idle 40',round(kb.value,3),'prop',PB.get(NAME))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
