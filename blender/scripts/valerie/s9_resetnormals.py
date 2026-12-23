# reset custom split normals to geometric where the mesh was moved vs a reference blend (fade over 2 rings): -- in ref out [thr_mm]
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]; thr=float(a[3])/1000 if len(a)>3 else 0.0002
bpy.ops.wm.open_mainfile(filepath=a[1]); R=np.array([v.co[:] for v in bpy.data.objects["state_nude"].data.vertices])
bpy.ops.wm.open_mainfile(filepath=a[0]); me=bpy.data.objects["state_nude"].data
P=np.array([v.co[:] for v in me.vertices]); w=(np.linalg.norm(P-R,axis=1)>thr).astype(float)
nb=[[] for _ in P]
for e in me.edges: x,y=e.vertices; nb[x].append(y); nb[y].append(x)
for _ in range(2): w=np.maximum(w,np.array([max([w[j] for j in nb[i]]+[0])*0.5 for i in range(len(P))]))
old=np.array([l.vector[:] for l in me.corner_normals]); vn=np.array([v.normal[:] for v in me.vertices]); lv=np.array([l.vertex_index for l in me.loops])
ww=w[lv][:,None]; new=old*(1-ww)+vn[lv]*ww; new/=np.linalg.norm(new,axis=1,keepdims=True)
me.normals_split_custom_set([tuple(x) for x in new]); me.update()
print("moved verts",int((np.linalg.norm(P-R,axis=1)>thr).sum()),"loops reset (w>0)",int((ww[:,0]>0).sum()))
bpy.ops.wm.save_as_mainfile(filepath=a[2])
