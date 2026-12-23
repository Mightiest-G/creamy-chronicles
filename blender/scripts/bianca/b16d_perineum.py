# B16d: spread perineum deformation: Hips share up to 0.6 at the midline below the vulva + strong weight smoothing in a 7 cm ball
import bpy,sys,json,math
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; R=float(A[2]) if len(A)>2 else 0.07; IT=int(A[3]) if len(A)>3 else 20; HW=float(A[4]) if len(A)>4 else 0.85
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; G={g.name:g for g in o.vertex_groups}; VG={g.index:g.name for g in o.vertex_groups}
C=Vector((0.0,0.02,0.55)); eyev=set(i for p in me.polygons if p.material_index==1 for i in p.vertices)
def ss(t): t=max(0,min(1,t)); return t*t*(3-2*t)
n=0
for v in me.vertices:
    if v.index in eyev: continue
    d=(v.co-C).length
    if d>R: continue
    wh=HW*ss(1-abs(v.co.x)/0.045)*ss(1-d/R)
    ws={VG[g.group]:g.weight for g in v.groups}
    if wh<=ws.get('mixamorig:Hips',0): continue
    add=wh-ws.get('mixamorig:Hips',0); rest=sum(w for k,w in ws.items() if k!='mixamorig:Hips') or 1
    for k,w in ws.items():
        if k!='mixamorig:Hips': G[k].add([v.index],w*(1-add/max(rest,1e-6)) if rest>add else w*0.4,'REPLACE')
    G['mixamorig:Hips'].add([v.index],ws.get('mixamorig:Hips',0)+add,'REPLACE'); n+=1
bpy.context.view_layer.objects.active=o
for x in bpy.context.scene.objects: x.select_set(x==o)
for v in me.vertices: v.select=(v.co-C).length<R*1.2 and v.index not in eyev
bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); me.use_paint_mask_vertex=True
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=IT,expand=0.0)
me.use_paint_mask_vertex=False; bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
for v in me.vertices: v.select=False
print('PERI',json.dumps(dict(hips_raised=n,unweighted=sum(1 for v in me.vertices if not v.groups))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
