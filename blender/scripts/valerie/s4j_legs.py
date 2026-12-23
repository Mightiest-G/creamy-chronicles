# reshape lower legs to the reference back-view silhouette: per-height radial scale about each leg's slice centre (rest space)
# -- in.blend out.blend profile.json [ymix]
import bpy,sys,json,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); prof=np.array(json.load(open(a[2]))); YM=float(a[3]) if len(a)>3 else 0.8
o=bpy.data.objects["state_nude"]; me=o.data; P=np.array([v.co[:] for v in me.vertices])
gname={g.index:g.name for g in o.vertex_groups}
dom=[gname[max(v.groups,key=lambda g:g.weight).group] if v.groups else "" for v in me.vertices]
isleg=np.array([("Leg" in d) or ("Foot" in d) for d in dom])
zmin,zmax=P[:,2].min(),P[:,2].max(); H=zmax-zmin; hn=(P[:,2]-zmin)/H
ok=~np.isnan(prof[:,1]); h,r=prof[ok,0],prof[ok,2]/prof[ok,1]
# smooth ratio (gaussian over 0.015 hn), clamp, fade window
hs=np.linspace(0.05,0.45,401); rr=np.interp(hs,h,r)
k=np.exp(-((hs[:,None]-hs[None,:])/0.015)**2/2); rr=(k@rr)/k.sum(1)
LO=float(a[4]) if len(a)>4 else 0.78; rr=np.clip(rr,LO,1.10)
ss=lambda x,e0,e1: np.clip((x-e0)/(e1-e0),0,1)**2*(3-2*np.clip((x-e0)/(e1-e0),0,1))
w=ss(hs,0.10,0.13)*(1-ss(hs,0.37,0.41)); S=1+w*(rr-1)
for x in (0.12,0.15,0.16,0.18,0.2,0.22,0.25,0.28,0.31,0.33,0.36,0.39): print("hn",x,"scale",round(float(np.interp(x,hs,S)),3))
s=np.interp(hn,hs,S)
P2=P.copy(); zb=np.round((P[:,2]-zmin)/0.005).astype(int)
for side in (1,-1):
    sel=isleg&(side*P[:,0]>0.0)&(hn<0.42)&(hn>0.08)
    idx=np.where(sel)[0]; bins=np.unique(zb[idx])
    cx={};cy={}
    for b in bins:
        q=idx[zb[idx]==b]; cx[b]=(P[q,0].min()+P[q,0].max())/2; cy[b]=(P[q,1].min()+P[q,1].max())/2
    bl=np.array(sorted(bins)); X=np.array([cx[b] for b in bl]); Y=np.array([cy[b] for b in bl])
    kk=np.exp(-((bl[:,None]-bl[None,:])/3.0)**2/2); X=(kk@X)/kk.sum(1); Y=(kk@Y)/kk.sum(1)
    c_x=np.interp(zb[idx],bl,X); c_y=np.interp(zb[idx],bl,Y)
    P2[idx,0]=c_x+s[idx]*(P[idx,0]-c_x); P2[idx,1]=c_y+(1+YM*(s[idx]-1))*(P[idx,1]-c_y)
    # extra posterior-only (y>centre, body faces -Y) flattening of the low calf bulb and the back-of-knee hump
    CALF=float(a[5]) if len(a)>5 else 0; KNEE=float(a[6]) if len(a)>6 else 0; KC=float(a[7]) if len(a)>7 else 0.27
    g=lambda x,m,sd: np.exp(-((x-m)/sd)**2/2)
    fpost=1-CALF*g(hn[idx],0.17,0.022)-KNEE*g(hn[idx],KC,0.018)
    back=P2[idx,1]>c_y
    P2[idx[back],1]=c_y[back]+fpost[back]*(P2[idx[back],1]-c_y[back])
mv=np.linalg.norm(P2-P,axis=1); print("moved >0.5mm",(mv>0.0005).sum(),"max mm",round(mv.max()*1000,1))
me.vertices.foreach_set("co",P2.ravel().astype(np.float32)); me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
