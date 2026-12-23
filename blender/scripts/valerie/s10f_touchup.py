# Round-3 fix 1, last pass: torso verts that selfcol.py (nearest-face test) still finds inside the arm are pushed out along the
# arm surface normal (+3 mm, 1-ring half) directly in the corrective key (posed -> rest via inverse LBS). -- in.blend keys.npz selfcol_detail.json clip out_keys.npz
import bpy,sys,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); K=np.load(a[1]); det=json.load(open(a[2]))[a[3]]; clip=a[3]
arm=bpy.data.objects["Valerie_Rig"]; body=bpy.data.objects["state_nude"]; me=body.data; sc=bpy.context.scene; N=len(me.vertices)
gname={g.index:g.name for g in body.vertex_groups}; bones=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bones)}
import scipy.sparse as sp
r=[];c=[];v=[]; dom=[]
for vx in me.vertices:
    gs=[(g.weight,gname[g.group]) for g in vx.groups]; dom.append(max(gs)[1] if gs else ""); s=sum(w for w,n in gs if n in bidx) or 1
    for w,n in gs:
        if n in bidx: r.append(vx.index); c.append(bidx[n]); v.append(w/s)
Wm=sp.csr_matrix((v,(r,c)),shape=(N,len(bones)))
ARM=np.array([any(k in d for k in ("LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand")) for d in dom])
polys=[tuple(p.vertices) for p in me.polygons]; armP=[p for p in polys if all(ARM[i] for i in p)]
nb=[[] for _ in range(N)]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
ids=list(K['ids']); E=np.zeros((N,3)); E[K['ids']]=K['B'][0]
co0=np.array([vx.co[:] for vx in me.vertices])
o=body
if me.shape_keys: o.shape_key_clear()
me.vertices.foreach_set("co",(co0+E).ravel().astype(np.float32)); me.update()
arm.animation_data.action=bpy.data.actions[clip]; add=np.zeros((N,3)); n=0
for f,dd in det.items():
    if not dd["T"]: continue
    sc.frame_set(int(f)); e=body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); Q=np.array([x.co[:] for x in m.vertices]); e.to_mesh_clear()
    Ms=np.array([[(arm.matrix_world@arm.pose.bones[b].matrix@arm.data.bones[b].matrix_local.inverted())[i][j] for i in range(3) for j in range(3)] for b in bones]); A=(Wm@Ms).reshape(N,3,3)
    t=BVHTree.FromPolygons([Vector(x) for x in Q],armP)
    for i,dep in dd["T"]:
        loc,nn,_,_=t.find_nearest(Vector(Q[i]),0.08); nrm=np.array(nn[:])
        if (Q[i]-np.array(loc[:]))@nrm>0: nrm=-nrm   # point outward from the arm (vertex is inside)
        dp=-nrm*(dep+0.003)
        for j,wt in [(i,1.0)]+[(j,0.5) for j in nb[i]]:
            dr=np.linalg.solve(A[j],dp*wt)
            if np.linalg.norm(dr)>np.linalg.norm(add[j]): add[j]=dr
        n+=1
E2=E+add; ids2=np.where(np.linalg.norm(E2,axis=1)>1e-7)[0]
print("touch-up verts",n,"max add mm",round(float(np.linalg.norm(add,axis=1).max())*1000,2))
np.savez_compressed(a[4],names=K['names'],ids=ids2,B=E2[ids2][None].astype(np.float32),nids=K['nids'],dN=K['dN'],rest=K['rest'])
