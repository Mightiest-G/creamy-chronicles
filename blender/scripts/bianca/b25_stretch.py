# Locate high-stretch / sliver faces in aim+fire at the breast/armpit and
# render them. Also shoot a game-like camp frame. Does not save. Args: src
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC=A[0]
OUT='/tmp/b25/stretch'; os.makedirs(OUT,exist_ok=True)
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices],np.float64)

def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def face_area(P):
    A=np.zeros(len(me.polygons)); C=np.zeros((len(me.polygons),3))
    for pi,p in enumerate(me.polygons):
        vs=list(p.vertices); C[pi]=P[vs].mean(0)
        n=np.cross(P[vs[1]]-P[vs[0]], P[vs[2]]-P[vs[0]])
        A[pi]=0.5*np.linalg.norm(n)
    return A,C
A0,C0=face_area(R)

# color attr
if 'stcol' in me.color_attributes:
    me.color_attributes.remove(me.color_attributes['stcol'])
ca=me.color_attributes.new(name='stcol', type='FLOAT_COLOR', domain='POINT')

sc=bpy.context.scene
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)
cam=bpy.data.objects.new('b25c', bpy.data.cameras.new('b25c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sh.show_backface_culling=False
sc.render.resolution_x=800; sc.render.resolution_y=800

def shoot(target,offset,lens,path,color='VERTEX'):
    sh.color_type=color
    if color=='SINGLE': sh.single_color=(0.8,0.62,0.5)
    t=Vector(target); cam.data.lens=float(lens); cam.location=t+Vector(offset)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)

VG={g.index:g.name for g in o.vertex_groups}
for tag,act,fr in (('aim','aim',34),('fire','fire',4)):
    pose_clip(act,fr)
    P=posed()
    A1,C1=face_area(P)
    ratio=np.divide(A1, np.maximum(A0,1e-12))
    # breast/armpit/upper-chest faces
    def inreg(pi):
        c=C0[pi]
        return (1.08<c[2]<1.40) and (abs(c[0])<0.28) and (c[1]>-0.12)
    ids=np.array([i for i in range(len(me.polygons)) if inreg(i)])
    r=ratio[ids]
    print(f'{tag} region faces',len(ids),'ratio p90/p99/max',[round(float(x),2) for x in np.percentile(r,[90,99,100])],
          'slivers<0.15',int((r<0.15).sum()),'>3x',int((r>3).sum()),'>5x',int((r>5).sum()))
    # print worst stretched and worst slivers
    order=ids[np.argsort(-ratio[ids])]
    print(f'{tag} WORST stretch:')
    for pi in order[:12]:
        vs=list(me.polygons[pi].vertices)
        print(f'  face {pi} ratio {ratio[pi]:.2f} rest mid {np.round(C0[pi],4)} posed mid {np.round(C1[pi],4)} area0 {A0[pi]:.6f} verts {vs}')
    sliv=ids[np.argsort(ratio[ids])]
    print(f'{tag} WORST slivers:')
    for pi in sliv[:8]:
        if ratio[pi]>=0.15: break
        print(f'  face {pi} ratio {ratio[pi]:.3f} rest mid {np.round(C0[pi],4)} posed mid {np.round(C1[pi],4)}')

    # color: default grey, region khaki, stretch>3x red, sliver cyan
    cols=np.full((nv,4),(0.65,0.65,0.65,1.0),np.float32)
    for pi in ids:
        vs=list(me.polygons[pi].vertices)
        if ratio[pi]<0.15:
            cols[vs]=(0.1,0.95,1.0,1)
        elif ratio[pi]>5:
            cols[vs]=(1.0,0.05,0.05,1)
        elif ratio[pi]>3:
            cols[vs]=(1.0,0.45,0.05,1)
        else:
            # keep khaki if not already marked
            for v in vs:
                if cols[v,0]<0.9 and cols[v,1]<0.9:
                    cols[v]=(0.75,0.55,0.40,1)
    ca.data.foreach_set('color', cols.ravel())
    me.color_attributes.active_color=ca
    # close-ups
    shoot((-0.08,-0.04,1.22),(-0.25,-0.55,0.10),55, os.path.join(OUT,f'{tag}_stretch_chestR.png'))
    shoot((X0,-0.04,1.22),(0,-0.70,0.08),50, os.path.join(OUT,f'{tag}_stretch_chestF.png'))
    # game-like camp (two sides)
    shoot((0,0,0.95),(1.6,-3.0,0.50),35, os.path.join(OUT,f'{tag}_stretch_campL.png'))  # from her left +X
    shoot((0,0,0.95),(-1.6,-3.0,0.50),35, os.path.join(OUT,f'{tag}_stretch_campR.png')) # from her right
    # tex camp too
    shoot((0,0,0.95),(1.6,-3.0,0.50),35, os.path.join(OUT,f'{tag}_tex_campL.png'), color='TEXTURE')
    shoot((0,0,0.95),(-1.6,-3.0,0.50),35, os.path.join(OUT,f'{tag}_tex_campR.png'), color='TEXTURE')
    # tighter chest from game-like left (matches the aim zoom side)
    shoot((0.0,-0.02,1.22),(0.8,-1.2,0.15),40, os.path.join(OUT,f'{tag}_tex_game34.png'), color='TEXTURE')
    shoot((0.0,-0.02,1.22),(0.8,-1.2,0.15),40, os.path.join(OUT,f'{tag}_stretch_game34.png'))

print('STRETCH_DONE')
