# B24 step 1: close the visible idle inner-thigh cave (the black horizontal
# slit under the groin overhang in idle_clay_crease / zoom_inner_thigh).
# Uses the diagnosis crease camera, back-projects the dark slit pixels, and
# pushes the cavity back wall toward the lip plane while easing the upper
# and lower lips together. Basis / rest gap / slit chain / vertex count
# unchanged. Additive inverse-skinned delta on corr_idle_front only.
# Args: src out
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195
SLIT=set(range(33465,33482))
W=H=800
# PIL-space bbox of the black slit in /tmp/b24/diag/idle_clay_crease.png
HOLE=tuple(int(x) for x in os.environ.get('HOLE','286,353,358,374').split(','))  # x0,y0,x1,y1 inclusive, y from top
SIDE=os.environ.get('SIDE','')  # 'R' => x<X0 only, 'L' => x>X0 only
CAPM=float(os.environ.get('CAP','0.012'))
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices); npoly0=len(me.polygons)
sc=bpy.context.scene
R=np.array([v.co[:] for v in me.vertices],np.float64)
NB=[[] for _ in range(nv)]
for e in me.edges:
    a,b=e.vertices; NB[a].append(b); NB[b].append(a)
side=np.sign(R[:,0]-X0); side[side==0]=1
SN=[[j for j in NB[i] if side[j]==side[i] or side[i]==0] for i in range(nv)]
VG={g.index:g.name for g in o.vertex_groups}
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)

def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',Wgt[ids],Ms)
def gap_mm(P,z,half=0.008):
    sl=(np.abs(R[:,2]-z)<half)
    L=P[sl&(R[:,0]>X0)]; Rr=P[sl&(R[:,0]<X0)]
    if not len(L) or not len(Rr): return None
    d=1e9
    for p in L:
        dd=np.linalg.norm(Rr-p,axis=1).min()
        if dd<d: d=dd
    return d*1000

for t in arm.animation_data.nla_tracks: t.mute=True
arm.animation_data.action=bpy.data.actions['idle']
sc.frame_set(40); bpy.context.view_layer.update()
kb=me.shape_keys.key_blocks['corr_idle_front']
print('IDLE driver',round(kb.value,3))
P=posed()
print('GAP idle-posed mm',[round(gap_mm(P,z),1) for z in (0.66,0.64,0.60,0.58,0.56)])

# exact diagnosis crease camera
reg=(np.abs(R[:,0]-X0)<0.08)&(R[:,2]>0.52)&(R[:,2]<0.70)&(R[:,1]<0.06)
tx=float(P[reg,0].mean())
tgt=Vector((tx, -0.02, 0.64)); off=Vector((0.0,-0.55,0.05))
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)
cam=bpy.data.objects.new('b24c', bpy.data.cameras.new('b24c'))
sc.collection.objects.link(cam); sc.camera=cam
cam.data.clip_start=0.01; cam.data.lens=70
cam.location=tgt+off
cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.resolution_x=W; sc.render.resolution_y=H
bpy.context.view_layer.update()
print('CAM loc',tuple(round(x,4) for x in cam.location),'tgt',tuple(round(x,4) for x in tgt))

# project all verts
sx=np.full(nv,np.nan); sy=np.full(nv,np.nan); depth=np.full(nv,np.nan)
cam_loc=np.array(cam.location)
for i in range(nv):
    co=world_to_camera_view(sc,cam,Vector(P[i]))
    sx[i]=co.x*W
    sy[i]=(1.0-co.y)*H  # PIL y, top=0
    depth[i]=co.z  # camera-space view depth (positive in front)
# in front of cam, on screen
onscreen=(sx>=-20)&(sx<W+20)&(sy>=-20)&(sy<H+20)&(depth>0)

x0,y0,x1,y1=HOLE
# bands
in_hole=onscreen&(sx>=x0-4)&(sx<=x1+4)&(sy>=y0-2)&(sy<=y1+2)
# slightly tighter for "inside the slit"
in_slit=onscreen&(sx>=x0-1)&(sx<=x1+1)&(sy>=y0-1)&(sy<=y1+1)
upper=onscreen&(sx>=x0-6)&(sx<=x1+6)&(sy>=y0-28)&(sy<=y0-1)
lower=onscreen&(sx>=x0-6)&(sx<=x1+6)&(sy>=y1+1)&(sy<=y1+28)
# keep only junction-height verts (don't pick belly or far thigh)
upper&=(R[:,2]>0.64)&(R[:,2]<0.76)&(R[:,1]<0.05)
lower&=(R[:,2]>0.58)&(R[:,2]<0.72)&(R[:,1]<0.05)
in_hole&=(R[:,2]>0.60)&(R[:,2]<0.76)
print('PROJ hole/slit/upper/lower',int(in_hole.sum()),int(in_slit.sum()),int(upper.sum()),int(lower.sum()))
if upper.any():
    print('UPPER n',int(upper.sum()),'depth p50',round(float(np.median(depth[upper])),4),
          'z rest',np.round([R[upper,2].min(),R[upper,2].max()],3),'posed z',np.round([P[upper,2].min(),P[upper,2].max()],3),
          'posed y',np.round([P[upper,1].min(),P[upper,1].max()],3))
if lower.any():
    print('LOWER n',int(lower.sum()),'depth p50',round(float(np.median(depth[lower])),4),
          'z rest',np.round([R[lower,2].min(),R[lower,2].max()],3),'posed z',np.round([P[lower,2].min(),P[lower,2].max()],3),
          'posed y',np.round([P[lower,1].min(),P[lower,1].max()],3))

# raycast dark-slit pixels to measure cave depth
faces=[tuple(p.vertices) for p in me.polygons]
bvh=BVHTree.FromPolygons([tuple(p) for p in P], faces, epsilon=0.0)
tr,tl,bl,br=cam.data.view_frame(scene=sc)
# view_frame is in camera local space
mw=np.array(cam.matrix_world)
origin=np.array(cam.location)
hits_d=[]; hit_pts=[]
miss=0
for py in range(y0,y1+1):
    for px in range(x0,x1+1):
        su=(px+0.5)/W
        sv=1.0-(py+0.5)/H  # bottom-origin
        # interpolate bl--br (x) and bl--tl (y)
        vec=bl + (br-bl)*su + (tl-bl)*sv
        world=np.array(cam.matrix_world @ vec)
        direc=world-origin
        nrm=np.linalg.norm(direc)
        if nrm<1e-9: continue
        direc=direc/nrm
        hit=bvh.ray_cast(Vector(origin), Vector(direc), 2.0)
        if not hit or hit[0] is None:
            miss+=1; continue
        loc,hn,fi,dist=hit
        hits_d.append(float(dist)); hit_pts.append(np.array(loc))
print('RAY hits',len(hits_d),'misses',miss,
      'dist mm p10/p50/p90/max',[round(float(x)*1000,1) for x in np.percentile(hits_d,[10,50,90,100])] if hits_d else None)

# lip plane depth: median of upper+lower
lip=upper|lower
if not lip.any():
    print('NO LIP verts — abort'); raise SystemExit(1)
lip_depth=float(np.median(depth[lip]))
print('LIP depth median',round(lip_depth,4),'upper',round(float(np.median(depth[upper])),4) if upper.any() else None,
      'lower',round(float(np.median(depth[lower])),4) if lower.any() else None)
# back = in the opening and deeper than the lips (further into the scene)
# world_to_camera_view z is typically distance along view; larger = farther
back=in_hole & (depth>lip_depth+0.003)
print('BACK n',int(back.sum()),'depth p50/max',
      [round(float(x),4) for x in (np.median(depth[back]), depth[back].max())] if back.any() else None)

# view direction (camera -> target): into the scene
view=np.array(tgt-cam.location); view/=np.linalg.norm(view)
# "up" in the image ~ world Z-ish but use camera Y
cam_up=np.array(cam.matrix_world.to_3x3() @ Vector((0,1,0)))
cam_up/=np.linalg.norm(cam_up)
print('view',np.round(view,3),'cam_up',np.round(cam_up,3))

# expand lip bands — previous 3+8 verts were too few to close a see-through slit
upper=onscreen&(sx>=x0-10)&(sx<=x1+10)&(sy>=y0-40)&(sy<=y0+4)
lower=onscreen&(sx>=x0-10)&(sx<=x1+10)&(sy>=y1-4)&(sy<=y1+45)
upper&=(R[:,2]>0.64)&(R[:,2]<0.76)&(R[:,1]<0.06)
lower&=(R[:,2]>0.58)&(R[:,2]<0.72)&(R[:,1]<0.08)
# also grab verts whose projection is near a missed pixel
# (filled below after we list miss points)

# missed-ray points at the lip plane (these are the see-through hole)
miss_pts=[]
# re-walk the bbox for misses
for py in range(y0,y1+1):
    for px in range(x0,x1+1):
        su=(px+0.5)/W; sv=1.0-(py+0.5)/H
        vec=bl+(br-bl)*su+(tl-bl)*sv
        world=np.array(cam.matrix_world @ vec)
        direc=world-origin; nrm=np.linalg.norm(direc)
        if nrm<1e-9: continue
        direc=direc/nrm
        hit=bvh.ray_cast(Vector(origin), Vector(direc), 2.0)
        if not hit or hit[0] is None:
            miss_pts.append(origin+direc* (lip_depth if lip_depth>0.1 else 0.55))
print('MISS pts',len(miss_pts))
miss_pts=np.array(miss_pts) if miss_pts else np.zeros((0,3))

# build weights
w=np.zeros(nv)
near_slit=(np.abs(R[:,0]-X0)<0.004)&(R[:,2]>0.655)&(R[:,2]<0.70)&(R[:,1]>-0.05)
if back.any():
    dd=np.clip((depth-lip_depth-0.002)/0.015,0,1)
    w[back]=np.maximum(w[back], 0.5+0.5*dd[back])
if upper.any():
    w[upper]=np.maximum(w[upper], 0.85)
if lower.any():
    w[lower]=np.maximum(w[lower], 1.00)
# verts close in 3D to any miss point (the actual hole lips)
if len(miss_pts):
    # only consider junction verts
    cand=np.where((R[:,2]>0.58)&(R[:,2]<0.76)&(R[:,1]<0.08)&onscreen)[0]
    for i in cand:
        d=np.linalg.norm(P[i]-miss_pts,axis=1).min()
        if d<0.025:
            w[i]=max(w[i], float(np.clip((0.025-d)/0.015,0.3,1.0)))
for i in SLIT:
    w[i]=0
w[near_slit]=0
if SIDE=='R':
    w[R[:,0]>=X0]=0
elif SIDE=='L':
    w[R[:,0]<=X0]=0
core=np.where(w>0.05)[0]
halo=set()
for i in core:
    for j in NB[i]:
        if w[j]==0 and j not in SLIT and not near_slit[j]:
            if 0.58<R[j,2]<0.76 and R[j,1]<0.08:
                halo.add(j)
for j in halo:
    w[j]=max(w[j],0.30)
ids=np.where(w>0.05)[0]
print('MOVE n',len(ids),'back',int(back.sum()),'upper',int(upper.sum()),'lower',int(lower.sum()),
      'halo',len(halo),'w max',round(float(w.max()),3),
      'sides L',int((R[ids,0]>X0).sum()),'R',int((R[ids,0]<X0).sum()))

Q=P.copy()
# 1) push deeper verts toward the camera down to the lip plane
far=ids[depth[ids]>lip_depth+0.002]
if len(far):
    extra=np.clip(depth[far]-(lip_depth+0.001), 0, 0.018)
    Q[far]=Q[far] + (-view)*(extra*w[far])[:,None]
# 2) close lips along cam_up: lower up, upper down. Leave a ~2 mm crease.
if upper.any() and lower.any():
    cu=P[upper].mean(0); cl=P[lower].mean(0)
    sep=cu-cl
    gap_h=float(np.dot(sep, cam_up))
    print('LIP 3D sep mm',round(float(np.linalg.norm(sep))*1000,1),'along cam_up mm',round(gap_h*1000,1))
    leave=0.0020
    if abs(gap_h)>leave:
        close=abs(gap_h)-leave
        sign=1.0 if gap_h>0 else -1.0
        Q[np.where(upper)[0]]=Q[np.where(upper)[0]] + (-cam_up*sign)*(close*0.45*w[upper])[:,None]
        Q[np.where(lower)[0]]=Q[np.where(lower)[0]] + ( cam_up*sign)*(close*0.80*w[lower])[:,None]
# 3) pull nearest lip verts toward each miss point so the opening is covered
if len(miss_pts) and upper.any() and lower.any():
    uids=np.where(upper)[0]; lids=np.where(lower)[0]
    n_pull=0
    for mp in miss_pts[::3]:  # subsample, dense already
        iu=uids[np.linalg.norm(Q[uids]-mp,axis=1).argmin()]
        il=lids[np.linalg.norm(Q[lids]-mp,axis=1).argmin()]
        # move each 70% of the way to the miss point, weighted
        Q[iu]=Q[iu]+(mp-Q[iu])*(0.55*w[iu])
        Q[il]=Q[il]+(mp-Q[il])*(0.70*w[il])
        n_pull+=1
    print('pulled toward miss pts',n_pull)
# light same-side smooth (don't undo the close)
for _ in range(3):
    avg=np.array([Q[SN[i]].mean(0) if SN[i] else Q[i] for i in ids])
    Q[ids]+=0.25*(avg-Q[ids])*(w[ids,None])
# clamp toward other thigh
inward=-side[ids]*(Q[ids,0]-P[ids,0])
cap=0.0012
over=inward>cap
if over.any():
    Q[ids[over],0]=P[ids[over],0]+(-side[ids[over]])*cap
# cap 12 mm
mag=np.linalg.norm(Q-P,axis=1)
hitm=mag>CAPM
Q[hitm]=P[hitm]+(Q[hitm]-P[hitm])*(CAPM/mag[hitm])[:,None]
Q[list(SLIT)]=P[list(SLIT)]
Q[near_slit]=P[near_slit]
Dp=Q-P
print('posed move mm max/mean',round(float(np.linalg.norm(Dp,axis=1).max())*1000,2),
      round(float(np.linalg.norm(Dp[ids],axis=1).mean())*1000,2) if len(ids) else 0,
      'moved',int((np.linalg.norm(Dp,axis=1)>1e-5).sum()),'inward-clamped',int(over.sum()))
if np.linalg.norm(Dp,axis=1).max()<5e-5:
    print('NO MOVE — abort'); raise SystemExit(1)

moved_ids=np.where(np.linalg.norm(Dp,axis=1)>1e-6)[0]
M3=skin3(moved_ids)
Dr=np.zeros((nv,3))
try:
    Dr[moved_ids]=np.linalg.solve(M3,Dp[moved_ids][...,None])[...,0]
except np.linalg.LinAlgError:
    for k,i in enumerate(moved_ids):
        try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
        except np.linalg.LinAlgError: pass
print('rest-space additive mm max/mean',round(float(np.linalg.norm(Dr,axis=1).max())*1000,2),
      round(float(np.linalg.norm(Dr[moved_ids],axis=1).mean())*1000,2))

B=np.array([v.co[:] for v in me.shape_keys.key_blocks['Basis'].data],np.float64)
K=np.array([v.co[:] for v in kb.data],np.float64)
Dlt=(K+Dr)-B
for _ in range(3):
    new=Dlt.copy()
    for i in moved_ids:
        if SN[i]:
            new[i]=0.75*Dlt[i]+0.25*Dlt[SN[i]].mean(0)
    Dlt=new
for i in SLIT:
    Dlt[i]=(K-B)[i]
Dlt[near_slit]=(K-B)[near_slit]
kb.data.foreach_set('co', (B+Dlt).ravel())
bpy.context.view_layer.update()

P2=posed()
print('GAP after idle-posed mm',[round(gap_mm(P2,z),1) for z in (0.66,0.64,0.60,0.58,0.56)])
print('VERTS',len(me.vertices),'FACES',len(me.polygons),'delta',len(me.vertices)-nv,len(me.polygons)-npoly0)

# re-raycast the same pixels
faces=[tuple(p.vertices) for p in me.polygons]
bvh2=BVHTree.FromPolygons([tuple(p) for p in P2], faces, epsilon=0.0)
# keep camera
hits2=[]; miss2=0
for py in range(y0,y1+1):
    for px in range(x0,x1+1):
        su=(px+0.5)/W; sv=1.0-(py+0.5)/H
        vec=bl+(br-bl)*su+(tl-bl)*sv
        world=np.array(cam.matrix_world @ vec)
        direc=world-origin; direc=direc/np.linalg.norm(direc)
        hit=bvh2.ray_cast(Vector(origin), Vector(direc), 2.0)
        if not hit or hit[0] is None:
            miss2+=1; continue
        hits2.append(float(hit[3]))
print('AFTER RAY hits',len(hits2),'misses',miss2,
      'dist mm p10/p50/p90/max',[round(float(x)*1000,1) for x in np.percentile(hits2,[10,50,90,100])] if hits2 else None)

os.makedirs('/tmp/b24/pitfix',exist_ok=True)
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sc.render.resolution_x=W; sc.render.resolution_y=H
def shoot(tex, path, target=None, offset=None, lens=70):
    sh.color_type='TEXTURE' if tex else 'SINGLE'
    if not tex: sh.single_color=(0.8,0.62,0.5)
    if target is not None:
        t=Vector(target); cam.location=t+Vector(offset)
        cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)
# same crease camera (already set)
shoot(False,'/tmp/b24/pitfix/idle_clay_crease.png')
shoot(True, '/tmp/b24/pitfix/idle_tex_crease.png')
# 3/4 closeup near the hole (use a projected hole centroid in 3D)
# reuse original cam after
shoot(False,'/tmp/b24/pitfix/idle_clay_34.png', (tx,-0.03,0.67), (0.22,-0.42,0.10), 55)
shoot(True, '/tmp/b24/pitfix/idle_tex_34.png', (tx,-0.03,0.67), (0.22,-0.42,0.10), 55)
# reset crease cam not needed after save
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
