import bpy, bmesh, glob, os, json, math, time
from mathutils import Vector
OUT='/workspace/project2/cast300k/logs/inv_blender.json'
res={}
if os.path.exists(OUT): res=json.load(open(OUT))
files=sorted(glob.glob('/workspace/drive_nov24/ex/Creamy-*/rigged/*.glb'))
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
for p in files:
    k=os.path.basename(p)
    if k in res: continue
    t0=time.time(); clear()
    bpy.ops.import_scene.gltf(filepath=p)
    meshes=[o for o in bpy.data.objects if o.type=='MESH']
    arms=[o for o in bpy.data.objects if o.type=='ARMATURE']
    me=max(meshes,key=lambda o:len(o.data.polygons)); arm=arms[0] if arms else None
    r={}
    r['objects']=[(o.name,o.type,[round(x,4) for x in o.matrix_world.to_scale()]) for o in bpy.data.objects]
    # rest-world bbox (no armature deform)
    mw=me.matrix_world
    cos=[mw@v.co for v in me.data.vertices]
    zs=[c.z for c in cos]; xs=[c.x for c in cos]; ys=[c.y for c in cos]
    r['rest_bbox']=[round(min(xs),4),round(max(xs),4),round(min(ys),4),round(max(ys),4),round(min(zs),4),round(max(zs),4)]
    r['rest_h']=round(max(zs)-min(zs),4)
    dg=bpy.context.evaluated_depsgraph_get(); ev=me.evaluated_get(dg); m2=ev.to_mesh()
    zz=[(ev.matrix_world@v.co).z for v in m2.vertices]; r['eval_h']=round(max(zz)-min(zz),4); ev.to_mesh_clear()
    r['tris']=sum(len(pl.vertices)-2 for pl in me.data.polygons)
    r['verts']=len(me.data.vertices)
    bm=bmesh.new(); bm.from_mesh(me.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.edges.ensure_lookup_table()
    bnd=[e for e in bm.edges if e.is_boundary]
    nonman=sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    # loops = connected components of boundary edges
    adj={}
    for e in bnd:
        a,b=e.verts
        adj.setdefault(a.index,[]).append(b.index); adj.setdefault(b.index,[]).append(a.index)
    seen=set(); loops=[]
    vco={v.index:(mw@v.co) for v in bm.verts if v.index in adj}
    for s in adj:
        if s in seen: continue
        st=[s]; comp=[]
        while st:
            x=st.pop()
            if x in seen: continue
            seen.add(x); comp.append(x); st+=adj[x]
        c=sum((vco[i] for i in comp),Vector())/len(comp)
        ext=max((vco[i]-c).length for i in comp)
        loops.append((len(comp),[round(c.x,3),round(c.y,3),round(c.z,3)],round(ext*1000,1)))
    loops.sort(key=lambda t:-t[0])
    shells=0
    bm.verts.ensure_lookup_table(); vs=set(); 
    for v in bm.verts:
        if v.index in vs: continue
        shells+=1; st=[v]
        while st:
            x=st.pop()
            if x.index in vs: continue
            vs.add(x.index); st+=[e.other_vert(x) for e in x.link_edges]
    r['welded_verts']=len(bm.verts); r['boundary_edges']=len(bnd); r['holes']=len(loops); r['nonmanifold']=nonman; r['shells']=shells
    r['loops_top']=loops[:12]; r['loops_small']=sum(1 for l in loops if l[0]<=4)
    bm.free()
    r['vgroups']=len(me.vertex_groups)
    if arm:
        r['bones']=len(arm.data.bones)
        defs=[b for b in arm.data.bones if b.name.startswith('DEF-')]
        r['def']=[b.name for b in defs]
        r['def_used']=sorted(set(g.name for g in me.vertex_groups))[:60]
        aw=arm.matrix_world
        r['heads']={b.name:[round(x,4) for x in (aw@b.head_local)] for b in defs}
        r['tails']={b.name:[round(x,4) for x in (aw@b.tail_local)] for b in defs}
        # pose (imported pose vs rest)
        posed=0
        for pb in arm.pose.bones:
            if pb.rotation_quaternion.angle>1e-4 or pb.location.length>1e-6: posed+=1
        r['posed_bones']=posed
    imgs=[]
    for im in bpy.data.images:
        imgs.append((im.name,list(im.size)))
    r['images']=imgs
    r['mats']=[m.name for m in me.data.materials]
    r['secs']=round(time.time()-t0,1)
    res[k]=r
    json.dump(res,open(OUT,'w'),indent=1)
    print('DONE',k,r['tris'],r['rest_h'],r['eval_h'],'holes',r['holes'],r['secs'],flush=True)
print('ALL_DONE')
