# B19 step 1c: the two ends of the cut's lower edge (rest ~(-0.009,0.029,0.587) and (-0.008,-0.025,0.590)) are clusters of
# near-coincident verts (0.3-2 mm apart) that render as two hanging spikes behind/below the gap in idle.
# Fix: bmesh remove_doubles (MD) on verts within CR of each centre (shape keys and weights carried by bmesh),
# then harmonic relaxation (IT rounds, rings RING around the merged verts, boundary fixed) of positions and deform weights;
# position deltas are added to every shape key. Env CS='x,y,z;...' (centres) and SR (seed radius) reuse it for the left-wall bulb at (-0.007,0.039,0.58).
import bpy,bmesh,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
CS=[np.array([float(x) for x in c.split(',')]) for c in os.environ.get('CS','-0.009,0.029,0.587;-0.008,-0.025,0.590').split(';')]
SR=float(os.environ.get('SR','0.004'))
CR=float(os.environ.get('CR','0.012')); MD=float(os.environ.get('MD','0.0025')); RING=int(os.environ.get('RING','3')); IT=int(os.environ.get('IT','100'))
o=bpy.data.objects['char_bianca_nude']; me=o.data; n0=len(me.vertices)
bm=bmesh.new(); bm.from_mesh(me)
vs=[v for v in bm.verts if min(np.linalg.norm(np.array(v.co[:])-c) for c in CS)<CR]
if MD>0: bmesh.ops.remove_doubles(bm,verts=vs,dist=MD)
if MD>0: bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=1e-5)
bm.to_mesh(me); bm.free(); me.update()
R=np.array([v.co[:] for v in me.vertices]); nv=len(R); NB=[[] for _ in range(nv)]
for e in me.edges: a,b=e.vertices; NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
sel=np.array([min(np.linalg.norm(R[i]-c) for c in CS)<SR for i in range(nv)])
for _ in range(RING): sel|=np.array([sel[n].any() if len(n) else False for n in NB])
ii=np.where(sel)[0]; P=R.copy()
for _ in range(IT): P[ii]=np.array([P[NB[i]].mean(0) for i in ii])
gn=[g.name for g in o.vertex_groups]; dgi=[k for k,n in enumerate(gn) if n.startswith('mixamorig:')]
Wm=np.zeros((nv,len(gn)))
for v in me.vertices:
    for g in v.groups: Wm[v.index,g.group]=g.weight
W2=Wm.copy()
for _ in range(IT): W2[ii]=np.array([W2[NB[i]].mean(0) for i in ii])
s=W2[:,dgi].sum(1); s[s==0]=1; W2[:,dgi]/=s[:,None]
for i in ii:
    for k in dgi:
        w=float(W2[i,k])
        if w>1e-4: o.vertex_groups[k].add([int(i)],w,'REPLACE')
        elif Wm[i,k]>0: o.vertex_groups[k].remove([int(i)])
D=P-R
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        X=np.empty(nv*3); kb.data.foreach_get('co',X); kb.data.foreach_set('co',(X.reshape(-1,3)+D).ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
bm=bmesh.new(); bm.from_mesh(me); nm=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
print('TIPS verts',n0,'->',nv,'relaxed',len(ii),'max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),2),'nonmanifold edges',nm)
bpy.ops.wm.save_as_mainfile(filepath=A[1])
