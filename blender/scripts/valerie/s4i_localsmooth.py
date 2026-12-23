# local Laplacian smooth (boundary fixed): -- in out cx,cy,cz radius iters
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); c=np.array([float(x) for x in a[2].split(",")]); R=float(a[3]); IT=int(a[4])
o=bpy.data.objects["state_nude"]; me=o.data; P=np.array([v.co[:] for v in me.vertices])
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
core=np.where(np.linalg.norm(P-c,axis=1)<R)[0]; P0=P.copy()
for _ in range(IT): P[core]=0.5*P[core]+0.5*np.array([P[nb[i]].mean(0) for i in core])
print("smoothed",len(core),"max move mm",round(np.linalg.norm(P-P0,axis=1).max()*1000,1))
me.vertices.foreach_set("co",P.ravel().astype(np.float32)); me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
