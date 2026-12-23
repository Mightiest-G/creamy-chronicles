# search rest-space breast shift t (mirrored L/R, gaussian falloff * breast weight) clearing the idle rifle stock
import bpy,sys,numpy as np,itertools
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/tripo_nude/work/cand_v8.blend")
arm=bpy.data.objects["Valerie_Rig"]; rifle=bpy.data.objects["prop_story_rifle"]; body=bpy.data.objects["state_nude"]; sc=bpy.context.scene
me=body.data; P0=np.array([v.co[:] for v in me.vertices]); N=len(P0)
gname={g.index:g.name for g in body.vertex_groups}
jw=np.array([sum(g.weight for g in v.groups if 'breast' in gname[g.group]) for v in me.vertices])
reg=(P0[:,0]<-0.04)&(P0[:,2]>1.2)&(P0[:,2]<1.45)&(P0[:,1]<-0.15); tip=P0[np.where(reg)[0][np.argmin(P0[reg,1])]]
print("tipR",tip)
DIRS=[Vector((0.31,0.52,0.79)).normalized(),Vector((-0.6,0.2,-0.77)).normalized(),Vector((0.7,-0.65,0.29)).normalized(),Vector((0,0,1))]
def par(bt,p,d):
    c=0;o=p.copy()
    for _ in range(60):
        h=bt.ray_cast(o,d)
        if h[0] is None: break
        c+=1;o=h[0]+d*1e-5
    return c%2
arm.animation_data.action=bpy.data.actions["idle"]
FR=[1,25,49,67,85]; RT={}
for f in FR:
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); re=rifle.evaluated_get(dg); rm=re.to_mesh()
    RT[f]=BVHTree.FromPolygons([re.matrix_world@v.co for v in rm.vertices],[tuple(p.vertices) for p in rm.polygons]); re.to_mesh_clear()
cand=np.where(np.linalg.norm(P0-tip,axis=1)<0.12)[0]
def field(t,S):
    P=P0.copy()
    for s in (1,-1):
        tp=tip*np.array([s*-1*-1,1,1]) if s==1 else tip*np.array([-1,1,1])
        tv=np.array(t)*np.array([1 if s==1 else -1,1,1])
        d=np.linalg.norm(P0-tp,axis=1); w=np.exp(-d**2/(2*S**2))*np.clip(jw*1.5,0,1)
        P+=w[:,None]*tv
    return P
def evaluate(P):
    me.vertices.foreach_set("co",P.ravel().astype(np.float32)); me.update()
    ins=0; mind=9
    for f in FR:
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
        co=[be.matrix_world@m.vertices[i].co for i in cand]; be.to_mesh_clear()
        for p in co:
            loc,n,fi,d=RT[f].find_nearest(p,0.05)
            if loc is None: continue
            if sum(par(RT[f],p,D) for D in DIRS)>=3: ins+=1; mind=min(mind,-d)
            else: mind=min(mind,d)
    return ins,mind
print("base",evaluate(P0))
import math
res=[]
for S in (0.045,0.06):
  for el in (-30,-45,-60):
    for az in (0,20):
      e=math.radians(el); a_=math.radians(az)
      dv=(math.cos(e)*math.sin(a_), math.cos(e)*math.cos(a_), math.sin(e))
      for mag in (0.022,0.026,0.03):
        r=evaluate(field(np.array(dv)*mag,S)); print("S",S,"el",el,"az",az,mag,"inside",r[0],"min_mm",round(r[1]*1000,1),flush=True)
