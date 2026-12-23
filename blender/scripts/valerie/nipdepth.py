# per body vertex: inside-rifle depth (rifle ray parity), max over idle frames -> npy  (-- blend clip frames out)
import bpy,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]; rifle=bpy.data.objects["prop_story_rifle"]; body=bpy.data.objects["state_nude"]; sc=bpy.context.scene
arm.animation_data.action=bpy.data.actions[a[1]]
gname={g.index:g.name for g in body.vertex_groups}
dom=[max(v.groups,key=lambda g:g.weight) for v in body.data.vertices]
isArm=np.array([any(k in gname[g.group] for k in ("ForeArm","Hand")) for g in dom])
DIRS=[Vector((0.31,0.52,0.79)).normalized(),Vector((-0.6,0.2,-0.77)).normalized(),Vector((0.7,-0.65,0.29)).normalized(),Vector((0,0,1))]
def par(bt,p,d):
    c=0; o=p.copy()
    for _ in range(60):
        h=bt.ray_cast(o,d)
        if h[0] is None: break
        c+=1; o=h[0]+d*1e-5
    return c%2
N=len(body.data.vertices); dep=np.zeros(N); near=np.full(N,9.0)
frames=[int(x) for x in a[2].split(",")]
for f in frames:
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    re=rifle.evaluated_get(dg); rm=re.to_mesh(); rco=[re.matrix_world@v.co for v in rm.vertices]; rp=[tuple(p.vertices) for p in rm.polygons]; re.to_mesh_clear()
    rt=BVHTree.FromPolygons(rco,rp)
    be=body.evaluated_get(dg); m=be.to_mesh(); co=[be.matrix_world@v.co for v in m.vertices]; be.to_mesh_clear()
    cnt=0
    for i in range(N):
        if isArm[i]: continue
        loc,n,fi,d=rt.find_nearest(co[i],0.05)
        if loc is None: continue
        near[i]=min(near[i],d)
        if sum(par(rt,co[i],D) for D in DIRS)>=3: dep[i]=max(dep[i],d); cnt+=1
    print("FRAME",f,"body verts inside rifle",cnt)
np.save(a[3],np.stack([dep,near]))
m=dep>0; P=np.array([v.co[:] for v in body.data.vertices])
print("inside verts",m.sum(),"max depth mm",round(dep.max()*1000,1),"rest bbox",P[m].min(0).round(3) if m.any() else "",P[m].max(0).round(3) if m.any() else "")
import collections; print(collections.Counter(gname[dom[i].group] for i in np.where(m)[0]).most_common(6))
print("verts <3mm",((near<0.003)&~m).sum())
