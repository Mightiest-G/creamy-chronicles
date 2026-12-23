# render helper: bright 3-point lighting, cycles CPU
import bpy
from mathutils import Vector
def setup(samples=16,res=(600,900)):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=samples
    sc.cycles.use_denoising=True
    try: sc.cycles.denoiser='OPENIMAGEDENOISE'
    except: pass
    w=bpy.data.worlds.get('rhw') or bpy.data.worlds.new('rhw'); sc.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.55,0.57,0.62,1); bg.inputs[1].default_value=0.9
    if 'rhK' not in bpy.data.objects:
        for n,e,rot in [('rhK',3.2,(0.9,0.15,0.5)),('rhF',1.4,(1.1,-0.2,-2.6)),('rhR',2.0,(-1.2,0,3.14))]:
            L=bpy.data.objects.new(n,bpy.data.lights.new(n,'SUN')); L.data.energy=e; L.rotation_euler=rot; sc.collection.objects.link(L)
    sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
    sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100; sc.render.film_transparent=False
    return sc
def cam(name='rhC'):
    sc=bpy.context.scene
    c=bpy.data.objects.get(name) or bpy.data.objects.new(name,bpy.data.cameras.new(name))
    if c.name not in sc.collection.objects: sc.collection.objects.link(c)
    sc.camera=c; c.data.clip_end=100; c.data.clip_start=0.01; return c
def shot(path,ctr,d,dist=3.0,ortho=None,lens=50):
    sc=bpy.context.scene; c=cam(); ctr=Vector(ctr); d=Vector(d).normalized()
    c.location=ctr+d*dist; c.rotation_euler=(ctr-c.location).to_track_quat('-Z','Y').to_euler()
    if ortho: c.data.type='ORTHO'; c.data.ortho_scale=ortho
    else: c.data.type='PERSP'; c.data.lens=lens
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
