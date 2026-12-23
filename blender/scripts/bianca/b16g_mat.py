# swap the skin textures to the B16g images (images are packed: load the new files, re-point the nodes, pack)
import bpy,sys
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
T='/workspace/project2/bianca_repair/work/tex/'
o=bpy.data.objects['char_bianca_nude']
SW={'bianca16_basecolor_2k':'bianca16g_basecolor_2k.png','bianca16_normal_2k':'bianca16g_normal_2k.png','bianca16g_basecolor_2k':'bianca16g_basecolor_2k.png','bianca16g_normal_2k':'bianca16g_normal_2k.png'}
for m in o.data.materials:
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            key=n.image.name.replace('.png','').split('.')[0]
            if key in SW:
                cs=n.image.colorspace_settings.name; old=n.image
                new=bpy.data.images.load(T+SW[key],check_existing=False); new.colorspace_settings.name=cs; new.pack()
                n.image=new; print('SWAP',old.name,'->',new.name,cs)
                if old.users==0: bpy.data.images.remove(old)
bpy.ops.wm.save_as_mainfile(filepath=A[1])
