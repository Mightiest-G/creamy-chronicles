# Round-3 fix 1: write the final corrective key into the candidate blend (shape key) + keys npz (rest offsets, normal deltas) + weights json.
# -- in.blend keys.npz clip out.blend out_keys.npz out_weights.json
import bpy,sys,json,numpy as np
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); K=np.load(a[1]); clip=a[2]
o=bpy.data.objects["state_nude"]; me=o.data; name=f"selfcol_{clip}"
co0=np.array([v.co[:] for v in me.vertices]); co=co0.copy(); co[K['ids']]+=K['B'][0]
if not me.shape_keys: o.shape_key_add(name="Basis")
kb=o.shape_key_add(name=name,from_mix=False); kb.data.foreach_set("co",co.ravel()); kb.value=0
F=[list(p.vertices) for p in me.polygons]; T=np.array([[f[0],f[t],f[t+1]] for f in F for t in range(1,len(f)-1)])
def vn(X):
    fn=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]); nn=np.zeros_like(X)
    for j in range(3): np.add.at(nn,T[:,j],fn)
    return nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
dN=(vn(co)-vn(co0)).astype(np.float32); nid=np.where(np.abs(dN).max(1)>1e-4)[0]
np.savez_compressed(a[4],names=np.array([name]),ids=K['ids'],B=K['B'],nids=nid,dN=dN[nid][None],rest=co0.astype(np.float32))
act=bpy.data.actions[clip]; f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
json.dump({clip:{str(f):{name:1.0} for f in range(f0,f1+1)}},open(a[5],"w"))
bpy.ops.wm.save_as_mainfile(filepath=a[3]); print("KEY",name,"verts",len(K['ids']),"max mm",round(float(np.linalg.norm(K['B'][0],axis=1).max())*1000,1),"normal-delta verts",len(nid))
