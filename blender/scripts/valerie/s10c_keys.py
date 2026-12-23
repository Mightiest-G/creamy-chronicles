# Round-3 fix 1, stage B: compress the per-frame yield fields (s10 npz) into K shape keys sc_00..sc_K-1 (SVD over all frames of all
# clips) + per-frame weights. Writes keys into the blend and weights json {clip:{frame:{key:w}}} (used by selfcol, proofs, GLB post).
# -- in.blend sol.npz K out.blend weights.json
import bpy,sys,json,numpy as np
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); d=np.load(a[1]); K=int(a[2])
ids=d['ids']; D=d['D'].reshape(len(d['frames']),-1).astype(np.float64); fr=[str(x) for x in d['frames']]
U,S,Vt=np.linalg.svd(D,full_matrices=False); B=Vt[:K]; Wt=D@B.T
# scale each basis so its weights span ~[0,1]
sc=np.abs(Wt).max(0); sc[sc==0]=1; B=B*sc[:,None]; Wt=Wt/sc
R=(Wt@B-D).reshape(len(fr),-1,3); err=np.linalg.norm(R,axis=2)*1000
print("K",K,"energy kept",round(float((S[:K]**2).sum()/(S**2).sum()),5),"recon err mm p99/max",round(float(np.percentile(err,99)),2),round(float(err.max()),2))
o=bpy.data.objects["state_nude"]; me=o.data
if not me.shape_keys: o.shape_key_add(name="Basis")
for kb in list(me.shape_keys.key_blocks[1:]): o.shape_key_remove(kb)
co0=np.array([v.co[:] for v in me.vertices])
for k in range(K):
    kb=o.shape_key_add(name=f"sc_{k:02d}",from_mix=False); co=co0.copy(); co[ids]+=B[k].reshape(-1,3); kb.data.foreach_set("co",co.ravel()); kb.value=0; kb.slider_min=-10; kb.slider_max=10
W={}
for f,w in zip(fr,Wt):
    c,n=f.split(":"); W.setdefault(c,{})[n]={f"sc_{k:02d}":round(float(w[k]),6) for k in range(K)}
# normals of rest and rest+key (area-weighted face normals) for the GLB post (morph NORMAL deltas)
F=np.array([list(p.vertices) for p in me.polygons if len(p.vertices)==3]); Q=[list(p.vertices) for p in me.polygons if len(p.vertices)==4]
if Q: Q=np.array(Q); F=np.concatenate([F.reshape(-1,3),Q[:,[0,1,2]],Q[:,[0,2,3]]])
def vn(X):
    fn=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]); n=np.zeros_like(X)
    for j in range(3): np.add.at(n,F[:,j],fn)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
n0=vn(co0); dN=[]
for k in range(K):
    co=co0.copy(); co[ids]+=B[k].reshape(-1,3); dN.append((vn(co)-n0).astype(np.float32))
dN=np.stack(dN); nid=np.where(np.abs(dN).max((0,2))>1e-4)[0]
np.savez_compressed(a[3].replace(".blend","_keys.npz"),names=np.array([f"sc_{k:02d}" for k in range(K)]),ids=ids,B=B.reshape(K,-1,3).astype(np.float32),nids=nid,dN=dN[:,nid],rest=co0.astype(np.float32))
json.dump(W,open(a[4],"w")); bpy.ops.wm.save_as_mainfile(filepath=a[3]); print("saved",a[3])
