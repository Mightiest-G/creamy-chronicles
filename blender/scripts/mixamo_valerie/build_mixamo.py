import bpy, bmesh, json
from mathutils import Vector, Matrix
A="/workspace/project2/mixamo/anims/"
OUT="/workspace/project2/source/Creamy_Chronicles/assets/char/char_valerie_mixamo.glb"
R={}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=A+"valerie_tpose.fbx")
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; arm.name="Valerie_Rig"
body=[o for o in bpy.data.objects if o.type=='MESH'][0]; body.name="state_intact"
for ac in list(bpy.data.actions): bpy.data.actions.remove(ac)
keep=set(bpy.data.objects)
acts={}
for clip,f in [("idle","rifle_idle"),("walk","rifle_walk"),("aim","rifle_aim"),("fire","rifle_fire")]:
    before=set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=A+f+".fbx")
    ac=[a for a in bpy.data.actions if a not in before][0]; ac.name=clip; ac.use_fake_user=True
    for o in list(bpy.data.objects):
        if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
    acts[clip]=ac
# walk: remove forward travel (Hips location index 2 trends linearly), keep bob
w=acts["walk"]
for fc in w.fcurves:
    if fc.data_path=='pose.bones["mixamorig:Hips"].location' and fc.array_index in (0,2):
        k=fc.keyframe_points; f0,f1=k[0].co.x,k[-1].co.x; v0,v1=k[0].co.y,k[-1].co.y
        for kp in k:
            t=(kp.co.x-f0)/(f1-f0); d=v0+(v1-v0)*t-v0
            kp.co.y-=d; kp.handle_left.y-=d; kp.handle_right.y-=d
        fc.update()
        R["walk_hips_idx%d_drift_removed"%fc.array_index]=round(v1-v0,2)
# NLA tracks
arm.animation_data_create()
for n,ac in acts.items():
    tr=arm.animation_data.nla_tracks.new(); tr.name=n; tr.strips.new(n,int(ac.frame_range[0]),ac); tr.mute=True
# weapon_r bone
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones; rh=eb["mixamorig:RightHand"]
wb=eb.new("weapon_r"); wb.head=rh.head.copy(); wb.tail=rh.head+(rh.tail-rh.head); wb.parent=rh; wb.use_deform=False
bpy.ops.object.mode_set(mode='OBJECT')
R["rest_RightHand_world"]=tuple(round(c,3) for c in arm.matrix_world@arm.data.bones["mixamorig:RightHand"].head_local)
# evaluate aim pose
arm.animation_data.action=acts["aim"]; bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
def wp(b,tail=False):
    pb=arm.pose.bones[b]; return arm.matrix_world@(pb.tail if tail else pb.head)
rhand=wp("mixamorig:RightHand"); lhand=wp("mixamorig:LeftHand"); rsh=wp("mixamorig:RightArm")
rmid=wp("mixamorig:RightHandMiddle1") if "mixamorig:RightHandMiddle1" in arm.pose.bones else rhand
grip=(rhand+rmid)/2
fwd=lhand-grip; fwd.z=0; fwd.normalize()
up=Vector((0,0,1)); side=fwd.cross(up).normalized()
R.update(aim_rhand=tuple(round(c,3) for c in rhand),aim_lhand=tuple(round(c,3) for c in lhand),aim_rshoulder=tuple(round(c,3) for c in rsh),fwd=tuple(round(c,3) for c in fwd))
# rifle mesh: local origin at grip, barrel along local -Y, up +Z, butt toward +Y
bm=bmesh.new()
def box(c,d): bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(Vector(c))@Matrix.Diagonal((d[0],d[1],d[2],1)))
# measure stock length so butt reaches shoulder
L=max(0.12,((rsh-grip).dot(-fwd)))
box((0,L*0.55,0.05),(0.04,L*0.9,0.075))     # stock to shoulder
box((0,0.0,0.06),(0.045,0.16,0.06))        # receiver
box((0,0.0,0.005),(0.028,0.035,0.07))      # pistol grip
box((0,-0.15,0.06),(0.04,0.16,0.045))      # handguard
box((0,-0.33,0.065),(0.018,0.22,0.018))    # barrel
box((0,-0.01,0.105),(0.02,0.08,0.03))      # sight rail
me=bpy.data.meshes.new("prop_story_rifle_mesh"); bm.to_mesh(me)
mat=bpy.data.materials.new("rifle_metal"); mat.use_nodes=True
p=mat.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value=(0.03,0.035,0.04,1); p.inputs["Metallic"].default_value=0.6; p.inputs["Roughness"].default_value=0.4
me.materials.append(mat)
rifle=bpy.data.objects.new("prop_story_rifle",me); bpy.context.scene.collection.objects.link(rifle)
mz=bpy.data.objects.new("muzzle",None); bpy.context.scene.collection.objects.link(mz); mz.parent=rifle; mz.location=(0,-0.44,0.065)
rot=Matrix((( -side.x, -fwd.x, up.x),(-side.y,-fwd.y,up.y),(-side.z,-fwd.z,up.z)))  # local X->-side, local -Y->fwd, Z->up
target=Matrix.Translation(grip-up*0.0)@rot.to_4x4()
rifle.parent=arm; rifle.parent_type='BONE'; rifle.parent_bone="weapon_r"
bpy.context.view_layer.update(); rifle.matrix_world=target; bpy.context.view_layer.update()
R["muzzle_aim_world"]=tuple(round(c,3) for c in mz.matrix_world.translation)
R["butt_aim_world"]=tuple(round(c,3) for c in rifle.matrix_world@Vector((0,L,0.05)))
# metallic/roughness texture
bm_mat=body.data.materials[0]; nt=bm_mat.node_tree; P=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
img=bpy.data.images.load("/workspace/project2/mixamo/tex/texture_0_metallic_roughness_001.png"); img.colorspace_settings.name='Non-Color'
tn=nt.nodes.new("ShaderNodeTexImage"); tn.image=img
sp=nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(tn.outputs["Color"],sp.inputs["Color"]); nt.links.new(sp.outputs["Green"],P.inputs["Roughness"]); nt.links.new(sp.outputs["Blue"],P.inputs["Metallic"])
uv=[n for n in nt.nodes if n.type=='TEX_IMAGE' and n is not tn]
R["body_imgs"]=[n.image.name for n in uv]
arm.animation_data.action=None
for o in bpy.context.selected_objects: o.select_set(False)
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_image_format='AUTO')
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/mixamo/valerie_mixamo.blend")
open('/tmp/mx_report.json','w').write(json.dumps(R,indent=0))
