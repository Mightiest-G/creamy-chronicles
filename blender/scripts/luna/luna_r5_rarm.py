# r5: nude right arm never got arm weights (verts weighted to RightUpLeg/Hips). Transfer right arm-chain weights from the
# underwear r4 blend (same rest pose, right arm separated & correctly weighted) by nearest point on its right-arm surface.
# env: BLEND OUTBLEND DONOR TAG
import bpy, os, json, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; DONOR=os.environ['DONOR']; TAG=os.environ.get('TAG','nude_rarm')
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/')
P='mixamorig:'; ROOT='/workspace/project2/cast300k'; t0=time.time()
def log(m): print('[%5.1fs] %s'%(time.time()-t0,m),flush=True)
bpy.ops.wm.open_mainfile(filepath=DONOR)
dm=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
dgn={g.index:g.name for g in dm.vertex_groups}
ARM=['RightShoulder','RightArm','RightForeArm','RightHand']
dv=np.array([(dm.matrix_world@v.co)[:] for v in dm.data.vertices])
dw=[]
for v in dm.data.vertices:
    w={dgn[g.group].replace(P,''):g.weight for g in v.groups}; s=sum(w.values()) or 1; dw.append({k:x/s for k,x in w.items()})
dm.data.calc_loop_triangles()
dtri=[tuple(t.vertices) for t in dm.data.loop_triangles]
dbvh=BVHTree.FromPolygons([tuple(v) for v in dv.tolist()],dtri)
darm=np.array([sum(w.get(a,0) for a in ARM)>0.5 for w in dw])
log('donor verts %d, right-arm-chain verts %d'%(len(dv),int(darm.sum())))
bpy.ops.wm.open_mainfile(filepath=BLEND)
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
gn={g.index:g.name.replace(P,'') for g in me.vertex_groups}; gi={g.name.replace(P,''):g.index for g in me.vertex_groups}
V=np.array([(me.matrix_world@v.co)[:] for v in me.data.vertices])
cand=[]
for i,v in enumerate(me.data.vertices):
    p=V[i]
    if p[0]>-0.10 or p[2]<0.70 or p[2]>1.42: continue
    w={gn[g.group]:g.weight for g in v.groups}
    dom=max(w,key=w.get) if w else ''
    loc,nrm,fi,d=dbvh.find_nearest(Vector(p),0.03)
    if fi is None: continue
    tri=dtri[fi]
    a,b,c=[dv[k] for k in tri]; pp=np.array(loc[:])
    v0=b-a; v1=c-a; v2=pp-a
    d00=v0@v0; d01=v0@v1; d11=v1@v1; d20=v2@v0; d21=v2@v1; den=d00*d11-d01*d01
    if abs(den)<1e-14: continue
    bv=(d11*d20-d01*d21)/den; bw=(d00*d21-d01*d20)/den; bu=1-bv-bw
    acc={}
    for k,wt in zip(tri,(bu,bv,bw)):
        for g_,x in dw[k].items(): acc[g_]=acc.get(g_,0)+max(wt,0)*x
    armw=sum(acc.get(a_,0) for a_ in ARM)
    cand.append((i,dom,d,armw,acc))
log('candidates %d; donor-arm-weight>0.5 among them %d; dom of those %s'%(len(cand),sum(1 for c in cand if c[3]>0.5),Counter(c[1] for c in cand if c[3]>0.5).most_common(5)))
changed=0; bydom=Counter()
for i,dom,d,armw,acc in cand:
    if armw<=0.5: continue
    if dom in ARM: continue
    v=me.data.vertices[i]
    for g in list(v.groups): me.vertex_groups[g.group].remove([i])
    s=sum(acc.values())
    for g_,x in acc.items():
        if x/s>0.001:
            if g_ not in gi: me.vertex_groups.new(name=P+g_); gi[g_]=me.vertex_groups[P+g_].index
            me.vertex_groups[gi[g_]].add([i],x/s,'REPLACE')
    changed+=1; bydom[dom]+=1
REP={'changed':changed,'prev_dominant':dict(bydom)}
log('changed %s'%REP)
for c in ['idle','walk','run','aim','fire']: bpy.data.actions[c].use_fake_user=True
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
json.dump(REP,open(ROOT+'/logs/r5rarm_%s.json'%TAG,'w'))
