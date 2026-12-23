# B28: diagnose sail UVs/albedo/normals, then bake a small local underarm zip morph.
# From b24_final. Bind weights unchanged.
# Args: src.blend zip.npz out.blend render_dir
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A=sys.argv[sys.argv.index('--')+1:]
SRC, ZIP, OUT, RDIR = A[:4]
os.makedirs(RDIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices); sc=bpy.context.scene
Z=np.load(ZIP)
print('MESH',nv,'faces',len(me.polygons),'keys',[kb.name for kb in me.shape_keys.key_blocks])

# ---------- Step 1: UV / albedo / normals / sky-through ----------
# packed albedo
img=None
for im in bpy.data.images:
    if 'basecolor' in im.name.lower() or 'albedo' in im.name.lower() or 'bianca24' in im.name.lower():
        if im.size[0]>0:
            img=im; break
if img is None:
    # first color tex on BiancaSkin
    for mat in me.materials:
        if mat and 'Skin' in mat.name:
            for n in mat.node_tree.nodes:
                if n.type=='TEX_IMAGE' and n.image and n.image.size[0]>0:
                    img=n.image; break
print('ALBEDO image', img.name if img else None, img.size[:] if img else None)

def px_lum(uv):
    if img is None: return None
    w,h=img.size
    x=int(np.clip(uv[0]%1,0,1-1e-9)*w)
    y=int(np.clip(uv[1]%1,0,1-1e-9)*h)
    # blender images are float pixels, bottom-left origin
    i=(y*w+x)*img.channels
    pix=img.pixels[i:i+3]
    r,g,b=float(pix[0]),float(pix[1]),float(pix[2])
    return dict(rgb=(round(r,4),round(g,4),round(b,4)), lum=round(0.2126*r+0.7152*g+0.0722*b,4))

# sail faces: those with all 3 verts among moved or incident to gun edge
moved=set(int(i) for i in Z['moved_aim'])
gun={27388,27781}
sail_faces=[]
uv_layer=me.uv_layers.active
for pi,p in enumerate(me.polygons):
    vs=[int(v) for v in p.vertices]
    if gun.issubset(vs) or (sum(v in moved for v in vs)>=2):
        # uv at face loops
        uvs=[]
        for li in p.loop_indices:
            uvs.append(tuple(uv_layer.data[li].uv))
        mid=np.mean([me.vertices[v].co[:] for v in vs],0)
        samples=[px_lum(u) for u in uvs]
        lums=[s['lum'] for s in samples if s]
        sail_faces.append(dict(i=pi, vs=vs, mat=p.material_index, smooth=bool(p.use_smooth),
                               uvs=[(round(u[0],4),round(u[1],4)) for u in uvs],
                               lum=lums, lum_mean=round(float(np.mean(lums)),4) if lums else None))

lums=[f['lum_mean'] for f in sail_faces if f['lum_mean'] is not None]
print('SAIL faces',len(sail_faces),'lum min/med/max',
      None if not lums else (round(min(lums),4), round(float(np.median(lums)),4), round(max(lums),4)),
      'smooth',sum(1 for f in sail_faces if f['smooth']),'flat',sum(1 for f in sail_faces if not f['smooth']),
      'mat0',sum(1 for f in sail_faces if f['mat']==0))
# faces on the gun edge
gun_faces=[f for f in sail_faces if gun.issubset(f['vs'])]
print('GUN-EDGE faces',len(gun_faces), gun_faces)

# flipped / custom normals
print('use_auto_smooth', getattr(me, 'use_auto_smooth', None), 'has_custom_normals', me.has_custom_normals)

# ---------- pose helpers ----------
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

def inverse_skin(Q,P):
    Dp=Q-P
    d=np.linalg.norm(Dp,axis=1)
    moved=np.where(d>1e-7)[0]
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
    print('  rest mm max/mean',round(float(nrm.max())*1000,2),
          round(float(nrm[moved].mean())*1000,2) if len(moved) else 0,
          'verts',int((nrm>1e-5).sum()))
    return Dr

def gun(P):
    return float(np.linalg.norm(P[27388]-P[27781])/np.linalg.norm(Z['R'][27388]-Z['R'][27781]))

# sky-through at aim: rays from mid of gun edge outward
pose_clip('aim',34)
P0=posed()
print('aim posed vs zip dump mm', round(float(np.linalg.norm(P0-Z['Paim'],axis=1).max())*1000,4), 'gun',round(gun(P0),3))
# build BVH of posed mesh
# use depsgraph mesh
dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); em=oe.to_mesh()
bvh=BVHTree.FromPolygons([v.co.copy() for v in em.vertices], [list(p.vertices) for p in em.polygons])
mid=Vector(((P0[27388]+P0[27781])*0.5))
# shoot a fan of rays in a small disc around the mid, along the camera-ish dir and along the edge-normal
# If many rays from just outside the mid escape, it's a hole
hits={'hit':0,'miss':0}
# ray origins slightly offset around mid in a 8mm sphere, dir toward +Y (back/sky-ish) and toward camera game34
dirs=[Vector((0.8,-1.2,0.15)).normalized(), Vector((0,0,1)), Vector((0,-1,0)), Vector((1,0,0)), Vector((-1,0,0))]
for d in dirs:
    for k in range(12):
        rng=np.random.RandomState(k+7)
        off=Vector(tuple((rng.rand(3)-0.5)*0.008))
        loc, nrm, idx, dist=bvh.ray_cast(mid+off, d, 0.25)
        if loc is None: hits['miss']+=1
        else: hits['hit']+=1
print('RAY fan from gun mid (0.25m)',hits,'=>', 'HOLE/sky' if hits['miss']>hits['hit'] else 'mostly hits')
oe.to_mesh_clear()

# ---------- cameras / before renders ----------
for ob in list(bpy.data.objects):
    if ob.type=='CAMERA' and ob.name.startswith('b28'):
        try: bpy.data.objects.remove(ob, do_unlink=True)
        except Exception: pass
cam=bpy.data.objects.new('b28c', bpy.data.cameras.new('b28c'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
if sc.world is None: sc.world=bpy.data.worlds.new('b28w')
sc.world.color=(0.22,0.22,0.22)
try: sh.background_type='WORLD'
except Exception: pass
sc.render.film_transparent=False
sc.render.resolution_x=800; sc.render.resolution_y=800
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'

def place(which):
    if which=='game34':
        t=Vector((0.0,-0.02,1.22)); off=Vector((0.8,-1.2,0.15)); cam.data.lens=40
    elif which=='campR':
        t=Vector((-0.05,-0.02,1.22)); off=Vector((-0.8,-1.2,0.15)); cam.data.lens=40
    else:
        t=Vector((0.05,-0.14,1.20)); off=Vector((0.35,-0.45,0.08)); cam.data.lens=50
    cam.location=t+off
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()

def shoot(act,fr,which,path):
    pose_clip(act,fr); place(which)
    sh.color_type='TEXTURE'
    sc.render.filepath=path
    bpy.ops.render.render(write_still=True)
    print('RENDER',path)

os.makedirs(os.path.join(RDIR,'before'), exist_ok=True)
for act,fr in (('idle',40),('aim',34),('fire',5),('walk',12),('run',8)):
    for which in ('game34','zoomL','campR'):
        if act in ('idle','walk','run') and which=='campR': continue
        shoot(act,fr,which,os.path.join(RDIR,'before',f'{act}{fr}_{which}.png'))

# try custom-normal recalc (step 1) and shoot one aim zoom to document it does not close the hole
try:
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    try:
        bpy.ops.mesh.set_normals_from_faces()
    except Exception as e:
        print('set_normals_from_faces',e)
    bpy.ops.object.mode_set(mode='OBJECT')
    print('NORMALS recalculated (consistent + from faces if available)')
except Exception as e:
    print('NORMALS recalc failed',e)
    try: bpy.ops.object.mode_set(mode='OBJECT')
    except Exception: pass
shoot('aim',34,'zoomL',os.path.join(RDIR,'before','aim34_zoomL_after_normals.png'))
shoot('aim',34,'game34',os.path.join(RDIR,'before','aim34_game34_after_normals.png'))
# we do not keep a special normal-only mesh; morph comes next on this same file.
# Recalc is cheap and should not change rest shading much; if it did, it stays.

# ---------- Step 2: bake zip morph ----------
print('AIM inverse-skin')
# posed already at aim 34 from last shoot... re-pose to be sure
pose_clip('aim',34)
Paim=posed()
print('  dump match mm', round(float(np.linalg.norm(Paim-Z['Paim'],axis=1).max())*1000,4))
Dr_aim=inverse_skin(Z['Qaim'], Paim)

fire_frames=[int(f) for f in Z['fire_frames']]
# pick worst pre gun = f5 is index of max in dump; use that
pre=[gun(Z['Pfire'][i]) for i in range(len(fire_frames))]
pick=int(np.argmax(pre))
print('FIRE pick',fire_frames[pick],'pre',pre[pick])
Dr_fire_all=[]
for i,fr in enumerate(fire_frames):
    pose_clip('fire',fr)
    Pf=posed()
    print(f'FIRE f{fr} inverse-skin')
    Dr_fire_all.append(inverse_skin(Z['Qfire'][i], Pf))
spread=[float(np.linalg.norm(d-Dr_fire_all[pick],axis=1).max())*1000 for d in Dr_fire_all]
print('fire rest-delta vs pick max-mm', [round(x,2) for x in spread])
Dr_fire=Dr_fire_all[pick]

def add_key(name, Dr):
    if not me.shape_keys:
        o.shape_key_add(name='Basis', from_mix=False)
    kb=me.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name, from_mix=False)
    B=np.array([v.co[:] for v in me.shape_keys.key_blocks['Basis'].data], np.float64)
    kb.data.foreach_set('co', (B+Dr).ravel())
    kb.value=0.0
    return kb

def drive_key(name, on_acts):
    kb=me.shape_keys.key_blocks[name]
    PB=arm.pose.bones['weapon_r']
    try:
        PB[name]=0.0
        try: PB.id_properties_ui(name).update(min=0,max=1,default=0)
        except Exception: pass
    except Exception as e:
        print('prop',e)
    path=f'pose.bones["weapon_r"]["{name}"]'
    for act in bpy.data.actions:
        if act.name not in ('idle','walk','run','aim','fire'): continue
        fc=act.fcurves.find(path)
        if fc: act.fcurves.remove(fc)
        f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
        val=1.0 if act.name in on_acts else 0.0
        fc=act.fcurves.new(path,action_group='weapon_r'); fc.keyframe_points.add(2)
        for k,f in enumerate((f0,f1)):
            kp=fc.keyframe_points[k]; kp.co=(f,val); kp.interpolation='LINEAR'
        print('KEYS',name,act.name,'val',val)
    if me.shape_keys.animation_data:
        for d in list(me.shape_keys.animation_data.drivers):
            if d.data_path==kb.path_from_id('value'):
                me.shape_keys.animation_data.drivers.remove(d)
    fc=kb.driver_add('value'); dr=fc.driver; dr.type='SUM'
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    var=dr.variables.new(); var.name='w'; var.type='SINGLE_PROP'
    var.targets[0].id=arm; var.targets[0].data_path=path
    print('driver',name)

# vertex group documentation
if 'b28_underarm' in o.vertex_groups:
    o.vertex_groups.remove(o.vertex_groups['b28_underarm'])
vg=o.vertex_groups.new(name='b28_underarm')
vg.add([int(i) for i in Z['moved_aim']], 1.0, 'REPLACE')

add_key('corr_aim_underarm', Dr_aim)
add_key('corr_fire_underarm', Dr_fire)
drive_key('corr_aim_underarm', ('aim',))
drive_key('corr_fire_underarm', ('fire',))

report={}
for act, frames in (('idle',[40]),('walk',[12]),('run',[8]),
                    ('aim',[1,15,34,50,70,94]),
                    ('fire',fire_frames)):
    rows=[]
    for fr in frames:
        pose_clip(act,fr)
        P=posed()
        kb=me.shape_keys.key_blocks
        row=dict(frame=fr, gun=gun(P),
                 aim_ua=float(kb['corr_aim_underarm'].value),
                 fire_ua=float(kb['corr_fire_underarm'].value),
                 idle_front=float(kb['corr_idle_front'].value),
                 aim_armpit=float(kb['corr_aim_armpit'].value))
        rows.append(row)
        print(f'AFTER {act} f{fr} gun={row["gun"]:.2f} aimUA={row["aim_ua"]:.2f} fireUA={row["fire_ua"]:.2f} idleF={row["idle_front"]:.2f} armpit={row["aim_armpit"]:.2f}')
    report[act]=rows

os.makedirs(os.path.join(RDIR,'after'), exist_ok=True)
for act,fr in (('idle',40),('aim',34),('fire',5),('fire',1),('fire',9),('walk',12),('run',8)):
    for which in ('game34','zoomL','campR'):
        if act in ('idle','walk','run') and which=='campR': continue
        shoot(act,fr,which,os.path.join(RDIR,'after',f'{act}{fr}_{which}.png'))

# write diagnosis json
diag=dict(sail_n=len(sail_faces), lum=(None if not lums else (min(lums),float(np.median(lums)),max(lums))),
          gun_faces=gun_faces, ray=hits, gun_after=report)
json.dump(diag, open(os.path.join(RDIR,'diag.json'),'w'), indent=2, default=str)

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
print('DONE b28 bake')
