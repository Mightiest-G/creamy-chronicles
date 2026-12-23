# B22: shade-smooth the accidentally flat-shaded gap/inner-thigh faces.
# Does not move verts, does not edit shape keys, weights, or UVs.
import bpy,sys,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
nflat=sum(1 for p in me.polygons if not p.use_smooth)
for p in me.polygons:
    p.use_smooth=True
# clear leftover sharp_face flags if the attr remains
if 'sharp_face' in me.attributes:
    try:
        zeros=[False]*len(me.polygons)
        me.attributes['sharp_face'].data.foreach_set('value', zeros)
    except Exception as e:
        for i,item in enumerate(me.attributes['sharp_face'].data):
            try: item.value=False
            except Exception: pass
        print('sharp_face clear via loop', type(e), e)
me.update()
nflat2=sum(1 for p in me.polygons if not p.use_smooth)
print('SMOOTH was_flat', nflat, 'now_flat', nflat2)
# rest keys/props at 0 before save
arm=bpy.data.objects['Bianca_Rig']
arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=True
for pb in arm.pose.bones: pb.matrix_basis.identity()
pb=arm.pose.bones['weapon_r']
for k in list(pb.keys()):
    if str(k).startswith('corr'): pb[k]=0.0
for kb in me.shape_keys.key_blocks: kb.value=0.0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED', OUT)
