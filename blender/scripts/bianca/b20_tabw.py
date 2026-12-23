# B20: surgical fix for the hanging tab/flap at the lower ends of the gap (rest ~(-0.001,0.031,0.585) and (-0.001,-0.027,0.590)).
# Those verts carry a mix of Hips/RightUpLeg/LeftUpLeg, so they lag between the legs in idle and render as a hanging fin.
# Only verts within CR of a centre are touched (the roof/perineum are left alone). Other-leg weights and a share of Hips (HIPS)
# move onto the own-side UpLeg (side = sign(rest x - X0)); then GIT rounds of Taubin on the same verts with a smooth falloff
# (deltas to every shape key). Args: src out. Env CS CR HIPS GIT
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
CS=[np.array([float(x) for x in c.split(',')]) for c in os.environ.get('CS','-0.001,0.031,0.585;-0.001,-0.027,0.590').split(';')]
CR=float(os.environ.get('CR','0.018')); HIPS=float(os.environ.get('HIPS','0.7')); GIT=int(os.environ.get('GIT','8'))
X0=-0.0195
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices]); nv=len(R)
NB=[[] for _ in range(nv)]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
d=np.min([np.linalg.norm(R-c,axis=1) for c in CS],0)
w=np.clip(1-d/CR,0,1); w=w*w*(3-2*w)
ii=np.where(w>1e-3)[0]
gi={g.name:g.index for g in o.vertex_groups}
H,RL,LL=gi['mixamorig:Hips'],gi['mixamorig:RightUpLeg'],gi['mixamorig:LeftUpLeg']
# also swap the lower-leg chain if present
pairs=[('mixamorig:LeftUpLeg','mixamorig:RightUpLeg'),('mixamorig:LeftLeg','mixamorig:RightLeg')]
n=0; mx=0
for i in ii:
    s=1 if R[i,0]>X0 else -1
    W={o.vertex_groups[g.group].name:g.weight for g in me.vertices[int(i)].groups}
    ch=False; f=float(w[i])
    for L,Rr in pairs:
        own,oth=(L,Rr) if s>0 else (Rr,L)
        if W.get(oth,0)>1e-4 and own in gi:
            mv=W[oth]*f; W[oth]-=mv; W[own]=W.get(own,0)+mv; mx=max(mx,mv); ch=True
    ownU='mixamorig:LeftUpLeg' if s>0 else 'mixamorig:RightUpLeg'
    if HIPS>0 and W.get('mixamorig:Hips',0)>1e-4:
        mv=W['mixamorig:Hips']*HIPS*f; W['mixamorig:Hips']-=mv; W[ownU]=W.get(ownU,0)+mv; mx=max(mx,mv); ch=True
    if ch:
        n+=1
        for nm,wt in W.items():
            if wt>1e-4: o.vertex_groups[gi[nm]].add([int(i)],wt,'REPLACE')
            else: o.vertex_groups[gi[nm]].remove([int(i)])
P=R.copy()
for _ in range(GIT):
    for lam in (0.5,-0.53):
        av=np.array([P[NB[i]].mean(0) for i in ii]); P[ii]+=(lam*w[ii])[:,None]*(av-P[ii])
D=P-R
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        X=np.empty(nv*3); kb.data.foreach_get('co',X); kb.data.foreach_set('co',(X.reshape(-1,3)+D).ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
print('TABW verts',len(ii),'changed',n,'max w moved',round(mx,3),'max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),2))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
