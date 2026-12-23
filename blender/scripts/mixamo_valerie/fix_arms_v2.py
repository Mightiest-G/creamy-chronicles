# Per-clip arm fix: IK both arms to a rifle placed per clip, bake, export GLB.
import bpy, json, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SRC="/workspace/project2/mixamo/valerie_mixamo_v1.blend"
OUT="/workspace/project2/source/Creamy_Chronicles/assets/char/char_valerie_mixamo.glb"
bpy.ops.wm.open_mainfile(filepath=SRC)
sc=bpy.context.scene
arm=bpy.data.objects["Valerie_Rig"]; body=bpy.data.objects["state_intact"]; rifle=bpy.data.objects["prop_story_rifle"]
P=lambda n: arm.pose.bones["mixamorig:"+n]
R={}
# remove NLA tracks; we'll rebuild
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
L=max(v.co.y for v in rifle.data.vertices)          # butt end (local +Y), grip at origin
BUTT=Vector((0,L,0.05)); GUARD=Vector((0,-0.15,0.01))
hg=bpy.data.objects.new("handguard",None); sc.collection.objects.link(hg); hg.parent=rifle; hg.location=GUARD
R["rifle_L"]=round(L,3)
def W(m): return arm.matrix_world@m
def ev(f): sc.frame_set(f); bpy.context.view_layer.update()
def rifle_rot(fwd,pitch_deg):
    fwd=Vector((fwd.x,fwd.y,0)).normalized(); side=fwd.cross(Vector((0,0,1))).normalized()
    p=math.radians(pitch_deg); f=(fwd*math.cos(p)+Vector((0,0,1))*math.sin(p)).normalized(); up=side.cross(f).normalized()
    return Matrix(((-side.x,-f.x,up.x),(-side.y,-f.y,up.y),(-side.z,-f.z,up.z)))
# hand->rifle offset (constant, weapon_r has no animation)
arm.animation_data.action=bpy.data.actions["aim"]; ev(1)
O=(W(P("RightHand").matrix)).inverted()@rifle.matrix_world
fwd_aim=Vector((0.057,-0.998,0))
def mk(n):
    e=bpy.data.objects.new(n,None); sc.collection.objects.link(e); return e
tR=mk("tgt_RH"); tL=mk("tgt_LH")
CFG={
 "aim":  dict(fwd=fwd_aim,pitch=0,  right=True, off=Vector((-0.03,-0.07,-0.06))),
 "fire": dict(fwd=fwd_aim,pitch=0,  right=True, off=Vector((-0.03,-0.07,-0.06))),
 "walk": dict(fwd=Vector((0,-1,0)),pitch=-35,right=True, off=Vector((-0.0,-0.07,-0.07))),
 "idle": dict(right=False),
}
newacts={}
for clip,c in CFG.items():
    src=bpy.data.actions[clip]; arm.animation_data.action=src
    f0,f1=int(src.frame_range[0]),int(src.frame_range[1])
    for e in (tR,tL): e.animation_data_clear()
    ev(f0); S0=W(P("Spine2").matrix)
    if c["right"]:
        rot=rifle_rot(c["fwd"],c["pitch"]).to_4x4()
        B=W(P("RightArm").matrix).translation+c["off"]
        Rw0=rot.copy(); Rw0.translation=B-(rot.to_3x3()@BUTT)
    for f in range(f0,f1+1):
        ev(f)
        if c["right"]:
            S=W(P("Spine2").matrix); Rw=S@S0.inverted()@Rw0
            H=Rw@O.inverted()
            loc,q,_=H.decompose(); tR.matrix_world=Matrix.Translation(loc)@q.to_matrix().to_4x4()
            tR.keyframe_insert("location",frame=f); tR.keyframe_insert("rotation_euler",frame=f)
        else:
            Rw=rifle.matrix_world
        tL.location=Rw@GUARD; tL.keyframe_insert("location",frame=f)
    # constraints
    if c["right"]:
        k=P("RightForeArm").constraints.new('IK'); k.target=tR; k.chain_count=2; k.use_tail=True
        cr=P("RightHand").constraints.new('COPY_ROTATION'); cr.target=tR
    k=P("LeftHand").constraints.new('IK'); k.target=tL; k.chain_count=3; k.use_tail=True
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True); bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.nla.bake(frame_start=f0,frame_end=f1,only_selected=False,visual_keying=True,clear_constraints=True,use_current_action=False,bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT')
    na=arm.animation_data.action; newacts[clip]=na
    # metrics in Blender across frames
    hidx=body.vertex_groups["mixamorig:Head"].index
    hv_ids=[v.index for v in body.data.vertices if any(g.group==hidx and g.weight>0.3 for g in v.groups)]
    m=dict(lh_dist_max=0,pitch=[],head_hits=0,rh_err_max=0)
    for f in range(f0,f1+1,max(1,(f1-f0)//10)):
        ev(f)
        palm=W(P("LeftHand").matrix)@Vector((0,P("LeftHand").length,0))
        m["lh_dist_max"]=max(m["lh_dist_max"],(palm-hg.matrix_world.translation).length)
        d=rifle.matrix_world.to_3x3()@Vector((0,-1,0)); m["pitch"].append(round(math.degrees(math.asin(d.normalized().z)),1))
        dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); me=be.to_mesh()
        rv=[rifle.matrix_world@v.co for v in rifle.data.vertices]
        bv=BVHTree.FromPolygons(rv,[p.vertices for p in rifle.data.polygons])
        # point-in/near test: head verts within 1cm of rifle surface
        hits=0
        for i in hv_ids[::3]:
            p=be.matrix_world@me.vertices[i].co
            r=bv.find_nearest(p,0.01)
            if r[0] is not None: hits+=1
        be.to_mesh_clear(); m["head_hits"]=max(m["head_hits"],hits)
    m["lh_dist_max"]=round(m["lh_dist_max"],3); R[clip]=m
for clip,na in newacts.items():
    old=bpy.data.actions.get(clip)
    if old and old is not na: bpy.data.actions.remove(old)
    na.name=clip; na.use_fake_user=True
    tr=arm.animation_data.nla_tracks.new(); tr.name=clip; tr.strips.new(clip,int(na.frame_range[0]),na); tr.mute=True
for a in list(bpy.data.actions):
    if a.name not in newacts: bpy.data.actions.remove(a)
for e in (tR,tL): bpy.data.objects.remove(e,do_unlink=True)
arm.animation_data.action=None
R["actions"]=[a.name for a in bpy.data.actions]
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True)
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/mixamo/valerie_mixamo.blend")
open('/tmp/v2.json','w').write(json.dumps(R))
