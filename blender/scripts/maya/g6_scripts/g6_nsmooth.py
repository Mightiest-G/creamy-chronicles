# Smooth custom normals in a zone: area-weighted average of POSED (CLIP/FR) face normals within RAD mm, mapped back to rest
# by each vertex's blended LBS matrix, blended with the original by falloff weight * STR. Other loops keep their custom normals.
import bpy, numpy as np, os
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
exec(open('/workspace/project2/maya_repair/work/g1/scripts/g1_gates_lib.py').read())
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']; me=body.data; sc=bpy.context.scene
import_game_clips(); quat_mode(arm)
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
B=[float(x) for x in os.environ['BOX'].split(',')]; M=float(os.environ.get('MARG','20')); RAD=float(os.environ.get('RAD','30'))/1000; STR=float(os.environ.get('STR','1'))
CLIP=os.environ.get('CLIP','aim'); FR=int(os.environ.get('FR','62'))
clear_pose(arm); rest=np.array([tuple(body.matrix_world@v.co) for v in me.vertices])
d=rest-cr; fw=d@f*1000; sd=d@u*1000; z=(rest[:,2]-cr[2]+0.529)*1000
def w(i):
    dx=max(0,B[0]-fw[i],fw[i]-B[1]); dy=max(0,B[2]-sd[i],sd[i]-B[3]); dz=max(0,B[4]-z[i],z[i]-B[5])
    return max(0,1-np.sqrt(dx*dx+dy*dy+dz*dz)/M)
Wt=np.array([w(i) for i in range(len(me.vertices))])*STR; zone=np.where(Wt>0)[0]; print('zone',len(zone))
n=len(me.loops); cn=np.zeros(n*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
lv=np.zeros(n,np.int64); me.loops.foreach_get('vertex_index',lv)
arm.animation_data.action=bpy.data.actions[CLIP]; sc.frame_set(FR); bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get(); eo=body.evaluated_get(dg); em=eo.to_mesh(); mw=eo.matrix_world
fc=np.array([tuple(mw@p.center) for p in em.polygons]); fn=np.array([tuple((mw.to_3x3()@p.normal).normalized()) for p in em.polygons]); fa=np.array([p.area for p in em.polygons])
pv=np.array([tuple(mw@v.co) for v in em.vertices]); eo.to_mesh_clear()
kd=KDTree(len(fc))
for i,c in enumerate(fc): kd.insert(c,i)
kd.balance()
G={g.index:g.name for g in body.vertex_groups}
mats={pb.name:(arm.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@arm.matrix_world.inverted()).to_3x3() for pb in arm.pose.bones}
bw=body.matrix_world.to_3x3()
newv={}
for i in zone:
    hits=kd.find_range(Vector(pv[i]),RAD)
    if not hits: continue
    idx=[h[1] for h in hits]; dist=np.array([h[2] for h in hits])
    wt=fa[idx]*(1-dist/RAD)
    ns=(fn[idx]*wt[:,None]).sum(0); 
    if np.linalg.norm(ns)<1e-9: continue
    ns/=np.linalg.norm(ns)
    v=me.vertices[i]; acc=Matrix(((0,0,0),(0,0,0),(0,0,0))); s=0
    for g in v.groups:
        nm=G[g.group]
        if nm in mats and g.weight>0: acc=acc+mats[nm]*g.weight; s+=g.weight
    if s<=0: continue
    Mv=acc*(1/s)
    nr=(bw.inverted()@(Mv.inverted()@Vector(ns))).normalized()
    newv[i]=nr
out=[]
ch=0
for li in range(n):
    vi=lv[li]
    if vi in newv:
        a=Vector(cn[li]); b=newv[vi]; t=Wt[vi]; m=(a*(1-t)+b*t).normalized(); out.append(tuple(m)); ch+=1
    else: out.append(tuple(cn[li]))
clear_pose(arm)
me.normals_split_custom_set(out); print('loops changed',ch)
bpy.ops.wm.save_as_mainfile(filepath=os.environ['OUT']); print('SAVED')
