# B17 step 5: static right-hand grip. Per clip and finger (Middle/Ring/Pinky; index stays on the trigger, thumb unchanged):
# flexion axis = the local bone axis (X or Z, either sign) whose +10 deg rotation of joints 1-3 brings the fingertip closer to the RightHand head;
# then close the finger in 3 deg steps until any finger-surface sample (joint 2/3 heads, tip, mid points) is within CONTACT of the rifle surface (max 75 deg).
# Constant delta right-multiplied onto every key of the clip.  Args: src out [contact_mm]
import bpy,sys,json,numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); OUT=A[1]; CONTACT=(float(A[2]) if len(A)>2 else 9.0)/1000
arm=bpy.data.objects['Bianca_Rig']; rif=bpy.data.objects['prop_bianca_rifle']
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; RES={}
def samples(f):
    b=[arm.pose.bones['mixamorig:RightHand%s%d'%(f,j)] for j in (1,2,3)]
    P=[b[0].head.lerp(b[0].tail,0.6),b[1].head,b[1].head.lerp(b[1].tail,0.5),b[2].head,b[2].head.lerp(b[2].tail,0.5),b[2].tail]
    return [arm.matrix_world@p for p in P]
for c in ('idle','walk','run','aim','fire'):
    a=bpy.data.actions[c]; arm.animation_data.action=a; sc.frame_set(int(a.frame_range[0]))
    dg=bpy.context.evaluated_depsgraph_get(); bt=BVHTree.FromObject(rif.evaluated_get(dg),dg); mw=rif.matrix_world.copy(); mi=mw.inverted(); s=mw.to_scale()[0]
    hand=arm.matrix_world@arm.pose.bones['mixamorig:RightHand'].head
    RES[c]={}
    for f in ('Middle','Ring','Pinky'):
        bones=[arm.pose.bones['mixamorig:RightHand%s%d'%(f,j)] for j in (1,2,3)]
        for b in bones: b.rotation_mode='QUATERNION'
        q0=[b.rotation_quaternion.copy() for b in bones]
        def setang(ax,ang):
            dq=Quaternion(ax,np.radians(ang))
            for b,q in zip(bones,q0): b.rotation_quaternion=q@dq
            bpy.context.view_layer.update()
        def mind():
            return min(bt.find_nearest(mi@p)[3]*s for p in samples(f))
        setang((1,0,0),0); tip0=(samples(f)[-1]-hand).length; d0=mind(); best=None
        for ax in ((1,0,0),(-1,0,0),(0,0,1),(0,0,-1)):
            setang(ax,10); g=tip0-(samples(f)[-1]-hand).length
            if best is None or g>best[0]: best=(g,ax)
        ax=best[1]; ang=0
        if d0>CONTACT:
            for t in range(3,76,3):
                setang(ax,t)
                if mind()<=CONTACT: break
                ang=t
        setang(ax,ang); d1=mind()
        for b,q in zip(bones,q0): b.rotation_quaternion=q
        RES[c][f]=dict(axis=ax,deg=ang,tip_closing_mm=round(best[0]*1000,1),rifle_gap_before_mm=round(d0*1000,1),rifle_gap_after_mm=round(d1*1000,1))
        if ang:
            dq=Quaternion(ax,np.radians(ang))
            for b in bones:
                fcs=[a.fcurves.find('pose.bones["%s"].rotation_quaternion'%b.name,index=k) for k in range(4)]
                if None in fcs: print('NOFC',c,b.name); continue
                for k in range(len(fcs[0].keyframe_points)):
                    q=Quaternion([fcs[m].keyframe_points[k].co[1] for m in range(4)])@dq
                    for m in range(4):
                        kp=fcs[m].keyframe_points[k]; kp.co[1]=q[m]; kp.handle_left[1]=q[m]; kp.handle_right[1]=q[m]
                for fc in fcs: fc.update()
        print('GRIP',c,f,RES[c][f],flush=True)
arm.animation_data.action=None
for p in arm.pose.bones: p.matrix_basis.identity()
json.dump(RES,open(OUT.replace('.blend','_grip.json'),'w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
