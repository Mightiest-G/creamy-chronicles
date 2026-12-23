# Blender-side VM rule head/neck + torso penetration check on a blend, for given clips. env BLEND CLIPS=run
import bpy, os, numpy as np, json
from scipy.spatial import cKDTree
P='mixamorig:'
bpy.ops.wm.open_mainfile(filepath=os.environ['BLEND'])
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; arm=bpy.data.objects['Armature']; rm=bpy.data.objects['prop_story_rifle']
scn=bpy.context.scene
gn={g.index:g.name for g in me.vertex_groups}
dom=np.array([ (gn[max(v.groups,key=lambda g:g.weight).group].replace(P,'') if v.groups else '') for v in me.data.vertices])
rest=np.array([v.co[:] for v in me.data.vertices])
hv=np.flatnonzero(np.isin(dom,['Head','Neck'])&(rest[:,2]>1.30))
RV=np.array([v.co[:] for v in rm.data.vertices]); RN=np.array([v.normal[:] for v in rm.data.vertices])
def mw():
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh(); n=len(m.vertices); a=np.empty(n*3,'f4'); m.vertices.foreach_get('co',a); e.to_mesh_clear(); M=np.array(me.matrix_world); return a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
out={}
for c in os.environ.get('CLIPS','run').split(','):
    arm.animation_data.action=bpy.data.actions[c]; a=bpy.data.actions[c]; rows=[]
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1):
        scn.frame_set(f); bpy.context.view_layer.update()
        M=np.array(rm.matrix_world); RW=RV@M[:3,:3].T+M[:3,3]; RNw=RN@M[:3,:3].T; X=mw()[hv]
        tr=cKDTree(RW); d,ix=tr.query(X); sd=((X-RW[ix])*RNw[ix]).sum(1); ins=(d<0.012)&(sd<-0.002)
        loc=(RV[ix[ins]]) if ins.any() else np.zeros((0,3))
        rows.append((f,int(ins.sum()),round(float(d.min())*1000,1),loc.mean(0).round(3).tolist() if len(loc) else None))
    out[c]=dict(max_in=max(r[1] for r in rows),frames_in=[r[:2] for r in rows if r[1]>0],min_mm=min(r[2] for r in rows),loc=[r[3] for r in rows if r[3]][:3])
    print('HEAD',c,json.dumps(out[c]),flush=True)
