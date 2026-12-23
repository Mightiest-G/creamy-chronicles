# B18: weight Laplacian smoothing in a region (rest-space box with smooth falloff). Args: src out ; env BOX="x0,x1,y0,y1,z0,z1" ITERS FALL SIDE(=1 left only)
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
x0,x1,y0,y1,z0,z1=map(float,os.environ['BOX'].split(',')); IT=int(os.environ.get('ITERS','30')); FA=float(os.environ.get('FALL','0.03'))
R=np.array([v.co[:] for v in me.vertices]); nv=len(R)
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
f=ss((R[:,0]-x0)/FA)*ss((x1-R[:,0])/FA)*ss((R[:,1]-y0)/FA)*ss((y1-R[:,1])/FA)*ss((R[:,2]-z0)/FA)*ss((z1-R[:,2])/FA)
ex=set()
for g in o.vertex_groups:
    if any(k in g.name for k in ('Hand','Arm','Head','Eye','weapon','Finger','Thumb','Index','Middle','Ring','Pinky')): ex.add(g.index)
W=np.zeros((nv,len(o.vertex_groups)))
for v in me.vertices:
    for gg in v.groups: W[v.index,gg.group]=gg.weight
E=np.array([e.vertices[:] for e in me.edges]); NB=[[] for _ in range(nv)]
for a,b in E: NB[a].append(b); NB[b].append(a)
idx=np.where(f>0.01)[0]; hasex=(W[:,sorted(ex)].sum(1)>0.01) if ex else np.zeros(nv,bool)
idx=idx[~hasex[idx]]
W0=W.copy()
for it in range(IT):
    avg=np.array([W[NB[i]].mean(0) for i in idx]); W[idx]=W[idx]+f[idx,None]*0.6*(avg-W[idx])
W[W<0.004]=0; W/=np.maximum(W.sum(1,keepdims=True),1e-9)
ch=idx[np.abs(W[idx]-W0[idx]).max(1)>1e-3]
for i in ch:
    v=me.vertices[int(i)]
    for gg in list(v.groups): o.vertex_groups[gg.group].remove([int(i)])
    for gi in np.nonzero(W[i])[0]: o.vertex_groups[int(gi)].add([int(i)],float(W[i,gi]),'REPLACE')
print('WSMOOTH region',len(idx),'changed',len(ch),'max dw',round(float(np.abs(W-W0).max()),3))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
