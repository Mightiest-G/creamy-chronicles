# B12: weights (transfer from source + heat on CC0 hands), eyeballs, armature bind, weapon_r bone
import bpy,bmesh,json,math,sys,collections
from mathutils import Vector,Matrix
from mathutils.geometry import intersect_point_line as ipl
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
W='/workspace/project2/bianca_repair/work/'
BN=json.load(open(W+'bones.json')); EY=json.load(open(W+'eyes.json'))
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['body_lo']
with bpy.data.libraries.load(W+'b2_src_scaled.blend',link=False) as (df,dt): dt.objects=['Armature','BiancaBody']
for o in dt.objects: bpy.context.collection.objects.link(o)
arm=bpy.data.objects['Armature']; src=bpy.data.objects['BiancaBody']
print('ARM mw',[list(r) for r in arm.matrix_world],'body mw',[list(r) for r in body.matrix_world],'src mw',[list(r) for r in src.matrix_world])
for m in list(src.modifiers): src.modifiers.remove(m)
src.parent=None
for p in body.data.polygons: p.use_smooth=True
# --- transfer weights ---
for g in src.vertex_groups: body.vertex_groups.new(name=g.name)
m=body.modifiers.new('dt','DATA_TRANSFER'); m.object=src; m.use_vert_data=True; m.data_types_verts={'VGROUP_WEIGHTS'}
m.vert_mapping='POLYINTERP_NEAREST'; m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'
bpy.context.view_layer.objects.active=body
for o in bpy.context.scene.objects: o.select_set(o==body)
bpy.ops.object.modifier_apply(modifier='dt')
G={g.name:g for g in body.vertex_groups}
def H(n): return Vector(BN[n][0])
def T(n): return Vector(BN[n][1])
def segs(side):
    out=[]
    for name in BN:
        if not name.startswith(side+'Hand'): continue
        h,t=H(name),T(name)
        if name.endswith('4'): continue
        rad=0.020 if name==side+'Hand' else (0.011 if name.endswith('1') else 0.009)
        out.append(('mixamorig:'+name,h,t,rad))
    out.append(('mixamorig:'+side+'ForeArm',H(side+'ForeArm'),H(side+'Hand'),0.02))
    return out
handnames=[g for g in G if 'Hand' in g]
cnt=collections.Counter()
for side in ('Left','Right'):
    hh=H(side+'Hand'); d=(hh-H(side+'ForeArm')).normalized(); S=segs(side)
    for v in body.data.vertices:
        p=v.co; t=(p-hh).dot(d); rad=((p-hh)-d*t).length
        if t<-0.03 or rad>0.09 or t>0.2: continue
        # nearest seg
        dl=[]
        for name,a,b,r in S:
            q,u=ipl(p,a,b); u=min(1,max(0,u)); dl.append(((p-(a+(b-a)*u)).length,name,r))
        dmin=min(x[0] for x in dl)
        if dmin>0.035: continue
        if t< -0.012: continue
        ws=[(nm,max(0.0,1-dd/(r*1.6))**2) for dd,nm,r in dl]; ws=[x for x in ws if x[1]>1e-4] or [(min(dl)[1],1.0)]
        k=min(1.0,(t+0.012)/0.012); k=k*k*(3-2*k)
        old={body.vertex_groups[g.group].name:g.weight for g in v.groups}
        s=sum(w for _,w in ws); new=collections.defaultdict(float)
        for nm,w in ws: new[nm]+=k*w/s
        so=sum(old.values()) or 1
        for nm,w in old.items(): new[nm]+=(1-k)*w/so
        for g in list(v.groups): body.vertex_groups[g.group].remove([v.index])
        for nm,w in sorted(new.items(),key=lambda x:-x[1])[:4]:
            if w>1e-4: G[nm].add([v.index],w,'REPLACE')
        cnt[side]+=1
print('heat hands',dict(cnt))
# strip hand/finger weights far from the hands (thigh contact)
SEG={sd:segs(sd) for sd in ('Left','Right')}
strip=0
for v in body.data.vertices:
    names={body.vertex_groups[g.group].name:g for g in v.groups}
    hn=[n for n in names if 'Hand' in n]
    if not hn: continue
    side='Left' if 'Left' in hn[0] else 'Right'
    hh=H(side+'Hand'); d=(hh-H(side+'ForeArm')).normalized(); t=(v.co-hh).dot(d); rad=((v.co-hh)-d*t).length
    far=True
    if t>=-0.04:
        for name,a,b,r in SEG[side]:
            q,u=ipl(v.co,a,b); u=min(1,max(0,u))
            if (v.co-(a+(b-a)*u)).length<0.03: far=False; break
    if far:
        for n in hn: body.vertex_groups[names[n].group].remove([v.index]); strip+=1
print('stripped hand weights',strip)
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
unw=[v.index for v in body.data.vertices if not v.groups]; print('unweighted',len(unw))
import mathutils
if unw:
    import statistics
    print('unweighted centroid',[round(statistics.mean(body.data.vertices[i].co[k] for i in unw),3) for k in range(3)],'xs',sorted(set(round(body.data.vertices[i].co.x,1) for i in unw)))
    wd=[v for v in body.data.vertices if v.groups]; kd=mathutils.kdtree.KDTree(len(wd))
    for j,v in enumerate(wd): kd.insert(v.co,j)
    kd.balance()
    for i in unw:
        co,j,_=kd.find(body.data.vertices[i].co); src_v=wd[j]
        for g in src_v.groups: body.vertex_groups[g.group].add([i],g.weight,'REPLACE')
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    print('unweighted after fill',sum(1 for v in body.data.vertices if not v.groups))
# --- eyeballs ---
skin=bpy.data.materials.new('BiancaSkin'); skin.use_nodes=True
eye=bpy.data.materials.new('BiancaEye'); eye.use_nodes=True
body.data.materials.clear(); body.data.materials.append(skin); body.data.materials.append(eye)
for p in body.data.polygons: p.material_index=0
for k,e in enumerate(EY):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=16,radius=e['r'],calc_uvs=True)
    f=Vector(e['f']); up=Vector(e['up']); ex=f.cross(up).normalized(); up=ex.cross(f).normalized()
    R=Matrix((ex,up,f)).transposed()   # local z -> f
    bmesh.ops.transform(bm,matrix=Matrix.Translation(Vector(e['center']))@R.to_4x4(),verts=bm.verts)
    me=bpy.data.meshes.new(f'eye{k}'); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(f'eye{k}',me); bpy.context.collection.objects.link(o)
    me.materials.append(skin); me.materials.append(eye)
    for p in me.polygons: p.material_index=1; p.use_smooth=True
    vg=o.vertex_groups.new(name='mixamorig:Head'); vg.add(list(range(len(me.vertices))),1.0,'REPLACE')
    for o2 in bpy.context.scene.objects: o2.select_set(o2 in (o,body))
    bpy.context.view_layer.objects.active=body; bpy.ops.object.join()
# --- bind ---
bpy.data.objects.remove(src,do_unlink=True)
body.name='char_bianca_nude'; body.data.name='char_bianca_nude'
body.parent=arm; body.matrix_parent_inverse.identity()
mm=body.modifiers.new('Armature','ARMATURE'); mm.object=arm
arm.name='Bianca_Rig'
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones; rh=eb['mixamorig:RightHand']; wb=eb.new('weapon_r'); wb.head=rh.head.copy(); wb.tail=rh.tail.copy(); wb.parent=rh; wb.use_deform=False
bpy.ops.object.mode_set(mode='OBJECT')
bm=bmesh.new(); bm.from_mesh(body.data)
print('STATS',json.dumps(dict(v=len(bm.verts),tris=sum(len(f.verts)-2 for f in bm.faces),bound=sum(1 for e in bm.edges if e.is_boundary),nonman=sum(1 for e in bm.edges if not e.is_manifold))))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
