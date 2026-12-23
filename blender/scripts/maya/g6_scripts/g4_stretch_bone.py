# list most-stretched edges in posed frames within a region (body frame), with dominant bones
import bpy, numpy as np, os
exec(open('/workspace/project2/maya_repair/work/g1/scripts/g1_gates_lib.py').read())
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']; me=body.data
import_game_clips(); quat_mode(arm); sc=bpy.context.scene
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
MW=np.array(body.matrix_world)
clear_pose(arm); bpy.context.view_layer.update(); rest=np.array(eval_cos(body))
d=rest-cr; fw=d@f*1000; sd=d@u*1000; z=(rest[:,2]-cr[2]+0.529)*1000
E=np.zeros(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
import re
PAT=re.compile(os.environ['BONEPAT'])
vgn={g.index:g.name for g in body.vertex_groups}
sel=np.zeros(len(me.vertices),bool)
for v in me.vertices:
    s_=sum(g.weight for g in v.groups if PAT.search(vgn[g.group]))
    sel[v.index]=s_>0.3
m=sel[E[:,0]]|sel[E[:,1]]; idx=np.where(m)[0]
L0=np.linalg.norm(rest[E[idx,0]]-rest[E[idx,1]],axis=1)*1000
vg={g.index:g.name.replace('mixamorig:','') for g in body.vertex_groups}
def dom(i): 
    ws=[(vg[g.group],g.weight) for g in me.vertices[i].groups if vg[g.group].startswith(('Left','Right','Spine','Neck','Head','Hips'))]
    ws.sort(key=lambda t:-t[1]); return ' '.join('%s%.2f'%(a[:9],b) for a,b in ws[:3])
for pose in os.environ.get('POSES','idle,aim').split(','):
    arm.animation_data.action=bpy.data.actions[pose]; sc.frame_set(FRAMES[pose]); bpy.context.view_layer.update()
    P=np.array(eval_cos(body)); L=np.linalg.norm(P[E[idx,0]]-P[E[idx,1]],axis=1)*1000
    r=L/np.maximum(L0,1e-3); o=np.argsort(-(L-L0))[:int(os.environ.get('TOP','15'))]
    print('==',pose,'edges in box',len(idx))
    for k in o:
        a,b=E[idx[k]]
        print('E %d-%d rest %.1f posed %.1f x%.1f | fw %.0f sd %.0f z %.0f | %s || %s'%(a,b,L0[k],L[k],r[k],fw[a],sd[a],z[a],dom(a),dom(b)))
