# B16c: soften perineum / inner-thigh weights: wider Hips blend at the midline bottom + strong local weight smoothing
import bpy,sys,json,collections
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; HW=float(A[2]) if len(A)>2 else 0.6; RAD=float(A[3]) if len(A)>3 else 0.07; REP=int(A[4]) if len(A)>4 else 20
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; G={g.name:g for g in o.vertex_groups}; VG={g.index:g.name for g in o.vertex_groups}
C=Vector((0.0,0.02,0.56))
def ss(t): t=max(0,min(1,t)); return t*t*(3-2*t)
n=0; reg=[]
for v in me.vertices:
    d=(v.co-C); dd=Vector((d.x*1.0,d.y*0.8,d.z*1.3)).length
    if dd>RAD: continue
    reg.append(v.index)
    wh=HW*ss(1-dd/RAD)*ss(1-abs(v.co.x)/0.06)
    ws={VG[g.group]:g.weight for g in v.groups}
    cur=ws.get('mixamorig:Hips',0)
    if wh<=cur: continue
    new={k:w*(1-wh)/max(1e-6,1-cur) for k,w in ws.items() if k!='mixamorig:Hips'}; new['mixamorig:Hips']=wh
    for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
    for k,w in new.items():
        if w>1e-4: G[k].add([v.index],w,'REPLACE')
    n+=1
bpy.context.view_layer.objects.active=o
for x in bpy.context.scene.objects: x.select_set(x==o)
for v in me.vertices: v.select=False
for i in reg: me.vertices[i].select=True
bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); me.use_paint_mask_vertex=True
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=REP,expand=0.0)
me.use_paint_mask_vertex=False; bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4); bpy.ops.object.vertex_group_normalize_all(lock_active=False)
print('PERI',json.dumps(dict(region=len(reg),hips_raised=n)))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
