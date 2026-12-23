# soften nipple projection symmetrically: -- in.blend out.blend zone factor
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); Z=float(a[2]); F=float(a[3])
o=bpy.data.objects["state_nude"]; me=o.data; P=np.array([v.co[:] for v in me.vertices])
for s in (1,-1):
    reg=(s*P[:,0]>0.04)&(P[:,2]>1.2)&(P[:,2]<1.45)&(P[:,1]<-0.15)
    i=np.where(reg)[0][np.argmin(P[reg,1])]; tip=P[i].copy(); print("tip",s,tip)
    d=np.linalg.norm(P-tip,axis=1); m=(d<0.05)&(P[:,1]<tip[1]+Z)
    y0=tip[1]+Z; t=np.clip(1-d/0.05,0,1)  # radial falloff
    P[m,1]=P[m,1]+(y0-P[m,1])*(1-F)*t[m]
me.vertices.foreach_set("co",P.ravel().astype(np.float32)); me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
