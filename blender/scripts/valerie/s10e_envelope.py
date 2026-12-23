# Round-3 fix 1, stage B (idle): ONE conservative corrective key = per-vertex envelope (largest push over all frames of the clip)
# of the per-frame yield fields; weight 1 on every frame of that clip, 0 elsewhere. (SVD keys left 2-8 mm residuals at the inner upper arm.)
# -- in.blend sol.npz clip out.blend weights.json
import bpy,sys,json,numpy as np
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); d=np.load(a[1]); clip=a[2]
fr=[str(x) for x in d['frames']]; D=d['D']; ids=d['ids']; m=np.array([f.startswith(clip+":") for f in fr])
Dc=D[m]; n=np.linalg.norm(Dc,axis=2); k=n.argmax(0); E=Dc[k,np.arange(len(ids))]
print("envelope max mm",round(float(np.linalg.norm(E,axis=1).max())*1000,1),"verts",int((np.linalg.norm(E,axis=1)>1e-5).sum()),
      "mean extra vs per-frame mm",round(float((n.max(0)-n.mean(0)).mean())*1000,2))
o=bpy.data.objects["state_nude"]; me=o.data
if not me.shape_keys: o.shape_key_add(name="Basis")
name=f"selfcol_{clip}"; co0=np.array([v.co[:] for v in me.vertices]); co=co0.copy(); co[ids]+=E
kb=o.shape_key_add(name=name,from_mix=False); kb.data.foreach_set("co",co.ravel()); kb.value=0
W={clip:{f.split(":")[1]:{name:1.0} for f in np.array(fr)[m]}}
json.dump(W,open(a[4],"w"))
F=[list(p.vertices) for p in me.polygons]; T=[]
for f_ in F:
    for t in range(1,len(f_)-1): T.append([f_[0],f_[t],f_[t+1]])
T=np.array(T)
def vn(X):
    fn=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]); nn=np.zeros_like(X)
    for j in range(3): np.add.at(nn,T[:,j],fn)
    return nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
dN=(vn(co)-vn(co0)).astype(np.float32); nid=np.where(np.abs(dN).max(1)>1e-4)[0]
np.savez_compressed(a[3].replace(".blend","_keys.npz"),names=np.array([name]),ids=ids,B=E[None].astype(np.float32),nids=nid,dN=dN[nid][None],rest=co0.astype(np.float32))
bpy.ops.wm.save_as_mainfile(filepath=a[3])
