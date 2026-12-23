# idle-stock clearance: mirrored rest-space breast shift (down/in/medial), gaussian falloff from nipple tip * breast weight
# -- in.blend out.blend mag S el az
import bpy,sys,math,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); MAG,S,EL,AZ=map(float,a[2:6])
o=bpy.data.objects["state_nude"]; me=o.data; P0=np.array([v.co[:] for v in me.vertices])
gname={g.index:g.name for g in o.vertex_groups}
jw=np.array([sum(g.weight for g in v.groups if 'breast' in gname[g.group]) for v in me.vertices])
reg=(P0[:,0]<-0.04)&(P0[:,2]>1.2)&(P0[:,2]<1.45)&(P0[:,1]<-0.15); tip=P0[np.where(reg)[0][np.argmin(P0[reg,1])]]
e,z=math.radians(EL),math.radians(AZ); dv=np.array([math.cos(e)*math.sin(z),math.cos(e)*math.cos(z),math.sin(e)])*MAG
P=P0.copy()
for s in (1,-1):
    tp=tip*np.array([s,1,1]); tv=dv*np.array([s,1,1])
    d=np.linalg.norm(P0-tp,axis=1); w=np.exp(-d**2/(2*S**2))*np.clip(jw*1.5,0,1)
    P+=w[:,None]*tv
mv=np.linalg.norm(P-P0,axis=1); print("moved >0.5mm",(mv>0.0005).sum(),"max mm",round(mv.max()*1000,1),"shift",dv.round(4))
me.vertices.foreach_set("co",P.ravel().astype(np.float32)); me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
