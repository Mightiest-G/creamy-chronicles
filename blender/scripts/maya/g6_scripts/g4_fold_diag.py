# edges whose dihedral angle grows most from rest to pose (folds/creases), within a body-frame box
import bpy, numpy as np, os
exec(open('/workspace/project2/maya_repair/work/g1/scripts/g1_gates_lib.py').read())
body=bpy.data.objects['char_maya']; arm=bpy.data.objects['Armature']; me=body.data
import_game_clips(); quat_mode(arm); sc=bpy.context.scene
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
clear_pose(arm); bpy.context.view_layer.update(); rest=np.array(eval_cos(body))
d=rest-cr; fw=d@f*1000; sd=d@u*1000; z=(rest[:,2]-cr[2]+0.529)*1000
B=[float(x) for x in os.environ['BOX'].split(',')]
inb=(fw>B[0])&(fw<B[1])&(sd>B[2])&(sd<B[3])&(z>B[4])&(z<B[5])
if os.environ.get('EXCL'):
    import re as _re; _P=_re.compile(os.environ['EXCL']); _n={g.index:g.name for g in body.vertex_groups}
    for v in me.vertices:
        if inb[v.index] and sum(g.weight for g in v.groups if _P.search(_n[g.group]))>0.3: inb[v.index]=False
P=np.array([list(p.vertices) for p in me.polygons if len(p.vertices)==3])
ek={}
for fi,t in enumerate(P):
    for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])):
        ek.setdefault((min(a,b),max(a,b)),[]).append(fi)
E=[(k,v) for k,v in ek.items() if len(v)==2 and inb[k[0]] and inb[k[1]]]
def fn(C):
    n=np.cross(C[P[:,1]]-C[P[:,0]],C[P[:,2]]-C[P[:,0]]); return n/(np.linalg.norm(n,axis=1)[:,None]+1e-12)
def dih(N): return np.array([np.degrees(np.arccos(np.clip(N[a]@N[b],-1,1))) for _,(a,b) in E])
r0=dih(fn(rest))
vg={g.index:g.name.replace('mixamorig:','') for g in body.vertex_groups}
def dom(i):
    ws=sorted([(vg[g.group],g.weight) for g in me.vertices[i].groups if vg[g.group] in [b.name.replace('mixamorig:','') for b in arm.data.bones]],key=lambda t:-t[1])
    return ' '.join('%s%.2f'%(a[:14],b) for a,b in ws[:3])
print('tri-only faces',len(P),'of',len(me.polygons),'edges in box',len(E))
for pose in os.environ.get('POSES','idle').split(','):
    arm.animation_data.action=bpy.data.actions[pose]; sc.frame_set(FRAMES[pose]); bpy.context.view_layer.update()
    C=np.array(eval_cos(body)); r1=dih(fn(C)); dd=r1-r0
    o=np.argsort(-dd)[:int(os.environ.get('TOP','20'))]
    print('==',pose,'edges with +>40deg:',int((dd>40).sum()))
    for k in o:
        (a,b),_=E[k]; print('F %d-%d dih %.0f->%.0f | fw %.0f sd %.0f z %.0f | %s || %s'%(a,b,r0[k],r1[k],fw[a],sd[a],z[a],dom(a),dom(b)))
