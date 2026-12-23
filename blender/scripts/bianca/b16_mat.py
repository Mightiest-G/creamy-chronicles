import bpy,sys
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
T='/workspace/project2/bianca_repair/work/tex/'
o=bpy.data.objects['char_bianca_nude']; me=o.data
def mat(m,bc,nrm=None,rough=0.55):
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); bs=nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0],out.inputs[0])
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(T+bc); t.image.pack(); nt.links.new(t.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=rough
    if nrm:
        tn=nt.nodes.new('ShaderNodeTexImage'); tn.image=bpy.data.images.load(T+nrm); tn.image.colorspace_settings.name='Non-Color'; tn.image.pack()
        nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal'])
mat(me.materials[0],'bianca16_basecolor_2k.png','bianca16_normal_2k.png',0.55)
mat(me.materials[1],'bianca16_eye_512.png',None,0.12)
for im in list(bpy.data.images):
    if im.users==0 or im.name in ('eye_dummy','pos','handw','bc_raw','nrm_raw','hipm') or im.name.startswith('bianca_'): bpy.data.images.remove(im)
for m in list(bpy.data.materials):
    if m.users==0: bpy.data.materials.remove(m)
bpy.context.scene.render.engine='BLENDER_EEVEE_NEXT'
bpy.ops.wm.save_as_mainfile(filepath=A[1])
print('MAT_OK',[i.name for i in bpy.data.images])
