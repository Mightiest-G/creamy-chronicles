# remove the two hip "nubs" (leftover of Tripo hand-on-thigh contact after bridge deletion): -- in.blend out.blend
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
o=bpy.data.objects["state_nude"]; me=o.data; P=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices])
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
gname={g.index:g.name for g in o.vertex_groups}
dom=[gname[max(v.groups,key=lambda g:g.weight).group] for v in me.vertices]
okb=np.array([any(k in d for k in ("Hips","UpLeg","Spine")) for d in dom])
def smooth(X,it):
    for _ in range(it): X=np.array([X[n].mean(0) if n else X[i] for i,n in enumerate(nb)])
    return X
D=((P-smooth(P.copy(),6))*N).sum(1)
P2=P.copy(); tot=0
for c in (np.array([-0.207,-0.095,0.871]),np.array([0.205,-0.021,0.906])):
    r=np.linalg.norm(P-c,axis=1)
    core=set(np.where((r<0.03)&(D>0.002)&okb)[0])
    for _ in range(3): core|={j for i in list(core) for j in nb[i] if okb[j]}
    core=np.array(sorted(core)); tot+=len(core)
    for _ in range(80):
        P2[core]=np.array([P2[nb[i]].mean(0) for i in core])
    print("nub",c,"verts",len(core),"max move mm",round(np.linalg.norm(P2[core]-P[core],axis=1).max()*1000,1))
D2=((P2-smooth(P2.copy(),6))*N).sum(1); reg=(P[:,2]>0.6)&(P[:,2]<1.05)&np.array([("Hips" in d or "UpLeg" in d) for d in dom])
print("max hip/thigh bump mm before",round(D[reg].max()*1000,1),"after",round(D2[reg].max()*1000,1))
me.vertices.foreach_set("co",P2.ravel().astype(np.float32)); me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
