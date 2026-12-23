# B23 diagnosis: idle thigh blotch + aim right-armpit (clay vs tex, stretch vs texture/backface).
# Does not save the blend. Args: src. Writes /tmp/b23/diag/
import bpy,sys,os,numpy as np
from mathutils import Vector, Matrix
from math import pi

A=sys.argv[sys.argv.index('--')+1:]; SRC=A[0]
OUT=os.environ.get('B23OUT','/tmp/b23/diag')
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
print('MATS',[m.name for m in me.materials])
print('KEYS',[kb.name for kb in me.shape_keys.key_blocks])
print('ACTIONS',sorted(a.name for a in bpy.data.actions))
print('VCOLS',[d.name for d in me.color_attributes])
print('BONES',[b.name for b in arm.data.bones if any(s in b.name.lower() for s in ('arm','shoulder','clav','breast','pec','head','hair','neck','hand','spine'))])

# save packed albedo
for img in list(bpy.data.images):
    if img.size[0] and 'basecolor' in (img.name or '').lower():
        p=os.path.join(OUT, img.name.replace('/','_')+'.png')
        img.filepath_raw=p; img.file_format='PNG'
        try:
            img.save(); print('SAVEDIMG',p, tuple(img.size))
        except Exception as e:
            print('SAVEFAIL',img.name,e)

X0=-0.0195

def rest_pose():
    if arm.animation_data:
        arm.animation_data.action=None
        for t in arm.animation_data.nla_tracks: t.mute=True
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    pb=arm.pose.bones['weapon_r']
    for k in list(pb.keys()):
        if str(k).startswith('corr'): pb[k]=0.0
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks: kb.value=0.0
    bpy.context.view_layer.update()

def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
    pb=arm.pose.bones['weapon_r']
    print(f'POSE {act} f{frame} corrs', {k:round(float(pb[k]),3) for k in pb.keys() if str(k).startswith('corr')},
          'keys', {kb.name:round(kb.value,3) for kb in me.shape_keys.key_blocks if kb.value>1e-4})

def world_verts():
    dg=bpy.context.evaluated_depsgraph_get()
    ev=o.evaluated_get(dg)
    mw=np.array(ev.matrix_world)
    P=np.array([v.co[:] for v in ev.data.vertices],np.float64)
    # apply world
    Pw=P@mw[:3,:3].T + mw[:3,3]
    return Pw, ev

def get_cam():
    sc=bpy.context.scene
    cam=sc.camera
    if cam is None or cam.name!='b23c':
        for ob in list(bpy.data.objects):
            if ob.type=='CAMERA':
                bpy.data.objects.remove(ob, do_unlink=True)
        cam=bpy.data.objects.new('b23c', bpy.data.cameras.new('b23c'))
        sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
    return sc, cam

def setup_wb(tex=False, w=800, h=800):
    sc,cam=get_cam()
    sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading
    sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
    if tex:
        sh.color_type='TEXTURE'
    else:
        sh.color_type='SINGLE'; sh.single_color=(0.8,0.62,0.5)
    sc.render.resolution_x=w; sc.render.resolution_y=h
    sc.render.film_transparent=False
    return sc, cam

def shoot(cam, sc, target, offset, lens, path):
    t=Vector(target); off=Vector(offset)
    cam.data.lens=float(lens)
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER', path)

# ---------- rest geometry for armpit selection ----------
rest_pose()
R=np.array([v.co[:] for v in me.vertices],np.float64)
# her right armpit / side chest in rest: under the arm, beside the breast
# guess from z (height) and x
print('REST bbox', R.min(0), R.max(0))
# print a few bone rest heads
for b in arm.data.bones:
    if any(s in b.name.lower() for s in ('arm','shoulder','clav','upper','breast','pec','hand','head')):
        h=arm.matrix_world @ b.head_local
        print('  BONE', b.name, 'head', [round(x,3) for x in h])

# ---------- IDLE renders (thigh blotch) ----------
pose_clip('idle', 40)
sc,cam=setup_wb(tex=True)
# crease / left-inner-thigh (her left is +X, but the visible blotch in game is the closer inner thigh)
for tex,tag in ((True,'tex'),(False,'clay')):
    setup_wb(tex=tex)
    shoot(cam, sc, (-0.02, 0.0, 0.64), (0, -0.55, 0.05), 70, os.path.join(OUT, f'idle_{tag}_crease.png'))
    shoot(cam, sc, (-0.02, 0.0, 0.62), (0.15, -0.45, 0.02), 80, os.path.join(OUT, f'idle_{tag}_Lthigh.png'))  # her left +X is screen-right in front, this offset +X looks slightly from her left
    shoot(cam, sc, (-0.05, 0.0, 0.62), (-0.20, -0.45, 0.02), 80, os.path.join(OUT, f'idle_{tag}_Rthigh.png'))
    shoot(cam, sc, (-0.02, 0.0, 0.66), (0, -1.5, 0.0), 70, os.path.join(OUT, f'idle_{tag}_front.png'))
    # back of head hair
    shoot(cam, sc, (-0.02, 0.05, 1.50), (0.1, 0.55, 0.05), 70, os.path.join(OUT, f'idle_{tag}_hairback.png'))

# ---------- AIM pose analysis + renders ----------
pose_clip('aim', 34)
Pw, ev = world_verts()
print('AIM posed bbox', Pw.min(0), Pw.max(0))

# posed bones
for b in arm.pose.bones:
    if any(s in b.name.lower() for s in ('arm','shoulder','clav','upper','hand','head','breast')):
        h=arm.matrix_world @ b.head
        print('  AIM BONE', b.name, 'head', [round(float(x),3) for x in h])

# right armpit: verts near the right upper arm pit in posed space.
# Use rest-space box first (more stable): rest x < X0-0.02, z 1.10-1.35, y between -0.06 and 0.08
armpit_rest=(R[:,0]<X0-0.01)&(R[:,2]>1.08)&(R[:,2]<1.38)&(R[:,1]>-0.08)&(R[:,1]<0.10)
print('armpit_rest verts', int(armpit_rest.sum()), 'rest centroid', R[armpit_rest].mean(0) if armpit_rest.any() else None)
print('armpit posed centroid', Pw[armpit_rest].mean(0) if armpit_rest.any() else None)

# stretch: rest edge lengths vs posed (use original mesh edges)
# build unique edges from rest mesh
me.calc_loop_triangles()
edges=set()
for t in me.loop_triangles:
    v=t.vertices
    for a,b_ in ((v[0],v[1]),(v[1],v[2]),(v[2],v[0])):
        edges.add((min(a,b_), max(a,b_)))
edges=np.array(list(edges),np.int32)
# only edges with at least one armpit vert, or both in a slightly larger box
box=(R[:,0]<X0+0.02)&(R[:,2]>1.00)&(R[:,2]<1.42)&(np.abs(R[:,1])<0.12)
e_keep=box[edges[:,0]]|box[edges[:,1]]
E=edges[e_keep]
rest_len=np.linalg.norm(R[E[:,0]]-R[E[:,1]], axis=1)
pose_len=np.linalg.norm(Pw[E[:,0]]-Pw[E[:,1]], axis=1)
ratio=np.divide(pose_len, np.maximum(rest_len, 1e-8))
print('ARM stretch edges', len(E), 'ratio p50/p90/p99/max', [round(float(x),3) for x in np.percentile(ratio,[50,90,99,100])],
      'n>1.5', int((ratio>1.5).sum()), 'n>2', int((ratio>2).sum()), 'n>3', int((ratio>3).sum()))
if (ratio>1.8).any():
    # worst edges
    order=np.argsort(-ratio)[:15]
    for i in order:
        a,b_=E[i]
        print('  WEDGE r', round(float(ratio[i]),2), 'rest', round(float(rest_len[i])*1000,1), 'mm pose', round(float(pose_len[i])*1000,1),
              'restA', np.round(R[a],3), 'poseA', np.round(Pw[a],3))

# face area ratios + backfaces
# camera looking at armpit from typical game 3/4 (similar to camp, from her right-front)
cent = Pw[armpit_rest].mean(0) if armpit_rest.any() else np.array([-0.08,0.0,1.25])
# also use posed verts with high |x| on right and mid-chest height
# render cameras from several angles around the posed centroid

# UV of armpit + albedo sample
uvl=me.uv_layers['UVMap']
# loop uv -> vertex mean
uv=np.zeros((len(me.loops),2),np.float32)
uvl.data.foreach_get('uv', uv.ravel())
# map loops to verts
loop_v=np.array([l.vertex_index for l in me.loops],np.int32)
# sample albedo at armpit UVs
# load pixels
img=None
mat=me.materials[0]
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name:
        img=n.image; break
if img:
    W_,H_=img.size
    px=np.empty(W_*H_*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H_,W_,4)
    lum=(px[...,:3]@np.array([0.3,0.59,0.11],np.float32))
    av=uv[armpit_rest[loop_v]]  # may be large
    # unique armpit loops
    aloops=np.where(armpit_rest[loop_v])[0]
    u=uv[aloops]
    # blender pixels: v=0 at bottom
    xs=np.clip((u[:,0]*W_).astype(int),0,W_-1)
    ys=np.clip((u[:,1]*H_).astype(int),0,H_-1)
    sl=lum[ys,xs]
    print('ARM uv samples', len(sl), 'lum min/p10/med/p90/max', [round(float(x),3) for x in np.percentile(sl,[0,10,50,90,100])],
          'uv box', u.min(0), u.max(0))
    # save a crop of albedo around armpit UVs
    if len(u):
        x0,y0=int(u[:,0].min()*W_)-8, int(u[:,1].min()*H_)-8
        x1,y1=int(u[:,0].max()*W_)+8, int(u[:,1].max()*H_)+8
        x0,y0=max(0,x0),max(0,y0); x1,y1=min(W_,x1),min(H_,y1)
        # blender row 0 is bottom; numpy after foreach is bottom-up, PIL wants top-down so flip
        crop=px[y0:y1,x0:x1,:3]
        crop8=(np.clip(crop,0,1)*255).astype(np.uint8)[::-1]
        from bpy_extras.image_utils import load_image  # noqa - just skip if no PIL
        # write via blender image
        tmp=os.path.join(OUT,'armpit_uv_albedo.png')
        # use raw write of png via blender
        try:
            import numpy as _n
            # write ppm then skip; use image
            img2=bpy.data.images.new('armcrop', width=crop8.shape[1], height=crop8.shape[0], alpha=False)
            # blender wants bottom-up float
            flat=np.dstack([crop[::-1], np.ones((crop.shape[0],crop.shape[1]),np.float32)])
            # actually crop is already bottom-up from foreach
            rgba=np.concatenate([crop, np.ones(crop.shape[:2]+(1,),np.float32)],3) if False else None
        except Exception as e:
            print('CROPFAIL',e)
        # simple PPM
        ppm=os.path.join(OUT,'armpit_uv_albedo.ppm')
        h,w=crop8.shape[:2]
        open(ppm,'wb').write(f'P6\n{w} {h}\n255\n'.encode()+crop8.tobytes())
        print('ARM crop', x0,y0,x1,y1,'->',ppm)

# face stretch + backface toward an armpit camera
# build camera looking at cent from in front and slightly to her right (-X) and up
# Blender: front -Y
cam_pos = Vector((float(cent[0])-0.15, float(cent[1])-0.35, float(cent[2])+0.05))
view_dir = (Vector(cent) - cam_pos).normalized()  # from cam to target, but we need face normal vs -view (towards cam)
# face normals in posed ev mesh
ev.data.calc_loop_triangles()
# get posed coords from ev
EP=np.array([v.co[:] for v in ev.data.vertices],np.float64)
mw=np.array(ev.matrix_world)
EPw=EP@mw[:3,:3].T + mw[:3,3]
# compute area ratio + backface for armpit-adjacent faces
n_back=0; n_faces=0; area_rats=[]
for t in ev.data.loop_triangles:
    vs=list(t.vertices)
    if not any(armpit_rest[v] for v in vs):
        continue
    n_faces+=1
    a,b,c=EPw[vs]
    n=np.cross(b-a,c-a)
    area=0.5*np.linalg.norm(n)
    ra,rb,rc=R[vs]
    rn=np.cross(rb-ra,rc-ra)
    rarea=0.5*np.linalg.norm(rn)
    if rarea>1e-10:
        area_rats.append(area/rarea)
    # backface if normal points away from camera (dot with (cam-face) < 0)
    mid=(a+b+c)/3
    to_cam = np.array(cam_pos)-mid
    if n.dot(to_cam) < 0:
        n_back+=1
print('ARM faces', n_faces, 'backfaces toward close cam', n_back,
      'area ratio p50/p90/p99/max', [round(float(x),3) for x in np.percentile(area_rats,[50,90,99,100])] if area_rats else None,
      'n area>2', int(sum(r>2 for r in area_rats)), 'n area>4', int(sum(r>4 for r in area_rats)))

# renders aim clay + tex, several cameras around posed armpit
C=tuple(map(float, cent))
print('AIM armpit target', C)
cams=[
    # close from front-right (her right = -X), slightly below
    ('pit_fr', C, (-0.12, -0.28, 0.00), 85),
    ('pit_front', C, (0.00, -0.32, 0.02), 80),
    ('pit_side', C, (-0.30, -0.08, 0.02), 80),  # from her right
    ('pit_up', C, (-0.10, -0.22, 0.18), 80),
    # wider aim body like in-game 3/4
    ('aim_body', (C[0], 0.0, 1.05), (0.35, -1.1, 0.15), 70),
    # closer breast+pit
    ('pit_tight', C, (-0.08, -0.20, 0.02), 100),
]
for tex,tag in ((True,'tex'),(False,'clay')):
    sc,cam=setup_wb(tex=tex, w=800, h=800)
    for name,tgt,off,lens in cams:
        shoot(cam, sc, tgt, off, lens, os.path.join(OUT, f'aim_{tag}_{name}.png'))

# also a second aim frame
pose_clip('aim', 50)
Pw2,_=world_verts()
print('AIM50 armpit centroid', Pw2[armpit_rest].mean(0) if armpit_rest.any() else None)
# one tight pair at f50
C2=tuple(map(float, Pw2[armpit_rest].mean(0))) if armpit_rest.any() else C
for tex,tag in ((True,'tex'),(False,'clay')):
    sc,cam=setup_wb(tex=tex, w=800, h=800)
    shoot(cam, sc, C2, (-0.12, -0.28, 0.00), 85, os.path.join(OUT, f'aim50_{tag}_pit_fr.png'))
    shoot(cam, sc, C2, (-0.08, -0.20, 0.02), 100, os.path.join(OUT, f'aim50_{tag}_pit_tight.png'))

print('DIAG_DONE')
