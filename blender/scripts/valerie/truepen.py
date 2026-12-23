# true rifle-in-body test with ray parity (majority of 3 dirs): -- blend clip frames
import bpy,sys,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]; rifle=bpy.data.objects["prop_story_rifle"]; body=bpy.data.objects["state_nude"]; sc=bpy.context.scene
arm.animation_data.action=bpy.data.actions[a[1]]
gname={g.index:g.name for g in body.vertex_groups}
dom=[max([(g.weight,gname[g.group]) for g in v.groups] or [(0,"")])[1] for v in body.data.vertices]
me=rifle.data; RP=[]
for e in me.edges:
    p,q=me.vertices[e.vertices[0]].co,me.vertices[e.vertices[1]].co; n=max(1,int((p-q).length/0.015))
    RP+=[p.lerp(q,i/n) for i in range(n+1)]
DIRS=[Vector((0.31,0.52,0.79)).normalized(),Vector((-0.6,0.2,-0.77)).normalized(),Vector((0.7,-0.65,0.29)).normalized()]
def par(bt,p,d):
    c=0; o=p.copy()
    for _ in range(50):
        h=bt.ray_cast(o,d)
        if h[0] is None: break
        c+=1; o=h[0]+d*1e-5
    return c%2
for f in [int(x) for x in a[2].split(",")]:
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
    co=[be.matrix_world@v.co for v in m.vertices]; polys=[tuple(p.vertices) for p in m.polygons]; be.to_mesh_clear()
    bt=BVHTree.FromPolygons(co,polys)
    ins=[];
    for p in RP:
        w=rifle.matrix_world@p; loc,n,i,d=bt.find_nearest(w,0.06)
        if loc is None: continue
        if sum(par(bt,w,D) for D in DIRS)>=2: ins.append((d,dom[polys[i][0]],tuple(round(x,3) for x in w),polys[i][0]))
    ins.sort(reverse=True)
    import collections
    print("FRAME",f,"inside",len(ins),"maxdepth_mm",round(ins[0][0]*1000,1) if ins else 0, dict(collections.Counter(x[1] for x in ins).most_common(5)), ins[:3])
