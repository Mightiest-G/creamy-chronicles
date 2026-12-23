# B25: close the aim/fire see-through hole at the upper/outer breast edge.
# The 3 shells are body + two eyeballs, not a breast shell. The hole is the
# same body shell pulling apart under arm-vs-spine weights when the arm is
# raised (visible as lavender sky triangles in game). Bounded posed-space
# close + stretch relax, inverse-skinned into corr_aim_armpit, driven on
# aim AND fire. Basis, pit (corr_idle_front), rest gap, vert count unchanged.
# Args: src out
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195
NAME='corr_aim_armpit'
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices); npoly0=len(me.polygons)
sc=bpy.context.scene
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

def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def skin3(ids):
    Ms=np.array([np.array(arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted())[:3,:3] for n in bn])
    return np.einsum('vb,bij->vij',Wgt[ids],Ms)
def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    sc.frame_set(int(frame))
    bpy.context.view_layer.update()
    kb=me.shape_keys.key_blocks[NAME]
    print('POSE',act,'f',frame,'driver',round(kb.value,3))

# region: breast / armpit / upper chest, not head, not far back
reg=(R[:,2]>1.08)&(R[:,2]<1.38)&(np.abs(R[:,0])<0.26)&(R[:,1]>-0.12)&(R[:,1]<0.10)
print('REG verts',int(reg.sum()))
reg_ids=np.where(reg)[0]

# camera matching the game34 view where the hole is obvious
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)
cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
def place_game34():
    t=Vector((0.0,-0.02,1.22)); off=Vector((0.8,-1.2,0.15))
    cam.data.lens=40; cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()

faces=[tuple(p.vertices) for p in me.polygons]
def face_area(P):
    A=np.zeros(len(me.polygons))
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        n=np.cross(P[vs[1]]-P[vs[0]], P[vs[2]]-P[vs[0]])
        A[pi]=0.5*np.linalg.norm(n)
    return A
A0=face_area(R)

def hole_and_stretch(P, W=160, H=160):
    """Return (weights on verts, hole miss count, stretch face ids)."""
    bvh=BVHTree.FromPolygons([tuple(p) for p in P], faces, epsilon=0.0)
    place_game34()
    tr,tl,bl,br=cam.data.view_frame(scene=sc)
    origin=np.array(cam.location)
    # raster
    hit_fi=np.full((H,W),-1,np.int32); hit_d=np.zeros((H,W)); hit_loc=np.zeros((H,W,3))
    dirs=np.zeros((H,W,3))
    for py in range(H):
        for px in range(W):
            su=(px+0.5)/W; sv=1.0-(py+0.5)/H
            vec=bl+(br-bl)*su+(tl-bl)*sv
            world=np.array(cam.matrix_world @ vec)
            direc=world-origin; nrm=np.linalg.norm(direc)
            if nrm<1e-12: continue
            direc=direc/nrm; dirs[py,px]=direc
            hit=bvh.ray_cast(Vector(origin), Vector(direc), 8.0)
            if hit and hit[0] is not None and hit[2] is not None:
                hit_fi[py,px]=int(hit[2]); hit_d[py,px]=float(hit[3]); hit_loc[py,px]=np.array(hit[0])
    # hole = miss whose 4-neighbour hits the BODY (not rifle — we only have body mesh in this bvh, rifle is a separate object, good)
    miss=(hit_fi<0)
    hole=np.zeros((H,W),bool)
    for py,px in zip(*np.where(miss)):
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            ny,nx=py+dy,px+dx
            if 0<=ny<H and 0<=nx<W and hit_fi[ny,nx]>=0:
                # neighbour hit should be in the chest/breast z band
                loc=hit_loc[ny,nx]
                if 1.05<loc[2]<1.45 and abs(loc[0])<0.35:
                    hole[py,px]=True
                    break
    # depths of neighbouring hits, to place a close-target
    hole_pts=[]; hole_n=int(hole.sum())
    w=np.zeros(nv)
    for py,px in zip(*np.where(hole)):
        depths=[]; locs=[]
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
            ny,nx=py+dy,px+dx
            if 0<=ny<H and 0<=nx<W and hit_fi[ny,nx]>=0:
                depths.append(hit_d[ny,nx]); locs.append(hit_loc[ny,nx])
        if not depths: continue
        d=float(np.median(depths))
        pt=origin+dirs[py,px]*d
        hole_pts.append(pt)
        # weight nearby region verts
        dist=np.linalg.norm(P[reg_ids]-pt,axis=1)
        near=dist<0.035  # 35 mm
        if near.any():
            ww=np.clip((0.035-dist[near])/0.035,0,1)
            ids=reg_ids[near]
            w[ids]=np.maximum(w[ids], ww)
    # stretch faces in the region
    A1=face_area(P)
    ratio=np.divide(A1, np.maximum(A0,1e-12))
    stretch_ids=[]
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        if not any(reg[v] for v in vs): continue
        if ratio[pi]>3.0 or ratio[pi]<0.15:
            stretch_ids.append(pi)
            for v in vs:
                # stronger on more extreme stretch
                if ratio[pi]>3:
                    w[v]=max(w[v], float(np.clip((ratio[pi]-3.0)/6.0,0.25,1.0)))
                else:
                    w[v]=max(w[v], 0.4)
    print('  hole px',hole_n,'stretch faces',len(stretch_ids),'move verts',int((w>0.05).sum()),
          'w max',round(float(w.max()),3),'hole_pts',len(hole_pts))
    return w, hole_n, stretch_ids, hole_pts, ratio

def close_pose(P, w, hole_pts, ratio):
    ids=np.where(w>0.05)[0]
    Q=P.copy()
    if not len(ids):
        return Q
    # 1) pull verts toward nearby hole-rim targets (median of nearby hole pts and nearby unmoved skin)
    if hole_pts:
        Hpts=np.array(hole_pts)
        # for each weighted vert, move toward the local surface implied by OTHER verts
        # also contract toward the centroid of hole pts in a small radius, but along the
        # plane, to close the opening: move toward the nearest hole-pt, then a bit past
        # into the flesh? Better: move toward the mean of neighbours that are more
        # "inside" (closer to the breast volume / away from the camera).
        pass
    # Laplacian relax (all neighbours) on weighted verts — reduces sails
    for _ in range(14):
        avg=np.array([Q[NB[i]].mean(0) if NB[i] else Q[i] for i in ids])
        Q[ids]+=0.50*(avg-Q[ids])*(w[ids,None])
    # 2) if we still have hole pts, pull the nearest verts slightly toward each other
    #    across the hole: for each hole pt, find 2 closest region verts and pull together
    if hole_pts:
        Hpts=np.array(hole_pts)
        for pt in Hpts[::2]:
            d=np.linalg.norm(Q[ids]-pt,axis=1)
            if len(ids)<2: break
            k=np.argsort(d)[:4]
            # pull those 4 toward their centroid
            c=Q[ids[k]].mean(0)
            for j in k:
                Q[ids[j]]=Q[ids[j]]+(c-Q[ids[j]])*(0.35*w[ids[j]])
    # cap 18 mm (sails can be large)
    mag=np.linalg.norm(Q-P,axis=1)
    cap=0.018
    hit=mag>cap
    Q[hit]=P[hit]+(Q[hit]-P[hit])*(cap/mag[hit])[:,None]
    # don't let a vert wander far in rest-z (keep the fix local in body space)
    # already limited by w support
    print('  posed move mm max/mean',round(float(np.linalg.norm((Q-P)[ids],axis=1).max())*1000,2) if len(ids) else 0,
          round(float(np.linalg.norm((Q-P)[ids],axis=1).mean())*1000,2) if len(ids) else 0,
          'moved',int((np.linalg.norm(Q-P,axis=1)>1e-5).sum()))
    return Q

# bake from aim and fire, mean the rest-space deltas
Drs=[]
hole_before={}
for act,fr in (('aim',34),('fire',4)):
    pose_clip(act,fr)
    P=posed()
    w,hole_n,st_ids,hpts,ratio=hole_and_stretch(P)
    hole_before[act]=hole_n
    Q=close_pose(P,w,hpts,ratio)
    Dp=Q-P
    moved=np.where(np.linalg.norm(Dp,axis=1)>1e-6)[0]
    if not len(moved):
        print('  no move on',act); Drs.append(np.zeros((nv,3))); continue
    M3=skin3(moved)
    Dr=np.zeros((nv,3))
    try:
        Dr[moved]=np.linalg.solve(M3,Dp[moved][...,None])[...,0]
    except np.linalg.LinAlgError:
        for k,i in enumerate(moved):
            try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
            except np.linalg.LinAlgError: pass
    print('  rest-space additive mm max/mean',round(float(np.linalg.norm(Dr,axis=1).max())*1000,2),
          round(float(np.linalg.norm(Dr[moved],axis=1).mean())*1000,2))
    Drs.append(Dr)

# mean of aim and fire rest deltas (both arm-up poses are similar)
K=np.mean(Drs,0)
print('MEAN rest mm max',round(float(np.linalg.norm(K,axis=1).max())*1000,2),
      'verts',int((np.linalg.norm(K,axis=1)>1e-5).sum()))

# apply ADDITIVELY to existing corr_aim_armpit (keep B23 work, add the hole close)
kb=me.shape_keys.key_blocks[NAME]
B=np.array([v.co[:] for v in me.shape_keys.key_blocks['Basis'].data],np.float64)
old=np.array([v.co[:] for v in kb.data],np.float64)
kb.data.foreach_set('co', (old+K).ravel())
# drive on aim AND fire
PB=arm.pose.bones['weapon_r']
path='pose.bones["weapon_r"]["%s"]'%NAME
for act in bpy.data.actions:
    if act.name not in ('idle','walk','run','aim','fire'): continue
    fc=act.fcurves.find(path)
    if fc: act.fcurves.remove(fc)
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
    val=1.0 if act.name in ('aim','fire') else 0.0
    fc=act.fcurves.new(path,action_group='weapon_r'); fc.keyframe_points.add(2)
    for k,f in enumerate((f0,f1)):
        kp=fc.keyframe_points[k]; kp.co=(f,val); kp.interpolation='LINEAR'
    print('KEYS',NAME,act.name,'val',val)
# ensure driver still SUM from the prop
if me.shape_keys.animation_data:
    for d in list(me.shape_keys.animation_data.drivers):
        if d.data_path==kb.path_from_id('value'):
            me.shape_keys.animation_data.drivers.remove(d)
fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
for m in list(fc.modifiers): fc.modifiers.remove(m)
var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'
var.targets[0].id_type='OBJECT'; var.targets[0].id=arm; var.targets[0].data_path=path

# re-measure holes and render
os.makedirs('/tmp/b25/aimclose',exist_ok=True)
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sh.show_backface_culling=False
sc.render.resolution_x=800; sc.render.resolution_y=800
def shoot(tex, path):
    # game34 already placed by hole_and_stretch or we place
    place_game34()
    sh.color_type='TEXTURE' if tex else 'SINGLE'
    if not tex: sh.single_color=(0.8,0.62,0.5)
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)

for act,fr in (('aim',34),('fire',4)):
    pose_clip(act,fr)
    P2=posed()
    w2,hole2,st2,hpts2,ratio2=hole_and_stretch(P2)
    print(f'AFTER {act} hole px {hole_before[act]} -> {hole2}  stretch faces now {len(st2)}')
    # region stretch stats
    ids=reg_ids
    # face ratios in region
    A1=face_area(P2)
    rats=[]
    for pi,p in enumerate(me.polygons):
        if any(reg[v] for v in p.vertices):
            rats.append(A1[pi]/max(A0[pi],1e-12))
    rats=np.array(rats)
    print(f'AFTER {act} stretch p90/p99/max',[round(float(x),2) for x in np.percentile(rats,[90,99,100])])
    shoot(True, f'/tmp/b25/aimclose/{act}_tex_game34.png')
    shoot(False,f'/tmp/b25/aimclose/{act}_clay_game34.png')

print('VERTS',len(me.vertices),'FACES',len(me.polygons),'delta',len(me.vertices)-nv,len(me.polygons)-npoly0)
# rest gap sanity: go to rest and print (gap helper uses rest coords only)
def gap_at(z,half=0.008):
    sl=(np.abs(R[:,2]-z)<half)
    L=R[sl&(R[:,0]>X0)]; Rr=R[sl&(R[:,0]<X0)]
    if not len(L) or not len(Rr): return None
    d=1e9
    for p in L:
        dd=np.linalg.norm(Rr-p,axis=1).min()
        if dd<d: d=dd
    return d*1000
print('REST GAP mm (basis unchanged)',[round(gap_at(z),1) for z in (0.66,0.64,0.60,0.58,0.56)])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
