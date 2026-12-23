# B16g: weight smoothing in a ball (centre cx,cy,cz radius R, IT iterations) - spreads Hips/UpLeg transition to stop the outer-glute crumple
import bpy,sys,json
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; C=Vector([float(x) for x in A[2].split(',')]); R=float(A[3]); IT=int(A[4])
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
isarm=lambda n: any(k in n for k in ('Hand','ForeArm','LeftArm','RightArm'))
eyev=set(i for p in me.polygons if p.material_index==1 for i in p.vertices)
bpy.context.view_layer.objects.active=o
for x in bpy.context.scene.objects: x.select_set(x==o)
n=0
for v in me.vertices:
    v.select=(v.co-C).length<R and v.index not in eyev and not any(isarm(VG[g.group]) and g.weight>0.01 for g in v.groups); n+=v.select
bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); me.use_paint_mask_vertex=True
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=IT,expand=0.0)
me.use_paint_mask_vertex=False; bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
for v in me.vertices: v.select=False
print('WSMOOTH',n,'unweighted',sum(1 for v in me.vertices if not v.groups))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
