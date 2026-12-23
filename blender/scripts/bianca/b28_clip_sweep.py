# B28 step 3: sweep a small aim/fire clavicle+shoulder lift reduction on b24_final.
# Does not save the file. Writes /tmp/b28/clip_sweep.json
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Quaternion

SRC = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=SRC)
o = bpy.data.objects['char_bianca_nude']
me = o.data
arm = bpy.data.objects['Bianca_Rig']
rif = bpy.data.objects['prop_bianca_rifle']
sc = bpy.context.scene
nv = len(me.vertices)

# bone names
def bn(name):
    for pref in ('mixamorig:', ''):
        n = pref + name
        if n in arm.pose.bones:
            return n
    raise KeyError(name)

LS, RS = bn('LeftShoulder'), bn('RightShoulder')
LA, RA = bn('LeftArm'), bn('RightArm')
RH, RSHld = bn('RightHand'), bn('RightShoulder')
# weapon bone
WR = 'weapon_r' if 'weapon_r' in arm.pose.bones else bn('weapon_r')

GUN = (27388, 27781)
Rrest = np.array([v.co[:] for v in me.vertices])
l0g = float(np.linalg.norm(Rrest[GUN[0]] - Rrest[GUN[1]]))

def pose_clip(act, frame):
    if arm.animation_data:
        for t in arm.animation_data.nla_tracks:
            t.mute = True
    arm.animation_data.action = bpy.data.actions[act]
    sc.frame_set(int(frame))
    bpy.context.view_layer.update()

def posed():
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    m = oe.to_mesh()
    P = np.empty(nv * 3)
    m.vertices.foreach_get('co', P)
    oe.to_mesh_clear()
    return P.reshape(-1, 3)

def gun(P):
    return float(np.linalg.norm(P[GUN[0]] - P[GUN[1]]) / l0g), float(np.linalg.norm(P[GUN[0]] - P[GUN[1]]) * 1000)

def elev_deg(bname):
    """Angle of the bone's +Y (Mixamo bone axis) vs world -Z (down) ... use bone vector shoulder->arm or arm->forearm vs world down / vs spine."""
    pb = arm.pose.bones[bname]
    # world direction of the bone (head to tail)
    d = (pb.tail - pb.head).normalized()
    # elevation vs world -Z (Blender Z-up: down is -Z). For a hanging arm d≈(0,0,-1).
    # "lift" = angle from down toward +Y / horizontal / up.
    down = Vector((0, 0, -1))
    ang = math.degrees(down.angle(d))
    return ang

def world_head(bname):
    pb = arm.pose.bones[bname]
    return list((arm.matrix_world @ pb.head))

def rifle_metrics():
    # palm: RightHand head to rifle bbox/nearest; stock: rifle verts near butt vs RightShoulder
    dg = bpy.context.evaluated_depsgraph_get()
    Mr = rif.matrix_world
    hand = arm.matrix_world @ arm.pose.bones[RH].head
    sh = arm.matrix_world @ arm.pose.bones[RSHld].head
    # rifle verts in world
    re = rif.evaluated_get(dg)
    # use object origin + bound, and a few verts
    RV = [Mr @ v.co for v in rif.data.vertices]
    # nearest rifle vert to hand, to shoulder
    d_hand = min((rv - hand).length for rv in RV) * 1000
    d_sh = min((rv - sh).length for rv in RV) * 1000
    # rifle origin
    orig = Mr.translation
    return dict(palm_mm=round(d_hand, 1), stock_mm=round(d_sh, 1),
                hand=list(hand), shoulder=list(sh), rif_orig=list(orig))

def apply_k(k, bones):
    """Slerp each bone's current basis rotation toward identity by k (k=0.2 => 20% less authored offset)."""
    ident = Quaternion((1, 0, 0, 0))
    for name in bones:
        pb = arm.pose.bones[name]
        if pb.rotation_mode != 'QUATERNION':
            # convert
            q = pb.matrix_basis.to_quaternion()
        else:
            q = pb.rotation_quaternion.copy()
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = ident.slerp(q, 1.0 - k)
    bpy.context.view_layer.update()

# leftover region stretch
X0 = -0.0195
E = [(int(e.vertices[0]), int(e.vertices[1])) for e in me.edges]

def leftover(P, thr=3.0):
    rows = []
    for a, b in E:
        mid = 0.5 * (Rrest[a] + Rrest[b])
        if not (1.06 < mid[2] < 1.23 and 0.07 < abs(mid[0] - X0) < 0.19 and -0.085 < mid[1] < 0.085):
            continue
        l0 = np.linalg.norm(Rrest[a] - Rrest[b])
        if l0 < 1e-6 or l0 > 0.04:
            continue
        r = np.linalg.norm(P[a] - P[b]) / l0
        if r >= thr:
            rows.append((float(r), a, b, float(l0 * 1000)))
    rows.sort(reverse=True)
    return rows

# ---------- baseline report ----------
report = {'bones': {'LS': LS, 'RS': RS, 'LA': LA, 'RA': RA, 'RH': RH, 'WR': WR}}
for act, fr in (('idle', 40), ('aim', 34), ('fire', 5), ('walk', 12), ('run', 8)):
    pose_clip(act, fr)
    P = posed()
    rec = dict(act=act, frame=fr, gun=gun(P),
               elev={n: round(elev_deg(n), 2) for n in (LS, RS, LA, RA)},
               rifle=rifle_metrics(),
               nleft3=len(leftover(P, 3.0)),
               top=leftover(P, 3.0)[:5])
    report.setdefault('baseline', []).append(rec)
    print('BASE', act, 'gun', rec['gun'], 'elev', rec['elev'], 'rifle', rec['rifle'],
          '>3x', rec['nleft3'], flush=True)

# ---------- sweep ----------
SETS = {
    'shoulders': [LS, RS],
    'shoulders_arms': [LS, RS, LA, RA],
    'arms_only': [LA, RA],
}
KS = [0.08, 0.12, 0.16, 0.20, 0.25, 0.30, 0.40]
sweep = []
for tag, bones in SETS.items():
    for k in KS:
        row = {'set': tag, 'k': k, 'poses': []}
        for act, fr in (('aim', 34), ('fire', 5)):
            pose_clip(act, fr)
            apply_k(k, bones)
            P = posed()
            rec = dict(act=act, frame=fr, gun=gun(P),
                       elev={n: round(elev_deg(n), 2) for n in (LS, RS, LA, RA)},
                       rifle=rifle_metrics(),
                       nleft3=len(leftover(P, 3.0)),
                       top=leftover(P, 2.5)[:4])
            row['poses'].append(rec)
            print(f'SWEEP {tag} k={k} {act} gun={rec["gun"]} elev={rec["elev"]} rif={rec["rifle"]} >3x={rec["nleft3"]}', flush=True)
        sweep.append(row)
report['sweep'] = sweep
os.makedirs('/tmp/b28', exist_ok=True)
json.dump(report, open('/tmp/b28/clip_sweep.json', 'w'), indent=2)
print('WROTE /tmp/b28/clip_sweep.json')
print('DONE sweep')
