# B17 perineum correctives, two keys (left-leg phase / right-leg phase), each driven by ROTATION_DIFF(UpLeg, Hips).
# Per frame target = posed-space Laplacian relaxation of the crotch web, pulled back to rest through skinning 3x3.
# Joint per-vertex least squares: Dr(f) ~ sL(f) KL + sR(f) KR.  Args: src out cx,cy,cz radius iters clips
import bpy,sys,json,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]; C=np.array([float(x) for x in A[2].split(',')]); RAD=float(A[3]); IT=int(A[4]); CLIPS=A[5].split(',')
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
for t in arm.animation_data.nla_tracks: t.mute=True
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        if kb.name.startswith('corr_peri'): o.shape_key_remove(kb)
sc=bpy.context.scene; nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices])
eye=np.zeros(nv,bool)
for p in me.polygons:
    if p.material_index==1: eye[list(p.vertices)]=True
d=np.linalg.norm(R-C,axis=1); reg=(d<RAD)&~eye
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
wfall=ss((RAD-d)/(RAD*0.35))
E=np.array([e.vertices[:] for e in me.edges]); nbr=[[] for _ in range(nv)]
for a,b in E: nbr[a].append(b); nbr[b].append(a)
PER=np.linalg.norm((R[E[:,0]]+R[E[:,1]])/2-np.array([0,0.03,0.56]),axis=1)<0.10
L0=np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1)
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
W=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: W[v.index,bidx[n]]=g.weight
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
IR=np.where(reg)[0]; NB=[np.array(nbr[i]) for i in IR]
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',W[ids],Ms)
def ang(BA,BB):
    qa=(arm.matrix_world@arm.pose.bones[BA].matrix).to_quaternion(); qb=(arm.matrix_world@arm.pose.bones[BB].matrix).to_quaternion()
    return qa.rotation_difference(qb).angle
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh(); P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def grow(P): L=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); return float(((L-L0)[PER]).max())
BL,BR,BH='mixamorig:LeftUpLeg','mixamorig:RightUpLeg','mixamorig:Hips'
S=[]
for c in CLIPS:
    a=bpy.data.actions[c]; arm.animation_data.action=a
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1):
        sc.frame_set(f); P=posed(); Q=P.copy()
        for it in range(IT):
            avg=np.array([Q[nb].mean(0) for nb in NB]); Q[IR]+=(avg-Q[IR])*0.6*wfall[IR,None]
        M3=skin3(IR); Dr=np.zeros((len(IR),3)); Dr[:]=np.linalg.solve(M3,(Q[IR]-P[IR])[...,None])[...,0]
        S.append((c,f,ang(BL,BH),ang(BR,BH),Dr,grow(P),grow(Q)))
        print('S',c,f,round(S[-1][2],3),round(S[-1][3],3),'grow',round(S[-1][5]*1000,1),'ideal',round(S[-1][6]*1000,1),flush=True)
AL=np.array([s[2] for s in S]); AR=np.array([s[3] for s in S]); D=np.array([s[4] for s in S])  # F x n x 3
best=None
for l0 in np.linspace(AL.min(),np.percentile(AL,60),6):
  for l1 in np.linspace(np.percentile(AL,70),AL.max(),5):
    for r0 in np.linspace(AR.min(),np.percentile(AR,60),6):
      for r1 in np.linspace(np.percentile(AR,70),AR.max(),5):
        if l1<=l0+0.02 or r1<=r0+0.02: continue
        sl=np.clip((AL-l0)/(l1-l0),0,1); sr=np.clip((AR-r0)/(r1-r0),0,1); X=np.stack([sl,sr],1)
        G=X.T@X+1e-3*np.eye(2); K=np.einsum('ij,jvk->ivk',np.linalg.solve(G,X.T),D)
        err=((D-np.einsum('fi,ivk->fvk',X,K))**2).sum()
        if best is None or err<best[0]: best=(err,l0,l1,r0,r1,K)
err,l0,l1,r0,r1,K=best
print('FIT',[round(x,3) for x in (l0,l1,r0,r1)],'Kmax mm',[round(float(np.linalg.norm(K[i],axis=1).max())*1000,1) for i in range(2)])
if not me.shape_keys: o.shape_key_add(name='Basis',from_mix=False)
meta={}
for i,(nm,bone,a0,a1) in enumerate([('corr_peri_L',BL,l0,l1),('corr_peri_R',BR,r0,r1)]):
    kb=o.shape_key_add(name=nm,from_mix=False); co=R.copy(); co[IR]+=K[i]; kb.data.foreach_set('co',co.ravel()); kb.slider_min=0; kb.slider_max=1
    fc=kb.driver_add('value'); dr=fc.driver; dr.type='AVERAGE'
    var=dr.variables.new(); var.name='a'; var.type='ROTATION_DIFF'
    var.targets[0].id=arm; var.targets[0].bone_target=bone; var.targets[1].id=arm; var.targets[1].bone_target=BH
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    fc.keyframe_points.add(2); fc.keyframe_points[0].co=(a0,0.0); fc.keyframe_points[1].co=(a1,1.0)
    for k in fc.keyframe_points: k.interpolation='LINEAR'
    fc.extrapolation='CONSTANT'; meta[nm]=dict(bone=bone,a0=float(a0),a1=float(a1),kmax_mm=float(np.linalg.norm(K[i],axis=1).max()*1000))
# verify
for c in CLIPS:
    a=bpy.data.actions[c]; arm.animation_data.action=a; g=[]
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1):
        sc.frame_set(f); g.append(grow(posed()))
    print('VER',c,'max',round(max(g)*1000,1)); meta['ver_'+c]=max(g)*1000
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
json.dump(meta,open(OUT.replace('.blend','_peri.json'),'w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
