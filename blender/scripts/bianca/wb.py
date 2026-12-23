# workbench clay preview: blender -b --python wb.py -- blend obj outprefix name:tx,ty,tz:ox,oy,oz:lens ...
import bpy,sys,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name not in a[1].split(','))
    if o.type in {'CAMERA','LIGHT'}: bpy.data.objects.remove(o,do_unlink=True)
import os
sc=bpy.context.scene
if os.environ.get('WB_ACT'):
    ar=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    for t in ar.animation_data.nla_tracks: t.mute=True
    ar.animation_data.action=bpy.data.actions[os.environ['WB_ACT']]; sc.frame_set(int(os.environ.get('WB_FRAME','1')))
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='SINGLE'; sh.single_color=(0.8,0.62,0.5)
if os.environ.get('WB_TEX'): sh.color_type='TEXTURE'
sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_specular_highlight=True
sc.display.shading.studio_light='paint.sl' if 'paint.sl' in [l.name for l in bpy.context.preferences.studio_lights] else sh.studio_light
sc.render.resolution_x=600; sc.render.resolution_y=700
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
for spec in a[3:]:
    nm,t,off,l=spec.split(':'); t=Vector([float(x) for x in t.split(',')]); off=Vector([float(x) for x in off.split(',')])
    cam.data.lens=float(l); cam.location=t+off; cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=a[2]+nm+'.png'; bpy.ops.render.render(write_still=True)
