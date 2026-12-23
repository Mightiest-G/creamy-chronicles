# B16e: per-clip additive arm layer, baked into the actions. Per frame (from the retargeted FK pose):
#  right hand moved by O=(out,fwd,up) in the posed chest frame (rotation kept), left hand IK'd onto the rifle foregrip
#  (rotation kept relative to the right hand), 2-bone IK with elbows pushed out by E (m) from their clip position.
import bpy,sys,json,math
from mathutils import Vector,Matrix,Quaternion
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; PAR=json.loads(A[2])
W='/workspace/project2/bianca_repair/work/'; import os; RA=json.load(open(os.environ.get('ATTACH',W+'b16_rifle_attach.json')))
Lr=Matrix(RA['local_matrix_in_hand']); FOREPALM=Vector((0.15,0.0,0.078))
bpy.ops.wm.open_mainfile(filepath=SRC)
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; me=body.data; VG={g.index:g.name for g in body.vertex_groups}
for t in arm.animation_data.nla_tracks: t.mute=True
bones=arm.data.bones; PB=arm.pose.bones; sc=bpy.context.scene
def rest(n): return bones[n].matrix_local
# left palm offset in left-hand local (rest)
pl=[v.co for v in me.vertices if sum(g.weight for g in v.groups if VG[g.group]=='mixamorig:LeftHand')>0.6]
plc=sum(pl,Vector())/len(pl); PLOFF=rest('mixamorig:LeftHand').inverted()@plc
def ik(S,T,L1,L2,pole):
    d=(T-S); dl=min(d.length,(L1+L2)*0.999); u=d.normalized(); T=S+u*dl
    a=(L1*L1-L2*L2+dl*dl)/(2*dl); h=math.sqrt(max(L1*L1-a*a,0)); pv=(pole-S); pv=pv-pv.dot(u)*u
    pv=pv.normalized() if pv.length>1e-8 else Vector((0,0,1))
    return S+u*a+pv*h, T
def swing(R,old,new): return old.normalized().rotation_difference(new.normalized())@R
rep={}
for clip,p in PAR.items():
    act=bpy.data.actions[clip]; arm.animation_data.action=act
    O=Vector(p.get('O',(0,0,0))); E=p.get('E',0.0); LH=p.get('LH',True); EF=p.get('EF',0.0); EU=p.get('EU',0.0); ES={'Right':p.get('ER',E),'Left':p.get('EL',E)}; OL=Vector(p.get('OL',(0,0,0)))
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
    frames={}
    for f in range(f0,f1+1):
        sc.frame_set(f); frames[f]={n:PB[n].matrix.copy() for n in ('mixamorig:Spine2','mixamorig:LeftShoulder','mixamorig:RightShoulder','mixamorig:LeftArm','mixamorig:RightArm','mixamorig:LeftForeArm','mixamorig:RightForeArm','mixamorig:LeftHand','mixamorig:RightHand')}
    lhd=[]
    for f,M in frames.items():
        Rc=M['mixamorig:Spine2'].to_quaternion()@rest('mixamorig:Spine2').to_quaternion().inverted()
        fwd=Rc@Vector((0,-1,0)); up=Rc@Vector((0,0,1)); lat=Rc@Vector((1,0,0))   # +x = her left
        new={}
        # right side
        Mh=M['mixamorig:RightHand']; Rh=Mh.to_quaternion()
        Th=Mh.translation+lat*(-O.x)+fwd*O.y+up*O.z
        # left target from rifle
        Mh_new=Matrix.LocRotScale(Th,Rh,None)
        MlL=M['mixamorig:LeftHand']; Rl_rel=Rh.inverted()@MlL.to_quaternion(); RlN=Rh@Rl_rel
        palm_w=Mh_new@(Lr@FOREPALM)
        TlL=palm_w-(RlN.to_matrix()@PLOFF)
        orig_rel=(MlL.translation-Mh.translation).length
        if not LH or orig_rel>0.45: TlL=MlL.translation+lat*(OL.x)+fwd*OL.y+up*OL.z
        lhd.append((TlL-MlL.translation).length)
        for side,T,Rhand in (('Right',Th,Rh),('Left',TlL,RlN)):
            s=-1 if side=='Right' else 1
            Ma=M['mixamorig:%sArm'%side]; Mf=M['mixamorig:%sForeArm'%side]
            S=Ma.translation; El=Mf.translation; Wr=M['mixamorig:%sHand'%side].translation
            L1=(El-S).length; L2=(Wr-El).length
            pole=El+lat*(s*ES[side])+fwd*EF+up*EU
            En,Tn=ik(S,T,L1,L2,pole)
            Ra=swing(Ma.to_quaternion(),El-S,En-S)
            Rf=swing(Mf.to_quaternion(),Wr-El,Tn-En)
            new[side]=(Matrix.LocRotScale(S,Ra,None),Matrix.LocRotScale(En,Rf,None),Matrix.LocRotScale(Tn,Rhand,None))
        frames[f]=(M,new)
    # write keys (overwrite rotation keys of the 6 bones)
    for f,(M,new) in frames.items():
        for side in ('Left','Right'):
            names=['mixamorig:%s%s'%(side,k) for k in ('Arm','ForeArm','Hand')]
            parentM=M['mixamorig:%sShoulder'%side]
            for n,Mp in zip(names,new[side]):
                b=bones[n]; L=b.parent.matrix_local.inverted()@b.matrix_local
                basis=(parentM@L).inverted()@Mp
                q=basis.to_quaternion(); pb=PB[n]; pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=q
                pb.keyframe_insert('rotation_quaternion',frame=f,group=n)
                parentM=Mp
    rep[clip]=dict(params=p,left_hand_move_max_m=round(max(lhd),3))
arm.animation_data.action=None
for pb in PB: pb.matrix_basis.identity()
print('ARMFIX',json.dumps(rep))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
