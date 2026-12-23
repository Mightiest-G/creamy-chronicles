# Round-3 fix 1 (last resort, shared clips): carry BOTH hands -- and with them the rifle on weapon_r -- forward along the body's
# forward axis (Spine2 head -> breast-bone midpoint, made perpendicular to Spine2) by a per-clip constant, protract both
# clavicles (Left/RightShoulder about the Spine2 axis) and re-solve the 2-bone arm IK with the elbow pole pulled forward
# (pole = old pole + K*fwd). Bone lengths kept, hand WORLD orientation kept (grip and rifle/hand relation unchanged).
# Re-keys Shoulder/Arm/ForeArm/Hand (L+R) on every baked frame; constant offsets keep loops seamless.
# -- in.blend out.blend "clip:hand_m:pole_K:protract_deg,..."
import bpy,sys,math
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0])
CFG={x.split(":")[0]:tuple(map(float,x.split(":")[1:])) for x in a[2].split(",")}
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]; MW=arm.matrix_world; MWi=MW.inverted(); vl=bpy.context.view_layer
P=lambda n: arm.pose.bones["mixamorig:"+n]
for clip,(dl,KP,PR) in CFG.items():
    act=bpy.data.actions[clip]; arm.animation_data.action=act; f0,f1=int(act.frame_range[0]),int(math.ceil(act.frame_range[1]))
    prevq={}; dmax=0; emax=0
    for f in range(f0,f1+1):
        sc.frame_set(f); vl.update()
        up=(MW.to_3x3()@(P("Spine2").tail-P("Spine2").head)).normalized()
        sp=MW@P("Spine2").head; mid=(MW@arm.pose.bones["jiggle_breast_L"].head+MW@arm.pose.bones["jiggle_breast_R"].head)/2
        fwd=(mid-sp); fwd=(fwd-fwd.project(up)).normalized()
        H0={S:(MW@P(S+"Hand").matrix).copy() for S in ("Left","Right")}
        E0={S:(MW@P(S+"ForeArm").matrix).translation.copy() for S in ("Left","Right")}
        # 1) clavicle protraction: rotate about the up axis through the Shoulder head so the shoulder joint moves forward
        if PR:
            for S in ("Left","Right"):
                pb=P(S+"Shoulder"); M=MW@pb.matrix; o=M.translation.copy(); j=MW@P(S+"Arm").head
                best=None
                for sg in (1,-1):
                    R=Matrix.Rotation(math.radians(PR*sg),4,up); jn=o+(R.to_3x3()@(j-o))
                    if best is None or (jn-j).dot(fwd)>best[0]: best=((jn-j).dot(fwd),R)
                R=best[1]; nM=Matrix.Translation(o)@R@Matrix.Translation(-o)@M; pb.matrix=MWi@nM; vl.update()
        tgt={}
        for S in ("Left","Right"):
            A,F,H=P(S+"Arm"),P(S+"ForeArm"),P(S+"Hand")
            MA,MF=MW@A.matrix,MW@F.matrix; MH=H0[S]
            s,e,w=MA.translation.copy(),MF.translation.copy(),MH.translation.copy()
            la,lb=(e-s).length,(MW@H.matrix).translation.__sub__(e).length
            w2=w+fwd*dl; d=w2-s; L=min(d.length,la+lb-1e-4); dn=d.normalized()
            pole=(e-s)-(e-s).project(dn); pole.normalize(); pole=pole+fwd*KP; pole=(pole-pole.project(dn)).normalized()
            x=(la*la-lb*lb+L*L)/(2*L); h=math.sqrt(max(la*la-x*x,0)); e2=s+dn*x+pole*h; w2=s+dn*L
            R1=(e-s).rotation_difference(e2-s).to_matrix().to_4x4()
            nA=Matrix.Translation(s)@R1@Matrix.Translation(-s)@MA
            wf=R1.to_3x3()@((MW@H.matrix).translation-e); R2=wf.rotation_difference(w2-e2).to_matrix().to_4x4()
            nF=Matrix.Translation(e2)@R2@R1@Matrix.Translation(-e)@MF
            nH=MH.copy(); nH.translation=w2
            tgt[S]=(nA,nF,nH); dmax=max(dmax,(w2-w).length); emax=max(emax,(e2-E0[S]).length)
        for S,(nA,nF,nH) in tgt.items():
            for n,M in ((S+"Arm",nA),(S+"ForeArm",nF),(S+"Hand",nH)):
                pb=P(n); pb.matrix=MWi@M; vl.update()
        for S in ("Left","Right"):
            for n in (S+"Shoulder",S+"Arm",S+"ForeArm",S+"Hand"):
                pb=P(n); q=pb.rotation_quaternion.copy()
                if n in prevq and q.dot(prevq[n])<0: q.negate(); pb.rotation_quaternion=q
                prevq[n]=q.copy(); pb.keyframe_insert("rotation_quaternion",frame=f,group=pb.name); pb.keyframe_insert("location",frame=f,group=pb.name)
    print("HANDFWD",clip,"hand",dl,"poleK",KP,"protract",PR,"max hand move m",round(dmax,4),"max elbow move m",round(emax,4))
arm.animation_data.action=None
bpy.ops.wm.save_as_mainfile(filepath=a[1])
