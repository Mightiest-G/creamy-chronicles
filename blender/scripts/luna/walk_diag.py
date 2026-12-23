import bpy, os, numpy as np
from scipy.spatial import cKDTree
P='mixamorig:'
bpy.ops.wm.open_mainfile(filepath=os.environ['BLEND'])
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; arm=bpy.data.objects['Armature']; rm=bpy.data.objects['prop_story_rifle']; scn=bpy.context.scene
gn={g.index:g.name for g in me.vertex_groups}
dom=np.array([ (gn[max(v.groups,key=lambda g:g.weight).group].replace(P,'') if v.groups else '') for v in me.data.vertices])
TS=['Spine','Spine1','Spine2','RightShoulder','LeftShoulder','RightArm','LeftArm','Hips']
tv=np.flatnonzero(np.isin(dom,TS)); RV=np.array([v.co[:] for v in rm.data.vertices]); RN=np.array([v.normal[:] for v in rm.data.vertices])
def mw():
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh(); n=len(m.vertices); a=np.empty(n*3,'f4'); m.vertices.foreach_get('co',a); e.to_mesh_clear(); M=np.array(me.matrix_world); return a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
for c in os.environ.get('CLIPS','walk').split(','):
    arm.animation_data.action=bpy.data.actions[c]; a=bpy.data.actions[c]; allpush=[];grp={};mx=0;depth=0
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1):
        scn.frame_set(f); bpy.context.view_layer.update(); M=np.array(rm.matrix_world); RW=RV@M[:3,:3].T+M[:3,3]; RNw=RN@M[:3,:3].T; X=mw()[tv]
        d,ix=cKDTree(RW).query(X); sd=((X-RW[ix])*RNw[ix]).sum(1); ins=(d<0.012)&(sd<-0.002)
        mx=max(mx,int(ins.sum()))
        for k in np.flatnonzero(ins): allpush.append(-RNw[ix[k]]*(-sd[k])); grp[dom[tv[k]]]=grp.get(dom[tv[k]],0)+1; depth=max(depth,-sd[k])
    ap=np.array(allpush) if allpush else np.zeros((1,3))
    print('WALKDIAG',c,'max_in',mx,'groups',grp,'mean push dir',ap.mean(0).round(3).tolist(),'max push comps',np.abs(ap).max(0).round(3).tolist(),'depth mm',round(depth*1000,1),flush=True)
