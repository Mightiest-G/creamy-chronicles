import bpy, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/workspace/drive_nov15/ex/Maya-Nude.glb')
for img in bpy.data.images:
    print(img.name, tuple(img.size), img.packed_file is not None, img.depth, img.channels)
    if img.size[0]>=256:
        w,h=img.size
        px=[0.0]*(w*h*4)
        img.pixels.foreach_get(px)
        # stats
        # sample a few
        def samp(x,y):
            j=(y*w+x)*4
            return px[j],px[j+1],px[j+2],px[j+3]
        print(' corner', samp(0,0), 'mid', samp(w//2,h//2), 'nunique-ish')
        # uniqueness via subsample
        seen=set()
        for y in range(0,h,8):
            for x in range(0,w,8):
                r,g,b,a=samp(x,y)
                seen.add((round(r,3),round(g,3),round(b,3)))
        print(' subsample unique colors', len(seen))
        # write via blender save_render to be sure
        out='/workspace/project2/maya_repair/work/m12/src_tex/maya_basecolor_restored.png'
        img.filepath_raw=out
        img.file_format='PNG'
        img.save()
        print('saved', out, os.path.getsize(out))
print('DONE')
