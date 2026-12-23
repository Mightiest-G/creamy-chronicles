import bpy, numpy as np
exec(open('/workspace/project2/maya_repair/work/g1/scripts/g1_gates_lib.py').read())
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']
import_game_clips(); quat_mode(arm); sc=bpy.context.scene
clear_pose(arm); bpy.context.view_layer.update(); rest=np.array(eval_cos(body))
arm.animation_data.action=bpy.data.actions['idle']; sc.frame_set(39); bpy.context.view_layer.update(); idle=np.array(eval_cos(body))
G={g.index:g.name for g in body.vertex_groups}
for side in ('Right','Left'):
    sc_=[(pb.name.split(':')[1],tuple(round(x,3) for x in pb.scale)) for pb in arm.pose.bones if pb.name.startswith(f'mixamorig:{side}Hand') and any(abs(x-1)>0.01 for x in pb.scale)]
    print(side,'non-unit pose scales at idle:',sc_[:10])
    L=[(b.name.split(':')[1],round(b.length*1000,1)) for b in arm.data.bones if b.name.startswith(f'mixamorig:{side}Hand') and b.name[-1] in '123']
    print(side,'finger bone lengths mm',L)
    # skinned finger length: rest vs idle distance between Middle1 head-weighted verts centroid and Middle3 verts centroid
    def cent(P,name):
        gi=[i for i,n in G.items() if n==f'mixamorig:{side}Hand{name}'][0]
        idx=[v.index for v in body.data.vertices if any(g.group==gi and g.weight>0.8 for g in v.groups)]
        return P[idx].mean(0),len(idx)
    for a,b in (('Middle1','Middle3'),('Index1','Index3'),('Thumb1','Thumb3')):
        (ra,n1),(rb,n2)=cent(rest,a),cent(rest,b); (ia,_),(ib,_)=cent(idle,a),cent(idle,b)
        print(side,a,b,'rest %.1f idle %.1f mm'%(np.linalg.norm(ra-rb)*1000,np.linalg.norm(ia-ib)*1000),'n',n1,n2)
    # weight spread: verts on the hand part with >4% weight on forearm
    gi=[i for i,n in G.items() if n==f'_part_hand{side[0]}']
    hv=[v for v in body.data.vertices if any(g.group in gi for g in v.groups)]
    fa=[v for v in hv if any(G[g.group]==f'mixamorig:{side}ForeArm' and g.weight>0.04 for g in v.groups)]
    print(side,'hand-part verts',len(hv),'with ForeArm>0.04',len(fa))
    hl=np.linalg.norm((rest[[v.index for v in hv]].max(0)-rest[[v.index for v in hv]].min(0)))*1000
    print(side,'hand bbox diag mm %.1f'%hl)
