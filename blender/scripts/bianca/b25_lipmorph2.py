# B25 lip close v2, from b24_final. Aggressive shortening of short-rest
# sail edges + camera-hole zipper inside the projected breast hull only.
# Additive inverse-skin into corr_aim_armpit; driven on aim AND fire.
# Does not change bind weights, Basis, corr_idle_front, or vert count.
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195
NAME='corr_aim_armpit'
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices)
sc=bpy.context.scene
R=np.array([v.co[:] for v in me.vertices],np.float64)
NB=[[] for _ in range(nv)]
edges=[]
for e in me.edges:
    a,b=int(e.vertices[0]),int(e.vertices[1])
    NB[a].append(b); NB[b].append(a)
    edges.append((a,b))
VG={g.index:g.name for g in o.vertex_groups}
bn=[b.name for b in arm.data.bones]; bidx={n:i for i,n in enumerate(bn)}
Wgt=np.zeros((nv,len(bn)))
for v in me.vertices:
    for g in v.groups:
        n=VG[g.group]
        if n in bidx: Wgt[v.index,bidx[n]]=g.weight
Wgt/=np.maximum(Wgt.sum(1,keepdims=True),1e-9)
def is_arm(n):
    n=n.lower()
    return ('arm' in n or 'forearm' in n or 'hand' in n) and 'shoulder' not in n
arm_i=[i for i,n in enumerate(bn) if is_arm(n)]
w_arm=Wgt[:,arm_i].sum(1)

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
    print('POSE',act,'f',frame,'driver',round(kb.value,3),
          'idle_front',round(me.shape_keys.key_blocks['corr_idle_front'].value,3))

def in_front_chest(c):
    return (1.08<c[2]<1.33) and (0.06<abs(c[0]-X0)<0.23) and (-0.12<c[1]<0.10)

# breast volumes (rest), left (+X) and right (-X)
def in_breast(c):
    return (1.10<c[2]<1.30) and (0.07<abs(c[0]-X0)<0.22) and (-0.11<c[1]<0.06)

breast_ids=np.where(np.array([in_breast(R[i]) for i in range(nv)]))[0]
print('breast-region verts',len(breast_ids))

def face_area(P):
    A=np.zeros(len(me.polygons))
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices)
        n=np.cross(P[vs[1]]-P[vs[0]], P[vs[2]]-P[vs[0]])
        A[pi]=0.5*np.linalg.norm(n)
    return A
A0=face_area(R)

# --- first, enable B23 morph on fire as well so both bakes see it ---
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
print('pre-keyed corr_aim_armpit on aim+fire (B23 present for both bakes)')

# camera: game34 (left 3/4) and a right 3/4 for the other breast
def ensure_cam():
    for ob in list(bpy.data.objects):
        if ob.type=='CAMERA' and ob.name!='b25c':
            try: bpy.data.objects.remove(ob, do_unlink=True)
            except: pass
    cam=bpy.data.objects.get('b25c')
    if cam is None:
        cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
        sc.collection.objects.link(cam)
    sc.camera=cam; cam.data.clip_start=0.01
    return cam
cam=ensure_cam()

def place_cam(which='L'):
    if which=='L':
        t=Vector((0.0,-0.02,1.22)); off=Vector((0.8,-1.2,0.15))
    else:
        t=Vector((-0.05,-0.02,1.22)); off=Vector((-0.8,-1.2,0.15))
    cam.data.lens=40
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()

def long_edges_of(P, rmin=2.8, rest_max=0.022):
    out=[]
    for a,b in edges:
        mid=0.5*(R[a]+R[b])
        if not in_front_chest(mid): continue
        if w_arm[a]>0.88 and w_arm[b]>0.88: continue
        l0=np.linalg.norm(R[a]-R[b])
        if l0<1e-6 or l0>rest_max: continue
        l1=np.linalg.norm(P[a]-P[b])
        r=l1/l0
        if r<rmin: continue
        out.append((a,b,r,l0,l1))
    out.sort(key=lambda t:-t[2])
    return out

def edge_stats(P, tag, rest_max=0.022):
    rs=[np.linalg.norm(P[a]-P[b])/max(np.linalg.norm(R[a]-R[b]),1e-9)
        for a,b in edges
        if in_front_chest(0.5*(R[a]+R[b]))
        and not (w_arm[a]>0.88 and w_arm[b]>0.88)
        and 1e-6<np.linalg.norm(R[a]-R[b])<=rest_max]
    rs=np.array(rs) if rs else np.array([0.0])
    print(tag,'sail-edge p90/p99/max',[round(float(x),2) for x in np.percentile(rs,[90,99,100])],
          '>2.5x',int((rs>2.5).sum()),'>4x',int((rs>4).sum()))

def build_bvh(P):
    # BVH of posed triangles
    verts=[Vector(p) for p in P]
    tris=[tuple(p.vertices) if len(p.vertices)==3 else tuple(p.vertices[:3]) for p in me.polygons]
    return BVHTree.FromPolygons(verts, tris, all_triangles=True)

def breast_hull_holes(P, which='L', W=200, H=200):
    """Count miss pixels that sit inside the 2D projection of the posed breast verts
    and have at least one body-hit neighbour. Returns (count, list of 3D pts, lip vert ids)."""
    place_cam(which)
    mw=cam.matrix_world.inverted()
    # project breast verts
    pts2=[]
    ids_side=[]
    sign=1.0 if which=='L' else -1.0
    for i in breast_ids:
        if sign*R[i,0] < sign*X0: continue  # this side only (rest x)
        # even if rest x is this side, use posed
        x,y,z=(mw @ Vector(P[i]))[:]
        if z>=0: continue
        # rough NDC-like using view frame
        pts2.append((x,y,z,i)); ids_side.append(i)
    if len(pts2)<8:
        return 0,[],[]
    # view frame at z=-1
    tr,tl,bl,br=cam.data.view_frame(scene=sc)
    # cam view_frame is in camera space at the near? actually at d=-1 typically for lens
    # use the four corners' xy at each vertex's z by scaling (corners are at a fixed z)
    # Standard: p_screen = ((x/(-z) - xmin)/(xmax-xmin))
    # Get xy range of view_frame (z is negative)
    fz=tr.z  # typically -1
    xs=[tr.x,tl.x,bl.x,br.x]; ys=[tr.y,tl.y,bl.y,br.y]
    xmin,xmax=min(xs),max(xs); ymin,ymax=min(ys),max(ys)
    def to_px(x,y,z):
        s=-fz/z
        u=(x*s-xmin)/(xmax-xmin)
        v=(y*s-ymin)/(ymax-ymin)
        return u*(W-1), (1-v)*(H-1)
    pix=[]
    for x,y,z,i in pts2:
        px,py=to_px(x,y,z)
        pix.append((px,py))
    pix=np.array(pix)
    # 2D bbox of this breast, padded
    pad=8
    x0=max(0,int(pix[:,0].min())-pad); x1=min(W-1,int(pix[:,0].max())+pad)
    y0=max(0,int(pix[:,1].min())-pad); y1=min(H-1,int(pix[:,1].max())+pad)
    # hull-ish: keep pixels within 12 px of any projected breast vert (cheap soft hull)
    bvh=build_bvh(P)
    cam_loc=cam.matrix_world.translation
    # precompute ray origins/dirs for the grid
    hit=np.zeros((H,W),bool)
    miss=np.zeros((H,W),bool)
    hit_p=np.zeros((H,W,3))
    for py in range(y0,y1+1):
        for px in range(x0,x1+1):
            # skip if far from any breast projection
            d2=((pix[:,0]-px)**2+(pix[:,1]-py)**2).min()
            if d2>14*14: continue
            # pixel -> world ray
            u=px/(W-1); v=1-py/(H-1)
            # point on view frame in cam space
            p_cam=Vector((xmin+u*(xmax-xmin), ymin+v*(ymax-ymin), fz))
            p_w=cam.matrix_world @ p_cam
            direc=(p_w-cam_loc).normalized()
            loc,nrm,idx,dist=bvh.ray_cast(cam_loc, direc, 4.0)
            if loc is None:
                miss[py,px]=True
            else:
                hit[py,px]=True
                hit_p[py,px]=np.array(loc)
    # hole = miss with a hit neighbour
    hole=np.zeros((H,W),bool)
    for py in range(y0,y1+1):
        for px in range(x0,x1+1):
            if not miss[py,px]: continue
            nb=False
            for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):
                yy,xx=py+dy,px+dx
                if 0<=yy<H and 0<=xx<W and hit[yy,xx]:
                    nb=True; break
            if nb: hole[py,px]=True
    hpts=[]
    lip=set()
    for py,px in zip(*np.where(hole)):
        # estimate 3D as mean of neighbour hits
        acc=[]; 
        for dy,dx in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)):
            yy,xx=py+dy,px+dx
            if 0<=yy<H and 0<=xx<W and hit[yy,xx]:
                acc.append(hit_p[yy,xx])
        if not acc: continue
        pt=np.mean(acc,0)
        hpts.append(pt)
        # nearby breast-side verts
        d=np.linalg.norm(P[breast_ids]-pt,axis=1)
        near=breast_ids[d<0.030]
        for i in near: lip.add(int(i))
    print(f'  {which} breast-hull hole px {int(hole.sum())} pts {len(hpts)} lip verts {len(lip)} bbox {x0,y0,x1,y1}')
    return int(hole.sum()), hpts, list(lip)

def close_lips(P, tag):
    Q=P.copy()
    moved=set()
    # 1) aggressive edge shorten
    for it in range(10):
        le=long_edges_of(Q, rmin=2.2, rest_max=0.022)
        n_this=0
        for a,b,r,l0,l1 in le:
            target=max(1.25*l0, 0.006)
            cur=np.linalg.norm(Q[a]-Q[b])
            excess=cur-target
            if excess<=0.0008: continue
            if w_arm[a]>=w_arm[b]+0.03:
                lead,lag=a,b
            elif w_arm[b]>=w_arm[a]+0.03:
                lead,lag=b,a
            else:
                mid=0.5*(Q[a]+Q[b])
                frac=min(0.55, excess/max(cur,1e-9)*0.7)
                Q[a]=Q[a]+(mid-Q[a])*frac
                Q[b]=Q[b]+(mid-Q[b])*frac
                moved.add(a); moved.add(b); n_this+=1
                continue
            direction=Q[lead]-Q[lag]
            ln=np.linalg.norm(direction)
            if ln<1e-9: continue
            step=min(0.80*excess, 0.018)
            Q[lag]=Q[lag]+direction/ln*step
            # also move lead a little toward lag so the arm lip doesn't stay put if the lag can't reach
            Q[lead]=Q[lead]-direction/ln*min(0.25*step, 0.006)
            moved.add(int(lag)); moved.add(int(lead)); n_this+=1
        # very light laplacian, only to kill spikes
        if moved and it%2==1:
            ids=list(moved)
            avg=np.array([Q[NB[i]].mean(0) if NB[i] else Q[i] for i in ids])
            Q[ids]+=0.12*(avg-Q[ids])
        print(f'  {tag} edge-iter {it} closed {n_this} moved {len(moved)}')
        if n_this==0: break
    # 2) zipper camera holes on both breasts
    for which in ('L','R'):
        n,hpts,lip=breast_hull_holes(Q, which)
        if not hpts: continue
        Hpts=np.array(hpts)
        # for each hole point, pull the 6 nearest region verts toward their centroid
        # (and slightly toward the hole point from both sides, closing the gap)
        cand=np.array(sorted(set(lip)|moved|set(breast_ids)),dtype=int)
        for pt in Hpts:
            d=np.linalg.norm(Q[cand]-pt,axis=1)
            k=np.argsort(d)[:6]
            if d[k[0]]>0.035: continue
            ids=cand[k]
            c=Q[ids].mean(0)
            # move them toward centroid (closes a split) 35%
            for i in ids:
                Q[i]=Q[i]+(c-Q[i])*0.35
                moved.add(int(i))
        print(f'  {tag} zipper {which} used {len(hpts)} hole pts')
    # re-measure holes
    for which in ('L','R'):
        breast_hull_holes(Q, which)
    d=np.linalg.norm(Q-P,axis=1)
    print(f'  {tag} posed move mm max/mean',round(float(d.max())*1000,2),
          round(float(d[d>1e-6].mean())*1000,2) if (d>1e-6).any() else 0,
          'n',int((d>1e-6).sum()))
    return Q, np.where(d>1e-6)[0]

# bake
Drs=[]
for act,fr in (('aim',34),('fire',4)):
    pose_clip(act,fr)
    P=posed()
    print(f'BEFORE {act}:')
    le=long_edges_of(P)
    print('  long sail edges',len(le),'max r',round(le[0][2],2) if le else 0)
    for a,b,r,l0,l1 in le[:6]:
        print(f'    e {a}-{b} r={r:.2f} rest={l0*1000:.1f} pose={l1*1000:.1f} arm {w_arm[a]:.2f}/{w_arm[b]:.2f}')
    edge_stats(P,f'BEFORE {act}')
    for which in ('L','R'):
        breast_hull_holes(P, which)
    Q,moved=close_lips(P, act)
    edge_stats(Q,f'CLOSED {act} pre-skin')
    Dp=Q-P
    Dr=np.zeros((nv,3))
    if len(moved):
        M3=skin3(moved)
        try:
            Dr[moved]=np.linalg.solve(M3,Dp[moved][...,None])[...,0]
        except np.linalg.LinAlgError:
            for k,i in enumerate(moved):
                try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
                except np.linalg.LinAlgError: pass
    nrm=np.linalg.norm(Dr,axis=1)
    print('  rest-space mm max/mean',round(float(nrm.max())*1000,2),
          round(float(nrm[moved].mean())*1000,2) if len(moved) else 0)
    Drs.append(Dr)

# prefer the larger per-vert delta (union of aim and fire closes) rather than a diluted mean
K=np.zeros((nv,3))
for i in range(nv):
    a,b=Drs[0][i],Drs[1][i]
    K[i]=a if np.linalg.norm(a)>=np.linalg.norm(b) else b
nrm=np.linalg.norm(K,axis=1)
cap=0.035
over=nrm>cap
if over.any():
    K[over]*=(cap/nrm[over])[:,None]
    print('CAPPED',int(over.sum()),'verts to 35 mm')
print('UNION rest mm max',round(float(np.linalg.norm(K,axis=1).max())*1000,2),
      'verts',int((np.linalg.norm(K,axis=1)>1e-5).sum()))

kb=me.shape_keys.key_blocks[NAME]
old=np.array([v.co[:] for v in kb.data],np.float64)
kb.data.foreach_set('co', (old+K).ravel())
# drivers already keyed; rebuild SUM driver to be safe
if me.shape_keys.animation_data:
    for d in list(me.shape_keys.animation_data.drivers):
        if d.data_path==kb.path_from_id('value'):
            me.shape_keys.animation_data.drivers.remove(d)
fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
for m in list(fc.modifiers): fc.modifiers.remove(m)
var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'
var.targets[0].id=arm; var.targets[0].data_path='pose.bones["weapon_r"]["%s"]'%NAME
print('driver rebuilt, shape additive applied')

for act,fr in (('aim',34),('fire',4),('idle',40)):
    pose_clip(act,fr)
    P2=posed()
    print(f'AFTER {act}:')
    edge_stats(P2,f'AFTER {act}')
    if act!='idle':
        for which in ('L','R'):
            breast_hull_holes(P2, which)

print('VERT',nv,'faces',len(me.polygons))

os.makedirs('/tmp/b25/lipmorph2',exist_ok=True)
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sc.render.resolution_x=800; sc.render.resolution_y=800
def shoot(act,fr,path, which='L', zoom=False):
    pose_clip(act,fr)
    if zoom:
        t=Vector((0.05,-0.14,1.20)); off=Vector((0.35,-0.45,0.08)); cam.data.lens=50
        cam.location=t+off
        cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    else:
        place_cam(which)
    sh.color_type='TEXTURE'
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)
shoot('aim',34,'/tmp/b25/lipmorph2/aim_tex_game34.png','L')
shoot('fire',4,'/tmp/b25/lipmorph2/fire_tex_game34.png','L')
shoot('idle',40,'/tmp/b25/lipmorph2/idle_tex_game34.png','L')
shoot('aim',34,'/tmp/b25/lipmorph2/aim_tex_campR.png','R')
shoot('fire',4,'/tmp/b25/lipmorph2/fire_tex_campR.png','R')
shoot('aim',34,'/tmp/b25/lipmorph2/aim_tex_zoomL.png','L',zoom=True)
shoot('fire',4,'/tmp/b25/lipmorph2/fire_tex_zoomL.png','L',zoom=True)

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
