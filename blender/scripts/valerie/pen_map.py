# map rifle->body penetration back to rest-space body verts across clips; save per-vertex max depth
import bpy,sys,math,numpy as np,json
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT=a[1]
arm=bpy.data.objects["Valerie_Rig"]; rifle=bpy.data.objects["prop_story_rifle"]; body=bpy.data.objects["state_nude"]; sc=bpy.context.scene
gname={g.index:g.name for g in body.vertex_groups}
isArm=np.array([any(k in gname[g.group] for k in ("ForeArm","Hand")) and g.weight>0.3 for v in body.data.vertices for g in [max(v.groups,key=lambda g:g.weight)]])
REST=np.array([v.co[:] for v in body.data.vertices])
polys=[tuple(p.vertices) for p in body.data.polygons if not any(isArm[i] for i in p.vertices)]
me=rifle.data; RP=[]
for e in me.edges:
    p,q=me.vertices[e.vertices[0]].co,me.vertices[e.vertices[1]].co; n=max(1,int((p-q).length/0.015))
    RP+=[p.lerp(q,i/n) for i in range(n+1)]
dep=np.zeros(len(REST)); rep={}
import os
for clip in os.environ.get("CLIPS","idle,walk,run,aim,fire").split(","):
    act=bpy.data.actions[clip]; arm.animation_data.action=act; mx=0; nf=0
    for f in range(int(act.frame_range[0]),int(math.ceil(act.frame_range[1]))+1,2):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
        co=[be.matrix_world@v.co for v in m.vertices]; be.to_mesh_clear(); bt=BVHTree.FromPolygons(co,polys); hit=0
        for p in RP:
            w=rifle.matrix_world@p; loc,n,i,d=bt.find_nearest(w,0.04)
            if loc is None or (w-loc).dot(n)>=-0.003: continue
            # walk to find depth along -n: use distance d as depth
            for vi in polys[i]: dep[vi]=max(dep[vi],d)
            mx=max(mx,d); hit+=1
        nf+=hit>0
    rep[clip]=dict(max_depth_mm=round(mx*1000,1),frames_hit=nf)
    print("CLIP",clip,rep[clip])
np.save(OUT,dep); m=dep>0
print("verts",m.sum(),"rest bbox",REST[m].min(0) if m.any() else None,REST[m].max(0) if m.any() else None)
dom=[max(v.groups,key=lambda g:g.weight) for v in body.data.vertices]
import collections; print(collections.Counter(gname[dom[i].group] for i in np.where(m)[0]).most_common(8))
