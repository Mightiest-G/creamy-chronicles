# Round-2 L-hip paint-out, part 1: give the hand-contact patch faces their own clean UV box
# (the Tripo atlas maps them into the finger texels, which are shared and can't be repainted).
# -- in.blend out.blend cx,cy,cz R box_x,box_y,box_px out.npz
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); c=np.array([float(x) for x in a[2].split(",")]); R=float(a[3])
bx,by,bp=map(int,a[4].split(",")); S=2048
o=bpy.data.objects["state_nude"]; me=o.data; uv=me.uv_layers.active.data
P=np.array([v.co[:] for v in me.vertices])
sel=[p.index for p in me.polygons if np.linalg.norm(np.array(p.center[:])-c)<R]
selset=set(sel)
pv=sorted(set(v for i in sel for v in me.polygons[i].vertices))
# boundary verts: also used by a non-patch polygon -> remember their old UVs (from non-patch loops)
oldUV={}
for p in me.polygons:
    if p.index in selset: continue
    for v,l in zip(p.vertices,p.loop_indices):
        oldUV.setdefault(v,[]).append(uv[l].uv[:])
bnd=[v for v in pv if v in oldUV]
# planar projection (PCA of patch verts) into the box
X=P[pv]; mu=X.mean(0); _,_,Vt=np.linalg.svd(X-mu); Q=(X-mu)@Vt[:2].T
lo,hi=Q.min(0),Q.max(0); sc=(bp-8)/(hi-lo).max()
pix=(Q-lo)*sc+4+np.array([bx,by]); newuv=np.stack([pix[:,0]/S,1-pix[:,1]/S],1)
vmap={v:i for i,v in enumerate(pv)}
for i in sel:
    p=me.polygons[i]
    for v,l in zip(p.vertices,p.loop_indices): uv[l].uv=newuv[vmap[v]]
tris=[]
for i in sel:
    vs=list(me.polygons[i].vertices)
    for k in range(1,len(vs)-1): tris.append([vmap[vs[0]],vmap[vs[k]],vmap[vs[k+1]]])
edges=set()
for t in tris:
    for x,y in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): edges.add((min(x,y),max(x,y)))
np.savez(a[5],pv=np.array(pv),newuv=newuv,tris=np.array(tris),edges=np.array(sorted(edges)),
         bnd=np.array([vmap[v] for v in bnd]),bnduv=np.array([np.mean(oldUV[v],0) for v in bnd]),sel=np.array(sel),
         lp_uv=np.array([u for v in bnd for u in oldUV[v]]),lp_own=np.array([k for k,v in enumerate(bnd) for _ in oldUV[v]]))
print("patch polys",len(sel),"verts",len(pv),"boundary",len(bnd),"scale px/m",round(sc,1))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
