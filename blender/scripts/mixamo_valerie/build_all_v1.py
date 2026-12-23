# One GLB: 4 state meshes on the Mixamo skeleton, meter units, idle/walk/run/aim/fire.
import bpy, bmesh, json, math
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
BIN="/workspace/tools/blender-4.2.3-linux-x64/blender"
SRCBLEND="/workspace/project2/mixamo/valerie_mixamo_v3.blend"
ORIG="/workspace/project2/source/Creamy_Chronicles/assets/char/char_valerie_binds.glb"
OUT="/workspace/project2/source/Creamy_Chronicles/assets/char/char_valerie_all.glb"
R={}
bpy.ops.wm.open_mainfile(filepath=SRCBLEND)
sc=bpy.context.scene
arm=bpy.data.objects["Valerie_Rig"]; intact=bpy.data.objects["state_intact"]
arm.data.pose_position='REST'; arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=True
bpy.context.view_layer.update()
def evbbox(o):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh(); vs=[e.matrix_world@v.co for v in m.vertices]; e.to_mesh_clear()
    return [(min(v[i] for v in vs),max(v[i] for v in vs)) for i in range(3)]
mixbb=evbbox(intact)
JW={n:arm.matrix_world@arm.data.bones["mixamorig:"+n].head_local for n in
    ["RightShoulder","RightArm","RightForeArm","RightHand","RightHandMiddle1","LeftShoulder","LeftArm","LeftForeArm","LeftHand","LeftHandMiddle1"]}
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=ORIG)
new=[o for o in bpy.data.objects if o not in before]
def find(prefix): return [o for o in new if o.name.split(".")[0]==prefix][0]
oi=find("state_intact"); ob=[oi.matrix_world@v.co for v in oi.data.vertices]
origbb=[(min(v[i] for v in ob),max(v[i] for v in ob)) for i in range(3)]
OFF=Vector([(mixbb[i][0]+mixbb[i][1])/2-(origbb[i][0]+origbb[i][1])/2 for i in range(2)]+[mixbb[2][0]-origbb[2][0]])
R["offset"]=tuple(round(c,5) for c in OFF)
states={n:find(n) for n in ["state_damaged","state_underwear","state_nude"]}
bpy.data.objects.remove(oi,do_unlink=True)
for n,o in states.items():
    o.name=n; o.data.name=n+"_mesh"
    for c in o.users_collection: c.objects.unlink(o)
    sc.collection.objects.link(o)
    o.matrix_world=Matrix.Translation(OFF)@o.matrix_world
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)

# ---------- nude: re-pose fused arms into the skeleton's A-pose before weight transfer ----------
nude=states["state_nude"]
def ycenter(vs,x,z,r=0.04):
    s=[v.y for v in vs if abs(v.x-x)<r and abs(v.z-z)<r]; return (min(s)+max(s))/2 if s else 0.0
NUDE=dict(sh_in=(-0.08,0.55),sh=(-0.24,0.53),el=(-0.32,0.33),wr=(-0.36,0.08),tip=(-0.39,-0.01))
def build_tmp_rig(obj):
    vs=[v.co for v in obj.data.vertices]
    a=bpy.data.armatures.new("tmp"); rig=bpy.data.objects.new("tmp_rig",a); sc.collection.objects.link(rig)
    for x in bpy.context.selected_objects: x.select_set(False)
    rig.select_set(True); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
    eb=a.edit_bones
    def P(x,z): z=z+OFF.z; x=x+OFF.x; return Vector((x,ycenter(vs,x,z),z))
    def nb(n,h,t,par=None,conn=False):
        b=eb.new(n); b.head=h; b.tail=t
        if par: b.parent=eb[par]; b.use_connect=conn
    nb("Hips",P(0,0.05),P(0,0.25)); nb("Spine",P(0,0.25),P(0,0.45),"Hips",True); nb("Chest",P(0,0.45),P(0,0.60),"Spine",True)
    nb("Head",P(0,0.60),P(0,0.95),"Chest",True)
    for side,sx in (("Right",1),("Left",-1)):
        f=lambda k:(NUDE[k][0]*sx,NUDE[k][1])
        nb(side+"Shoulder",P(*f("sh_in")),P(*f("sh")),"Chest")
        nb(side+"UpperArm",P(*f("sh")),P(*f("el")),side+"Shoulder",True)
        nb(side+"LowerArm",P(*f("el")),P(*f("wr")),side+"UpperArm",True)
        nb(side+"Hand",P(*f("wr")),P(*f("tip")),side+"LowerArm",True)
    for side,sx in (("Right",-1),("Left",1)):
        nb(side+"UpLeg",P(sx*0.15,-0.02),P(sx*0.15,-0.45),"Hips"); nb(side+"Leg",P(sx*0.15,-0.45),P(sx*0.135,-0.88),side+"UpLeg",True)
    bpy.ops.object.mode_set(mode='OBJECT'); return rig
def heat_weight(obj,rig):
    proxy=obj.copy(); proxy.data=obj.data.copy(); sc.collection.objects.link(proxy)
    bm=bmesh.new(); bm.from_mesh(proxy.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4); bm.to_mesh(proxy.data); bm.free()
    for x in bpy.context.selected_objects: x.select_set(False)
    proxy.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    pv=proxy.data.vertices; R["nude_proxy_unweighted"]=sum(1 for v in pv if not v.groups)
    kd=KDTree(len(pv))
    for v in pv: kd.insert(v.co,v.index)
    kd.balance(); names={g.index:g.name for g in proxy.vertex_groups}
    groups={n:obj.vertex_groups.new(name=n) for n in names.values()}
    for v in obj.data.vertices:
        _,j,_=kd.find(v.co)
        for g in pv[j].groups: groups[names[g.group]].add([v.index],g.weight,'REPLACE')
    bpy.data.objects.remove(proxy,do_unlink=True)
    m=obj.modifiers.new("tmp_arm",'ARMATURE'); m.object=rig
REPOSE_NUDE=False
if REPOSE_NUDE:
  rig=build_tmp_rig(nude); heat_weight(nude,rig)
if REPOSE_NUDE:
  def aim_to(bname,target_tail):
      pb=rig.pose.bones[bname]; M=pb.matrix.copy(); head=M.translation
      q=M.col[1].xyz.normalized().rotation_difference((target_tail-head).normalized())
      N=(q.to_matrix()@M.to_3x3()).to_4x4(); N.translation=head; pb.matrix=N; bpy.context.view_layer.update()
  bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='POSE')
  for side in ("Right","Left"):
      aim_to(side+"Shoulder",JW[side+"Arm"])
      aim_to(side+"UpperArm",JW[side+"ForeArm"])
      aim_to(side+"LowerArm",JW[side+"Hand"])
      aim_to(side+"Hand",JW[side+"HandMiddle1"])
  bpy.ops.object.mode_set(mode='OBJECT')
  for x in bpy.context.selected_objects: x.select_set(False)
  nude.select_set(True); bpy.context.view_layer.objects.active=nude
  bpy.ops.object.modifier_apply(modifier="tmp_arm")
  for vg in list(nude.vertex_groups): nude.vertex_groups.remove(vg)
  bpy.data.objects.remove(rig,do_unlink=True)
  
# ---------- weight transfer from skinned intact (rest pose) ----------
def nude_heat(o):
    # heat-weight nude on a copy of the Mixamo skeleton WITHOUT arm/hand bones (arms are fused behind the back)
    tmp=arm.copy(); tmp.data=arm.data.copy(); tmp.animation_data_clear(); sc.collection.objects.link(tmp)
    for x in bpy.context.selected_objects: x.select_set(False)
    tmp.select_set(True); bpy.context.view_layer.objects.active=tmp; bpy.ops.object.mode_set(mode='EDIT')
    for b in list(tmp.data.edit_bones):
        if any(k in b.name for k in ("Shoulder","Arm","Hand","weapon","End","Toe")): tmp.data.edit_bones.remove(b)
    bpy.ops.object.mode_set(mode='OBJECT')
    R["nude_heat_bones"]=[b.name for b in tmp.data.bones]
    proxy=o.copy(); proxy.data=o.data.copy(); sc.collection.objects.link(proxy)
    bm=bmesh.new(); bm.from_mesh(proxy.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4); bm.to_mesh(proxy.data); bm.free()
    for x in bpy.context.selected_objects: x.select_set(False)
    proxy.select_set(True); tmp.select_set(True); bpy.context.view_layer.objects.active=tmp
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    pv=proxy.data.vertices; R["nude_proxy_unweighted"]=sum(1 for v in pv if not any(g.weight>1e-4 for g in v.groups))
    kd=KDTree(len(pv))
    for v in pv: kd.insert(proxy.matrix_world@v.co,v.index)
    kd.balance(); names={g.index:g.name for g in proxy.vertex_groups}
    groups={n:o.vertex_groups.new(name=n) for n in names.values()}
    for v in o.data.vertices:
        _,j,_=kd.find(o.matrix_world@v.co)
        for g in pv[j].groups: groups[names[g.group]].add([v.index],g.weight,'REPLACE')
    bpy.data.objects.remove(proxy,do_unlink=True); bpy.data.objects.remove(tmp,do_unlink=True)
    # loose bits (hand stubs etc.) that heat could not reach: copy weights of nearest weighted vertex
    wv=[v for v in o.data.vertices if any(g.weight>1e-4 for g in v.groups)]
    zv=[v for v in o.data.vertices if not any(g.weight>1e-4 for g in v.groups)]
    kd2=KDTree(len(wv))
    for i,v in enumerate(wv): kd2.insert(v.co,i)
    kd2.balance(); gn={g.index:g for g in o.vertex_groups}
    for v in zv:
        _,i,_=kd2.find(v.co)
        for g in wv[i].groups: gn[g.group].add([v.index],g.weight,'REPLACE')
    R["nude_filled_from_nearest"]=len(zv)
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
for n,o in states.items():
    if n=="state_nude":
        nude_heat(o)
        R[n+"_unweighted"]=sum(1 for v in o.data.vertices if not any(g.weight>1e-4 for g in v.groups))
        mw=o.matrix_world.copy(); o.parent=arm; o.matrix_world=mw
        am=o.modifiers.new("Armature",'ARMATURE'); am.object=arm
        continue
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    for g in intact.vertex_groups: o.vertex_groups.new(name=g.name)
    m=o.modifiers.new("dt",'DATA_TRANSFER'); m.object=intact; m.use_vert_data=True
    m.data_types_verts={'VGROUP_WEIGHTS'}; m.vert_mapping='POLYINTERP_NEAREST'
    m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'
    bpy.ops.object.modifier_apply(modifier="dt")
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
    if n=="state_nude":
        # nude arms are sculpted fused behind the back: keep them rigid with the torso (no arm bones)
        armg=[g for g in o.vertex_groups if any(k in g.name for k in ("Shoulder","Arm","Hand"))]
        tg=o.vertex_groups["mixamorig:Spine1"]; moved=0
        ai={g.index for g in armg}
        for v in o.data.vertices:
            w=sum(g.weight for g in v.groups if g.group in ai)
            if w>0:
                moved+=1; cur=next((g.weight for g in v.groups if g.group==tg.index),0)
                for g in armg: g.remove([v.index])
                tg.add([v.index],cur+w,'REPLACE')
        R["nude_arm_verts_rigid"]=moved
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
    R[n+"_unweighted"]=sum(1 for v in o.data.vertices if not any(g.weight>1e-4 for g in v.groups))
    mw=o.matrix_world.copy(); o.parent=arm; o.matrix_world=mw
    am=o.modifiers.new("Armature",'ARMATURE'); am.object=arm
for x in bpy.context.selected_objects: x.select_set(False)
intact.select_set(True); bpy.context.view_layer.objects.active=intact
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)

# ---------- run clip (walk retimed x1.6) ----------
walk=bpy.data.actions["walk"]; run=walk.copy(); run.name="run"; run.use_fake_user=True
k=1/1.6
for fc in run.fcurves:
    for kp in fc.keyframe_points:
        for p in (kp.co,kp.handle_left,kp.handle_right): p.x=1+(p.x-1)*k
    fc.update()

# ---------- meter units: scale location fcurves, apply transforms ----------
rifle=bpy.data.objects["prop_story_rifle"]; muz=bpy.data.objects["muzzle"]; hg=bpy.data.objects["handguard"]
arm.data.pose_position='POSE'; arm.animation_data.action=bpy.data.actions["aim"]; sc.frame_set(20); bpy.context.view_layer.update()
pre=dict(muzzle=muz.matrix_world.translation.copy(),hg=hg.matrix_world.translation.copy(),bb=evbbox(intact),bbn=evbbox(states["state_nude"]))
S=arm.scale.x
for a in bpy.data.actions:
    for fc in a.fcurves:
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                for p in (kp.co,kp.handle_left,kp.handle_right): p.y*=S
            fc.update()
kids=[o for o in bpy.data.objects if o.parent==arm]
world={o.name:o.matrix_world.copy() for o in kids}
for x in bpy.context.selected_objects: x.select_set(False)
arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.context.view_layer.update()
for o in kids:  # re-seat children at their old world matrices, then bake their scale into mesh data
    o.matrix_world=world[o.name]
bpy.context.view_layer.update()
for o in kids:
    if o.type!='MESH': continue
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    if o is rifle:
        cw={c.name:c.matrix_world.copy() for c in o.children}
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        bpy.context.view_layer.update()
        for c in o.children: c.matrix_world=cw[c.name]
    else:
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.context.view_layer.update()
sc.frame_set(20); bpy.context.view_layer.update()
post=dict(muzzle=muz.matrix_world.translation.copy(),hg=hg.matrix_world.translation.copy(),bb=evbbox(intact),bbn=evbbox(states["state_nude"]))
R["unit_check"]=dict(muzzle_moved=round((pre["muzzle"]-post["muzzle"]).length,4),hg_moved=round((pre["hg"]-post["hg"]).length,4),
  intact_bb_pre=[tuple(round(x,3) for x in p) for p in pre["bb"]],intact_bb_post=[tuple(round(x,3) for x in p) for p in post["bb"]],
  nude_bb_post=[tuple(round(x,3) for x in p) for p in post["bbn"]])
R["scales"]={o.name:tuple(round(s,4) for s in o.scale) for o in [arm,rifle,intact]+list(states.values())}
for n in ["state_intact","state_damaged","state_underwear","state_nude"]:
    o=bpy.data.objects[n]; arm.data.pose_position='REST'; bpy.context.view_layer.update()
    R[n+"_rest_height"]=round(evbbox(o)[2][1]-evbbox(o)[2][0],3)
arm.data.pose_position='POSE'
# NLA rebuild
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
for a in bpy.data.actions:
    t=arm.animation_data.nla_tracks.new(); t.name=a.name; t.strips.new(a.name,int(a.frame_range[0]),a); t.mute=True
arm.animation_data.action=None
R["actions"]=[(a.name,tuple(a.frame_range)) for a in bpy.data.actions]
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_tangents=True,export_skins=True)
open('/tmp/all.json','w').write(json.dumps(R,indent=0))
