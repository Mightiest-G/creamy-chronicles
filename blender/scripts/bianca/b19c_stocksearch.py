# B19 step 3: as b18e_idlesearch plus vertical offset vt (along rifle 'up') and roll about the barrel; cost targets palmR 15-17 mm with forearm gap >= 5 mm.
# B18 step 5 (from b17_idlesearch): idle stock search targeting a 6-8 mm gap off the forearms (signed, parity inside test), other body depth <= 2 mm.
# B17 step 1c: rifle offset search with exact ray-parity inside test (forearm counts as body; hand surfaces excluded). Used for idle.
# Rigid B in the weapon_r frame: yaw/pitch about the mean right palm + slide along barrel + lateral. Writes clip entry into a stock json.
# Args: blend stock.json clip   env GRID=[[yaw range],[pitch range],[slides],[laterals]]
import bpy,sys,json,itertools,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial.transform import Rotation as Rot
from scipy.spatial import cKDTree
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); SJ=A[1]; CL=A[2]
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; rif=bpy.data.objects['prop_bianca_rifle']; me=body.data
VG={g.index:g.name for g in body.vertex_groups}
HV=np.array([sum(g.weight for g in v.groups if 'Hand' in VG[g.group])>0.5 for v in me.vertices])
def palm(s): return np.array([v.index for v in me.vertices if sum(g.weight for g in v.groups if VG[g.group]=='mixamorig:'+s+'Hand')>0.6])
PR,PL=palm('Right'),palm('Left'); FA=np.array([sum(g.weight for g in v.groups if 'ForeArm' in VG[g.group])>0.5 for v in me.vertices]); polyv=[list(p.vertices) for p in me.polygons]; PH=np.array([HV[p].mean()>0.5 for p in polyv]); PF=np.array([FA[p].mean()>0.5 for p in polyv])
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; wb=arm.pose.bones['weapon_r']
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
sc.frame_set(1); bpy.context.view_layer.update()
Lw=arm.matrix_world@wb.matrix; RV=np.array([(Lw.inverted()@rif.matrix_world@v.co)[:] for v in rif.data.vertices])
c0=RV.mean(0); U,S,Vt=np.linalg.svd(RV-c0,full_matrices=False); ax,up,lat=Vt
rk=cKDTree(RV)
a=bpy.data.actions[CL]; arm.animation_data.action=a; f0,f1=int(a.frame_range[0]),int(a.frame_range[1])
FR=sorted(set([f0,(f0+f1)//3,2*(f0+f1)//3,f1]))
DIRS=(Vector((0,0,1)),Vector((0.3,1,0.2)).normalized(),Vector((-1,0.1,-0.3)).normalized())
frames=[]
for f in FR:
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
    P=np.array([v.co[:] for v in m.vertices]); be.to_mesh_clear()
    wbm=wb.matrix@wb.matrix_basis.inverted(); L=np.array(arm.matrix_world@wbm); Mb=np.array(body.matrix_world)
    T=np.linalg.inv(Mb)@L
    bt=BVHTree.FromPolygons([Vector(p) for p in P],polyv)
    pr=(np.linalg.inv(T)@np.append(P[PR].mean(0),1))[:3]; pl=(np.linalg.inv(T)@np.append(P[PL].mean(0),1))[:3]
    frames.append((T,bt,pr,pl))
piv=np.mean([x[2] for x in frames],0)
sub=RV[::25]
def inside(bt,w):
    v=0
    for dv in DIRS:
        o=w.copy(); k=0
        for _ in range(30):
            h=bt.ray_cast(o,dv)
            if h[0] is None: break
            k+=1; o=h[0]+dv*1e-5
        v+=k%2
    return v>=2
def ev(p,pts=sub):
    yaw,pitch,sl,lx=p[:4]; vt=p[4] if len(p)>4 else 0.0; rl=p[5] if len(p)>5 else 0.0
    R=Rot.from_rotvec(np.radians(yaw)*up).as_matrix()@Rot.from_rotvec(np.radians(pitch)*lat).as_matrix()@Rot.from_rotvec(np.radians(rl)*ax).as_matrix(); t=piv+sl*ax+lx*lat+vt*up-R@piv
    Q=pts@R.T+t; dep=0; dR=[]; dL=[]; clr=1.0
    for T,bt,pr,pl in frames:
        W=Q@T[:3,:3].T+T[:3,3]
        for w in W:
            w=Vector(w); loc,n,i,dist=bt.find_nearest(w)
            if dist>0.06 or PH[i]: continue
            ins=inside(bt,w) if dist<0.03 else False
            if PF[i]:
                sd=-dist if ins else dist
                clr=min(clr,sd)
            elif ins and dist>dep: dep=dist
        for pc,LL in ((pr,dR),(pl,dL)): LL.append(rk.query(R.T@(pc-t))[0])
    ev.clr=clr
    return dep,max(dR),max(dL),R,t
def cost(p):
    dep,dR,dL,_,_=ev(p); c=ev.clr
    return 100*max(0,dep-0.002)+300*max(0,float(os.environ.get("CLO","0.0055"))-c)+200*max(0,abs(dR-float(os.environ.get("PT","0.016")))-0.001)+100*max(0,dL-float(os.environ.get("LT","0.012")))+0.0005*(abs(p[0]+14)+abs(p[1]))
base=ev((-14,0,0.0,-0.0415)); print('B18 dep',round(base[0]*1000,1),'forearm clr',round(ev.clr*1000,1),'R',round(base[1]*1000,1),'L',round(base[2]*1000,1),flush=True)
G=json.loads(os.environ.get("GRID","[[-12,13,4],[-12,13,4],[-0.03,0.0,0.03],[-0.015,0.0,0.015]]"))
cand=list(itertools.product(range(*G[0]),range(*G[1]),G[2],G[3],G[4] if len(G)>4 else [0.0],G[5] if len(G)>5 else [0]))
S=sorted([(cost(p),p) for p in cand]); print('COARSE',S[:3],flush=True)
for _,p0 in (S[:2] if not os.environ.get("NOREF") else []):
    for p in itertools.product(range(p0[0]-2,p0[0]+3,2),range(p0[1]-2,p0[1]+3,2),(p0[2]-0.005,p0[2],p0[2]+0.005),(p0[3]-0.0025,p0[3],p0[3]+0.0025),(p0[4]-0.003,p0[4],p0[4]+0.003),(p0[5]-3,p0[5],p0[5]+3)):
        S.append((cost(p),p))
S.sort(); p=S[0][1]; dep,dR,dL,R,t=ev(p,RV[::7])
M=np.eye(4); M[:3,:3]=R; M[:3,3]=t
print('BEST',p,'forearm clr',round(ev.clr*1000,1),'dep',round(dep*1000,1),'R',round(dR*1000,1),'L',round(dL*1000,1),flush=True)
J=json.load(open(SJ)) if os.path.exists(SJ) else {}
J[CL]=dict(yaw=p[0],pitch=p[1],slide=p[2],lateral=p[3],vt=p[4],roll=p[5],depth_mm=round(dep*1000,1),palmR_mm=round(dR*1000,1),palmL_mm=round(dL*1000,1),
  base=dict(depth_mm=round(base[0]*1000,1),palmR_mm=round(base[1]*1000,1),palmL_mm=round(base[2]*1000,1)),M=M.tolist(),forearm_clear_mm=round(ev.clr*1000,1),method='B18: parity; forearm gap target 6-8 mm; other body depth')
json.dump(J,open(SJ,'w'),indent=1)
