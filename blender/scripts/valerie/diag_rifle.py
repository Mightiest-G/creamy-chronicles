# where does the rifle penetrate? -- blend clip frame
import bpy,sys,math,collections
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
for f in [int(x) for x in a[2].split(",")]:
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
    co=[be.matrix_world@v.co for v in m.vertices]; polys=[tuple(p.vertices) for p in m.polygons]; be.to_mesh_clear()
    bt=BVHTree.FromPolygons(co,polys)
    C=collections.Counter(); depth=0; RL=collections.Counter()
    for p in RP:
        w=rifle.matrix_world@p; loc,n,i,d=bt.find_nearest(w,0.08)
        if loc is None: continue
        if (w-loc).dot(n)<-0.003:
            vi=polys[i][0]; C[dom[vi]]+=1; depth=max(depth,d)
            RL[tuple(round(x,1) for x in p)]+=1
    print("FRAME",f,dict(C.most_common(6)),"maxdepth",round(depth,3),"rifle-local",RL.most_common(4))
