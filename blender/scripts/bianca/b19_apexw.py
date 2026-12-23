# B19 step 1b: the lower end of the cut (rest z~0.587, x~-0.009, y -0.03..0.03) is a fold in idle: verts on both cut walls carry
# a mix of Hips/RightUpLeg/LeftUpLeg, so as the legs part they lag between them and form a hanging fin.
# Fix: in the box |x-X0|<XW, y Y0..Y1, z<ZHI, each vert's other-leg weight (and the share of Hips the PEL blend added) is moved onto its
# own leg (side = sign of the rest normal x: a left-thigh wall faces -x), with factor f = 1 at z<=ZLO falling to 0 at ZHI, then
# WIT rounds of same-side weight smoothing; GIT Taubin rounds on the fin verts (deltas to every shape key).
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
X0=-0.0195; XW=float(os.environ.get('XW','0.035')); Y0,Y1=[float(x) for x in os.environ.get('YR','-0.06,0.06').split(',')]
ZLO=float(os.environ.get('ZLO','0.60')); ZHI=float(os.environ.get('ZHI','0.64')); HIPS=float(os.environ.get('HIPS','0.6'))
WIT=int(os.environ.get('WIT','8')); GIT=int(os.environ.get('GIT','6'))
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices]); nv=len(R)
E=np.array([e.vertices[:] for e in me.edges]); NB=[[] for _ in range(nv)]
for a,b in E: NB[a].append(b); NB[b].append(a)
gi={g.name:g.index for g in o.vertex_groups}; H,RL,LL=gi['mixamorig:Hips'],gi['mixamorig:RightUpLeg'],gi['mixamorig:LeftUpLeg']
gn=[g.name for g in o.vertex_groups]; dgi=[k for k,n in enumerate(gn) if n.startswith('mixamorig:')]
Wm=np.zeros((nv,len(gn)))
for v in me.vertices:
    for g in v.groups: Wm[v.index,g.group]=g.weight
box=(np.abs(R[:,0]-X0)<XW)&(R[:,1]>Y0)&(R[:,1]<Y1)&(R[:,2]<ZHI)&(R[:,2]>0.50)
ii=np.where(box)[0]; side=np.where(N[:,0]<0,1,-1)  # +1 = left thigh wall
f=np.clip((ZHI-R[:,2])/(ZHI-ZLO),0,1)
W2=Wm.copy()
for i in ii:
    own,oth=(LL,RL) if side[i]>0 else (RL,LL)
    mv=f[i]*(W2[i,oth]+HIPS*W2[i,H]); W2[i,own]+=mv; W2[i,H]-=f[i]*HIPS*W2[i,H]; W2[i,oth]-=f[i]*W2[i,oth]
SN=[[j for j in NB[i] if side[j]==side[i]] for i in range(nv)]
for _ in range(WIT):
    av=np.array([W2[SN[i]].mean(0) if SN[i] else W2[i] for i in ii]); W2[ii]+=0.5*(av-W2[ii])
s=W2[:,dgi].sum(1); s[s==0]=1; W2[:,dgi]/=s[:,None]
for i in ii:
    for k in dgi:
        w=float(W2[i,k])
        if w>1e-4: o.vertex_groups[k].add([int(i)],w,'REPLACE')
        elif Wm[i,k]>0: o.vertex_groups[k].remove([int(i)])
P=R.copy(); NBa=[np.array(n) for n in NB]
for _ in range(GIT):
    for lam in (0.5,-0.53):
        av=np.array([P[NBa[i]].mean(0) for i in ii]); P[ii]+=(lam*f[ii])[:,None]*(av-P[ii])
D=P-R
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        X=np.empty(nv*3); kb.data.foreach_get('co',X); kb.data.foreach_set('co',(X.reshape(-1,3)+D).ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
print('APEXW verts',len(ii),'left',int((side[ii]>0).sum()),'max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),2),'max w change',round(float(np.abs(W2-Wm)[ii].max()),3))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
