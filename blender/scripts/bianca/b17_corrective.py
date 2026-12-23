# B17 corrective shape keys (rest-space, driven by a bone ROTATION_DIFF so the glTF exporter bakes them into each clip).
# mode 'peri': posed-space Laplacian relaxation of the crotch web in run/walk frames, pulled back through the skinning matrices to rest space.
# mode 'push': torso verts that sit inside the arm (from t_selfcol detail) pushed inward along their rest normal by the needed depth (+margin), smooth falloff.
# Args: src out mode name boneA boneB centre(x,y,z) radius [clips] [iters/margin]
import bpy,sys,json,math,os,numpy as np,bmesh
from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT,MODE,NAME,BA,BB=A[:6]; C=np.array([float(x) for x in A[6].split(',')]); RAD=float(A[7])
CLIPS=A[8].split(',') if len(A)>8 else ['run','walk']; PAR=float(A[9]) if len(A)>9 else 40
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices]); NR=np.array([v.normal[:] for v in me.vertices])
eye=np.zeros(nv,bool)
for p in me.polygons:
    if p.material_index==1: eye[list(p.vertices)]=True
d=np.linalg.norm(R-C,axis=1); reg=(d<RAD)&~eye
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
wfall=ss((RAD-d)/(RAD*0.4))
E=np.array([e.vertices[:] for e in me.edges]); nbr=[[] for _ in range(nv)]
for a,b in E: nbr[a].append(b); nbr[b].append(a)
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
W=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: W[v.index,bidx[n]]=g.weight
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
IR=np.where(reg)[0]
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',W[ids],Ms)
def ang():
    qa=(arm.matrix_world@arm.pose.bones[BA].matrix).to_quaternion(); qb=(arm.matrix_world@arm.pose.bones[BB].matrix).to_quaternion()
    return qa.rotation_difference(qb).angle
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh(); P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
DET=json.load(open(os.environ['DETAIL'])) if MODE=='push' else None
samples=[]
for c in CLIPS:
    a=bpy.data.actions[c]; arm.animation_data.action=a
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1):
        sc.frame_set(f); P=posed(); al=ang(); Dp=np.zeros((nv,3))
        if MODE=='peri':
            Q=P.copy()
            for it in range(int(PAR)):
                avg=np.array([Q[nbr[i]].mean(0) for i in IR]); Q[IR]+= (avg-Q[IR])*0.5*wfall[IR,None]
            Dp[IR]=Q[IR]-P[IR]
        else:
            hits=DET.get(c,{}).get(str(f),{}).get('T',[])
            for i,dep in hits:
                if reg[i]: Dp[i]=-(dep+0.0015)*np.ones(3)   # magnitude only, direction set below
        if MODE=='peri':
            M3=skin3(IR); Dr=np.zeros((nv,3)); Dr[IR]=np.linalg.solve(M3,Dp[IR][...,None])[...,0]
        else:
            Dr=np.zeros((nv,3)); mag=-Dp[:,0]; Dr[:]=0
            if (mag>0).any():
                # spread each hit depth over a 25 mm neighbourhood (max), direction = -rest normal
                hv=np.where(mag>0)[0]; need=np.zeros(nv)
                for i in hv:
                    dd=np.linalg.norm(R[IR]-R[i],axis=1); need[IR]=np.maximum(need[IR],mag[i]*ss((0.025-dd)/0.012))
                Dr=-NR*need[:,None]
        samples.append((c,f,al,Dr))
print('SAMPLES',len(samples),'angles',round(min(s[2] for s in samples),3),round(max(s[2] for s in samples),3))
ALL=np.array([s[2] for s in samples]); best=None
mags=np.array([np.linalg.norm(s[3],axis=1).max() for s in samples])
for a0 in np.linspace(ALL.min(),ALL.max(),25):
    for a1 in np.linspace(ALL.min(),ALL.max(),25):
        if a1<=a0+0.02: continue
        s=np.clip((ALL-a0)/(a1-a0),0,1)
        if (s**2).sum()<1e-6: continue
        K=sum(si*sm[3] for si,sm in zip(s,samples))/(s**2).sum()
        if MODE=='push':   # must cover every frame's need: scale K so s*K >= need where s>0
            err=sum(np.maximum(0,np.linalg.norm(sm[3],axis=1)-si*np.linalg.norm(K,axis=1)).max() for si,sm in zip(s,samples))+0.002*sum(si*np.linalg.norm(K,axis=1).max() for si in s)
        else:
            err=sum(((sm[3]-si*K)**2).sum() for si,sm in zip(s,samples))
        if best is None or err<best[0]: best=(err,a0,a1,K)
err,a0,a1,K=best
if MODE=='push':
    # make K cover the worst frame need exactly
    s=np.clip((ALL-a0)/(a1-a0),0,1); scale=1.0
    for si,sm in zip(s,samples):
        nd=np.linalg.norm(sm[3],axis=1); kk=np.linalg.norm(K,axis=1)
        m=nd>1e-5
        if m.any() and si>0: scale=max(scale,float((nd[m]/np.maximum(si*kk[m],1e-9)).max()))
    K=K*min(scale,3.0)
print('FIT',NAME,'a0',round(a0,3),'a1',round(a1,3),'Kmax mm',round(float(np.linalg.norm(K,axis=1).max())*1000,1),'verts',int((np.linalg.norm(K,axis=1)>1e-5).sum()))
if not me.shape_keys: o.shape_key_add(name='Basis',from_mix=False)
kb=me.shape_keys.key_blocks.get(NAME) or o.shape_key_add(name=NAME,from_mix=False)
co=R+K; kb.data.foreach_set('co',co.ravel()); kb.slider_min=0; kb.slider_max=1
fc=kb.driver_add('value'); dr=fc.driver; dr.type='AVERAGE'
for v in list(dr.variables): dr.variables.remove(v)
var=dr.variables.new(); var.name='a'; var.type='ROTATION_DIFF'
var.targets[0].id=arm; var.targets[0].bone_target=BA; var.targets[1].id=arm; var.targets[1].bone_target=BB
for m in list(fc.modifiers): fc.modifiers.remove(m)
fc.keyframe_points.add(2); fc.keyframe_points[0].co=(a0,0.0); fc.keyframe_points[1].co=(a1,1.0)
for k in fc.keyframe_points: k.interpolation='LINEAR'
fc.extrapolation='CONSTANT'
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
json.dump(dict(name=NAME,mode=MODE,boneA=BA,boneB=BB,a0=a0,a1=a1,kmax_mm=float(np.linalg.norm(K,axis=1).max())*1000),open(OUT.replace('.blend','_'+NAME+'.json'),'w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
