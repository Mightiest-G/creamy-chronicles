# gates + export. env: BLEND, OUTGLB (optional), TAG
import bpy, os, json, time, math
from mathutils import Vector
BLEND=os.environ['BLEND']; TAG=os.environ.get('TAG','x'); OUT=os.environ.get('OUTGLB')
ROOT='/workspace/project2/cast300k'
FRAMES={'idle':39,'walk':13,'run':2,'aim':62,'fire':7}
BAR={'idle':71.09,'walk':75.61,'run':76.91,'aim':68.36,'fire':68.70}; EPS=0.5
bpy.ops.wm.open_mainfile(filepath=BLEND)
bpy.app.handlers.save_pre.append(lambda *_: (_ for _ in ()).throw(RuntimeError('no save in gates')))
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
arm=bpy.data.objects['Armature']
def clear():
    arm.animation_data.action=None
    for pb in arm.pose.bones: pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0); pb.scale=(1,1,1)
    bpy.context.view_layer.update()
def ev():
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh(); c=[e.matrix_world@v.co for v in m.vertices]; e.to_mesh_clear(); return c
def vg_sets(pred,wmin=0.35):
    ids=set(); names={g.index:g.name for g in me.vertex_groups}
    for i,v in enumerate(me.data.vertices):
        for g in v.groups:
            if pred(names[g.group]) and g.weight>=wmin: ids.add(i)
    return ids
PALM=vg_sets(lambda n:'Hand' in n); THIGH=vg_sets(lambda n:any(s in n for s in ('UpLeg','LeftLeg','RightLeg')))
ht=sum(1 for e in me.data.edges if (e.vertices[0] in PALM and e.vertices[1] in THIGH) or (e.vertices[1] in PALM and e.vertices[0] in THIGH))
from mathutils.kdtree import KDTree
def palm_thigh(co):
    kd=KDTree(len(THIGH)); 
    for j in THIGH: kd.insert(co[j],j)
    kd.balance(); best=1e9; n6=0
    for i in PALM:
        p,j,d=kd.find(co[i]); best=min(best,d); n6+= d<0.006
    return best,n6
clear(); rest=ev()
rows=[]; npass=0
for c in ['idle','walk','run','aim','fire']:
    arm.animation_data.action=bpy.data.actions[c]; bpy.context.scene.frame_set(FRAMES[c]); bpy.context.view_layer.update()
    po=ev(); mx=0; n31=0; worst=None
    for e in me.data.edges:
        a,b=e.vertices; rl=(rest[a]-rest[b]).length
        if rl<1e-9: continue
        g=(po[a]-po[b]).length-rl
        if g>mx: mx=g; worst=(rest[a]+rest[b])/2
        if g>0.031: n31+=1
    pt,n6=palm_thigh(po)
    ok=mx*1000<=BAR[c]+EPS; npass+=ok
    rows.append(dict(clip=c,stretch_mm=round(mx*1000,2),n31=n31,bar=BAR[c],ok=bool(ok),palm_thigh_mm=round(pt*1000,2),n_lt6=n6,worst_at=[round(x,3) for x in worst]))
    print('GATE %s stretch %.2f mm n>31=%d bar %.2f %s palm-thigh %.1f mm n<6=%d worst@%s'%(c,mx*1000,n31,BAR[c],'PASS' if ok else 'FAIL',pt*1000,n6,rows[-1]['worst_at']),flush=True)
clear(); pt,n6=palm_thigh(rest)
z=[v[2] for v in rest]
summ=dict(tag=TAG,gates=rows,n_pass=npass,rest_ht=ht,rest_palm_thigh_mm=round(pt*1000,2),height=round(max(z)-min(z),4),tris=sum(len(p.vertices)-2 for p in me.data.polygons),verts=len(me.data.vertices))
print('SUMMARY',json.dumps(summ),flush=True)
os.makedirs(ROOT+'/logs/gates',exist_ok=True); json.dump(summ,open(ROOT+'/logs/gates/%s.json'%TAG,'w'),indent=1)
if OUT:
    assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/'), OUT
    for o in bpy.data.objects: o.select_set(o in (me,arm) or (o.parent==arm and o.type=='MESH') or (o.parent is not None and o.parent.name=='prop_story_rifle'))
    bpy.context.view_layer.objects.active=arm
    bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',use_selection=True,export_yup=True,export_animations=True,export_animation_mode='ACTIONS',
        export_skins=True,export_morph=True,export_cameras=False,export_lights=False,export_apply=False,export_image_format='JPEG',export_jpeg_quality=90,export_force_sampling=True,export_frame_step=1)
    print('EXPORTED',OUT,os.path.getsize(OUT))
