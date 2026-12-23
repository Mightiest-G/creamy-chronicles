import bpy,sys; sys.path.insert(0,'/workspace/project2/bianca_repair/work'); import rlib
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name!=a[1])
b=bpy.data.objects[a[1]]; cam=rlib.setup(); rlib.set_clay(b)
cam.data.type='ORTHO'; cam.data.ortho_scale=float(a[4]); 
sc=bpy.context.scene; sc.render.resolution_x=sc.render.resolution_y=800
cx,cz=float(a[2]),float(a[3])
cam.location=(cx,-1.0,cz); cam.rotation_euler=(1.5707963,0,0)
sc.render.filepath=a[5]; bpy.ops.render.render(write_still=True)
