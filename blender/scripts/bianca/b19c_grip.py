# B19 step 3: re-tighten the idle right grip by rotating the right HAND (constant local wrist offset dq on mixamorig:RightHand in the idle action)
# while compensating weapon_r so the rifle stays fixed in world space (forearm and stock clearance unchanged).
# Search dq (yaw/pitch/roll about the hand bone axes, degrees) so the right palm centroid -> rifle surface distance is ~TARGET over the idle frames.
# Args: src out [search-only]   env TARGET (m) GRID
import bpy,sys,os,json,itertools,numpy as np
from mathutils import Matrix,Quaternion,Euler,Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); OUT=A[1]
TG=float(os.environ.get('TARGET','0.016'))
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; rif=bpy.data.objects['prop_bianca_rifle']; me=body.data
for t in arm.animation_data.nla_tracks: t.mute=True
VG={g.index:g.name for g in body.vertex_groups}
PR=np.array([v.index for v in me.vertices if sum(g.weight for g in v.groups if VG[g.group]=='mixamorig:RightHand')>0.6])
HV=np.array([v.index for v in me.vertices if sum(g.weight for g in v.groups if 'RightHand' in VG[g.group])>0.5])
hb=arm.data.bones['mixamorig:RightHand']; wbn=arm.data.bones['weapon_r']
Hrest=hb.matrix_local; Mo=arm.matrix_world; Mb=body.matrix_world
prest=Vector(np.mean([me.vertices[i].co[:] for i in PR],0))
# palm/hand points in hand-bone rest space (armature space)
toA=Mo.inverted()@Mb
Ploc=Hrest.inverted()@(toA@prest)
Hloc=[Hrest.inverted()@(toA@me.vertices[int(i)].co) for i in HV[::4]]
act=bpy.data.actions['idle']; arm.animation_data.action=act
f0,f1=int(act.frame_range[0]),int(act.frame_range[1]); FR=list(range(f0,f1+1,6))
sc=bpy.context.scene; data=[]
for f in FR:
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    H=arm.pose.bones['mixamorig:RightHand'].matrix.copy()
    re=rif.evaluated_get(dg); M=Mo.inverted()@re.matrix_world
    bt=BVHTree.FromPolygons([M@v.co for v in re.data.vertices],[p.vertices[:] for p in re.data.polygons])
    data.append((H,bt))
def ev(e):
    dq=Euler([np.radians(x) for x in e],'XYZ').to_matrix().to_4x4()
    ds=[]; ins=0
    for H,bt in data:
        p=H@dq@Ploc; loc,n,i,d=bt.find_nearest(p); ds.append(d)
        for q in Hloc:
            q2=H@dq@q; loc,n,i,d2=bt.find_nearest(q2)
            if loc is not None and (q2-loc).dot(n)<-0.012: ins+=1
    return float(np.mean(ds)),float(np.max(ds)),ins
b=ev((0,0,0)); print('BASE palm mean %.1f max %.1f deep-inside %d'%(b[0]*1000,b[1]*1000,b[2]))
G=json.loads(os.environ.get('GRID','[[-16,17,4],[-16,17,4],[-16,17,4]]'))
best=None
for e in itertools.product(range(*G[0]),range(*G[1]),range(*G[2])):
    m,mx,ins=ev(e)
    c=abs(mx-TG)*1000+ (m<0.010)*20 + ins*2 + 0.05*sum(abs(x) for x in e)
    if best is None or c<best[0]: best=(c,e,m,mx,ins)
print('BEST',best[1],'palm mean %.1f max %.1f deep-inside %d'%(best[2]*1000,best[3]*1000,best[4]))
if len(A)>2: sys.exit(0)
e=best[1]; DQ=Euler([np.radians(x) for x in e],'XYZ').to_quaternion(); DQm=DQ.to_matrix().to_4x4()
# 1) hand keys q' = q @ dq
pb=arm.pose.bones['mixamorig:RightHand']; dp='pose.bones["mixamorig:RightHand"].rotation_quaternion'
fcs=[act.fcurves.find(dp,index=i) for i in range(4)]
n=len(fcs[0].keyframe_points)
for k in range(n):
    q=Quaternion([fcs[i].keyframe_points[k].co[1] for i in range(4)]); q2=q@DQ
    for i in range(4):
        kp=fcs[i].keyframe_points[k]; dv=q2[i]-kp.co[1]; kp.co[1]=q2[i]; kp.handle_left[1]+=dv; kp.handle_right[1]+=dv
for fc in fcs: fc.update()
# 2) weapon_r compensation: B' = Wr^-1 dq^-1 Wr B  (Wr = hand rest -> weapon rest)
Wr=hb.matrix_local.inverted()@wbn.matrix_local
wp='pose.bones["weapon_r"]'
L=[act.fcurves.find(wp+'.location',index=i) for i in range(3)]; Q=[act.fcurves.find(wp+'.rotation_quaternion',index=i) for i in range(4)]
for k in range(len(L[0].keyframe_points)):
    loc=Vector([L[i].keyframe_points[k].co[1] for i in range(3)]); q=Quaternion([Q[i].keyframe_points[k].co[1] for i in range(4)])
    B=Matrix.Translation(loc)@q.to_matrix().to_4x4()
    B2=Wr.inverted()@DQm.inverted()@Wr@B
    l2,q2,s2=B2.decompose()
    for i in range(3):
        kp=L[i].keyframe_points[k]; kp.co[1]=l2[i]; kp.handle_left[1]=l2[i]; kp.handle_right[1]=l2[i]
    for i in range(4):
        kp=Q[i].keyframe_points[k]; kp.co[1]=q2[i]; kp.handle_left[1]=q2[i]; kp.handle_right[1]=q2[i]
for fc in L+Q: fc.update()
print('APPLIED dq deg',e)
arm.animation_data.action=None
for b_ in arm.pose.bones: b_.matrix_basis.identity()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
