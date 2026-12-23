# Round-2 L-hip paint-out, part 3: the Tripo CUSTOM split normals still carry the old finger shapes.
# Optional local Laplacian smooth, then reset custom normals to geometric (blended to the originals over the last 1 cm).
# -- in out cx,cy,cz R smoothR iters [fitR]
# fitR>0: first pull verts within fitR onto a quadric fit of the ring fitR+5mm..fitR+25mm (both directions), fading over the last 1 cm
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); c=np.array([float(x) for x in a[2].split(",")]); R=float(a[3]); SR=float(a[4]); IT=int(a[5])
o=bpy.data.objects["state_nude"]; me=o.data
old=np.array([l.vector[:] for l in me.corner_normals])
P=np.array([v.co[:] for v in me.vertices]); P0=P.copy()
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
FR=float(a[6]) if len(a)>6 else 0
if FR>0:
    N=np.array([v.normal[:] for v in me.vertices]); r0=np.linalg.norm(P-c,axis=1)
    ring=np.where((r0>FR+0.005)&(r0<FR+0.025))[0]; n=N[ring].mean(0); n/=np.linalg.norm(n)
    ring=ring[N[ring]@n>0.3]
    u=np.cross(n,[0,0,1.0]); u/=np.linalg.norm(u); v=np.cross(n,u)
    L=lambda X:np.stack([(X-c)@u,(X-c)@v,(X-c)@n],1)
    feat=lambda Q:np.stack([np.ones(len(Q)),Q[:,0],Q[:,1],Q[:,0]**2,Q[:,0]*Q[:,1],Q[:,1]**2],1)
    Qr=L(P[ring]); coef=np.linalg.lstsq(feat(Qr),Qr[:,2],rcond=None)[0]
    print("ring fit rms mm",round(float(np.sqrt(np.mean((feat(Qr)@coef-Qr[:,2])**2))*1000),2))
    inn=np.where((r0<FR+0.005)&(N@n>-0.2))[0]; Qi=L(P[inn]); h=feat(Qi)@coef
    t=np.clip((FR+0.005-r0[inn])/0.01,0,1); dz=(h-Qi[:,2])*t
    print("fit verts",len(inn),"max |dz| mm",round(float(np.abs(dz).max())*1000,1))
    P[inn]+=dz[:,None]*n
core=np.where(np.linalg.norm(P-c,axis=1)<SR)[0]
for _ in range(IT): P[core]=0.5*P[core]+0.5*np.array([P[nb[i]].mean(0) for i in core])
me.vertices.foreach_set("co",P.ravel().astype(np.float32)); me.update()
vn=np.array([v.normal[:] for v in me.vertices]); lv=np.array([l.vertex_index for l in me.loops])
r=np.linalg.norm(P[lv]-c,axis=1); w=np.clip((R-r)/0.01,0,1)[:,None]
new=old*(1-w)+vn[lv]*w; new/=np.linalg.norm(new,axis=1,keepdims=True)
me.normals_split_custom_set([tuple(x) for x in new]); me.update()
chk=np.array([l.vector[:] for l in me.corner_normals]); far=r>R+0.002
print("smoothed",len(core),"max move mm",round(np.linalg.norm(P-P0,axis=1).max()*1000,1),"loops reset",int((w[:,0]>0).sum()),
      "far-loops changed >1deg",int((np.degrees(np.arccos(np.clip((chk[far]*old[far]).sum(1),-1,1)))>1).sum()),"of",int(far.sum()))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
