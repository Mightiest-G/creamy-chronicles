import bpy,bmesh,sys,json
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); kill=[]
for s in bm.verts:
    if s in seen: continue
    comp=[]; st=[s]
    while st:
        v=st.pop()
        if v in seen: continue
        seen.add(v); comp.append(v); st.extend(e.other_vert(v) for e in v.link_edges)
    if len(comp)<20: kill+=comp
bmesh.ops.delete(bm,geom=kill,context='VERTS')
zmin=min(v.co.z for v in bm.verts); moved=0
for v in bm.verts:
    if v.co.z<0.03: v.co.z-=zmin*(1-v.co.z/0.03); moved+=1
bm.to_mesh(me); bm.free()
for m in me.materials:
    if m.name.startswith('BiancaSkin'): m.name='BiancaSkin'
Z=[v.co.z for v in me.vertices]
print('PREP',json.dumps(dict(killed=len(kill),sole_shift_mm=round(zmin*1000,2),moved=moved,zmin=min(Z),zmax=max(Z),mats=[m.name for m in me.materials])))
bpy.ops.wm.save_as_mainfile(filepath=A[1])
