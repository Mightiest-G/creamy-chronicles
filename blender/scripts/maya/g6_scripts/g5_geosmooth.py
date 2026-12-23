# Taubin smoothing of REST geometry in a body-frame box (falloff MARG mm), optional bone-weight smoothing; recompute normals in zone.
import bpy, bmesh, numpy as np, os
from mathutils import Vector
body=bpy.data.objects['char_maya']; me=body.data
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
print('shape keys', None if me.shape_keys is None else [k.name for k in me.shape_keys.key_blocks])
MW=body.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
P=np.array([tuple(MW@v.co) for v in bm.verts]); d=P-cr
fw=d@f*1000; sd=d@u*1000; z=(P[:,2]-cr[2]+0.529)*1000
M=float(os.environ.get('MARG','15')); IT=int(os.environ.get('IT','10'))
B=[float(x) for x in os.environ['BOX'].split(',')]
EXCL=os.environ.get('EXCL')
import re
dl=bm.verts.layers.deform.active
ex=set()
if EXCL:
    gi={g.index for g in body.vertex_groups if re.search(EXCL,g.name)}
    ex={v.index for v in bm.verts if sum(x for g,x in v[dl].items() if g in gi)>0.3}
def w(i):
    dx=max(0,B[0]-fw[i],fw[i]-B[1]); dy=max(0,B[2]-sd[i],sd[i]-B[3]); dz=max(0,B[4]-z[i],z[i]-B[5])
    return max(0,1-np.sqrt(dx*dx+dy*dy+dz*dz)/M)
zone=[(v,w(v.index)) for v in bm.verts if v.index not in ex]; zone=[(v,x) for v,x in zone if x>0 and not v.is_boundary]
print('zone verts',len(zone),'excluded',len(ex))
if os.environ.get('DIAG'):
    for v,x in zone: pass
    res=[]
    for v,x in zone:
        if x<1: continue
        nb=[e.other_vert(v) for e in v.link_edges]; L=sum((n.co for n in nb),Vector())/len(nb)-v.co
        res.append((L.dot(v.normal)*1000,v.index,round(fw[v.index]),round(sd[v.index]),round(z[v.index])))
    res.sort(reverse=True); print('CONCAVE top', res[:25]); print('CONVEX top', res[-10:])
    raise SystemExit
lam=float(os.environ.get('LAM','0.5')); mu=-lam-0.03
before={v.index:v.co.copy() for v,x in zone}
for it in range(IT):
    for fac in (lam,mu):
        nc={}
        for v,x in zone:
            nb=[e.other_vert(v) for e in v.link_edges]; L=sum((n.co for n in nb),Vector())/len(nb)-v.co
            nc[v]=v.co+L*(fac*x)
        for v,c in nc.items(): v.co=c
mv=[(v.co-before[v.index]).length*1000 for v,x in zone]; print('moved mm max %.2f mean %.2f'%(max(mv),np.mean(mv)))
if os.environ.get('WIT'):
    bones={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
    def bw(v): return {g:x for g,x in v[dl].items() if g in bones}
    for it in range(int(os.environ['WIT'])):
        new={}
        for v,x in zone:
            acc={}; nb=[e.other_vert(v) for e in v.link_edges]
            for n in nb:
                for g,val in bw(n).items(): acc[g]=acc.get(g,0)+val/len(nb)
            cur=bw(v); mix={g:(1-0.6*x)*cur.get(g,0)+0.6*x*acc.get(g,0) for g in set(acc)|set(cur)}; new[v]=mix
        for v,mix in new.items():
            top=sorted(mix.items(),key=lambda t:-t[1])[:4]; s=sum(t[1] for t in top)
            for g in list(v[dl].keys()):
                if g in bones: del v[dl][g]
            for g,val in top:
                if val>1e-4: v[dl][g]=val/s
zset={v.index for v,x in zone}
n=len(me.loops); cn=np.zeros(n*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
lv=np.zeros(n,np.int64); me.loops.foreach_get('vertex_index',lv)
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        for v,x in zone: kb.data[v.index].co=kb.data[v.index].co+(v.co-before[v.index])
bm.to_mesh(me); me.update()
vn=[tuple(v.normal) for v in me.vertices]
cl=[tuple(vn[lv[i]]) if lv[i] in zset else tuple(cn[i]) for i in range(n)]
me.normals_split_custom_set(cl)
bpy.ops.wm.save_as_mainfile(filepath=os.environ['OUT']); print('SAVED')
