import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name not in a[1].split(','))
    if o.type in {'CAMERA','LIGHT'}: bpy.data.objects.remove(o,do_unlink=True)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='SINGLE'; sh.single_color=(0.8,0.62,0.5); sh.show_cavity=True
sc.render.resolution_x=sc.render.resolution_y=800
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=float(a[5]); u,v=float(a[3]),float(a[4])
if a[2]=='front': cam.location=(u,-1,v); cam.rotation_euler=(1.5707963,0,0)
elif a[2]=='left': cam.location=(1,u,v); cam.rotation_euler=(1.5707963,0,1.5707963)
elif a[2]=='back': cam.location=(u,1,v); cam.rotation_euler=(1.5707963,0,3.14159265)
sc.render.filepath=a[6]; bpy.ops.render.render(write_still=True)
