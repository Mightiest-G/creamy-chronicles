# B19 step 1b: the split leaves the back end of the cut (rest ~(-0.009,0.03,0.587)) as near-coincident verts whose weights pull
# to opposite thighs, which renders as a hanging tab/spike in idle. Verts within RAD of C get their deform weights Laplacian-smoothed
# (WIT iterations, normalized) and their positions Taubin-relaxed (GIT iterations; deltas added to every shape key).
# Args: src out. Env C="x,y,z" RAD WIT GIT
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
C=np.array([float(x) for x in os.environ.get('C','-0.009,0.03,0.587').split(',')]); RAD=float(os.environ.get('RAD','0.025'))
WIT=int(os.environ.get('WIT','15')); GIT=int(os.environ.get('GIT','10'))
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices]); nv=len(R)
E=np.array([e.vertices[:] for e in me.edges]); NB=[[] for _ in range(nv)]
for a,b in E: NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
d=np.linalg.norm(R-C,axis=1); ii=np.where(d<RAD)[0]; fall=np.clip(1-d/RAD,0,1)*1.0
gn=[g.name for g in o.vertex_groups]; dg=[k for k,n in enumerate(gn) if n.startswith('mixamorig:')]
Wm=np.zeros((nv,len(gn)))
for v in me.vertices:
    for g in v.groups: Wm[v.index,g.group]=g.weight
W2=Wm.copy()
for _ in range(WIT):
    av=np.array([W2[NB[i]].mean(0) for i in ii]); W2[ii]+= (0.6*fall[ii])[:,None]*(av-W2[ii])
s=W2[:,dg].sum(1); s[s==0]=1
W2[:,dg]/=s[:,None]
for i in ii:
    for k in dg:
        w=float(W2[i,k])
        if w>1e-4: o.vertex_groups[k].add([int(i)],w,'REPLACE')
        elif Wm[i,k]>0: o.vertex_groups[k].remove([int(i)])
P=R.copy()
for _ in range(GIT):
    for lam in (0.5,-0.53):
        av=np.array([P[NB[i]].mean(0) for i in ii]); P[ii]+=(lam*fall[ii])[:,None]*(av-P[ii])
D=P-R
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        X=np.empty(nv*3); kb.data.foreach_get('co',X); kb.data.foreach_set('co',(X.reshape(-1,3)+D).ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
print('APEX verts',len(ii),'max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),2),'max weight change',round(float(np.abs(W2-Wm)[ii].max()),3))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
