# Build a pose corrective shape key: smooth the POSED positions (Taubin) in a body-frame zone at a given clip frame,
# convert the posed-space delta back to rest space through each vertex's blended LBS matrix, store as shape key KEY.
import bpy, bmesh, numpy as np, os
from mathutils import Vector, Matrix
exec(open('/workspace/project2/maya_repair/work/g1/scripts/g1_gates_lib.py').read())
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']; me=body.data; sc=bpy.context.scene
import_game_clips(); quat_mode(arm)
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
KEY=os.environ.get('KEY','g6_aim_corr'); CLIP=os.environ.get('CLIP','aim'); FR=int(os.environ.get('FR','62'))
B=[float(x) for x in os.environ['BOX'].split(',')]; M=float(os.environ.get('MARG','20')); IT=int(os.environ.get('IT','15')); LAM=float(os.environ.get('LAM','0.5'))
MAXD=float(os.environ.get('MAXD','15'))/1000
clear_pose(arm); bpy.context.view_layer.update()
rest=np.array([tuple(body.matrix_world@v.co) for v in me.vertices])
d=rest-cr; fw=d@f*1000; sd=d@u*1000; z=(rest[:,2]-cr[2]+0.529)*1000
def w(i):
    dx=max(0,B[0]-fw[i],fw[i]-B[1]); dy=max(0,B[2]-sd[i],sd[i]-B[3]); dz=max(0,B[4]-z[i],z[i]-B[5])
    return max(0,1-np.sqrt(dx*dx+dy*dy+dz*dz)/M)
W=np.array([w(i) for i in range(len(me.vertices))]); zone=np.where(W>0)[0]; print('zone verts',len(zone))
arm.animation_data.action=bpy.data.actions[CLIP]; sc.frame_set(FR); bpy.context.view_layer.update()
posed=np.array(eval_cos(body))
nb=[[] for _ in me.vertices]
for e in me.edges: a,b=e.vertices; nb[a].append(b); nb[b].append(a)
Pz=posed.copy()
for it in range(IT):
    for fac in (LAM,-LAM-0.03):
        new=Pz.copy()
        for i in zone:
            if not nb[i]: continue
            c=Pz[nb[i]].mean(0); new[i]=Pz[i]+(c-Pz[i])*fac*W[i]
        Pz=new
D=Pz-posed; L=np.linalg.norm(D,axis=1); big=L>MAXD; D[big]*= (MAXD/L[big])[:,None]
print('posed delta mm max %.2f mean(zone) %.2f'%(L.max()*1000,L[zone].mean()*1000))
# blended LBS 3x3 per vertex (world space)
G={g.index:g.name for g in body.vertex_groups}
mats={}
for pb in arm.pose.bones:
    mats[pb.name]=(arm.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@arm.matrix_world.inverted()).to_3x3()
bw_inv=body.matrix_world.to_3x3().inverted()
if me.shape_keys is None: body.shape_key_add(name='Basis',from_mix=False)
kb=me.shape_keys.key_blocks.get(KEY) or body.shape_key_add(name=KEY,from_mix=False)
for v in me.vertices: kb.data[v.index].co=v.co.copy()
n=0
for i in zone:
    if L[i]<1e-6: continue
    v=me.vertices[i]; acc=Matrix(((0,0,0),(0,0,0),(0,0,0))); s=0
    for g in v.groups:
        nm=G[g.group]
        if nm in mats and g.weight>0: acc=acc+mats[nm]*g.weight; s+=g.weight
    if s<=0: continue
    Mv=acc*(1/s)
    try: dr=bw_inv@(Mv.inverted()@Vector(D[i]))
    except ValueError: continue
    kb.data[i].co=v.co+dr; n+=1
print('corr verts',n)
kb.value=1.0; bpy.context.view_layer.update(); chk=np.array(eval_cos(body)); err=np.linalg.norm(chk-Pz,axis=1)[zone]
print('verify posed err mm (with key=1) mean %.3f max %.2f'%(err.mean()*1000,err.max()*1000))
kb.value=0.0
clear_pose(arm); arm.animation_data.action=None
bpy.ops.wm.save_as_mainfile(filepath=os.environ['OUT']); print('SAVED')
