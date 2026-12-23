# B19 step 3 (copy of b18d_specks): same fix, but env GAPX excludes the rebuilt thigh-gap box (|x-X0|<0.09, y -0.13..0.15, z<0.72) so the new gap walls are not relaxed again.
# B18 step 4: geometric specks. Faces whose normal opposes their vertex normals (tiny fold-overs that render as dark specks) and small dents
# (>DENT mm below the neighbour average) in the hip/glute/back-thigh zones get their verts + RINGS rings Taubin-relaxed (deltas added to all shape keys).
# Args: src out
import bpy,bmesh,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
DENT=float(os.environ.get('DENT','1.4'))/1000; RINGS=int(os.environ.get('RINGS','2')); IT=int(os.environ.get('ITERS','12'))
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices]); nv=len(R)
E=np.array([e.vertices[:] for e in me.edges]); NB=[[] for _ in range(nv)]
for a,b in E: NB[a].append(b); NB[b].append(a)
NB=[np.array(n) for n in NB]
hand=set(g.index for g in o.vertex_groups if any(k in g.name for k in ('Hand','Arm','Finger','Thumb','Index','Middle','Ring','Pinky','Head','Eye')))
hw=np.zeros(nv)
for v in me.vertices:
    for g in v.groups:
        if g.group in hand: hw[v.index]+=g.weight
zone=((R[:,2]>0.58)&(R[:,2]<1.12)&(np.abs(R[:,0]+0.0195)<0.27))&(hw<0.05)
# exclude the vulva/canal and the new thigh caps
vul=(np.abs(R[:,0])<0.05)&(R[:,1]<0.06)&(R[:,1]>-0.14)&(R[:,2]>0.66)&(R[:,2]<0.88)
zone&=~vul
if os.environ.get('GAPX','1')=='1':
    zone&=~((np.abs(R[:,0]+0.0195)<0.09)&(R[:,1]>-0.13)&(R[:,1]<0.15)&(R[:,2]<0.72))
bm=bmesh.new(); bm.from_mesh(me); bm.normal_update()
seed=set()
for f in bm.faces:
    vn=sum((v.normal for v in f.verts),f.normal*0)
    if f.normal.dot(vn)<-0.3*len(f.verts) and all(zone[v.index] for v in f.verts): seed|=set(v.index for v in f.verts)
avg=np.array([R[n].mean(0) if len(n) else R[i] for i,n in enumerate(NB)]); L=((avg-R)*N).sum(1)
dent=np.where(zone&(L>DENT))[0]; seed|=set(dent.tolist())
sel=np.zeros(nv,bool); sel[list(seed)]=True
for _ in range(RINGS): sel|=np.array([sel[n].any() for n in NB])
sel&=zone
ii=np.where(sel)[0]; P=R.copy()
for it in range(IT):
    for lam in (0.5,-0.53):
        a_=np.array([P[NB[i]].mean(0) for i in ii]); P[ii]+=lam*(a_-P[ii])
D=P-R
print('SPECKFIX seeds',len(seed),'(dents',len(dent),') relaxed',len(ii),'max move mm',round(float(np.linalg.norm(D,axis=1).max()*1000),2))
print('SEEDPOS',[R[i].round(3).tolist() for i in list(seed)[:12]])
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        C=np.empty(nv*3); kb.data.foreach_get('co',C); C=C.reshape(-1,3)+D; kb.data.foreach_set('co',C.ravel())
me.vertices.foreach_set('co',P.ravel()); me.update()
bm2=bmesh.new(); bm2.from_mesh(me); bm2.normal_update()
fl=[f for f in bm2.faces if f.normal.dot(sum((v.normal for v in f.verts),f.normal*0))<-0.3*len(f.verts) and all(zone[v.index] for v in f.verts)]
print('SPECKFIX flipped after',len(fl),[tuple(round(x,3) for x in f.calc_center_median()) for f in fl])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
