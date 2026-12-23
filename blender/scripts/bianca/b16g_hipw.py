# B16g hip weights: the outer/upper hip was ~1.0 UpLeg up to z 0.94 while the back glute is Hips -> shear fold (flap) at the back-lateral glute
# when the thigh turns. Cap UpLeg share by height (smoothstep 1.0 at Z_A -> CAP at Z_B), excess to Hips, then smooth the band. Args: src out Z_A Z_B CAP IT
import bpy,sys,json
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; ZA,ZB,CAP,IT=float(A[2]),float(A[3]),float(A[4]),int(A[5])
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; G={g.name:g for g in o.vertex_groups}; VG={g.index:g.name for g in o.vertex_groups}
arm=bpy.data.objects['Bianca_Rig']
for s in ('Left','Right'): print('JOINT',s,[round(c,3) for c in arm.matrix_world@arm.data.bones['mixamorig:'+s+'UpLeg'].head_local])
isarm=lambda n: any(k in n for k in ('Hand','ForeArm','LeftArm','RightArm'))
eyev=set(i for p in me.polygons if p.material_index==1 for i in p.vertices)
def ss(t): t=max(0,min(1,t)); return t*t*(3-2*t)
n=0; band=set()
for v in me.vertices:
    if v.index in eyev or not (ZA-0.03<v.co.z<ZB+0.05) or abs(v.co.x)<0.07: continue
    ws={VG[g.group]:g.weight for g in v.groups}
    if any(isarm(k) and w>0.01 for k,w in ws.items()): continue
    leg='mixamorig:'+('Left' if v.co.x>0 else 'Right')+'UpLeg'
    band.add(v.index)
    cap=1-(1-CAP)*ss((v.co.z-ZA)/(ZB-ZA)); w=ws.get(leg,0)
    if w<=cap: continue
    G[leg].add([v.index],cap,'REPLACE'); G['mixamorig:Hips'].add([v.index],ws.get('mixamorig:Hips',0)+w-cap,'REPLACE'); n+=1
bpy.context.view_layer.objects.active=o
for x in bpy.context.scene.objects: x.select_set(x==o)
for v in me.vertices: v.select=v.index in band
bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); me.use_paint_mask_vertex=True
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=IT,expand=0.0)
me.use_paint_mask_vertex=False; bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
for v in me.vertices: v.select=False
print('HIPW',json.dumps(dict(capped=n,band=len(band),unweighted=sum(1 for v in me.vertices if not v.groups))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
