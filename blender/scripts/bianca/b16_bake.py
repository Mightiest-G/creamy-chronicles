# B13: UVs (smart project skin, planar eyes) + 2K bakes: basecolor (EMIT from source texture), position (EXR), hand-weight mask, tangent normal from hi master
import bpy,bmesh,sys,json,math
from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
W='/workspace/project2/bianca_repair/work/'; TX=W+'tex/'; EY=json.load(open(W+'eyes.json')); R=2048
STEP=A[2] if len(A)>2 else 'all'
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_bianca_nude']; me=body.data
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=1
sc.render.bake.margin=16
def sel_only(objs,active):
    for o in bpy.context.view_layer.objects: o.select_set(o in objs)
    bpy.context.view_layer.objects.active=active
import os
if not os.environ.get('KEEPUV'):
    # ---- UVs ----
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMap')
    sel_only([body],body); bpy.ops.object.mode_set(mode='EDIT')
    bm=bmesh.from_edit_mesh(me)
    for f in bm.faces: f.select=(f.material_index==0)
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0.004,area_weight=0.0,scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    # shrink skin UVs into [0,0.94]x[0,1] leaving a strip for the eyes at u>0.95
    uvl=me.uv_layers['UVMap'].data
    for p in me.polygons:
        for li in p.loop_indices:
            if p.material_index==0: uvl[li].uv=uvl[li].uv*Vector((0.94,1.0))
    # eyes: planar along each eye's forward axis -> discs in their own texture (BiancaEye uses eye.png, full 0..1)
    cen=[Vector(e['center']) for e in EY]
    for p in me.polygons:
        if p.material_index!=1: continue
        k=min(range(len(EY)),key=lambda i:(Vector(p.center)-cen[i]).length); e=EY[k]
        f=Vector(e['f']).normalized(); up=Vector(e['up']); ex=f.cross(up).normalized(); up=ex.cross(f).normalized()
        for li in p.loop_indices:
            q=me.vertices[me.loops[li].vertex_index].co-cen[k]
            uvl[li].uv=Vector((0.5+0.5*q.dot(ex)/e['r'],0.5+0.5*q.dot(up)/e['r']))

# ---- images + materials ----
def img(name,float_=False):
    i=bpy.data.images.get(name) or bpy.data.images.new(name,R,R,alpha=False,float_buffer=float_); return i
skin=me.materials[0]; eyem=me.materials[1]
def target(mat,im):
    nt=mat.node_tree; n=nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); n.name='BAKE'; n.image=im
    for x in nt.nodes: x.select=False
    n.select=True; nt.nodes.active=n
dummy=img('eye_dummy')
def bake(kind,im,**kw):
    target(skin,im); target(eyem,dummy)
    bpy.ops.object.bake(type=kind,**kw)
    if im.is_float:
        import numpy as np; a=np.empty(R*R*4,np.float32); im.pixels.foreach_get(a); np.save(TX+im.name+'.npy',a.reshape(R,R,4)[::-1].copy())
    im.filepath_raw=TX+im.name+('.exr' if im.is_float else '.png'); im.file_format='OPEN_EXR' if im.is_float else 'PNG'; im.save()
    print('BAKED',im.name)
# emission helper on body for attribute bakes
def emit_attr(mat,make):
    nt=mat.node_tree
    for n in list(nt.nodes):
        if n.name!='BAKE': nt.nodes.remove(n)
    out=nt.nodes.new('ShaderNodeOutputMaterial'); em=nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0],out.inputs['Surface'])
    s=make(nt); nt.links.new(s,em.inputs['Color'])
if STEP=='hip':
    pass
if STEP in ('all','attr'):
    # position
    emit_attr(skin,lambda nt: nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
    emit_attr(eyem,lambda nt: nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
    sel_only([body],body); bake('EMIT',img('pos',True))
    # hand weight mask -> color attribute
    VG={g.index:g.name for g in body.vertex_groups}
    ca=me.color_attributes.new('handw','FLOAT_COLOR','POINT')
    for v in me.vertices:
        h=sum(g.weight for g in v.groups if 'Hand' in VG[g.group]); ca.data[v.index].color=(h,h,h,1)
    def mk(nt):
        a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='handw'; return a.outputs['Color']
    emit_attr(skin,mk); bake('EMIT',img('handw'))
    me.color_attributes.remove(me.color_attributes['handw'])
    if 'hipfix' in me.attributes:
        def mk2(nt):
            a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_type='GEOMETRY'; a.attribute_name='hipfix'; return a.outputs['Fac']
        emit_attr(skin,mk2); bake('EMIT',img('hipm'))
if STEP in ('all','bc'):
    with bpy.data.libraries.load(W+'b2_src_scaled.blend',link=False) as (df,dt): dt.objects=['BiancaBody']
    src=dt.objects[0]; sc.collection.objects.link(src)
    for m in list(src.modifiers): src.modifiers.remove(m)
    src.parent=None
    sm=src.data.materials[0]; nt=sm.node_tree; tex=[n for n in nt.nodes if n.type=='TEX_IMAGE'][0]
    out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; em=nt.nodes.new('ShaderNodeEmission')
    nt.links.new(tex.outputs['Color'],em.inputs['Color']); nt.links.new(em.outputs[0],out.inputs['Surface'])
    emit_attr(skin,lambda nt: nt.nodes.new('ShaderNodeRGB').outputs[0])
    sel_only([src,body],body)
    bake('EMIT',img('bc_raw'),use_selected_to_active=True,cage_extrusion=0.012,max_ray_distance=0.05)
    bpy.data.objects.remove(src,do_unlink=True)
if STEP in ('all','nrm'):
    with bpy.data.libraries.load(W+'b9d_hi.blend',link=False) as (df,dt): dt.objects=['hi']
    hi=dt.objects[0]; sc.collection.objects.link(hi)
    hm=bpy.data.materials.new('hi_m'); hi.data.materials.clear(); hi.data.materials.append(hm)
    sel_only([hi,body],body)
    bake('NORMAL',img('nrm_raw'),use_selected_to_active=True,cage_extrusion=0.006,max_ray_distance=0.02,normal_space='TANGENT')
    bpy.data.objects.remove(hi,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
