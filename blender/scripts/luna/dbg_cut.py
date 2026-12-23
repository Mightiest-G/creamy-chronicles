import bpy,os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['BLEND'])
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
arm=bpy.data.objects['Armature']; arm.animation_data.action=None
P=os.environ.get('POSE','rest')
if P!='rest': arm.animation_data.action=bpy.data.actions[P]; bpy.context.scene.frame_set(int(os.environ.get('FR','62')))
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='VERTEX'
sc.render.resolution_x=450; sc.render.resolution_y=450
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
def shot(t,d,s,fn):
    d=Vector(d).normalized(); cam.location=Vector(t)-d*3; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cd.ortho_scale=s
    sc.render.filepath=fn; bpy.ops.render.render(write_still=True)
X=float(os.environ.get('X','0.2'))
shot((X,0,0.85),(0,1,0),0.5,'/tmp/cs_front.png'); shot((X,0,0.85),(-1 if X>0 else 1,0,0),0.5,'/tmp/cs_out.png'); shot((X,0,0.85),(0,-1,0),0.5,'/tmp/cs_back.png'); shot((X,0,0.85),(0.6 if X>0 else -0.6,0.6,0.5),0.5,'/tmp/cs_in.png')
