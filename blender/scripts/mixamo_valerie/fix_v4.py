# v3: readable rifle, per-clip rifle placement search with self-intersection tests, IK both arms, bake, export.
import bpy, bmesh, json, math, itertools
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SRC="/workspace/project2/mixamo/valerie_mixamo_v1.blend"
OUT="/workspace/project2/mixamo/char_valerie_mixamo_v4.glb"
bpy.ops.wm.open_mainfile(filepath=SRC)
sc=bpy.context.scene
arm=bpy.data.objects["Valerie_Rig"]
import os
RUNFBX="/workspace/project2/mixamo/anims/rifle_run.fbx"
if os.path.exists(RUNFBX):
    keep=set(bpy.data.objects); before=set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=RUNFBX)
    ra=[a for a in bpy.data.actions if a not in before]; ra=max(ra,key=lambda a:len(a.fcurves)); ra.name="run"; ra.use_fake_user=True
    for o in list(bpy.data.objects):
        if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
    for a in [a for a in bpy.data.actions if a not in before and a!=ra]: bpy.data.actions.remove(a)
    for fc in ra.fcurves:
        if fc.data_path=='pose.bones["mixamorig:Hips"].location' and fc.array_index in (0,2):
            k=fc.keyframe_points; f0,f1=k[0].co.x,k[-1].co.x; v0,v1=k[0].co.y,k[-1].co.y
            for kp in k:
                d=(v1-v0)*(kp.co.x-f0)/(f1-f0)
                kp.co.y-=d; kp.handle_left.y-=d; kp.handle_right.y-=d
            fc.update()
    REP_RUN=dict(frames=list(ra.frame_range),fcurves=len(ra.fcurves))
else: REP_RUN=None
body=bpy.data.objects["state_intact"]; rifle=bpy.data.objects["prop_story_rifle"]
P=lambda n: arm.pose.bones["mixamorig:"+n]
REP={}
REP["run_import"]=REP_RUN
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
def W(m): return arm.matrix_world@m
def ev(f): sc.frame_set(f); bpy.context.view_layer.update()
# ---------- readable rifle (local: grip at origin, muzzle -Y, top +Z, stock +Y) ----------
L=0.30
BUTT=Vector((0,L,0.04)); GUARD=Vector((0,-0.20,0.012)); MUZ=Vector((0,-0.60,0.065))
bm=bmesh.new(); parts=[]
def box(c,d,mat,rx=0):
    m=Matrix.Translation(Vector(c))@Matrix.Rotation(math.radians(rx),4,'X')@Matrix.Diagonal((d[0],d[1],d[2],1))
    r=bmesh.ops.create_cube(bm,size=1,matrix=m)
    for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index=mat
box((0,-0.02,0.06),(0.045,0.20,0.065),0)            # receiver (metal)
box((0,0.19,0.045),(0.034,0.22,0.055),1)            # stock (polymer)
box((0,L-0.012,0.03),(0.045,0.024,0.11),1)          # butt pad (tall, at back)
box((0,0.035,-0.02),(0.028,0.035,0.085),1,-18)      # pistol grip (raked back)
box((0,-0.075,-0.03),(0.026,0.05,0.12),0,12)        # magazine (raked forward)
box((0,-0.20,0.06),(0.05,0.14,0.05),1)              # handguard
box((0,-0.42,0.065),(0.016,0.30,0.016),0)           # thin barrel
box((0,-0.585,0.065),(0.028,0.04,0.028),0)          # muzzle brake
box((0,-0.26,0.10),(0.01,0.015,0.04),0)             # front sight post
box((0,-0.01,0.11),(0.03,0.09,0.035),0)             # optic/rear sight
old=rifle.data; me=bpy.data.meshes.new("prop_story_rifle_mesh"); bm.to_mesh(me)
m0=bpy.data.materials.new("rifle_metal"); m0.use_nodes=True; m0.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.02,0.022,0.025,1); m0.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=0.7
m1=bpy.data.materials.new("rifle_polymer"); m1.use_nodes=True; m1.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.16,0.12,0.07,1); m1.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=0.8
me.materials.append(m0); me.materials.append(m1); rifle.data=me; bpy.data.meshes.remove(old)
mz=bpy.data.objects["muzzle"]; mz.location=MUZ
hg=bpy.data.objects.new("handguard",None); sc.collection.objects.link(hg); hg.parent=rifle; hg.location=GUARD
# rifle sample points (verts + edge samples every 1.5cm)
RP=[]
for e in me.edges:
    a,b=me.vertices[e.vertices[0]].co,me.vertices[e.vertices[1]].co; n=max(1,int((a-b).length/0.015))
    RP+=[a.lerp(b,i/n) for i in range(n+1)]
REP["rifle_sample_pts"]=len(RP)
# ---------- body regions by dominant weight ----------
gname={g.index:g.name for g in body.vertex_groups}
def dom(v):
    gs=[(g.weight,gname[g.group]) for g in v.groups]; return max(gs)[1] if gs else ""
D=[dom(v) for v in body.data.vertices]
isHead=[("Head" in d) for d in D]
isNeck=[("Neck" in d) for d in D]
isCore=[any(k in d for k in ("Spine","Hips","UpLeg","Shoulder")) or h or nk for d,h,nk in zip(D,isHead,isNeck)]
isArm=[any(k in d for k in ("ForeArm","Hand")) for d in D]
isLeg=[("UpLeg" in d or d.endswith("Leg")) for d in D]
armIds=[i for i,a in enumerate(isArm) if a][::2]
polys=[tuple(p.vertices) for p in body.data.polygons]
corePolys=[p for p in polys if all(isCore[i] for i in p)]
headPolys=[p for p in polys if all(isHead[i] for i in p)]
bodyPolys=[p for p in polys if not any(isArm[i] for i in p)]
legPolys=[p for p in polys if all(isLeg[i] for i in p)]
REP["region_counts"]=dict(head=sum(isHead),core=sum(isCore),arm=sum(isArm))
def check():
    dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh()
    co=[be.matrix_world@v.co for v in m.vertices]; be.to_mesh_clear()
    core=BVHTree.FromPolygons(co,corePolys); head=BVHTree.FromPolygons(co,headPolys); bodyT=BVHTree.FromPolygons(co,bodyPolys); legT=BVHTree.FromPolygons(co,legPolys)
    def inside(t,p,tol=0.004,rng=0.08):
        loc,n,_,d=t.find_nearest(p,rng)
        return loc is not None and (p-loc).dot(n)<-tol
    hand=sum(1 for i in armIds if inside(core,co[i]))
    RW=rifle.matrix_world; pts=[RW@p for p in RP]
    rhead=sum(1 for p in pts if head.find_nearest(p,0.04)[0] is not None or inside(head,p,0.0,0.3))
    rcore=sum(1 for p in pts if inside(bodyT,p,0.003))
    rleg=sum(1 for p in pts if legT.find_nearest(p,0.06)[0] is not None)
    return hand,rhead,rcore,rleg
def rifle_rot(fwd,pitch):
    fwd=Vector((fwd.x,fwd.y,0)).normalized(); side=fwd.cross(Vector((0,0,1))).normalized()   # side = her right
    p=math.radians(pitch); f=(fwd*math.cos(p)+Vector((0,0,1))*math.sin(p)).normalized(); up=side.cross(f).normalized()
    return Matrix(((-side.x,-f.x,up.x),(-side.y,-f.y,up.y),(-side.z,-f.z,up.z))),side
arm.animation_data.action=bpy.data.actions["aim"]; ev(1)
O=(W(P("RightHand").matrix)).inverted()@rifle.matrix_world
Oi=O.inverted()
def mk(n):
    e=bpy.data.objects.new(n,None); sc.collection.objects.link(e); return e
tR=mk("tgt_RH"); tL=mk("tgt_LH")
# config: fwd, pitch, candidate offsets (right, forward, up) of butt relative to RightArm joint
FA=Vector((0.057,-0.998,0)); FW=Vector((0,-1,0))
CFG={
 "aim":  dict(fwd=FA,pitch=0),
 "fire": dict(fwd=FA,pitch=0),
 "walk": dict(fwd=FW,pitch=-25,pitches=(-20,-25,-30),grid=list(itertools.product((-0.04,-0.08,-0.12,-0.16,-0.20),(0.02,0.06,0.10,0.14),(-0.04,0.0,0.04,0.08)))),
 **({"run": dict(fwd=FW,pitch=-25,pitches=(-20,-25,-30),grid=list(itertools.product((-0.04,-0.08,-0.12,-0.16,-0.20),(0.02,0.06,0.10,0.14),(-0.04,0.0,0.04,0.08))))} if REP_RUN else {}),
 "idle": dict(fwd="hips",pitch=-45,pitches=(-40,-45),fwds=(0.25,0.5)),
}
GRID=list(itertools.product((0.0,-0.04,-0.08,-0.12),(0.06,0.10,0.14,0.18,0.22),(0.0,-0.04,-0.08)))  # (inward(-)/right(+) handled below)
def place(clip,c,off,f0,f1):
    for e in (tR,tL): e.animation_data_clear()
    ev(f0); S0=W(P("Spine2").matrix)
    fv=c["fwd"]
    if fv=="hips":
        rgt=W(P("RightUpLeg").matrix).translation-W(P("LeftUpLeg").matrix).translation; rgt.z=0; rgt.normalize()
        fv=Vector((0,0,1)).cross(rgt); fv=(fv*c.get("fwdmix",1.0)+Vector((0,-1,0))*(1-c.get("fwdmix",1.0))).normalized()
        REP["idle_fwd"]=tuple(round(x,3) for x in fv)
    rot,side=rifle_rot(fv,c["pitch"]); fwdh=Vector((fv.x,fv.y,0)).normalized()
    B=W(P("RightArm").matrix).translation+side*off[0]+fwdh*off[1]+Vector((0,0,off[2]))
    Rw0=rot.to_4x4(); Rw0.translation=B-(rot@BUTT)
    for f in range(f0,f1+1):
        ev(f)
        S=W(P("Spine2").matrix); Rw=S@S0.inverted()@Rw0
        loc,q,_=(Rw@Oi).decompose(); tR.matrix_world=Matrix.Translation(loc)@q.to_matrix().to_4x4()
        tR.keyframe_insert("location",frame=f); tR.keyframe_insert("rotation_euler",frame=f)
        tL.location=Rw@GUARD; tL.keyframe_insert("location",frame=f)
def reach(f):
    rh=(W(P("RightHand").matrix).translation-tR.matrix_world.translation).length
    palm=W(P("LeftHand").matrix)@Vector((0,P("LeftHand").length,0))
    return rh,(palm-hg.matrix_world.translation).length
newacts={}
for clip,c in CFG.items():
    src=bpy.data.actions[clip]; arm.animation_data.action=src
    f0,f1=int(src.frame_range[0]),int(src.frame_range[1]); step=max(1,(f1-f0)//10)
    k=P("RightForeArm").constraints.new('IK'); k.target=tR; k.chain_count=2; k.use_tail=True
    cr=P("RightHand").constraints.new('COPY_ROTATION'); cr.target=tR
    k=P("LeftHand").constraints.new('IK'); k.target=tL; k.chain_count=3; k.use_tail=True
    best=None; log=[]
    for off,pt,fm in itertools.product(c.get("grid",GRID),c.get("pitches",(c["pitch"],)),c.get("fwds",(1.0,))):
        off=(-off[0],off[1],off[2])  # positive = toward her right (away from face)
        c["pitch"]=pt; c["fwdmix"]=fm
        place(clip,c,off,f0,f1)
        tot=[0,0,0,0]; worst_reach=[0,0]
        for f in range(f0,f1+1,step):
            ev(f); h=check(); tot=[a+b for a,b in zip(tot,h)]
            r=reach(f); worst_reach=[max(worst_reach[0],r[0]),max(worst_reach[1],r[1])]
        pen=tot[0]+tot[1]*5+tot[2]+tot[3]*2+(1000 if worst_reach[0]>0.02 else 0)+(1000 if worst_reach[1]>0.05 else 0)
        score=pen+ (abs(off[0])+abs(off[1])+abs(off[2]))*10
        log.append((off,pt,tot,[round(x,3) for x in worst_reach],round(score,1)))
        if best is None or score<best[0]: best=(score,off,tot,worst_reach,pt,fm)
    c["pitch"]=best[4]; c["fwdmix"]=best[5]; REP[clip+"_fwdmix"]=best[5]
    REP[clip+"_best"]=dict(off=best[1],pitch=best[4],hits_hand_rifleHead_rifleCore=best[2],reach=[round(x,3) for x in best[3]])
    REP[clip+"_top5"]=sorted(log,key=lambda x:x[4])[:5]
    place(clip,c,best[1],f0,f1)
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True); bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.nla.bake(frame_start=f0,frame_end=f1,only_selected=False,visual_keying=True,clear_constraints=True,use_current_action=False,bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT')
    na=arm.animation_data.action; newacts[clip]=na
    # full-frame verification on baked action
    tot=[0,0,0,0]; bad=[]; pitch=[]; lhd=0
    for f in range(f0,f1+1):
        ev(f); h=check(); tot=[a+b for a,b in zip(tot,h)]
        if any(h): bad.append((f,h))
        d=rifle.matrix_world.to_3x3()@Vector((0,-1,0)); pitch.append(math.degrees(math.asin(d.normalized().z)))
        palm=W(P("LeftHand").matrix)@Vector((0,P("LeftHand").length,0)); lhd=max(lhd,(palm-hg.matrix_world.translation).length)
    REP[clip+"_verify"]=dict(frames=f1-f0+1,hits=tot,bad_frames=bad[:8],n_bad=len(bad),pitch=(round(min(pitch),1),round(max(pitch),1)),lh_guard_max=round(lhd,3))
    open('/tmp/v4.json','w').write(json.dumps(REP,indent=0))
# closed-grip finger layer: curl fingers about local X on every baked key
import mathutils
CURL={"1":math.radians(float(__import__("os").environ.get("CURL1","55"))),"2":math.radians(60),"3":math.radians(40)}
SIGN=float(__import__("os").environ.get("CURLSIGN","1"))
for clip,na in newacts.items():
    for side in ("Left","Right"):
        for fing in ("Index","Middle","Ring"):
            for seg in ("1","2","3"):
                bn=f"mixamorig:{side}Hand{fing}{seg}"; path=f'pose.bones["{bn}"].rotation_quaternion'
                fcs=[na.fcurves.find(path,index=i) for i in range(4)]
                if not all(fcs): continue
                dq=mathutils.Quaternion((1,0,0),SIGN*CURL[seg])
                for k in range(len(fcs[0].keyframe_points)):
                    q=mathutils.Quaternion([fcs[i].keyframe_points[k].co.y for i in range(4)])@dq
                    for i in range(4):
                        kp=fcs[i].keyframe_points[k]; kp.co.y=q[i]; kp.handle_left.y=q[i]; kp.handle_right.y=q[i]
                for f in fcs: f.update()
        # thumb: light curl
        for seg in ("2","3"):
            bn=f"mixamorig:{side}HandThumb{seg}"; path=f'pose.bones["{bn}"].rotation_quaternion'
            fcs=[na.fcurves.find(path,index=i) for i in range(4)]
            if not all(fcs): continue
            dq=mathutils.Quaternion((1,0,0),SIGN*math.radians(20))
            for k in range(len(fcs[0].keyframe_points)):
                q=mathutils.Quaternion([fcs[i].keyframe_points[k].co.y for i in range(4)])@dq
                for i in range(4):
                    kp=fcs[i].keyframe_points[k]; kp.co.y=q[i]; kp.handle_left.y=q[i]; kp.handle_right.y=q[i]
            for f in fcs: f.update()
for clip,na in newacts.items():
    o=bpy.data.actions.get(clip)
    if o and o is not na: bpy.data.actions.remove(o)
    na.name=clip; na.use_fake_user=True
    tr=arm.animation_data.nla_tracks.new(); tr.name=clip; tr.strips.new(clip,int(na.frame_range[0]),na); tr.mute=True
for a in list(bpy.data.actions):
    if a.name not in newacts: bpy.data.actions.remove(a)
for e in (tR,tL): bpy.data.objects.remove(e,do_unlink=True)
arm.animation_data.action=None
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True)
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/mixamo/valerie_mixamo_v4.blend")
open('/tmp/v4.json','w').write(json.dumps(REP,indent=0))
