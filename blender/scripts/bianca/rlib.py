import bpy, math, os, gc
from mathutils import Vector
def setup(world=(0.42,0.42,0.44),samples=8):
    sc=bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type in {'LIGHT','CAMERA'}: bpy.data.objects.remove(o,do_unlink=True)
    sc.render.engine='BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples=samples
    sc.view_settings.view_transform='Standard'; sc.render.image_settings.file_format='PNG'
    w=bpy.data.worlds.new('w'); sc.world=w; w.color=world
    L=bpy.data.objects.new('L',bpy.data.lights.new('L','SUN')); L.data.energy=1.6; L.rotation_euler=(0.8,0,-0.6); sc.collection.objects.link(L)
    L2=bpy.data.objects.new('L2',bpy.data.lights.new('L2','SUN')); L2.data.energy=0.5; L2.rotation_euler=(1.0,0,2.6); sc.collection.objects.link(L2)
    L3=bpy.data.objects.new('L3',bpy.data.lights.new('L3','SUN')); L3.data.energy=0.35; L3.rotation_euler=(2.6,0,0.3); sc.collection.objects.link(L3)
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
    cam.data.clip_start=0.01
    return cam
def clay_mat():
    m=bpy.data.materials.get('CLAY') or bpy.data.materials.new('CLAY'); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(0.45,0.43,0.41,1); p.inputs['Roughness'].default_value=0.6
    return m
def set_clay(obj,on=True,store={}):
    if on:
        store[obj.name]=[s.material for s in obj.material_slots]
        cm=clay_mat()
        if not obj.material_slots: obj.data.materials.append(cm)
        for s in obj.material_slots: s.material=cm
    else:
        for s,m in zip(obj.material_slots,store.get(obj.name,[])): s.material=m
def shot(path,tgt,off,lens=70,res=(600,700)):
    sc=bpy.context.scene; cam=sc.camera
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100
    cam.data.lens=lens; t=Vector(tgt); cam.location=t+Vector(off)
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
    rr=bpy.data.images.get('Render Result')
    if rr:
        try: rr.buffers_free()
        except Exception: pass
    gc.collect()
