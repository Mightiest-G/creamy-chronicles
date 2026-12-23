# B17 step 2: arm-torso clearance correctives, solved in posed space ("clamp").
# For each frame, every torso vert that t_selfcol found inside the arm (ray-parity confirmed) is moved (DIR=near) to the nearest arm surface + margin,
# or (default) along its -posed normal to where that ray exits the arm; spread 20 mm with smooth falloff; pulled back to rest through the inverse skinning 3x3.
# One shape key per clip group; per-vertex key = largest per-frame displacement; per-frame weight keyed on a custom property of pose bone weapon_r
# (SINGLE_PROP driver) so the glTF exporter bakes it per clip.  Args: src out detail.json group=clip,clip[;group=...] [margin_mm cap_mm mindep_mm]
import bpy,sys,json,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT,DJ,GS=A[:4]; MARG=float(A[4])/1000 if len(A)>4 else 0.002; CAP=float(A[5])/1000 if len(A)>5 else 0.03; MIND=float(A[6])/1000 if len(A)>6 else 0.0015
GROUPS={g.split('=')[0]:g.split('=')[1].split(',') for g in GS.split(';')}
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; o=bpy.data.objects['char_bianca_nude']; me=o.data; nv=len(me.vertices); VG={g.index:g.name for g in o.vertex_groups}
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; R=np.array([v.co[:] for v in me.vertices]); DET=json.load(open(DJ))
dom=[max(((g.weight,VG[g.group]) for g in v.groups),default=(0,''))[1] for v in me.vertices]
ARM=np.array([any(k in d for k in ('LeftArm','LeftForeArm','LeftHand','RightArm','RightForeArm','RightHand')) for d in dom])
armP=[list(p.vertices) for p in me.polygons if all(ARM[i] for i in p.vertices)]
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
W=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: W[v.index,bidx[n]]=g.weight
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); N=np.empty(nv*3); m.vertices.foreach_get('normal',N); oe.to_mesh_clear(); return P.reshape(-1,3),N.reshape(-1,3)
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',W[ids],Ms)
if not me.shape_keys: o.shape_key_add(name='Basis',from_mix=False)
PB=arm.pose.bones['weapon_r']
for gname,clips in GROUPS.items():
    NAME='corr_clear_'+gname; samples={}
    for c in clips:
        a=bpy.data.actions[c]; arm.animation_data.action=a
        for f,v in DET.get(c,{}).items():
            hits=[(i,d) for i,d in v['T'] if d>=MIND]
            if not hits: continue
            sc.frame_set(int(f)); P,N=posed(); bt=BVHTree.FromPolygons([Vector(p) for p in P],armP)
            Dp=np.zeros((nv,3)); amt=np.zeros(nv)
            for i,d in hits:
                if os.environ.get('DIR')=='near':
                    loc,nn,fi,dist=bt.find_nearest(Vector(P[i])); u=np.array(loc-Vector(P[i])); u/=max(np.linalg.norm(u),1e-9); need=min(CAP,dist+MARG)
                else:
                    dirv=Vector(-N[i]); o_=Vector(P[i]); tt=None
                    h=bt.ray_cast(o_+dirv*1e-5,dirv,0.06)
                    if h[0] is not None: tt=h[3]
                    need=min(CAP,(tt if tt is not None else d)+MARG); u=-N[i]
                dd=np.linalg.norm(P-P[i],axis=1); m=np.where(dd<0.02)[0]; fall=ss((0.02-dd[m])/0.012)
                upd=need*fall>amt[m]; mm=m[upd]; amt[mm]=need*fall[upd]; Dp[mm]=u*amt[mm,None]
            ids=np.where(amt>1e-6)[0]; M3=skin3(ids); Dr=np.zeros((nv,3)); Dr[ids]=np.linalg.solve(M3,Dp[ids][...,None])[...,0]
            samples[(c,int(f))]=Dr
    if not samples: print('NOHITS',gname); continue
    keys=list(samples); S=np.array([samples[k] for k in keys]); nrm=np.linalg.norm(S,axis=2)
    best=nrm.argmax(0); K=S[best,np.arange(nv)]
    kn2=(K**2).sum(1); msk=kn2>1e-12
    wts={k:float(np.clip(((samples[k][msk]*K[msk]).sum(1)/kn2[msk]).max(),0,1)) for k in keys}
    kb=me.shape_keys.key_blocks.get(NAME) or o.shape_key_add(name=NAME,from_mix=False)
    kb.data.foreach_set('co',(R+K).ravel()); kb.slider_min=0; kb.slider_max=1
    PB[NAME]=0.0; path='pose.bones["weapon_r"]["%s"]'%NAME
    for act in bpy.data.actions:
        if act.name not in ('idle','walk','run','aim','fire'): continue
        fc=act.fcurves.find(path)
        if fc: act.fcurves.remove(fc)
        f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
        raw=np.array([wts.get((act.name,f),0.0) for f in range(f0,f1+1)]); dil=raw.copy()
        for k in range(len(raw)): dil[k]=raw[max(0,k-1):k+2].max()
        fc=act.fcurves.new(path,action_group='weapon_r'); fc.keyframe_points.add(f1-f0+1)
        for k,f in enumerate(range(f0,f1+1)):
            kp=fc.keyframe_points[k]; kp.co=(f,float(dil[k])); kp.interpolation='LINEAR'
        if dil.max()>0: print('KEYS',NAME,act.name,'max',round(float(dil.max()),2),'active',int((dil>0).sum()),'/',len(dil))
    if me.shape_keys.animation_data:
        for d in list(me.shape_keys.animation_data.drivers):
            if d.data_path==kb.path_from_id('value'): me.shape_keys.animation_data.drivers.remove(d)
    fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'; var.targets[0].id_type='OBJECT'; var.targets[0].id=arm; var.targets[0].data_path=path
    print('KEY',NAME,'max mm',round(float(np.linalg.norm(K,axis=1).max())*1000,1),'verts',int((kn2>1e-10).sum()),'frames',len(keys))
arm.animation_data.action=None
for p in arm.pose.bones: p.matrix_basis.identity()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
