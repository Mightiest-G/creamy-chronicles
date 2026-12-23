import bpy,bmesh,json,sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/workspace/bianca/ex/Bianca-Martinez-Retopo-Final.glb")
R={}
for o in bpy.data.objects:
    R[o.name]=dict(type=o.type,parent=o.parent.name if o.parent else None,mw=[list(r) for r in o.matrix_world],dims=list(o.dimensions))
body=bpy.data.objects["BiancaBody"]; arm=bpy.data.objects["Armature"]
R["bones"]=[b.name for b in arm.data.bones]
R["mods"]=[(m.type,getattr(m,'object',None) and m.object.name) for m in body.modifiers]
me=body.data; R["nv"]=len(me.vertices); R["nf"]=len(me.polygons); R["uvs"]=[u.name for u in me.uv_layers]
R["mat"]=[m.name for m in me.materials]
bm=bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
mw=body.matrix_world
bnd=[e for e in bm.edges if e.is_boundary]
# loops
seen=set(); loops=[]
for e in bnd:
    if e in seen: continue
    comp=[];st=[e];seen.add(e)
    while st:
        x=st.pop();comp.append(x)
        for v in x.verts:
            for y in v.link_edges:
                if y.is_boundary and y not in seen: seen.add(y);st.append(y)
    vs={v for x in comp for v in x.verts}
    c=sum((mw@v.co for v in vs),Vector())/len(vs)
    ext=max((mw@v.co-c).length for v in vs)
    loops.append((len(comp),[round(x,4) for x in c],round(ext,4)))
loops.sort(key=lambda l:-l[0])
R["nloops"]=len(loops); R["loops_top"]=loops[:40]
R["nonman"]=sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
ws=[mw@v.co for v in bm.verts]
R["bbox"]=[[min(p[i] for p in ws) for i in range(3)],[max(p[i] for p in ws) for i in range(3)]]
R["welded_v"]=len(bm.verts)
# islands
import collections
R["vg"]=len(body.vertex_groups)
json.dump(R,open(sys.argv[-1],'w'),indent=0)
