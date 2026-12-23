# B14: retarget Valerie's 5 Mixamo rifle clips onto Bianca_Rig (world-rotation copy, scaled Hips, in-place walk/run), NLA tracks
import bpy,sys,json
from mathutils import Matrix,Vector,Quaternion
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
import math
ABDMAP={kv.split('=')[0]:math.radians(float(kv.split('=')[1])) for kv in A[2].split(',')} if len(A)>2 and '=' in A[2] else {}
ABD0=math.radians(float(A[2])) if len(A)>2 and '=' not in A[2] else 0.0
bpy.ops.wm.open_mainfile(filepath=SRC)
tgt=bpy.data.objects['Bianca_Rig']; tmw=tgt.matrix_world.copy()
if not tgt.animation_data: tgt.animation_data_create()
order=[]
def walk(b):
    order.append(b.name); [walk(c) for c in b.children]
for b in tgt.data.bones:
    if b.parent is None: walk(b)
CL=[('idle','rifle_idle'),('walk','rifle_walk'),('run','rifle_run'),('aim','rifle_aim'),('fire','rifle_fire')]
rep={}
for name,fb in CL:
    ABD=ABDMAP.get(name,ABD0)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f'/workspace/project2/mixamo/anims/{fb}.fbx',automatic_bone_orientation=False)
    new=[o for o in bpy.data.objects if o not in before]
    sa=[o for o in new if o.type=='ARMATURE'][0]; act=sa.animation_data.action
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
    smw=sa.matrix_world.copy()
    srest={b.name:(smw@b.matrix_local) for b in sa.data.bones}
    trest={b.name:(tmw@b.matrix_local) for b in tgt.data.bones}
    hn='mixamorig:Hips'
    ratio=trest[hn].translation.z/srest[hn].translation.z
    frames=list(range(f0,f1+1)); S={}
    sc=bpy.context.scene
    for f in frames:
        sc.frame_set(f); S[f]={pb.name:(smw@pb.matrix).copy() for pb in sa.pose.bones}
    # hips offsets, drift removal
    off={f:(S[f][hn].translation-srest[hn].translation)*ratio for f in frames}
    if name in ('walk','run'):
        a,b=off[f0],off[f1]
        for i,f in enumerate(frames):
            u=i/max(1,len(frames)-1); lin=a.lerp(b,u)
            off[f]=Vector((off[f].x-lin.x,off[f].y-lin.y,off[f].z))
    ta=bpy.data.actions.new(name); ta.use_fake_user=True; tgt.animation_data.action=ta
    missing=[n for n in order if n not in S[f0]]
    sc.frame_start=f0; sc.frame_end=f1
    for f in frames:
        P={}
        for n in order:
            pb=tgt.pose.bones[n]; bone=pb.bone
            Rrest_t=trest[n].to_quaternion()
            if n in S[f]:
                d=S[f][n].to_quaternion()@srest[n].to_quaternion().inverted()
                ty=(trest[n].to_3x3().normalized()@Vector((0,1,0))); sy=(srest[n].to_3x3().normalized()@Vector((0,1,0)))
                sw=ty.rotation_difference(sy)
                Rw=d@sw@Rrest_t
                if ABD and n in ('mixamorig:LeftArm','mixamorig:RightArm'):
                    sp=P['mixamorig:Spine2']; fwd=(sp.to_quaternion()@Vector((0,0,1))).normalized()   # Spine2 local z ~ body forward/back
                    ctr=sp.translation; bone_len=bone.length
                    best=None
                    for sg in (1,-1):
                        q=Quaternion(fwd,sg*ABD)@Rw
                        tail=P[bone.parent.name].translation  # approx shoulder
                        tip=tail+(q@Vector((0,1,0)))*bone_len
                        ax=(sp.to_quaternion()@Vector((0,1,0))).normalized(); r=(tip-ctr); r=r-r.dot(ax)*ax
                        if best is None or r.length>best[0]: best=(r.length,q)
                    Rw=best[1]
            else:
                Rw=None
            if bone.parent is None:
                head=trest[n].translation+off[f]
                Pw=Matrix.LocRotScale(head,Rw or Rrest_t,None)
                Pa=tmw.inverted()@Pw
                basis=bone.matrix_local.inverted()@Pa
            else:
                pp=P[bone.parent.name]; L=bone.parent.matrix_local.inverted()@bone.matrix_local
                if Rw is None:
                    basis=Matrix.Identity(4); Pa=pp@L
                else:
                    head=(pp@L).translation
                    Pa=Matrix.LocRotScale(head,(tmw.inverted().to_quaternion()@Rw),None)
                    basis=L.inverted()@pp.inverted()@Pa
            if bone.parent is None: Pa=bone.matrix_local@basis
            P[n]=Pa
            l,r,s=basis.decompose()
            pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=r
            pb.location=l if bone.parent is None else Vector()
            pb.keyframe_insert('rotation_quaternion',frame=f,group=n)
            if bone.parent is None: pb.keyframe_insert('location',frame=f,group=n)
    tr=tgt.animation_data.nla_tracks.new(); tr.name=name; tr.strips.new(name,f0,ta); tr.mute=True
    tgt.animation_data.action=None
    rep[name]=dict(frames=[f0,f1],ratio=round(ratio,3),missing=len(missing))
    for o in new:
        d=o.data; bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.actions.remove(act)
for pb in tgt.pose.bones: pb.matrix_basis.identity()
print('CLIPS',json.dumps(rep))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
