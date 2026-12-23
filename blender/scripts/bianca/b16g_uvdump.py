# dump per-polygon UVs, vertex ids, positions and the hipfix2 attribute for texture work in meshenv
import bpy,sys,json,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; me=o.data; uv=me.uv_layers.active.data
F=[list(p.vertices) for p in me.polygons]; U=[[list(uv[l].uv) for l in p.loop_indices] for p in me.polygons]
M=[p.material_index for p in me.polygons]
hf=[d.value for d in me.attributes['hipfix2'].data] if 'hipfix2' in me.attributes else []
P=[list(v.co) for v in me.vertices]
imgs={n.image.name:(bpy.path.abspath(n.image.filepath)) for m in me.materials for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image}
json.dump(dict(F=F,U=U,M=M,hf=hf,P=P,imgs=imgs),open(A[1],'w'))
print('UVDUMP',len(F),imgs)
