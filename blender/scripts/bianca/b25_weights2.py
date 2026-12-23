# B25 pass 2: equalize weights only on the long front-chest edges that
# open the aim/fire breast-edge tear. The first pass (b25a_wts) blended
# sail verts toward TORSO donors and made the hole worse — discarded.
# Here, lagging (lower-arm) endpoints inherit the leading (higher-arm)
# endpoint's weights so both lips of a stretched edge move together.
# Source: b24_final.blend. Args: src out.
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
APPLY=os.environ.get('APPLY','1')=='1'
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices],np.float64)
NB=[[] for _ in range(nv)]
edges=[]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)
    edges.append((int(a),int(b)))
VG={g.index:g.name for g in o.vertex_groups}
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
top=np.argmax(Wgt,axis=1)
def is_arm(n):
    n=n.lower()
    return ('arm' in n or 'forearm' in n or 'hand' in n) and 'shoulder' not in n
def is_torso(n):
    n=n.lower()
    return any(s in n for s in ('spine','chest','torso','hips','pelvis','neck','shoulder'))
arm_i=[i for i,n in enumerate(bn) if is_arm(n)]
torso_i=[i for i,n in enumerate(bn) if is_torso(n)]
w_arm=Wgt[:,arm_i].sum(1)
w_torso=Wgt[:,torso_i].sum(1)

def pose_clip(act,frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    bpy.context.scene.frame_set(int(frame)); bpy.context.view_layer.update()
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def face_area(P):
    A=np.zeros(len(me.polygons))
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        n=np.cross(P[vs[1]]-P[vs[0]], P[vs[2]]-P[vs[0]])
        A[pi]=0.5*np.linalg.norm(n)
    return A
def in_front_chest(c):
    # front / side chest-breast, not the back, not deep down the arm
    return (1.10<c[2]<1.32) and (0.07<abs(c[0]-X0)<0.22) and (c[1]>-0.10)

A0=face_area(R)
pose_clip('aim',34)
P=posed()
A1=face_area(P)
ratio=np.divide(A1,np.maximum(A0,1e-12))

# long edges in the front-chest region
print('LONG front-chest edges in aim:')
long_edges=[]
for a,b in edges:
    mid=0.5*(R[a]+R[b])
    if not in_front_chest(mid): continue
    l0=np.linalg.norm(R[a]-R[b])
    if l0<1e-6: continue
    l1=np.linalg.norm(P[a]-P[b])
    r=l1/l0
    if r<2.5 and l1<0.020: continue
    if r<2.5: continue
    long_edges.append((a,b,r,l0,l1,mid))
long_edges.sort(key=lambda t:-t[2])
print('  count',len(long_edges),'max ratio',round(long_edges[0][2],2) if long_edges else 0)
for a,b,r,l0,l1,mid in long_edges[:25]:
    print(f'  e {a}-{b} r={r:.2f} rest={l0*1000:.1f}mm pose={l1*1000:.1f}mm mid {np.round(mid,4)}')
    for v in (a,b):
        print(f'    v{v} top={bn[top[v]]} arm={w_arm[v]:.2f} torso={w_torso[v]:.2f} rest {np.round(R[v],4)} pose {np.round(P[v],4)}')

# also list high area-stretch faces in the same tight region
print('HIGH area-stretch faces in tight region:')
for pi,p in enumerate(me.polygons):
    vs=list(p.vertices)
    c=R[vs].mean(0)
    if not in_front_chest(c): continue
    if ratio[pi]<3.0: continue
    print(f'  face {pi} r={ratio[pi]:.2f} mid {np.round(c,4)} verts {vs}')
    for v in vs:
        print(f'    v{v} top={bn[top[v]]} arm={w_arm[v]:.2f} torso={w_torso[v]:.2f}')

# verts to fix: lagging endpoints of long edges, plus lagging verts of high-stretch faces
Wnew=Wgt.copy()
touched=set()
def blend_lag_to_lead(lag, lead, t, why):
    t=float(np.clip(t,0,0.75))
    if lag==lead or t<0.05: return
    # do not pull a nearly-pure arm vert off the arm
    if w_arm[lag]>0.85 and w_torso[lag]<0.12: return
    Wnew[lag]=(1-t)*Wnew[lag] + t*Wgt[lead]
    s=Wnew[lag].sum()
    if s>1e-9: Wnew[lag]/=s
    touched.add(int(lag))
    print(f'  BLEND v{lag}->v{lead} t={t:.2f} {why} arm {w_arm[lag]:.2f}->{Wnew[lag,arm_i].sum():.2f}')

if APPLY:
    for a,b,r,l0,l1,mid in long_edges:
        if w_arm[a]>=w_arm[b]+0.05:
            lead,lag=a,b
        elif w_arm[b]>=w_arm[a]+0.05:
            lead,lag=b,a
        else:
            # similar arm weights: equalize both toward the mean to kill shear
            mean=0.5*(Wgt[a]+Wgt[b])
            t=float(np.clip((r-2.5)/6.0,0.20,0.50))
            for v in (a,b):
                if w_arm[v]>0.85 and w_torso[v]<0.12: continue
                Wnew[v]=(1-t)*Wnew[v] + t*mean
                s=Wnew[v].sum()
                if s>1e-9: Wnew[v]/=s
                touched.add(int(v))
            print(f'  MEAN e {a}-{b} t={t:.2f} r={r:.2f}')
            continue
        t=0.30 + 0.35*np.clip((r-2.5)/6.0,0,1)
        blend_lag_to_lead(lag, lead, t, f'long-edge r={r:.2f}')
    # also equalize high-stretch faces in the tight region
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        c=R[vs].mean(0)
        if not in_front_chest(c) or ratio[pi]<3.5: continue
        arms=w_arm[vs]
        lead=vs[int(np.argmax(arms))]
        lag_t=0.25 + 0.30*np.clip((ratio[pi]-3.5)/8.0,0,1)
        for v in vs:
            if v==lead: continue
            if arms[vs.index(v)]+0.04>=arms[vs.index(lead)] and ratio[pi]<8:
                # close already; light mean only if very stretchy handled above
                continue
            blend_lag_to_lead(int(v), int(lead), lag_t, f'face {pi} r={ratio[pi]:.2f}')
    print('WEIGHT2 touched',len(touched),'verts, mean L1',
          round(float(np.abs(Wnew-Wgt).sum(1)[list(touched)].mean()*0.5),3) if touched else 0,
          'max',round(float(np.abs(Wnew-Wgt).sum(1).max()*0.5),3))
    # write back
    for i in sorted(touched):
        if np.allclose(Wnew[i], Wgt[i]): continue
        have={VG[g.group]:g for g in me.vertices[i].groups}
        for bi,name in enumerate(bn):
            w=float(Wnew[i,bi])
            if w<1e-5:
                if name in have:
                    try: o.vertex_groups[name].remove([int(i)])
                    except RuntimeError: pass
                continue
            if name in have:
                have[name].weight=w
            else:
                o.vertex_groups[name].add([int(i)], w, 'REPLACE')
    bpy.context.view_layer.update()

def reg_stats(rat, tag):
    vals=[]
    for pi,p in enumerate(me.polygons):
        c=R[list(p.vertices)].mean(0)
        if in_front_chest(c):
            vals.append(rat[pi])
    vals=np.array(vals) if len(vals) else np.array([0.0])
    print(tag,'p90/p99/max',[round(float(x),2) for x in np.percentile(vals,[90,99,100])],
          '>3x',int((vals>3).sum()),'>5x',int((vals>5).sum()),'slivers',int((vals<0.15).sum()))

def edge_stats(P, tag):
    rs=[]
    for a,b in edges:
        mid=0.5*(R[a]+R[b])
        if not in_front_chest(mid): continue
        l0=np.linalg.norm(R[a]-R[b])
        if l0<1e-6: continue
        rs.append(np.linalg.norm(P[a]-P[b])/l0)
    rs=np.array(rs) if rs else np.array([0.0])
    print(tag,'edge p90/p99/max',[round(float(x),2) for x in np.percentile(rs,[90,99,100])],
          '>2.5x',int((rs>2.5).sum()),'>4x',int((rs>4).sum()))

reg_stats(ratio,'BEFORE aim area')
edge_stats(P,'BEFORE aim')
if APPLY:
    pose_clip('aim',34); P2=posed(); A2=face_area(P2)
    ratio2=np.divide(A2,np.maximum(A0,1e-12))
    reg_stats(ratio2,'AFTER  aim area')
    edge_stats(P2,'AFTER  aim')
    pose_clip('fire',4); P3=posed(); A3=face_area(P3)
    ratio3=np.divide(A3,np.maximum(A0,1e-12))
    reg_stats(ratio3,'AFTER  fire area')
    edge_stats(P3,'AFTER  fire')
    pose_clip('idle',40); P4=posed(); A4=face_area(P4)
    ratio4=np.divide(A4,np.maximum(A0,1e-12))
    reg_stats(ratio4,'AFTER  idle area')
    edge_stats(P4,'AFTER  idle')

os.makedirs('/tmp/b25/weights2',exist_ok=True)
sc=bpy.context.scene
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)
cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sc.render.resolution_x=800; sc.render.resolution_y=800
def shoot(act,fr,path, target=(0.0,-0.02,1.22), off=(0.8,-1.2,0.15), lens=40):
    pose_clip(act,fr)
    t=Vector(target); cam.data.lens=lens; cam.location=Vector(target)+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sh.color_type='TEXTURE'
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)
if APPLY or True:
    shoot('aim',34,'/tmp/b25/weights2/aim_tex_game34.png')
    shoot('fire',4,'/tmp/b25/weights2/fire_tex_game34.png')
    shoot('idle',40,'/tmp/b25/weights2/idle_tex_game34.png')
    # her right breast (camp from her right, -X)
    shoot('aim',34,'/tmp/b25/weights2/aim_tex_campR.png',
          target=(-0.05,-0.02,1.22), off=(-0.8,-1.2,0.15), lens=40)
    shoot('fire',4,'/tmp/b25/weights2/fire_tex_campR.png',
          target=(-0.05,-0.02,1.22), off=(-0.8,-1.2,0.15), lens=40)

if APPLY:
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print('SAVED',OUT)
else:
    print('INSPECT ONLY, not saved')
