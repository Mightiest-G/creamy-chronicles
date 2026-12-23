import bpy,sys
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
T='/workspace/project2/bianca_repair/work/tex/'
m={'bianca_basecolor_2k.png':'b16_basecolor_2k.png','bianca_normal_2k.png':'b16_normal_2k.png','bianca_eye_512.png':'b16_eye_512.png'}
for im in bpy.data.images:
    if im.name in m:
        if im.packed_file: im.unpack(method='REMOVE')
        im.filepath=T+m[im.name]; im.reload(); im.pack(); print('swapped',im.name,'->',m[im.name],im.size[:])
bpy.ops.wm.save_as_mainfile(filepath=A[1])
