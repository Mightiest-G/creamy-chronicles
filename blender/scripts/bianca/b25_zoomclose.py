# B25: close only the interior see-through holes visible in the zoom/game34
# renders (alpha-0 blobs not connected to the frame border). From b24_final.
# Inverse-skin additive into corr_aim_armpit; drive aim AND fire.
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import deque
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
NAME='corr_aim_armpit'
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices); sc=bpy.context.scene
R=np.array([v.co[:] for v in me.vertices],np.float64)
NB=[[] for _ in range(nv)]
for e in me.edges:
    a,b=int(e.vertices[0]),int(e.vertices[1]); NB[a].append(b); NB[b].append(a)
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
    sc.frame_set(int(frame)); bpy.context.view_layer.update()
    print('POSE',act,'f',frame,'aimcorr',round(me.shape_keys.key_blocks[NAME].value,3),
          'idle_front',round(me.shape_keys.key_blocks['corr_idle_front'].value,3))

# key fire=1 as well so B23 is on for both bakes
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
print('keyed aim+fire')

# camera + transparent film
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        try: bpy.data.objects.remove(ob, do_unlink=True)
        except: pass
cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=False; sh.show_specular_highlight=False
sh.color_type='TEXTURE'
sc.render.film_transparent=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.resolution_x=700; sc.render.resolution_y=700
sc.render.resolution_percentage=100
OUTDIR='/tmp/b25/zoomclose'; os.makedirs(OUTDIR,exist_ok=True)

CAMS={
    'game34': dict(target=(0.0,-0.02,1.22), off=(0.8,-1.2,0.15), lens=40),
    'zoomL':  dict(target=(0.05,-0.14,1.20), off=(0.35,-0.45,0.08), lens=50),
    'campR':  dict(target=(-0.05,-0.02,1.22), off=(-0.8,-1.2,0.15), lens=40),
}
def place(name):
    c=CAMS[name]; t=Vector(c['target']); cam.data.lens=c['lens']
    cam.location=t+Vector(c['off'])
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()

def render_path(path):
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    return path

def load_rgba(path):
    img=bpy.data.images.load(path, check_existing=False)
    w,h=img.size
    px=np.array(img.pixels[:],dtype=np.float32).reshape(h,w,4)
    bpy.data.images.remove(img)
    return px  # origin bottom-left, matches Blender

def interior_holes(px):
    H,W=px.shape[:2]
    miss=px[:,:,3]<0.5
    vis=np.zeros((H,W),bool)
    q=deque()
    # flood from border misses
    for x in range(W):
        if miss[0,x]: q.append((0,x))
        if miss[H-1,x]: q.append((H-1,x))
    for y in range(H):
        if miss[y,0]: q.append((y,0))
        if miss[y,W-1]: q.append((y,W-1))
    while q:
        y,x=q.popleft()
        if vis[y,x]: continue
        if not miss[y,x]: continue
        vis[y,x]=True
        if y>0: q.append((y-1,x))
        if y<H-1: q.append((y+1,x))
        if x>0: q.append((y,x-1))
        if x<W-1: q.append((y,x+1))
    interior=miss & ~vis
    return interior

def view_frame_helpers():
    tr,tl,bl,br=cam.data.view_frame(scene=sc)
    xs=[tr.x,tl.x,bl.x,br.x]; ys=[tr.y,tl.y,bl.y,br.y]
    return min(xs),max(xs),min(ys),max(ys),tr.z, cam.matrix_world.copy(), cam.matrix_world.translation.copy()

def pixel_ray(px,py,W,H,xmin,xmax,ymin,ymax,fz,mw,cam_loc):
    # px,py in image space with origin bottom-left (same as Blender pixels)
    u=px/(W-1); v=py/(H-1)
    p_cam=Vector((xmin+u*(xmax-xmin), ymin+v*(ymax-ymin), fz))
    p_w=mw @ p_cam
    direc=(p_w-cam_loc).normalized()
    return cam_loc, direc

def build_bvh(P):
    verts=[Vector(p) for p in P]
    tris=[tuple(p.vertices) if len(p.vertices)==3 else tuple(p.vertices[:3]) for p in me.polygons]
    return BVHTree.FromPolygons(verts, tris, all_triangles=True)

def analyze(P, camname, tag):
    place(camname)
    path=f'{OUTDIR}/{tag}_{camname}.png'
    render_path(path)
    px=load_rgba(path)
    H,W=px.shape[:2]
    inter=interior_holes(px)
    n=int(inter.sum())
    print(f'  HOLE {tag} {camname} interior px {n}')
    # debug overlay: copy, paint interior holes magenta
    ov=px.copy(); ov[inter]= (1,0,1,1)
    # write overlay via blender image
    ovpath=f'{OUTDIR}/{tag}_{camname}_holes.png'
    img=bpy.data.images.new(f'ov_{tag}_{camname}',W,H,alpha=True)
    img.pixels=ov.reshape(-1).tolist()
    img.filepath_raw=ovpath; img.file_format='PNG'; img.save()
    bpy.data.images.remove(img)
    if n==0:
        return n,[],[]
    xmin,xmax,ymin,ymax,fz,mw,cloc=view_frame_helpers()
    bvh=build_bvh(P)
    # boundary hit points of each hole pixel's opaque neighbours
    hpts=[]
    ys,xs=np.where(inter)
    for y,x in zip(ys,xs):
        acc=[]
        for dy,dx in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)):
            yy,xx=y+dy,x+dx
            if 0<=yy<H and 0<=xx<W and not inter[yy,xx] and px[yy,xx,3]>=0.5:
                orig,dire=pixel_ray(xx,yy,W,H,xmin,xmax,ymin,ymax,fz,mw,cloc)
                loc,nrm,idx,dist=bvh.ray_cast(orig, dire, 4.0)
                if loc is not None:
                    acc.append(np.array(loc))
        if acc:
            hpts.append(np.mean(acc,0))
    lip=set()
    if hpts:
        Hpts=np.array(hpts)
        # only consider verts reasonably in the chest/breast (not rifle, not legs)
        cand=np.where((R[:,2]>1.05)&(R[:,2]<1.36)&(np.abs(R[:,0])<0.28)&(R[:,1]>-0.14)&(R[:,1]<0.12))[0]
        for pt in Hpts:
            d=np.linalg.norm(P[cand]-pt,axis=1)
            for i in cand[d<0.028]:
                lip.add(int(i))
    print(f'    3d hole pts {len(hpts)} lip verts {len(lip)}')
    return n,hpts,list(lip)

def close_from_holes(Q, hpts, lip, max_step=0.012):
    if not hpts or not lip: return Q,set()
    moved=set()
    ids=np.array(lip,dtype=int)
    for pt in hpts:
        d=np.linalg.norm(Q[ids]-pt,axis=1)
        k=np.argsort(d)
        k=k[d[k]<0.030][:8]
        if len(k)<2: continue
        sel=ids[k]
        c=Q[sel].mean(0)
        # collapse toward centroid, cap
        for i in sel:
            delta=c-Q[i]
            ln=np.linalg.norm(delta)
            if ln<1e-6: continue
            step=min(0.40*ln, max_step)
            Q[i]=Q[i]+delta/ln*step
            moved.add(int(i))
    # very light laplacian on moved
    if moved:
        ii=list(moved)
        avg=np.array([Q[NB[i]].mean(0) if NB[i] else Q[i] for i in ii])
        Q[ii]+=0.10*(avg-Q[ii])
    return Q,moved

# bake per clip
Drs=[]
os.makedirs(OUTDIR,exist_ok=True)
for act,fr in (('aim',34),('fire',4)):
    pose_clip(act,fr)
    P=posed()
    print(f'BEFORE {act}')
    all_hpts=[]; all_lip=set(); counts={}
    for cn in ('zoomL','game34','campR'):
        n,hpts,lip=analyze(P,cn,f'before_{act}')
        counts[cn]=n
        all_hpts.extend(hpts); all_lip.update(lip)
    Q=P.copy()
    moved=set()
    # 3 posed-space iterations: close, (the next analyze uses Q via a temp pose? 
    # We cannot easily re-deform the mesh without writing a shape. Instead iterate
    # on Q and recast holes using BVH of Q + the last render only on iter 0.
    # For iters 1-2, re-apply close on the same hole pts (they shrink).
    for it in range(4):
        Q,mv=close_from_holes(Q, all_hpts, list(all_lip), max_step=0.010)
        moved |= mv
        print(f'  close iter {it} moved {len(mv)} cumulative {len(moved)}')
        if not mv: break
        # refresh hole pts toward new lip centroid so later iters keep closing
        if all_hpts and moved:
            ids=np.array(list(all_lip),dtype=int)
            new_pts=[]
            for pt in all_hpts:
                d=np.linalg.norm(Q[ids]-pt,axis=1)
                k=np.argsort(d)[:6]
                new_pts.append(Q[ids[k]].mean(0))
            all_hpts=new_pts
    d=np.linalg.norm(Q-P,axis=1)
    print(f'  posed move mm max/mean',round(float(d.max())*1000,2),
          round(float(d[d>1e-6].mean())*1000,2) if (d>1e-6).any() else 0,'n',int((d>1e-6).sum()))
    Dp=Q-P
    Dr=np.zeros((nv,3))
    mid=np.where(d>1e-6)[0]
    if len(mid):
        M3=skin3(mid)
        try:
            Dr[mid]=np.linalg.solve(M3,Dp[mid][...,None])[...,0]
        except np.linalg.LinAlgError:
            for k,i in enumerate(mid):
                try: Dr[i]=np.linalg.solve(M3[k]+1e-8*np.eye(3),Dp[i])
                except np.linalg.LinAlgError: pass
    nrm=np.linalg.norm(Dr,axis=1)
    print('  rest mm max/mean',round(float(nrm.max())*1000,2),
          round(float(nrm[mid].mean())*1000,2) if len(mid) else 0)
    Drs.append(Dr)

# union of aim/fire deltas
K=np.zeros((nv,3))
for i in range(nv):
    a,b=Drs[0][i],Drs[1][i]
    K[i]=a if np.linalg.norm(a)>=np.linalg.norm(b) else b
nrm=np.linalg.norm(K,axis=1)
cap=0.020
over=nrm>cap
if over.any():
    K[over]*=(cap/nrm[over])[:,None]
    print('CAPPED',int(over.sum()),'to 20mm')
print('UNION rest mm max',round(float(np.linalg.norm(K,axis=1).max())*1000,2),
      'verts',int((np.linalg.norm(K,axis=1)>1e-5).sum()))

kb=me.shape_keys.key_blocks[NAME]
old=np.array([v.co[:] for v in kb.data],np.float64)
kb.data.foreach_set('co', (old+K).ravel())
if me.shape_keys.animation_data:
    for d in list(me.shape_keys.animation_data.drivers):
        if d.data_path==kb.path_from_id('value'):
            me.shape_keys.animation_data.drivers.remove(d)
fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
for m in list(fc.modifiers): fc.modifiers.remove(m)
var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'
var.targets[0].id=arm; var.targets[0].data_path='pose.bones["weapon_r"]["%s"]'%NAME
print('applied additive + driver')

# after renders
for act,fr in (('aim',34),('fire',4),('idle',40)):
    pose_clip(act,fr)
    P2=posed()
    print(f'AFTER {act}')
    cams=('zoomL','game34','campR') if act!='idle' else ('game34',)
    for cn in cams:
        analyze(P2,cn,f'after_{act}')

# also opaque (non-transparent) preview shots for visual judgement
sc.render.film_transparent=False
sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sc.render.image_settings.color_mode='RGB'
def shoot(act,fr,camname,path):
    pose_clip(act,fr); place(camname)
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)
shoot('aim',34,'game34',f'{OUTDIR}/aim_tex_game34.png')
shoot('fire',4,'game34',f'{OUTDIR}/fire_tex_game34.png')
shoot('idle',40,'game34',f'{OUTDIR}/idle_tex_game34.png')
shoot('aim',34,'zoomL',f'{OUTDIR}/aim_tex_zoomL.png')
shoot('fire',4,'zoomL',f'{OUTDIR}/fire_tex_zoomL.png')
shoot('aim',34,'campR',f'{OUTDIR}/aim_tex_campR.png')
shoot('fire',4,'campR',f'{OUTDIR}/fire_tex_campR.png')

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
