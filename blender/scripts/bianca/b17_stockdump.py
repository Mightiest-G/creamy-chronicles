# B17 step 1a: per clip/frame dump posed body verts+normals, palm centroids, expressed in the posed weapon_r frame (basis identity); rifle verts in that frame
import bpy,sys,numpy as np,json
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); OUT=A[1]; STEP=int(A[2]) if len(A)>2 else 3
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; rif=bpy.data.objects['prop_bianca_rifle']; me=body.data
VG={g.index:g.name for g in body.vertex_groups}
def palm(s): return np.array([v.index for v in me.vertices if sum(g.weight for g in v.groups if VG[g.group]=='mixamorig:'+s+'Hand')>0.6])
PR,PL=palm('Right'),palm('Left')
eye=np.zeros(len(me.vertices),bool)
for p in me.polygons:
    if p.material_index==1: eye[list(p.vertices)]=True
armv=np.array([sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('RightHand','RightForeArm','LeftHand')))>0.3 for v in me.vertices])
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; wb=arm.pose.bones['weapon_r']
# rifle in weapon_r frame (rest, static)
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
sc.frame_set(1); bpy.context.view_layer.update()
Lw=arm.matrix_world@wb.matrix; RV=np.array([(Lw.inverted()@rif.matrix_world@v.co)[:] for v in rif.data.vertices])
np.save(OUT+'_rifle.npy',RV)
meta={}
import os
HANDV=np.array([sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('RightHand','LeftHand')))>0.3 for v in me.vertices])
for c in os.environ.get('CLIPS','idle,walk,run,aim,fire').split(','):
    a=bpy.data.actions[c]; arm.animation_data.action=a; f0,f1=int(a.frame_range[0]),int(a.frame_range[1]); fr=list(range(f0,f1+1,STEP))
    if fr[-1]!=f1: fr.append(f1)
    for f in fr:
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
        co=np.empty(len(m.vertices)*3); m.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        no=np.empty(len(m.vertices)*3); m.vertices.foreach_get('normal',no); no=no.reshape(-1,3); be.to_mesh_clear()
        wbm=wb.matrix.copy(); wbm=wbm@wb.matrix_basis.inverted()   # basis-free frame
        Li=np.array((arm.matrix_world@wbm).inverted()); Mb=np.array(body.matrix_world)
        cw=co@Mb[:3,:3].T+Mb[:3,3]; cl=cw@Li[:3,:3].T+Li[:3,3]; nl=no@(Li[:3,:3]@Mb[:3,:3]).T
        if os.environ.get('EXC')=='hand':
            keep=~eye&~HANDV&(np.linalg.norm(co-co[PR].mean(0),axis=1)>0.05)&(np.linalg.norm(co-co[PL].mean(0),axis=1)>0.05)
        else: keep=~eye&~armv
        np.savez_compressed(f'{OUT}_{c}_{f}.npz',co=cl[keep].astype(np.float32),no=nl[keep].astype(np.float32),pr=cl[PR].mean(0),pl=cl[PL].mean(0))
    meta[c]=fr
json.dump(meta,open(OUT+'_meta.json','w')); print('DUMP',{k:len(v) for k,v in meta.items()},'rifle verts',len(RV))
