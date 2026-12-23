import bpy,sys,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]; rifle=bpy.data.objects["prop_story_rifle"]; body=bpy.data.objects["state_nude"]; sc=bpy.context.scene
arm.animation_data.action=bpy.data.actions[a[1]]
gname={g.index:g.name for g in body.vertex_groups}
jw=np.array([sum(g.weight for g in v.groups if 'breast' in gname[g.group]) for v in body.data.vertices])
rme=rifle.data
sc.frame_set(int(a[2])); dg=bpy.context.evaluated_depsgraph_get()
re=rifle.evaluated_get(dg); rm=re.to_mesh(); rco=[re.matrix_world@v.co for v in rm.vertices]; rp=[tuple(p.vertices) for p in rm.polygons]; re.to_mesh_clear()
rt=BVHTree.FromPolygons(rco,rp)
be=body.evaluated_get(dg); m=be.to_mesh(); co=[be.matrix_world@v.co for v in m.vertices]; be.to_mesh_clear()
print("rifle polys",len(rp),"verts",len(rco))
# breast verts inside / near rifle
D=[];
for i in np.where(jw>0.05)[0]:
    loc,n,fi,d=rt.find_nearest(co[i],0.1)
    if loc is None: continue
    s=(co[i]-loc).dot(n)
    D.append((d if s>0 else -d,i))
D=[(abs(x),i) for x,i in D]; D.sort(); print("closest breast verts to rifle (neg=inside by rifle normal):",[(round(x*1000,1),i) for x,i in D[:15]])
print("n<2mm",sum(1 for x,i in D if x<0.002),"n<10mm",sum(1 for x,i in D if x<0.01)); P=np.array([v.co[:] for v in body.data.vertices]); print("rest pos of 5 closest",P[[i for x,i in D[:5]]].round(3))
