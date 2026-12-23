# Round-3 fix 1 helper: breast "compression" field in rest space: verts weighted to jiggle_breast_L/R move toward the
# bone head (chest-wall side) by (1-s)*w_jiggle (projection scale s), optional lift. Baked into the base mesh of a TEMP blend
# (for solving/evaluating) and saved as npz delta.  -- in.blend out.blend s [lift_m] [out.npz]
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); s=float(a[2]); lift=float(a[3]) if len(a)>3 else 0.0
o=bpy.data.objects["state_nude"]; me=o.data; arm=bpy.data.objects["Valerie_Rig"]; g={x.index:x.name for x in o.vertex_groups}
P=np.array([v.co[:] for v in me.vertices]); D=np.zeros_like(P)
for side in "LR":
    h=np.array((arm.matrix_world@arm.data.bones["jiggle_breast_"+side].head_local)[:])
    w=np.zeros(len(P))
    for v in me.vertices:
        for x in v.groups:
            if g[x.group]=="jiggle_breast_"+side: w[v.index]=x.weight
    D+=((h-P)*(1-s)+np.array([0,0,lift]))*w[:,None]
P2=P+D; me.vertices.foreach_set("co",P2.ravel().astype(np.float32)); me.update()
print("max move mm",round(float(np.linalg.norm(D,axis=1).max())*1000,1),"verts",int((np.abs(D).sum(1)>0).sum()))
if len(a)>4: np.save(a[4],D.astype(np.float32))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
