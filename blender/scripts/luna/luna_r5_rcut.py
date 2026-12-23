# r5: separate the nude RIGHT arm (fused to body/hip) using the underwear right-arm surface as label reference,
# then cap both sides and weight the arm from the underwear donor.
# env: BLEND OUTBLEND DONOR LABEL TAG [ISLAND=40]
import bpy, bmesh, os, json, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; DONOR=os.environ['DONOR']; TAG=os.environ.get('TAG','rcut')
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/')
P='mixamorig:'; ROOT='/workspace/project2/cast300k'; t0=time.time()
def log(m): print('[%5.1fs] %s'%(time.time()-t0,m),flush=True)
lab=np.load(os.environ['LABEL']).astype(bool)
# donor weights
bpy.ops.wm.open_mainfile(filepath=DONOR)
dm=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
dgn={g.index:g.name.replace(P,'') for g in dm.vertex_groups}
dv=np.array([(dm.matrix_world@v.co)[:] for v in dm.data.vertices])
dw=[]
for v in dm.data.vertices:
    w={dgn[g.group]:g.weight for g in v.groups}; s=sum(w.values()) or 1; dw.append({k:x/s for k,x in w.items()})
dm.data.calc_loop_triangles(); dtri=[tuple(t.vertices) for t in dm.data.loop_triangles]
dbvh=BVHTree.FromPolygons([tuple(v) for v in dv.tolist()],dtri)
bpy.ops.wm.open_mainfile(filepath=BLEND)
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]
bpy.context.view_layer.objects.active=me; me.select_set(True)
if me.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
bm=bmesh.new(); bm.from_mesh(me.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
capl=bm.faces.layers.int.get('capf') or bm.faces.layers.int.new('capf')
uvl=bm.loops.layers.uv.active; dl=bm.verts.layers.deform.active
assert len(lab)==len(bm.faces)
# keep only the largest labelled island(s) connected; drop tiny labelled islands and fill tiny unlabelled holes inside
def islands(mask):
    seen=set(); out=[]
    for f in bm.faces:
        if f.index in seen or mask[f.index]!=True: continue
        st=[f]; seen.add(f.index); c=[f]
        while st:
            x=st.pop()
            for e in x.edges:
                for g in e.link_faces:
                    if g.index not in seen and mask[g.index]: seen.add(g.index); st.append(g); c.append(g)
        out.append(c)
    return out
isl=sorted(islands(lab),key=len,reverse=True)
REP={'label_islands':[len(c) for c in isl[:6]]}
lab2=np.zeros(len(lab),bool)
for c in isl[:1]:
    for f in c: lab2[f.index]=True
# unlabelled islands surrounded by labelled faces -> labelled
unl=islands(~lab2)
for c in unl:
    if len(c)<int(os.environ.get('ISLAND','40')):
        nb=set()
        for f in c:
            for e in f.edges:
                for g in e.link_faces:
                    if g not in c: nb.add(lab2[g.index])
        if nb=={True}:
            for f in c: lab2[f.index]=True
REP['labelled_faces']=int(lab2.sum()); log('labels %s'%REP)
cut=[e for e in bm.edges if len(e.link_faces)==2 and lab2[e.link_faces[0].index]!=lab2[e.link_faces[1].index]]
# split: duplicate verts of arm-side faces along cut
armfaces=[f for f in bm.faces if lab2[f.index]]
res=bmesh.ops.split_edges(bm,edges=cut,verts=list({v for e in cut for v in e.verts}),use_verts=False)
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
REP['cut_edges']=len(cut)
# boundary loops created
bnd=[e for e in bm.edges if e.is_boundary]
REP['boundary_after_split']=len(bnd)
def loops_of(edges):
    bn={}
    for e in edges:
        for v in e.verts: bn.setdefault(v,[]).append(e.other_vert(v))
    vis=set(); groups=[]
    for v0 in bn:
        if v0 in vis: continue
        st=[v0]; vis.add(v0); g=[v0]
        while st:
            x=st.pop()
            for y in bn[x]:
                if y not in vis: vis.add(y); st.append(y); g.append(y)
        groups.append(set(g))
    return groups
groups=loops_of(bnd)
REP['boundary_loops']=[len(g) for g in groups]
log('split %d cut edges; boundary %d in loops %s'%(len(cut),len(bnd),REP['boundary_loops']))
newcaps=[]
for g in groups:
    ge=[e for e in bnd if e.verts[0] in g]
    r=bmesh.ops.triangle_fill(bm,edges=ge,use_beauty=True)
    nf=[x for x in r['geom'] if isinstance(x,bmesh.types.BMFace)]
    newcaps+=nf
bm.faces.ensure_lookup_table(); bm.normal_update()
REP['cap_faces']=len(newcaps); REP['boundary_after_fill']=sum(1 for e in bm.edges if e.is_boundary)
log('caps %d, boundary left %d'%(len(newcaps),REP['boundary_after_fill']))
# orient caps consistently with neighbours
cs=set(newcaps)
for f in newcaps:
    vote=0
    for e in f.edges:
        for g in e.link_faces:
            if g not in cs: vote+=1 if f.normal.dot(g.normal)>0 else -1
    if vote<0: f.normal_flip()
    f[capl]=1; f.smooth=True
bm.normal_update()
# components now
seen=set(); comps=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index); c=[f]
    while st:
        x=st.pop()
        for e in x.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g); c.append(g)
    comps.append(c)
comps.sort(key=len,reverse=True)
REP['components']=[len(c) for c in comps]
log('components %s'%REP['components'])
# UV for new caps: uniform local skin sample from cap ring loops (skin-coloured)
img=next((im for im in bpy.data.images if 'basecolor' in im.name.lower() and 'rifle' not in im.name.lower() and im.size[0]>0),None)
bw,bh=img.size; px=np.empty(bw*bh*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(bh,bw,4)[:,:,:3]*255
col=lambda u: px[int((u[1]%1.0)*(bh-1)),int((u[0]%1.0)*(bw-1))]
# weights + uv per cap: from its neighbouring non-cap faces
gnames={g.index:g.name.replace(P,'') for g in me.vertex_groups}
for comp in []: pass
for f in newcaps:
    ring_loops=[l for e in f.edges for g in e.link_faces if g not in cs for l in g.loops]
    if not ring_loops:
        ring_loops=[l for v in f.verts for l in v.link_loops if l.face not in cs]
    if ring_loops:
        best=None
        for l in ring_loops:
            c=col(l[uvl].uv)
            if c[0]>120 and c[0]-c[2]>45: best=l[uvl].uv.copy(); break
        if best is None: best=ring_loops[0][uvl].uv.copy()
        for l in f.loops: l[uvl].uv=best
# weights: cap verts IDW from ring; arm component verts from donor
armcomp=[c for c in comps[1:] if np.mean([f.calc_center_median().x for f in c])<-0.08]
REP['arm_components']=[len(c) for c in armcomp]
def donor_w(p):
    loc,nrm,fi,d=dbvh.find_nearest(Vector(p),0.05)
    if fi is None: return None,d
    tri=dtri[fi]; a,b,c=[dv[k] for k in tri]; pp=np.array(loc[:])
    v0=b-a; v1=c-a; v2=pp-a
    d00=v0@v0; d01=v0@v1; d11=v1@v1; d20=v2@v0; d21=v2@v1; den=d00*d11-d01*d01
    if abs(den)<1e-14: return dw[tri[0]],d
    bv=(d11*d20-d01*d21)/den; bw=(d00*d21-d01*d20)/den; bu=1-bv-bw
    acc={}
    for k,wt in zip(tri,(bu,bv,bw)):
        for g_,x in dw[k].items(): acc[g_]=acc.get(g_,0)+max(wt,0)*x
    return acc,d
gidx={g.name.replace(P,''):g.index for g in me.vertex_groups}
def set_w(v,acc):
    s=sum(acc.values())
    if s<=1e-9: return
    top=sorted(acc.items(),key=lambda kv:-kv[1])[:4]; s=sum(x for _,x in top)
    for g in list(v[dl].keys()): del v[dl][g]
    for g_,x in top:
        if g_ not in gidx: me.vertex_groups.new(name=P+g_); gidx[g_]=me.vertex_groups[P+g_].index
        v[dl][gidx[g_]]=x/s
nw=0
if armcomp:
    av=set(v for f in armcomp[0] for v in f.verts)
    for v in av:
        acc,d=donor_w(v.co)
        if acc is not None: set_w(v,acc); nw+=1
REP['arm_verts_weighted']=nw
# body-side new cap verts: from neighbouring body weights (average of non-cap neighbours)
for f in newcaps:
    for v in f.verts:
        nb=[o for e in v.link_edges for o in [e.other_vert(v)] if all(g not in cs for g in o.link_faces)]
        if not nb or v in (set(x for f2 in armcomp[0] for x in f2.verts) if armcomp else set()): continue
        acc={}
        for o in nb:
            for g,x in o[dl].items(): acc[g]=acc.get(g,0)+x
        if acc:
            for g in list(v[dl].keys()): del v[dl][g]
            s=sum(acc.values())
            for g,x in acc.items(): v[dl][g]=x/s
bm.to_mesh(me.data); bm.free(); me.data.update()
for c in ['idle','walk','run','aim','fire']: bpy.data.actions[c].use_fake_user=True
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
json.dump(REP,open(ROOT+'/logs/r5rcut_%s.json'%TAG,'w'),indent=1); print('RCUT',json.dumps(REP),flush=True)
