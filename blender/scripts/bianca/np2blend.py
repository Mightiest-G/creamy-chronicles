# blender: import npz mesh as object, compute stats, save blend
import bpy,bmesh,numpy as np,sys,json
a=sys.argv[sys.argv.index('--')+1:]
d=np.load(a[0]); V=d['v'].astype(float); F=d['f']
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new('hi'); me.from_pydata(V.tolist(),[],F.tolist()); me.update()
o=bpy.data.objects.new('hi',me); bpy.context.collection.objects.link(o)
bm=bmesh.new(); bm.from_mesh(me)
vol=bm.calc_volume(signed=True)
if vol<0:
    bmesh.ops.reverse_faces(bm,faces=bm.faces); vol=-vol
bound=sum(1 for e in bm.edges if e.is_boundary); nonman=sum(1 for e in bm.edges if not e.is_manifold)
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth=True
print('STATS',json.dumps(dict(v=len(me.vertices),f=len(me.polygons),vol=vol,bound=bound,nonman=nonman)))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
