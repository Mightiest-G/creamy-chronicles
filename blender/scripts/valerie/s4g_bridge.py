# remove leftover hand<->hip / forearm<->torso bridge WIRE edges (no faces; long, invisible) and smooth the two hip nubs they left
# -- in.blend out.blend
import bpy,bmesh,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
o=bpy.data.objects["state_nude"]; me=o.data
bm=bmesh.new(); bm.from_mesh(me)
wire=[e for e in bm.edges if not e.link_faces]; print("wire edges",len(wire),"long(>6cm)",sum(e.calc_length()>0.06 for e in wire))
bmesh.ops.delete(bm,geom=wire,context='EDGES')
lv=[v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm,geom=lv,context='VERTS'); print("loose verts",len(lv))
print("boundary edges",sum(e.is_boundary for e in bm.edges))
bm.to_mesh(me); bm.free(); me.update()
P=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices])
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
def sm(X,it):
    for _ in range(it): X=np.array([X[n].mean(0) if n else X[i] for i,n in enumerate(nb)])
    return X
D=((P-sm(P.copy(),6))*N).sum(1); P2=P.copy()
for c in (np.array([-0.208,-0.095,0.871]),np.array([0.205,-0.021,0.906])):
    r=np.linalg.norm(P-c,axis=1); core=set(np.where((r<0.02)&(D>0.002))[0])
    for _ in range(2): core|={j for i in list(core) for j in nb[i] if r[j]<0.035}
    core=np.array(sorted(core))
    for _ in range(25): P2[core]=np.array([P2[nb[i]].mean(0) for i in core])
    loc=r<0.035
    print("nub",c,"verts",len(core),"max move mm",round(np.linalg.norm(P2[core]-P[core],axis=1).max()*1000,1),"local bump mm",round(D[loc].max()*1000,1),end=" ")
    D2=((P2-sm(P2.copy(),6))*N).sum(1); print("->",round(D2[loc].max()*1000,1))
me.vertices.foreach_set("co",P2.ravel().astype(np.float32)); me.update()
print("final tris",sum(len(p.vertices)-2 for p in me.polygons),"verts",len(me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
