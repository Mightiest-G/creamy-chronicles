# B16b: attach Bianca-Sniper-Rifle-Game.glb to weapon_r. Orientation = Valerie's rifle frame in RightHand space (barrel/up),
# re-aimed so the foregrip sits at the mean left-palm position of aim+fire; pistol grip at the right palm; scale from the palm spacing.
import bpy,sys,json,numpy as np
from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
W='/workspace/project2/bianca_repair/work/'; VR=json.load(open(W+'valerie_rifle_ref.json'))
GRIP=Vector((-0.247,0.0,0.046)); FORE=Vector((0.15,0.0,0.085))
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; me=body.data; VG={g.index:g.name for g in body.vertex_groups}
def palm(side):
    return np.array([v.index for v in me.vertices if sum(g.weight for g in v.groups if VG[g.group]=='mixamorig:'+side+'Hand')>0.6])
PR,PL=palm('Right'),palm('Left')
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene
def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=body.evaluated_get(dg); m=oe.to_mesh(); a=np.empty(len(m.vertices)*3); m.vertices.foreach_get('co',a); oe.to_mesh_clear(); return a.reshape(-1,3)
rel=[]
for act in ('aim','fire'):
    a=bpy.data.actions[act]; arm.animation_data.action=a
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1,4):
        sc.frame_set(f); P=posed(); Mh=arm.matrix_world@arm.pose.bones['mixamorig:RightHand'].matrix; inv=Mh.inverted()
        rel.append((list(inv@Vector(P[PR].mean(0))),list(inv@Vector(P[PL].mean(0)))))
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
sc.frame_set(1)
R=np.array([r[0] for r in rel]).mean(0); L=np.array([r[1] for r in rel]).mean(0); spread=np.array([r[1] for r in rel]).std(0)
gR=Vector(R); gL=Vector(L)
v=gL-gR; s=float(A[2]) if len(A)>2 else max(0.8,min(1.2,v.length/(FORE-GRIP).length))
# frame: x along (FORE-GRIP) rotated into v; up from Valerie orthogonalised
MODE=A[3] if len(A)>3 else 'palms'
up=Vector(VR['up']); xd=(Vector(VR['barrel']) if MODE=='valerie' else v).normalized(); up=(up-up.dot(xd)*xd).normalized(); yd=up.cross(xd)
Rl=Matrix((xd,yd,up)).transposed()      # rifle local x,y,z -> hand-local
# correct for FORE-GRIP not being exactly along +x
fg=(FORE-GRIP).normalized(); corr=fg.rotation_difference(Vector((1,0,0))).to_matrix()
Rl=Rl@corr if MODE!='valerie' else Rl
GOFF=Vector(json.loads(A[4])) if len(A)>4 else Vector((0,0,0))
gR=gR+GOFF
import math
TILT=math.radians(float(A[5])) if len(A)>5 else 0.0; RX=float(A[6]) if len(A)>6 else 0.0; RZ=float(A[7]) if len(A)>7 else 0.0
YAW=math.radians(float(A[8])) if len(A)>8 else 0.0
Rt=Matrix.Rotation(TILT,4,'Y')@Matrix.Rotation(YAW,4,'Z')
Lr=Matrix.Translation(gR)@Rl.to_4x4()@Matrix.Translation(Vector((RX,0,RZ)))@Rt@Matrix.Translation(-GRIP*s)@Matrix.Diagonal((s,s,s,1))
Mh0=arm.matrix_world@arm.data.bones['mixamorig:RightHand'].matrix_local
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath='/workspace/bianca/ex/Bianca-Sniper-Rifle-Game.glb')
new=[o for o in bpy.data.objects if o not in before]; rif=[o for o in new if o.type=='MESH'][0]
for o in new:
    if o is not rif: bpy.data.objects.remove(o,do_unlink=True)
rif.parent=None; rif.name='prop_bianca_rifle'; rif.data.name='prop_bianca_rifle'
bpy.context.view_layer.update()
rif.matrix_world=Mh0@Lr
rif.parent=arm; rif.parent_type='BONE'; rif.parent_bone='weapon_r'
bpy.context.view_layer.update()
rif.matrix_world=Mh0@Lr
bpy.context.view_layer.update()
info=dict(tilt_deg=round(math.degrees(TILT),1),yaw_deg=round(math.degrees(YAW),1),rx=RX,rz=RZ,mode=MODE,goff=list(GOFF),scale=round(s,3),length_m=round(0.983*s,3),right_palm_local=[round(x,3) for x in R],left_palm_local=[round(x,3) for x in L],left_palm_spread=[round(x,3) for x in spread],
          palm_distance=round(v.length,3),local_matrix_in_hand=[[round(x,5) for x in row] for row in Lr])
json.dump(info,open(W+'b16_rifle_attach.json','w'),indent=1)
print('RIFLE',json.dumps(info))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
