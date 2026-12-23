# flatten hip nubs: replace verts within R1 of the nub by a quadratic fit of the surrounding ring (R1..R2), blended -- in out cx,cy,cz [...]
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
o=bpy.data.objects["state_nude"]; me=o.data; P=np.array([v.co[:] for v in me.vertices]); N=np.array([v.normal[:] for v in me.vertices])
R1,R2=0.022,0.04
for cs in a[2:]:
    c=np.array([float(x) for x in cs.split(",")])
    r=np.linalg.norm(P-c,axis=1); near=np.where(r<R2)[0]
    # keep only the sheet facing outward like the ring (avoid grabbing the other side of a thin part)
    ring=near[r[near]>R1]; n=N[ring].mean(0); n/=np.linalg.norm(n)
    near=near[(N[near]@n>-0.2)|(r[near]<R1)]
    u=np.cross(n,[0,0,1.0]); u/=np.linalg.norm(u); v=np.cross(n,u)
    L=lambda X:np.stack([(X-c)@u,(X-c)@v,(X-c)@n],1)
    Q=L(P[ring]); A=np.stack([np.ones(len(Q)),Q[:,0],Q[:,1],Q[:,0]**2,Q[:,0]*Q[:,1],Q[:,1]**2],1)
    coef=np.linalg.lstsq(A,Q[:,2],rcond=None)[0]
    inner=near[r[near]<R1+0.008]; Qi=L(P[inner])
    h=np.stack([np.ones(len(Qi)),Qi[:,0],Qi[:,1],Qi[:,0]**2,Qi[:,0]*Qi[:,1],Qi[:,1]**2],1)@coef
    t=np.clip((R1+0.008-r[inner])/0.008,0,1)   # 1 inside R1, fades to 0 at R1+8mm
    up=Qi[:,2]-h; mask=up>0   # only pull DOWN things sticking out above the fitted surface
    newz=np.where(mask,Qi[:,2]-up*t,Qi[:,2])
    P[inner]=c+Qi[:,0:1]*u+Qi[:,1:2]*v+newz[:,None]*n
    print("nub",c,"verts",len(inner),"max height above fit mm",round(up.max()*1000,1),"moved",int((mask&(t>0)).sum()))
me.vertices.foreach_set("co",P.ravel().astype(np.float32)); me.update()
# drop tiny islands left behind by the wire-edge removal
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen=set(); kill=[]
for v0 in bm.verts:
    if v0.index in seen: continue
    st=[v0]; comp=[]; seen.add(v0.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            y=e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    if len(comp)<300: kill+=comp
bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(me); bm.free(); me.update(); print("tiny island verts removed",len(kill))
print("final tris",sum(len(p.vertices)-2 for p in me.polygons),"verts",len(me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
