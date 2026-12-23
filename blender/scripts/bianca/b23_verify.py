# Render aim body + pit from b23b vs the same cameras as diagnosis; print post-morph stretch.
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC=A[0]
OUT=os.environ.get('B23OUT','/tmp/b23/verify')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
print('KEYS',[kb.name for kb in me.shape_keys.key_blocks])
for t in arm.animation_data.nla_tracks: t.mute=True
arm.animation_data.action=bpy.data.actions['aim']
bpy.context.scene.frame_set(34); bpy.context.view_layer.update()
pb=arm.pose.bones['weapon_r']
print('aim34 corrs', {k:round(float(pb[k]),3) for k in pb.keys() if str(k).startswith('corr')},
      'keys', {kb.name:round(kb.value,3) for kb in me.shape_keys.key_blocks if kb.name!='Basis'})

R=np.array([v.co[:] for v in me.vertices],np.float64)
X0=-0.0195
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(len(me.vertices)*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
P=posed()
# same stretch box as diagnosis
box=(R[:,0]<X0+0.02)&(R[:,2]>1.00)&(R[:,2]<1.42)&(np.abs(R[:,1])<0.12)
E=[]
for e in me.edges:
    a,b=e.vertices
    if box[a] or box[b]: E.append((a,b))
E=np.array(E)
rl=np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1)
pl=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1)
ratio=np.divide(pl,np.maximum(rl,1e-8))
print('POST stretch p50/p90/p99/max',[round(float(x),3) for x in np.percentile(ratio,[50,90,99,100])],
      'n>1.5',int((ratio>1.5).sum()),'n>2',int((ratio>2).sum()),'n>3',int((ratio>3).sum()))
cent=P[(R[:,0]<X0-0.01)&(R[:,2]>1.08)&(R[:,2]<1.38)&(R[:,1]>-0.08)&(R[:,1]<0.10)].mean(0)
C=tuple(map(float,cent))
print('cent',C)

# cameras matching diagnosis body + a tighter one from the same side
cams=[
    ('aim_body', (C[0], 0.0, 1.05), (0.35, -1.1, 0.15), 70),
    ('pit_fromleft', (C[0]+0.02, -0.02, 1.22), (0.28, -0.55, 0.05), 80),
    ('pit_tightL', (-0.08, -0.05, 1.22), (0.22, -0.40, 0.04), 90),
]
# also idle crease for the tex check
def setup(tex,w=800,h=800):
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading
    sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
    if tex: sh.color_type='TEXTURE'
    else: sh.color_type='SINGLE'; sh.single_color=(0.8,0.62,0.5)
    sc.render.resolution_x=w; sc.render.resolution_y=h
    cam=sc.camera
    if cam is None or cam.name!='b23c':
        for ob in list(bpy.data.objects):
            if ob.type=='CAMERA': bpy.data.objects.remove(ob,do_unlink=True)
        cam=bpy.data.objects.new('b23c',bpy.data.cameras.new('b23c'))
        sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
    return sc,cam

def shoot(cam,sc,tgt,off,lens,path):
    t=Vector(tgt); o=Vector(off)
    cam.data.lens=float(lens); cam.location=t+o
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
    print('RENDER',path)

for tex,tag in ((True,'tex'),(False,'clay')):
    sc,cam=setup(tex)
    for name,tgt,off,lens in cams:
        shoot(cam,sc,tgt,off,lens,os.path.join(OUT,f'aim_{tag}_{name}.png'))

# idle crease + R/L thigh
arm.animation_data.action=bpy.data.actions['idle']
bpy.context.scene.frame_set(40); bpy.context.view_layer.update()
print('idle40 keys', {kb.name:round(kb.value,3) for kb in me.shape_keys.key_blocks if kb.name!='Basis'})
for tex,tag in ((True,'tex'),(False,'clay')):
    sc,cam=setup(tex)
    shoot(cam,sc,(-0.02,0.0,0.64),(0,-0.55,0.05),70,os.path.join(OUT,f'idle_{tag}_crease.png'))
    shoot(cam,sc,(-0.05,0.0,0.62),(-0.20,-0.45,0.02),80,os.path.join(OUT,f'idle_{tag}_Rthigh.png'))
    shoot(cam,sc,(-0.02,0.0,0.62),(0.15,-0.45,0.02),80,os.path.join(OUT,f'idle_{tag}_Lthigh.png'))
print('VERIFY_DONE')
