# Round-2 L-hip fix, weights: after the re-embed (s6d_unfold) the formerly folded verts sit next to verts whose
# weights came from elsewhere on the fold -> jumps between neighbours stretch in walk/run. Replace the weights of the
# region's INTERIOR verts by a harmonic interpolation of the boundary weights (per group), then normalise.
# -- in out cx,cy,cz R [cx,cy,cz R ...]
import bpy,sys,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
o=bpy.data.objects["state_nude"]; me=o.data; P=np.array([v.co[:] for v in me.vertices])
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
for k in range(2,len(a),2):
    c=np.array([float(x) for x in a[k].split(",")]); R=float(a[k+1]); r=np.linalg.norm(P-c,axis=1)
    seed=int(np.argmin(r)); reg={seed}; st=[seed]
    while st:
        i=st.pop()
        for j in nb[i]:
            if j not in reg and r[j]<R: reg.add(j); st.append(j)
    inreg=np.zeros(len(P),bool); inreg[list(reg)]=True
    interior=[i for i in reg if all(inreg[j] for j in nb[i])]; idx={g:n for n,g in enumerate(interior)}
    groups=sorted({g.group for i in reg for j in [i]+nb[i] for g in me.vertices[j].groups})
    W=lambda i:{g.group:g.weight for g in me.vertices[i].groups}
    rows=[];cols=[];vals=[]; Bm=np.zeros((len(interior),len(groups))); gi={g:n for n,g in enumerate(groups)}
    for n,i in enumerate(interior):
        rows.append(n); cols.append(n); vals.append(len(nb[i]))
        for j in nb[i]:
            if j in idx: rows.append(n); cols.append(idx[j]); vals.append(-1)
            else:
                for g,w in W(j).items():
                    if g in gi: Bm[n,gi[g]]+=w
    A=sp.csc_matrix((vals,(rows,cols)),shape=(len(interior),)*2); lu=spl.splu(A)
    X=np.clip(lu.solve(Bm),0,None); X[X<1e-3]=0; X/=X.sum(1,keepdims=True)
    old=np.zeros_like(X)
    for n,i in enumerate(interior):
        for g,w in W(i).items(): old[n,gi[g]]=w
    for n,i in enumerate(interior):
        for g in groups: o.vertex_groups[g].remove([i])
        for m,g in enumerate(groups):
            if X[n,m]>0: o.vertex_groups[g].add([i],float(X[n,m]),'REPLACE')
    print("region",c,R,"interior verts reweighted",len(interior),"groups",[o.vertex_groups[g].name for g in groups],"max |dw|",round(float(np.abs(X-old).max()),3))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
