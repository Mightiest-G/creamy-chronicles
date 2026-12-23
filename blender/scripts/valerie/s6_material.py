# Round-2 material: new base/normal textures, skin roughness, separate hair material (lower spec) on hair tris
# -- in.blend out.blend base.jpg normal.jpg hair_tris.npy skin_rough hair_rough hair_spec
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); SR,HR,HSP=map(float,a[5:8])
o=bpy.data.objects["state_nude"]; me=o.data
mat=me.materials[0]; nt=mat.node_tree; P=nt.nodes["Principled BSDF"]
ims=[n for n in nt.nodes if n.type=='TEX_IMAGE']
ib=[n for n in ims if n.image.colorspace_settings.name!='Non-Color'][0]; inn=[n for n in ims if n.image.colorspace_settings.name=='Non-Color'][0]
b=bpy.data.images.load(a[2]); b.name="tripo_nude_base_r2"; b.pack(); ib.image=b
n=bpy.data.images.load(a[3]); n.name="tripo_nude_normal_r2"; n.colorspace_settings.name='Non-Color'; n.pack(); inn.image=n
P.inputs["Roughness"].default_value=SR
mat.name="Nude_tripo_skin"
hm=mat.copy(); hm.name="Nude_tripo_hair"; hp=hm.node_tree.nodes["Principled BSDF"]
hp.inputs["Roughness"].default_value=HR; hp.inputs["Specular IOR Level"].default_value=HSP
if len(me.materials)<2: me.materials.append(hm)
else: me.materials[1]=hm
t2p=[]
for p in me.polygons: t2p+=[p.index]*(len(p.vertices)-2)
hair=set(t2p[i] for i in np.load(a[4]))
for p in me.polygons: p.material_index=1 if p.index in hair else 0
print("hair polys",len(hair),"skin rough",SR,"hair rough",HR,"hair spec",HSP)
for im in list(bpy.data.images):
    if im.users==0: bpy.data.images.remove(im)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
