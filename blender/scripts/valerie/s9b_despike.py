# Round-3: remove the Tripo hand-contact "fin" on the inner L forearm (~0.33,-0.066,1.06; folded flap, 43 flipped tris).
# Cylindrical re-embed about the forearm bone: region verts -> (axial s, arc = angle*r_mean); boundary fixed; interior
# Tutte/harmonic in (s,arc) (no flips) and radius = harmonic interpolation of the boundary radii. Coords only.
# -- in out cx,cy,cz R bone
import bpy,sys,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); c=np.array([float(x) for x in a[2].split(",")]); R=float(a[3])
arm=bpy.data.objects["Valerie_Rig"]; b=arm.data.bones[a[4]]; h=np.array((arm.matrix_world@b.head_local)[:]); t=np.array((arm.matrix_world@b.tail_local)[:])
ax=(t-h)/np.linalg.norm(t-h)
me=bpy.data.objects["state_nude"].data; P=np.array([v.co[:] for v in me.vertices])
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
r=np.linalg.norm(P-c,axis=1); s=(P-h)@ax; radv=P-h-s[:,None]*ax; rad=np.linalg.norm(radv,axis=1)
u=np.cross(ax,[0,0,1.0]); u/=np.linalg.norm(u); v=np.cross(ax,u); ang=np.arctan2(radv@v,radv@u)
seed=int(np.argmin(r)); reg={seed}; st=[seed]
while st:
    i=st.pop()
    for j in nb[i]:
        if j not in reg and r[j]<R: reg.add(j); st.append(j)
inreg=np.zeros(len(P),bool); inreg[list(reg)]=True
bnd=[i for i in reg if any(not inreg[j] for j in nb[i])]; interior=[i for i in reg if i not in set(bnd)]
a0=np.angle(np.exp(1j*ang[bnd])).mean(); rm=np.median(rad[bnd])
arc=np.angle(np.exp(1j*(ang-a0)))*rm
idx={g:k for k,g in enumerate(interior)}; rows=[];cols=[];vals=[]; B=np.zeros((len(interior),3))
for k,i in enumerate(interior):
    rows.append(k); cols.append(k); vals.append(len(nb[i]))
    for j in nb[i]:
        if j in idx: rows.append(k); cols.append(idx[j]); vals.append(-1)
        else: B[k]+=[s[j],arc[j],rad[j]]
lu=spl.splu(sp.csc_matrix((vals,(rows,cols)),shape=(len(interior),)*2)); X=lu.solve(B)
new=P.copy()
for k,i in enumerate(interior):
    an=a0+X[k,1]/rm; new[i]=h+X[k,0]*ax+X[k,2]*(np.cos(an)*u+np.sin(an)*v)
mv=np.linalg.norm(new-P,axis=1); print("region",len(reg),"boundary",len(bnd),"interior",len(interior),"r_mean mm",round(rm*1000,1),"max move mm",round(float(mv.max())*1000,1))
me.vertices.foreach_set("co",new.ravel().astype(np.float32)); me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
