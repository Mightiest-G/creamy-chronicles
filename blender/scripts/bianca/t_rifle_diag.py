import bpy,sys,json,collections,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; arm=bpy.data.objects['Bianca_Rig']; rif=bpy.data.objects['prop_bianca_rifle']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
dom=[VG[max(v.groups,key=lambda g:g.weight).group][10:] if v.groups else '' for v in me.vertices]
handish=[sum(g.weight for g in v.groups if 'Hand' in VG[g.group])>0.2 for v in me.vertices]
polys=[p for p in me.polygons if p.material_index==0]
PT=[tuple(p.vertices) for p in polys]

DIRS=[Vector((0.0,0.0,1.0)),Vector((0.577,0.577,-0.577)).normalized(),Vector((-0.6,0.3,0.74)).normalized()]
def parity_inside(t,p):
    ins=0
    for d in DIRS:
        q=p.copy(); n=0
        for _ in range(60):
            loc,nn,fi,dist=t.ray_cast(q,d,3.0)
            if loc is None: break
            n+=1; q=loc+d*1e-4
        ins+=n%2
    return ins>=2
for t in arm.animation_data.nla_tracks: t.mute=True
arm.animation_data.action=bpy.data.actions[A[1]]; bpy.context.scene.frame_set(int(A[2]))
dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh(); co=[v.co.copy() for v in m.vertices]; oe.to_mesh_clear()
t=BVHTree.FromPolygons(co,PT); Mr=rif.matrix_world; c=collections.Counter(); xs=collections.defaultdict(list)
GZ=[Vector((-0.247,0,0.046)),Vector((0.15,0,0.085))]
for v in [v for v in list(rif.data.vertices)[::8] if min((v.co-g).length for g in GZ)>0.075]:
    p=Mr@v.co; loc,n,fi,d=t.find_nearest(p,0.2)
    if loc is not None and (p-loc).dot(n)<-0.002 and parity_inside(t,p):
        b=dom[PT[fi][0]]; c[b]+=1; xs[b].append((round(v.co.x,2),round(d*1000)))
print('DIAG',c.most_common(8))
for b,_ in c.most_common(4): print('DIAG',b,sorted(xs[b])[::max(1,len(xs[b])//8)])
