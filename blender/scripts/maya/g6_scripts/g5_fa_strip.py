# Move <SIDE>ForeArm/<SIDE>Hand* weight on armpit/chest-side verts (inside BOX) onto <SIDE>Arm, then optional weight smoothing (WBOX).
import bpy, numpy as np, os, re
body=bpy.data.objects['char_maya']; me=body.data; arm=bpy.data.objects['Armature']
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
S=os.environ.get('SIDE','Left'); B=[float(x) for x in os.environ['BOX'].split(',')]
G={g.name:g.index for g in body.vertex_groups}; N={i:n for n,i in G.items()}
src={G[n] for n in G if re.match(rf'mixamorig:{S}(ForeArm|Hand)',n)}; dst=G[f'mixamorig:{S}Arm']
eb=arm.matrix_world@arm.data.bones[f'mixamorig:{S}ForeArm'].head_local
MIND=float(os.environ.get('MIND','150'))
cnt=0; tot=0
for v in me.vertices:
    co=body.matrix_world@v.co; d=np.array(co)-cr; fw=d@f*1000; sd=d@u*1000; z=(co.z-cr[2]+0.529)*1000
    if not (B[0]<fw<B[1] and B[2]<sd<B[3] and B[4]<z<B[5]): continue
    if (co-eb).length*1000<MIND: continue
    mv=sum(g.weight for g in v.groups if g.group in src)
    if mv<=0: continue
    for g in list(v.groups):
        if g.group in src: body.vertex_groups[g.group].remove([v.index])
    cur=next((g.weight for g in v.groups if g.group==dst),0.0)
    body.vertex_groups[dst].add([v.index],cur+mv,'REPLACE'); cnt+=1; tot+=mv
print('stripped verts',cnt,'total weight %.2f'%tot,'elbow',tuple(round(x,3) for x in eb))
bpy.ops.wm.save_as_mainfile(filepath=os.environ['OUT']); print('SAVED')
