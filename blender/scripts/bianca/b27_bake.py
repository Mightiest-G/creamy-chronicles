# B27: inverse-skin ARAP solves into corr_aim_breast / corr_fire_breast,
# drive 1 only on aim / fire, leave bind weights and corr_aim_armpit alone.
# Renders candidate A (full interior) and B (free 3 rings). Args:
#   src.blend arap.npz outA.blend outB.blend render_dir
import bpy, sys, os, json, numpy as np
from mathutils import Vector

A = sys.argv[sys.argv.index('--') + 1:]
SRC, NPZ, OUTA, OUTB, RDIR = A[:5]
os.makedirs(RDIR, exist_ok=True)
for sub in ('before', 'A', 'B'):
    os.makedirs(os.path.join(RDIR, sub), exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SRC)
o = bpy.data.objects['char_bianca_nude']; me = o.data; arm = bpy.data.objects['Bianca_Rig']
nv = len(me.vertices); sc = bpy.context.scene
D = np.load(NPZ)
print('MESH', nv, 'faces', len(me.polygons), 'keys', list(me.shape_keys.key_blocks.keys()))

VG = {g.index: g.name for g in o.vertex_groups}
bn = [b.name for b in arm.data.bones]; bidx = {n: i for i, n in enumerate(bn)}
Wgt = np.zeros((nv, len(bn)))
for v in me.vertices:
    for g in v.groups:
        n = VG[g.group]
        if n in bidx:
            Wgt[v.index, bidx[n]] = g.weight
Wgt /= np.maximum(Wgt.sum(1, keepdims=True), 1e-9)

def posed():
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); m = oe.to_mesh()
    P = np.empty(nv * 3); m.vertices.foreach_get('co', P); oe.to_mesh_clear()
    return P.reshape(-1, 3)

def skin3(ids):
    Ms = np.array([np.array(arm.pose.bones[n].matrix @ arm.data.bones[n].matrix_local.inverted())[:3, :3] for n in bn])
    return np.einsum('vb,bij->vij', Wgt[ids], Ms)

def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks:
        t.mute = True
    arm.animation_data.action = bpy.data.actions[act]
    sc.frame_set(int(frame)); bpy.context.view_layer.update()

def inverse_skin(Q, P):
    Dp = Q - P
    d = np.linalg.norm(Dp, axis=1)
    moved = np.where(d > 1e-7)[0]
    Dr = np.zeros((nv, 3))
    if len(moved):
        M3 = skin3(moved)
        try:
            Dr[moved] = np.linalg.solve(M3, Dp[moved][..., None])[..., 0]
        except np.linalg.LinAlgError:
            for k, i in enumerate(moved):
                try:
                    Dr[i] = np.linalg.solve(M3[k] + 1e-8 * np.eye(3), Dp[i])
                except np.linalg.LinAlgError:
                    pass
    nrm = np.linalg.norm(Dr, axis=1)
    print('  rest mm max/mean', round(float(nrm.max()) * 1000, 2),
          round(float(nrm[moved].mean()) * 1000, 2) if len(moved) else 0,
          'verts', int((nrm > 1e-5).sum()))
    return Dr

def gun(P):
    return float(np.linalg.norm(P[27388] - P[27781]) / np.linalg.norm(D['R'][27388] - D['R'][27781]))

def add_key(name, Dr):
    if not me.shape_keys:
        o.shape_key_add(name='Basis', from_mix=False)
    kb = me.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name, from_mix=False)
    B = np.array([v.co[:] for v in me.shape_keys.key_blocks['Basis'].data], np.float64)
    kb.data.foreach_set('co', (B + Dr).ravel())
    kb.value = 0.0
    return kb

def remove_key(name):
    kb = me.shape_keys.key_blocks.get(name)
    if not kb:
        return
    if me.shape_keys.animation_data:
        for d in list(me.shape_keys.animation_data.drivers):
            if d.data_path == kb.path_from_id('value'):
                me.shape_keys.animation_data.drivers.remove(d)
    o.shape_key_remove(kb)

def drive_key(name, on_acts):
    kb = me.shape_keys.key_blocks[name]
    PB = arm.pose.bones['weapon_r']
    try:
        PB[name] = 0.0
        try:
            PB.id_properties_ui(name).update(min=0, max=1, default=0)
        except Exception:
            pass
    except Exception as e:
        print('prop', e)
    path = f'pose.bones["weapon_r"]["{name}"]'
    for act in bpy.data.actions:
        if act.name not in ('idle', 'walk', 'run', 'aim', 'fire'):
            continue
        fc = act.fcurves.find(path)
        if fc:
            act.fcurves.remove(fc)
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        val = 1.0 if act.name in on_acts else 0.0
        fc = act.fcurves.new(path, action_group='weapon_r'); fc.keyframe_points.add(2)
        for k, f in enumerate((f0, f1)):
            kp = fc.keyframe_points[k]; kp.co = (f, val); kp.interpolation = 'LINEAR'
        print('KEYS', name, act.name, 'val', val)
    if me.shape_keys.animation_data:
        for d in list(me.shape_keys.animation_data.drivers):
            if d.data_path == kb.path_from_id('value'):
                me.shape_keys.animation_data.drivers.remove(d)
    fc = kb.driver_add('value'); dr = fc.driver; dr.type = 'SUM'
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    var = dr.variables.new(); var.name = 'w'; var.type = 'SINGLE_PROP'
    var.targets[0].id = arm; var.targets[0].data_path = path
    print('driver', name)

# vertex groups for the masks (documentation only; not used as weights)
for side in ('L', 'R'):
    gname = f'b27_breast_{side}'
    if gname in o.vertex_groups:
        o.vertex_groups.remove(o.vertex_groups[gname])
    vg = o.vertex_groups.new(name=gname)
    ids = [int(i) for i in D[f'{side}_vids']]
    vg.add(ids, 1.0, 'REPLACE')

# cameras
for ob in list(bpy.data.objects):
    if ob.type == 'CAMERA' and ob.name.startswith('b27'):
        try:
            bpy.data.objects.remove(ob, do_unlink=True)
        except Exception:
            pass
cam = bpy.data.objects.new('b27c', bpy.data.cameras.new('b27c'))
sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_specular_highlight = True
if sc.world is None:
    sc.world = bpy.data.worlds.new('b27w')
sc.world.color = (0.22, 0.22, 0.22)
try:
    sh.background_type = 'WORLD'
except Exception:
    pass
sc.render.film_transparent = False
sc.render.resolution_x = 800; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'

def place(which):
    if which == 'game34':
        t = Vector((0.0, -0.02, 1.22)); off = Vector((0.8, -1.2, 0.15)); cam.data.lens = 40
    elif which == 'campR':
        t = Vector((-0.05, -0.02, 1.22)); off = Vector((-0.8, -1.2, 0.15)); cam.data.lens = 40
    else:
        t = Vector((0.05, -0.14, 1.20)); off = Vector((0.35, -0.45, 0.08)); cam.data.lens = 50
    cam.location = t + off
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()

def shoot(act, fr, which, path):
    pose_clip(act, fr); place(which)
    sh.color_type = 'TEXTURE'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDER', path)

# befores (b24, no breast keys yet)
for act, fr in (('idle', 40), ('aim', 34), ('fire', 4), ('fire', 5)):
    for which in ('game34', 'zoomL', 'campR'):
        if act == 'idle' and which == 'campR':
            continue
        shoot(act, fr, which, os.path.join(RDIR, 'before', f'{act}{fr}_{which}.png'))

# -------- inverse-skin A and B --------
# Aim
pose_clip('aim', 34)
Paim = posed()
print('aim posed vs dump max mm', round(float(np.linalg.norm(Paim - D['Paim'], axis=1).max()) * 1000, 3),
      'gun dump/now', round(gun(D['Paim']), 3), round(gun(Paim), 3))
print('AIM A')
Dr_aim_A = inverse_skin(D['Qaim_A'], Paim)
print('AIM B')
Dr_aim_B = inverse_skin(D['Qaim_B'], Paim)

# Fire: all frames
fire_frames = [int(f) for f in D['fire_frames']]
pick = int(np.asarray(D["fire_pick"]).ravel()[0])
pick_idx = int(np.asarray(D["fire_pick_idx"]).ravel()[0])
Dr_fire_A_all = []; Dr_fire_B_all = []
for i, fr in enumerate(fire_frames):
    pose_clip('fire', fr)
    Pf = posed()
    print(f'FIRE f{fr} A')
    Dr_fire_A_all.append(inverse_skin(D['Qfire_A'][i], Pf))
    print(f'FIRE f{fr} B')
    Dr_fire_B_all.append(inverse_skin(D['Qfire_B'][i], Pf))

def spread(Drs, ref_i):
    ref = Drs[ref_i]
    return [float(np.linalg.norm(d - ref, axis=1).max()) * 1000 for d in Drs]

print('fire A rest-delta vs f', pick, 'max-mm', [round(x, 2) for x in spread(Dr_fire_A_all, pick_idx)])
print('fire B rest-delta vs f', pick, 'max-mm', [round(x, 2) for x in spread(Dr_fire_B_all, pick_idx)])
Dr_fire_A = Dr_fire_A_all[pick_idx]
Dr_fire_B = Dr_fire_B_all[pick_idx]
# also a mean rest-delta (in case one-key from pick is off on other frames)
Dr_fire_A_mean = np.mean(Dr_fire_A_all, axis=0)
Dr_fire_B_mean = np.mean(Dr_fire_B_all, axis=0)
print('fire A mean vs pick max mm', round(float(np.linalg.norm(Dr_fire_A_mean - Dr_fire_A, axis=1).max()) * 1000, 2))
print('fire B mean vs pick max mm', round(float(np.linalg.norm(Dr_fire_B_mean - Dr_fire_B, axis=1).max()) * 1000, 2))

def install(Dr_aim, Dr_fire, tag, outblend, rsub):
    # clear previous breast keys if re-running in this session
    for n in ('corr_aim_breast', 'corr_fire_breast'):
        remove_key(n)
    add_key('corr_aim_breast', Dr_aim)
    add_key('corr_fire_breast', Dr_fire)
    drive_key('corr_aim_breast', ('aim',))
    drive_key('corr_fire_breast', ('fire',))
    report = {}
    for act, frames in (('idle', [40]), ('walk', [12]), ('run', [8]),
                        ('aim', [1, 15, 34, 50, 70, 94]),
                        ('fire', fire_frames)):
        rows = []
        for fr in frames:
            pose_clip(act, fr)
            P = posed()
            kb = me.shape_keys.key_blocks
            row = dict(frame=fr, gun=gun(P),
                       aim_breast=float(kb['corr_aim_breast'].value),
                       fire_breast=float(kb['corr_fire_breast'].value),
                       idle_front=float(kb['corr_idle_front'].value),
                       aim_armpit=float(kb['corr_aim_armpit'].value))
            rows.append(row)
            if fr == frames[0] or act in ('aim', 'fire'):
                print(f'AFTER {tag} {act} f{fr} gun={row["gun"]:.2f} '
                      f'aimB={row["aim_breast"]:.2f} fireB={row["fire_breast"]:.2f} '
                      f'idleF={row["idle_front"]:.2f} armpit={row["aim_armpit"]:.2f}')
        report[act] = rows
    # renders
    for act, fr in (('idle', 40), ('aim', 34), ('fire', 5), ('fire', 4), ('walk', 12), ('run', 8)):
        for which in ('game34', 'zoomL', 'campR'):
            if act in ('idle', 'walk', 'run') and which == 'campR':
                continue
            shoot(act, fr, which, os.path.join(RDIR, rsub, f'{act}{fr}_{which}.png'))
    # extra fire in-betweens zoom
    for fr in fire_frames:
        shoot('fire', fr, 'zoomL', os.path.join(RDIR, rsub, f'fire{fr}_zoomL.png'))
        shoot('fire', fr, 'game34', os.path.join(RDIR, rsub, f'fire{fr}_game34.png'))
    bpy.ops.wm.save_as_mainfile(filepath=outblend)
    print('SAVED', outblend)
    with open(os.path.join(RDIR, rsub, 'after_metrics.json'), 'w') as f:
        json.dump(report, f, indent=2)
    return report

print('\n===== INSTALL A =====')
repA = install(Dr_aim_A, Dr_fire_A, 'A', OUTA, 'A')
print('\n===== INSTALL B =====')
repB = install(Dr_aim_B, Dr_fire_B, 'B', OUTB, 'B')
print('DONE bake A/B')
