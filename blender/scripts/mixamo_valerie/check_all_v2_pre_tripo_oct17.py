import bpy, json, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]; rifle=bpy.data.objects["prop_story_rifle"]
STATES=["state_intact","state_damaged","state_underwear","state_nude"]; CLIPS=["idle","walk","run","aim","fire"]
me=rifle.data; RP=[]
for e in me.edges:
    a,b=me.vertices[e.vertices[0]].co,me.vertices[e.vertices[1]].co; n=max(1,int((a-b).length/0.015))
    RP+=[a.lerp(b,i/n) for i in range(n+1)]
R={}; render="render" in sys.argv
def regions(body):
    gname={g.index:g.name for g in body.vertex_groups}
    D=[max([(g.weight,gname[g.group]) for g in v.groups] or [(0,"")])[1] for v in body.data.vertices]
    isHead=[("Head" in d) for d in D]
    isCore=[any(k in d for k in ("Spine","Hips","UpLeg","Shoulder","Neck","Head")) for d in D]
    isArm=[any(k in d for k in ("ForeArm","Hand")) for d in D]
    polys=[tuple(p.vertices) for p in body.data.polygons]
    return ([i for i,a in enumerate(isArm) if a][::2],[p for p in polys if all(isCore[i] for i in p)],
            [p for p in polys if all(isHead[i] for i in p)],[p for p in polys if not any(isArm[i] for i in p)])
def check(body,reg):
    armIds,coreP,headP,bodyP=reg
    dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
    co=[be.matrix_world@v.co for v in m.vertices]; be.to_mesh_clear()
    core=BVHTree.FromPolygons(co,coreP); head=BVHTree.FromPolygons(co,headP); bt=BVHTree.FromPolygons(co,bodyP)
    # bone centres used to orient face normals outward: open/torn/hair shells in the damaged mesh have
    # flipped or inconsistent normals, which made the old normal-sign "inside" test fire on points that are outside.
    C=[arm.matrix_world@arm.pose.bones["mixamorig:"+b].head for b in ("Hips","Spine","Spine1","Spine2","Neck","Head","LeftShoulder","RightShoulder","LeftUpLeg","RightUpLeg")]
    HC=arm.matrix_world@((arm.pose.bones["mixamorig:Head"].head+arm.pose.bones["mixamorig:Head"].tail)/2)
    def inside(t,p,tol=0.004,rng=0.08,head=False):
        loc,n,_,d=t.find_nearest(p,rng)
        if loc is None: return False
        # inside only if the mesh normal says so AND the bone-oriented normal agrees (rejects flipped shells)
        if not (p-loc).dot(n)<-tol: return False
        c=HC if head else min(C,key=lambda c:(c-loc).length)
        no=n if n.dot(loc-c)>=0 else -n
        # and the point must be nearer the bone centre than the surface is (otherwise it is outside that body part)
        return (p-loc).dot(no)<-tol and (p-c).length<(loc-c).length
    hand=sum(1 for i in armIds if inside(core,co[i]))
    pts=[rifle.matrix_world@p for p in RP]
    rh=sum(1 for p in pts if head.find_nearest(p,0.04)[0] is not None or inside(head,p,0.0,0.3,True))
    rb=sum(1 for p in pts if inside(bt,p,0.003))
    return hand,rh,rb
for s in STATES:
    body=bpy.data.objects[s]; reg=regions(body)
    for o in STATES: bpy.data.objects[o].hide_render=(o!=s)
    for c in CLIPS:
        a=bpy.data.actions[c]; arm.animation_data.action=a
        f0,f1=int(a.frame_range[0]),int(math.ceil(a.frame_range[1]))
        tot=[0,0,0]; badf=[]
        for f in range(f0,f1+1,3):
            sc.frame_set(f); bpy.context.view_layer.update(); h=check(body,reg)
            tot=[x+y for x,y in zip(tot,h)]
            if any(h): badf.append((f,h))
        R[s+"/"+c]=dict(sum_hand_rifleHead_rifleBody=tot,bad_frames=len(badf),worst=max(badf,key=lambda x:sum(x[1]))[:2] if badf else None)
    open('/tmp/check_all.json','w').write(json.dumps(R,indent=0))
