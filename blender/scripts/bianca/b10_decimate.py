# B10: decimate hi -> ~53k tris, keep detail at face/eyes, crotch, anus, nipples
import bpy,bmesh,json,sys,numpy as np
from mathutils import Vector
src=sys.argv[sys.argv.index('--')+1]; out=sys.argv[sys.argv.index('--')+2]; target=int(sys.argv[sys.argv.index('--')+3])
bpy.ops.wm.open_mainfile(filepath=src)
o=bpy.data.objects['hi']; me=o.data
vg=o.vertex_groups.new(name='dec')
P=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',P); P=P.reshape(-1,3)
def ell(c,r): return np.sqrt((((P-np.array(c))/np.array(r))**2).sum(1))
w=np.ones(len(P))
prot=[((0.037,-0.06,1.50),(0.075,0.06,0.07),0.15),   # face
      ((0.0,-0.075,0.76),(0.03,0.04,0.06),0.12),     # vulva
      ((0.0,0.035,0.57),(0.02,0.02,0.02),0.2),       # anus
      ((-0.136,-0.207,1.167),(0.03,0.03,0.03),0.3),((0.136,-0.207,1.167),(0.03,0.03,0.03),0.3)]
for c,r,lowv in prot:
    e=ell(c,r); t=np.clip((e-0.8)/0.4,0,1); w=np.minimum(w,lowv+(1-lowv)*t)
for val in np.unique(np.round(w,2)):
    ids=np.where(np.round(w,2)==val)[0].tolist(); vg.add(ids,float(val),'REPLACE')
m=o.modifiers.new('d','DECIMATE'); m.decimate_type='COLLAPSE'; m.vertex_group='dec'; m.vertex_group_factor=1.0; m.use_collapse_triangulate=True
nf=len(me.polygons); m.ratio=target/nf
bpy.context.view_layer.objects.active=o
for it in range(3):
    dg=bpy.context.evaluated_depsgraph_get(); got=len(o.evaluated_get(dg).data.polygons)
    print('ratio',m.ratio,'faces',got,flush=True)
    if abs(got-target)/target<0.04: break
    m.ratio*=target/got
bpy.ops.object.modifier_apply(modifier='d')
g_=o.vertex_groups.get('dec')
if g_: o.vertex_groups.remove(g_)
bm=bmesh.new(); bm.from_mesh(me)
st=dict(v=len(bm.verts),f=len(bm.faces),bound=sum(1 for e in bm.edges if e.is_boundary),nonman=sum(1 for e in bm.edges if not e.is_manifold),vol=bm.calc_volume(signed=True))
bm.free(); print('STATS',json.dumps(st))
o.name='body_lo'
bpy.ops.wm.save_as_mainfile(filepath=out)
