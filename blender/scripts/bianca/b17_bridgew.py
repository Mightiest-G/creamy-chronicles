# B17(3): inner-thigh/knee bridge ("run perineum sheet") weight re-blend.
# Midline bridge verts were weighted to the shins (LeftLeg/RightLeg up to 0.55) + Hips up to 0.85 (B16d). Knee flex in run dragged the midline back -> one-row sharp sheet.
# New weights inside an ellipsoid around the bridge: smooth left/right gradient across x (half width XW), UpLeg vs Leg split by height above the knee, small Hips share, blended into original by falloff, then weight Laplacian.
# Args: src out [trial]   env PARAMS="XW,H,RAD,IT;..." (trial mode evaluates all, saves best)
import bpy,sys,os,json,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; o=bpy.data.objects['char_bianca_nude']; me=o.data
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; nv=len(me.vertices); VG={g.index:g.name for g in o.vertex_groups}; GI={g.name:g.index for g in o.vertex_groups}
R=np.array([v.co[:] for v in me.vertices]); E=np.array([e.vertices[:] for e in me.edges])
eye=np.zeros(nv,bool)
for p in me.polygons:
    if p.material_index==1: eye[list(p.vertices)]=True
nbr=[[] for _ in range(nv)]
for a,b in E: nbr[a].append(b); nbr[b].append(a)
PER=np.linalg.norm((R[E[:,0]]+R[E[:,1]])/2-np.array([0,0.03,0.56]),axis=1)<0.10
L0=np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1)
names=[g.name for g in o.vertex_groups]; W0=np.zeros((nv,len(names)))
for v in me.vertices:
    for g in v.groups: W0[v.index,g.group]=g.weight
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
H_,LU,RU,LL,RL=[GI['mixamorig:'+n] for n in ('Hips','LeftUpLeg','RightUpLeg','LeftLeg','RightLeg')]
C=np.array([0.0,0.03,0.555])
def build(XW,HS,RAD,IT):
    d=np.linalg.norm((R-C)/np.array([1.0,1.3,0.8]),axis=1)
    reg=(d<RAD)&~eye; wf=ss((RAD-d)/(RAD*0.45))
    t=ss((R[:,0]+XW)/(2*XW))                         # 0 right .. 1 left
    kneeL=ss((0.56-R[:,2])/0.07)*0.6                 # shin share low near knee only
    h=HS*ss(1-np.abs(R[:,0])/0.04)*ss((R[:,2]-0.50)/0.10)
    Wn=np.zeros_like(W0)
    Wn[:,H_]=h; Wn[:,LU]=t*(1-h)*(1-kneeL); Wn[:,LL]=t*(1-h)*kneeL; Wn[:,RU]=(1-t)*(1-h)*(1-kneeL); Wn[:,RL]=(1-t)*(1-h)*kneeL
    W=W0.copy(); W[reg]=W0[reg]*(1-wf[reg,None])+Wn[reg]*wf[reg,None]
    IR=np.where(reg)[0]; NB=[np.array(nbr[i]) for i in IR]
    for it in range(IT):
        avg=np.array([W[nb].mean(0) for nb in NB]); W[IR]+= (avg-W[IR])*0.5*wf[IR,None]
    W=np.where(W<0.01,0,W); W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    return W,IR
def apply(W,IR):
    for i in IR:
        v=me.vertices[int(i)]
        for g in list(v.groups):
            o.vertex_groups[g.group].remove([int(i)])
        for j in np.nonzero(W[i])[0]: o.vertex_groups[int(j)].add([int(i)],float(W[i,j]),'REPLACE')
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh(); P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def evalc():
    res={}
    for c in ('run','walk','idle'):
        a=bpy.data.actions[c]; arm.animation_data.action=a; g=0; gall=0
        for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1,1 if c!='idle' else 5):
            sc.frame_set(f); P=posed(); L=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); dl=L-L0
            g=max(g,float(dl[PER].max())); gall=max(gall,float(dl.max()))
        res[c]=(round(g*1000,1),round(gall*1000,1))
    arm.animation_data.action=None; return res
print('BASE',evalc(),flush=True)
PS=[tuple(float(x) for x in p.split(',')) for p in os.environ.get('PARAMS','0.04,0.15,0.11,30').split(';')]
best=None
for p in PS:
    W,IR=build(*p[:3],int(p[3])); apply(W,IR); r=evalc(); print('TRY',p,len(IR),r,flush=True)
    sc_=max(r['run'][0],r['walk'][0]*1.2)
    if best is None or sc_<best[0]: best=(sc_,p)
    W,IR=build(*p[:3],int(p[3])); apply(W0.copy(),IR)   # restore
print('BEST',best)
W,IR=build(*best[1][:3],int(best[1][3])); apply(W,IR)
print('FINAL',evalc())
json.dump(dict(best=best[1]),open(OUT.replace('.blend','_bridgew.json'),'w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
