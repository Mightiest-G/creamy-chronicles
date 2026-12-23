# B20 step 1b: smooth the inner-thigh walls of the reopened gap (the rough vertical strip / leftover fin seam on her left wall,
# the ridge+notch in idle back, the rippled flap in idle front 3/4). Verts inside BOX with |x-X0|<XW get a smooth falloff weight;
# positions: Taubin (GIT rounds, deltas to every shape key); deform weights: Laplacian (WIT rounds) over the same verts, renormalized.
# Args: src out ; env XW Z0 Z1 Y0 Y1 GIT WIT
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
X0=-0.0195; XW=float(os.environ.get('XW','0.07')); Z0=float(os.environ.get('Z0','0.46')); Z1=float(os.environ.get('Z1','0.655'))
Y0=float(os.environ.get('Y0','-0.10')); Y1=float(os.environ.get('Y1','0.12')); GIT=int(os.environ.get('GIT','30')); WIT=int(os.environ.get('WIT','20'))
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices]); nv=len(R)
NB=[[] for _ in range(nv)]
for e in me.edges: a,b=e.vertices; NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
side=np.sign(R[:,0]-X0)
facing=(-side*N[:,0])>0.2
w=ss((XW-np.abs(R[:,0]-X0))/0.02)*ss((R[:,2]-Z0)/0.02)*ss((Z1-R[:,2])/0.015)*ss((R[:,1]-Y0)/0.02)*ss((Y1-R[:,1])/0.02)
w*=np.where(facing,1.0,0.5)
ii=np.where(w>1e-3)[0]; P=R.copy()
for _ in range(GIT):
    for lam in (0.5,-0.53):
        av=np.array([P[NB[i]].mean(0) for i in ii]); P[ii]+=(lam*w[ii])[:,None]*(av-P[ii])
gn=[g.name for g in o.vertex_groups]; dgi=[k for k,n in enumerate(gn) if n.startswith('mixamorig:')]
Wm=np.zeros((nv,len(gn)))
for v in me.vertices:
    for g in v.groups: Wm[v.index,g.group]=g.weight
W2=Wm.copy()
for _ in range(WIT):
    av=np.array([W2[NB[i]].mean(0) for i in ii]); W2[ii]+=(0.5*w[ii])[:,None]*(av-W2[ii])
s=W2[:,dgi].sum(1); s[s==0]=1; W2[:,dgi]/=s[:,None]
for i in ii:
    for k in dgi:
        x=float(W2[i,k])
        if x>1e-4: o.vertex_groups[k].add([int(i)],x,'REPLACE')
        elif Wm[i,k]>0: o.vertex_groups[k].remove([int(i)])
D=P-R
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        X=np.empty(nv*3); kb.data.foreach_get('co',X); kb.data.foreach_set('co',(X.reshape(-1,3)+D).ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
print('WALL verts',len(ii),'max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),2),'max w change',round(float(np.abs(W2-Wm)[ii].max()),3))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
