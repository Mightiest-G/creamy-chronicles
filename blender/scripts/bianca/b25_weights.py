# B25: inspect and fix arm-vs-spine weight fights at the breast-edge sails
# that tear open in aim/fire. Starts from b24 (does not use the failed morph
# close). Args: src out. Set APPLY=0 to inspect only.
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
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)
VG={g.index:g.name for g in o.vertex_groups}
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
top=np.argmax(Wgt,axis=1)
# bone name helpers
def is_arm(n):
    n=n.lower()
    return ('arm' in n or 'forearm' in n or 'hand' in n) and 'shoulder' not in n
def is_torso(n):
    n=n.lower()
    return any(s in n for s in ('spine','chest','torso','hips','pelvis','neck','shoulder'))
arm_i=[i for i,n in enumerate(bn) if is_arm(n)]
torso_i=[i for i,n in enumerate(bn) if is_torso(n)]
print('ARM bones',[bn[i] for i in arm_i])
print('TORSO bones',[bn[i] for i in torso_i][:12],'...')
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
A0=face_area(R)
pose_clip('aim',34)
P=posed()
A1=face_area(P)
ratio=np.divide(A1,np.maximum(A0,1e-12))

# worst stretch faces we already know, plus all region >3x
sail_v=set()
print('HIGH-STRETCH faces and their vert weights:')
for pi,p in enumerate(me.polygons):
    vs=list(p.vertices)
    c=R[vs].mean(0)
    if not (1.08<c[2]<1.38 and abs(c[0])<0.26): continue
    if ratio[pi]<3.0: continue
    sail_v.update(vs)
    if ratio[pi]>=5.0:
        print(f'  face {pi} r={ratio[pi]:.2f} mid {np.round(c,4)}')
        for v in vs:
            print(f'    v{v} top={bn[top[v]]} w={Wgt[v,top[v]]:.2f} arm={w_arm[v]:.2f} torso={w_torso[v]:.2f} rest {np.round(R[v],4)}')

# grow one ring (the sail neighborhood)
core=set(sail_v)
for i in list(core):
    for j in NB[i]:
        # don't swallow the whole arm: only chest-height, not far down the arm
        if 1.05<R[j,2]<1.40 and abs(R[j,0])<0.28 and R[j,1]>-0.12:
            sail_v.add(j)
print('SAIL verts',len(sail_v),'core stretch',len(core))
# weight summary
ids=np.array(sorted(sail_v))
print('sail arm-weight p50/p90/max',[round(float(x),3) for x in np.percentile(w_arm[ids],[50,90,100])])
print('sail torso-weight p50/p10/min',[round(float(x),3) for x in np.percentile(w_torso[ids],[50,10,0])])

if not APPLY:
    print('INSPECT ONLY')
    raise SystemExit(0)

# Transfer: for each sail vert, blend its weights toward the mean of nearby
# HIGH-TORSO, LOW-STRETCH neighbours (stable breast/chest skin), amount
# proportional to (arm weight * how stretchy its incident faces are).
# Do not retarget pure arm verts that are clearly on the arm (x far out and y back, or arm weight > 0.85 and away from midline chest).
vert_stretch=np.zeros(nv)
for pi,p in enumerate(me.polygons):
    for v in p.vertices:
        vert_stretch[v]=max(vert_stretch[v], ratio[pi])

Wnew=Wgt.copy()
nfix=0
for i in ids:
    # skip if almost no arm influence
    if w_arm[i]<0.08: continue
    # skip if this looks like the actual upper arm (far from chest x, high arm weight, low torso)
    if w_arm[i]>0.80 and w_torso[i]<0.15 and abs(R[i,0]-X0)>0.12:
        continue
    # donors: 2-ring neighbours with torso>arm and not super-stretched
    donors=[]
    ring=set(NB[i])
    for j in list(ring):
        ring.update(NB[j])
    for j in ring:
        if j==i: continue
        if w_torso[j]>=0.45 and w_arm[j]<=w_arm[i]-0.05 and vert_stretch[j]<3.0:
            donors.append(j)
    if not donors:
        # fallback: neighbours with higher torso than this vert
        donors=[j for j in NB[i] if w_torso[j]>w_torso[i]]
    if not donors: continue
    donor_w=Wgt[donors].mean(0)
    # blend factor: more for stretchier / more arm-heavy verts, cap 0.65
    t=0.25 + 0.40*np.clip((vert_stretch[i]-1.0)/5.0,0,1) + 0.20*np.clip(w_arm[i],0,1)
    t=float(min(t,0.70))
    Wnew[i]=(1-t)*Wgt[i] + t*donor_w
    s=Wnew[i].sum()
    if s>1e-9: Wnew[i]/=s
    nfix+=1
print('WEIGHT blended',nfix,'verts, mean L1 change',
      round(float(np.abs(Wnew-Wgt).sum(1)[ids].mean()*0.5),3),
      'max',round(float(np.abs(Wnew-Wgt).sum(1).max()*0.5),3))

# write weights back onto the object
# clear and re-assign is slow; set group weights
# First, ensure all used groups exist
# We'll iterate vertices and set group weights
for i in ids:
    if np.allclose(Wnew[i], Wgt[i]): continue
    v=me.vertices[i]
    # map existing groups
    have={VG[g.group]:g for g in v.groups}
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
            o.vertex_groups[name].add([int(i)], w, "REPLACE")

# re-pose and measure stretch
bpy.context.view_layer.update()
pose_clip('aim',34)
P2=posed()
A2=face_area(P2)
ratio2=np.divide(A2,np.maximum(A0,1e-12))
# compare region
def reg_stats(rat, tag):
    vals=[]
    for pi,p in enumerate(me.polygons):
        c=R[list(p.vertices)].mean(0)
        if 1.08<c[2]<1.38 and abs(c[0])<0.26:
            vals.append(rat[pi])
    vals=np.array(vals)
    print(tag,'p90/p99/max',[round(float(x),2) for x in np.percentile(vals,[90,99,100])],
          '>3x',int((vals>3).sum()),'>5x',int((vals>5).sum()),'slivers',int((vals<0.15).sum()))
reg_stats(ratio,'BEFORE aim')
reg_stats(ratio2,'AFTER  aim')
pose_clip('fire',4)
P3=posed(); A3=face_area(P3); ratio3=np.divide(A3,np.maximum(A0,1e-12))
# need fire before too — compute from this posed after only; before fire was similar to aim
reg_stats(ratio3,'AFTER  fire')

# renders
os.makedirs('/tmp/b25/weights',exist_ok=True)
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
def shoot(act,fr,path):
    pose_clip(act,fr)
    t=Vector((0.0,-0.02,1.22)); off=Vector((0.8,-1.2,0.15))
    cam.data.lens=40; cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sh.color_type='TEXTURE'
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)
shoot('aim',34,'/tmp/b25/weights/aim_tex_game34.png')
shoot('fire',4,'/tmp/b25/weights/fire_tex_game34.png')
shoot('idle',40,'/tmp/b25/weights/idle_tex_game34.png')

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
