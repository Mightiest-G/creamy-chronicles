# B24 verify: leftover dark UVs, rest gap, crease + shoulder renders.
# Does not save. Args: src
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC=A[0]
OUT=os.environ.get('B24VOUT','/tmp/b24/verify')
os.makedirs(OUT,exist_ok=True)
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices],np.float64)
print('VERTS',nv,'FACES',len(me.polygons),'KEYS',[k.name for k in me.shape_keys.key_blocks])

def gap_at(Ruse,z,half=0.008):
    sl=(np.abs(Ruse[:,2]-z)<half)
    L=Ruse[sl&(Ruse[:,0]>X0)]; Rr=Ruse[sl&(Ruse[:,0]<X0)]
    if not len(L) or not len(Rr): return None
    d=1e9
    for p in L:
        dd=np.linalg.norm(Rr-p,axis=1).min()
        if dd<d: d=dd
    return d*1000
print('REST GAP mm',[round(gap_at(R,z),1) for z in (0.66,0.64,0.60,0.58,0.56)])

# leftover dark body UVs
mat=me.materials[0]
img=None
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name.lower():
        img=n.image; break
W_,H_=img.size
px=np.empty(W_*H_*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H_,W_,4)
lum=(px[...,:3]@np.array([0.3,0.59,0.11],np.float32))
uv=np.zeros(len(me.loops)*2,np.float32); me.uv_layers['UVMap'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
loop_v=np.array([l.vertex_index for l in me.loops],np.int32)
def sample(u,v):
    xs=np.clip(np.floor(np.asarray(u)*W_).astype(int),0,W_-1)
    ys=np.clip(np.floor(np.asarray(v)*H_).astype(int),0,H_-1)
    return lum[ys,xs]
body=(R[:,2]>1.08)&(R[:,2]<1.38)&(np.abs(R[:,0])<0.30)
body &= ~((R[:,2]>1.34)&(R[:,1]>0.10))
body &= ~((R[:,2]>1.32)&(R[:,1]>0.08)&(R[:,0]>X0+0.02))
cand=np.where(body[loop_v])[0]
sl=sample(uv[cand,0],uv[cand,1])
bad=cand[sl<0.36]
print('leftover bad loops',len(bad))
# unique verts
seen=set()
for li in bad:
    vi=int(loop_v[li])
    if vi in seen: continue
    seen.add(vi)
    print('  v',vi,'co',np.round(R[vi],4),'uv',np.round(uv[li],4),'lum',round(float(sample(uv[li,0],uv[li,1])),3))
print('leftover unique verts',len(seen))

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
def pose_clip(act,frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)

# camera
sc=bpy.context.scene
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)
cam=bpy.data.objects.new('b24c', bpy.data.cameras.new('b24c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sc.render.resolution_x=800; sc.render.resolution_y=800
def shoot(tex, target, offset, lens, path):
    sh.color_type='TEXTURE' if tex else 'SINGLE'
    if not tex: sh.single_color=(0.8,0.62,0.5)
    t=Vector(target); off=Vector(offset)
    cam.data.lens=float(lens)
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)

# idle crease + chest
pose_clip('idle',40)
P=posed()
print('IDLE GAP mm',[round(gap_at(P,z),1) for z in (0.66,0.64,0.60,0.58,0.56)])
reg=(np.abs(R[:,0]-X0)<0.08)&(R[:,2]>0.52)&(R[:,2]<0.70)&(R[:,1]<0.06)
tx=float(P[reg,0].mean())
for tag,tex in (('tex',True),('clay',False)):
    shoot(tex,(tx,-0.02,0.64),(0,-0.55,0.05),70,os.path.join(OUT,f'idle_{tag}_crease.png'))
    # chest 3/4 from her right ( -X ) and left, and front
    shoot(tex,(-0.08,-0.04,1.22),(-0.25,-0.55,0.10),55,os.path.join(OUT,f'idle_{tag}_chestR.png'))
    shoot(tex,( 0.05,-0.04,1.22),( 0.25,-0.55,0.10),55,os.path.join(OUT,f'idle_{tag}_chestL.png'))
    shoot(tex,(X0,-0.04,1.22),(0.0,-0.70,0.08),50,os.path.join(OUT,f'idle_{tag}_chestF.png'))

pose_clip('aim',34)
P=posed()
for tag,tex in (('tex',True),('clay',False)):
    shoot(tex,(-0.08,-0.04,1.22),(-0.25,-0.55,0.10),55,os.path.join(OUT,f'aim_{tag}_chestR.png'))
    shoot(tex,( 0.05,-0.04,1.22),( 0.25,-0.55,0.10),55,os.path.join(OUT,f'aim_{tag}_chestL.png'))
    shoot(tex,(X0,-0.04,1.22),(0.0,-0.70,0.08),50,os.path.join(OUT,f'aim_{tag}_chestF.png'))

# rest gap already printed; also rest chest for seam
rest_pose()
for tag,tex in (('tex',True),('clay',False)):
    shoot(tex,(-0.10,-0.06,1.22),(0.05,-0.40,0.02),90,os.path.join(OUT,f'rest_{tag}_breastR.png'))
    shoot(tex,(X0,-0.04,1.22),(0.0,-0.70,0.08),50,os.path.join(OUT,f'rest_{tag}_chestF.png'))
print('VERIFY_DONE')
