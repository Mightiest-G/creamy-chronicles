import bpy,collections
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b12b_rig.blend')
me=bpy.data.objects['char_bianca_nude'].data
for zlo,zhi in ((0,0.05),(0.05,0.1),(0.1,0.15),(0.15,0.25),(0.25,0.35),(0.35,0.5),(0.5,0.6)):
    h=collections.Counter(round(v.co.x*200)/200 for v in me.vertices if zlo<=v.co.z<zhi and abs(v.co.x)<0.05)
    print(zlo,zhi,' '.join(f'{k:+.3f}:{h[k]}' for k in sorted(h)))
