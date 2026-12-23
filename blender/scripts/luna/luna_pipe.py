# cast300k Luna pipeline (Blender 4.2.3). env: STATE=intact|damaged|underwear|nude  WMODE=heat|deliv  TRI=70000
import bpy, bmesh, os, json, math, time, hashlib
from mathutils import Vector, Matrix, Quaternion
ROOT='/workspace/project2/cast300k'; W=ROOT+'/luna/work'; os.makedirs(W,exist_ok=True)
SRC={'intact':'Luna-Intact-Rigged.glb','damaged':'Luna-Damaged-Rigged.glb','underwear':'Luna-Underwear-Rigged.glb','nude':'Luna-Rigged.glb'}
STATE=os.environ.get('STATE','intact'); WMODE=os.environ.get('WMODE','heat'); TRI=int(os.environ.get('TRI','70000'))
TARGET_H=1.63
REFJ=W+'/ref_skeleton.json'
LOG=ROOT+'/logs/pipe_%s.log'%STATE
def log(m):
    s='[%s] %s'%(time.strftime('%H:%M:%S'),m); print(s,flush=True); open(LOG,'a').write(s+'\n')
open(LOG,'w').write('')
log('STATE %s WMODE %s TRI %d'%(STATE,WMODE,TRI))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/workspace/drive_nov24/ex/Creamy-Luna/rigged/'+SRC[STATE])
me=max([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:len(o.data.polygons))
rig=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for o in list(bpy.data.objects):
    if o not in (me,rig): bpy.data.objects.remove(o,do_unlink=True)
# unparent mesh keep transform
mw=me.matrix_world.copy(); me.parent=None; me.matrix_world=mw
bpy.context.view_layer.objects.active=me; me.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for m in list(me.modifiers): me.modifiers.remove(m)
DEFP={'DEF-spine':None,'DEF-spine.001':'DEF-spine','DEF-spine.002':'DEF-spine.001','DEF-spine.003':'DEF-spine.002','DEF-spine.004':'DEF-spine.003','DEF-spine.005':'DEF-spine.004','DEF-spine.006':'DEF-spine.005'}
for s in 'LR':
    DEFP.update({'DEF-pelvis.'+s:'DEF-spine','DEF-thigh.'+s:'DEF-spine','DEF-thigh.%s.001'%s:'DEF-thigh.'+s,'DEF-shin.'+s:'DEF-thigh.%s.001'%s,'DEF-shin.%s.001'%s:'DEF-shin.'+s,'DEF-foot.'+s:'DEF-shin.%s.001'%s,'DEF-toe.'+s:'DEF-foot.'+s,
     'DEF-shoulder.'+s:'DEF-spine.003','DEF-upper_arm.'+s:'DEF-shoulder.'+s,'DEF-upper_arm.%s.001'%s:'DEF-upper_arm.'+s,'DEF-forearm.'+s:'DEF-upper_arm.%s.001'%s,'DEF-forearm.%s.001'%s:'DEF-forearm.'+s,'DEF-hand.'+s:'DEF-forearm.%s.001'%s})
ORDER=[]
def addo(b):
    if b in ORDER: return
    if DEFP[b]: addo(DEFP[b])
    ORDER.append(b)
for b in DEFP: addo(b)
rw=rig.matrix_world
src_def={b:dict(h=list(rw@rig.data.bones[b].head_local),t=list(rw@rig.data.bones[b].tail_local)) for b in DEFP}
# rolls via edit mode
bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
for b in DEFP: src_def[b]['roll']=rig.data.edit_bones[b].roll
bpy.ops.object.mode_set(mode='OBJECT')
# height normalize (scale about floor origin)
zs=[v.co.z for v in me.data.vertices]; h0=max(zs)-min(zs); sc=TARGET_H/h0; z0=min(zs)
log('raw height %.4f -> scale %.5f'%(h0,sc))
def S(p): return [p[0]*sc,p[1]*sc,(p[2]-z0)*sc]
for v in me.data.vertices: v.co=Vector(S(v.co))
for b in src_def: src_def[b]['h']=S(src_def[b]['h']); src_def[b]['t']=S(src_def[b]['t'])
bpy.data.objects.remove(rig,do_unlink=True)
def build_arm(name,bones,parents):
    ad=bpy.data.armatures.new(name); ob=bpy.data.objects.new(name,ad); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob; bpy.ops.object.mode_set(mode='EDIT')
    for n in bones:
        eb=ad.edit_bones.new(n); eb.head=Vector(bones[n]['h']); eb.tail=Vector(bones[n]['t']); eb.roll=bones[n]['roll']
    for n in bones:
        if parents.get(n): ad.edit_bones[n].parent=ad.edit_bones[parents[n]]
    bpy.ops.object.mode_set(mode='OBJECT'); return ob
if STATE=='intact' and not os.path.exists(REFJ):
    json.dump(src_def,open(REFJ,'w'),indent=1); log('wrote reference skeleton '+REFJ)
ref=json.load(open(REFJ))
# ---- repose state mesh to reference rest (simple DEF armature, delivered weights)
if STATE!='intact':
    tmp=build_arm('tmpdef',src_def,DEFP)
    RSM=int(os.environ.get('RSMOOTH','0'))
    if RSM>0:
        # weld UV-seam duplicates first so the repose cannot pull seams apart (cracks)
        _b=bmesh.new(); _b.from_mesh(me.data); bmesh.ops.remove_doubles(_b,verts=_b.verts,dist=1e-5); _b.to_mesh(me.data); _b.free()
        # round 2: the delivered weights are spiky/leaky; smooth them before the repose so it does not crumple the skin
        import numpy as np
        nv=len(me.data.vertices); gl=list(me.vertex_groups); Wt=np.zeros((nv,len(gl)),np.float32)
        for v in me.data.vertices:
            for g in v.groups: Wt[v.index,g.group]=g.weight
        ev=np.empty(len(me.data.edges)*2,np.int64); me.data.edges.foreach_get('vertices',ev); ev=ev.reshape(-1,2)
        a_=np.concatenate([ev[:,0],ev[:,1]]); b_=np.concatenate([ev[:,1],ev[:,0]]); deg=np.bincount(a_,minlength=nv).astype(np.float32)
        for _ in range(RSM):
            nb=np.stack([np.bincount(a_,weights=Wt[b_,k],minlength=nv) for k in range(Wt.shape[1])],1).astype(np.float32)
            Wt=0.5*Wt+0.5*nb/np.maximum(deg,1)[:,None]
        Wt/=np.maximum(Wt.sum(1,keepdims=True),1e-8)
        for k,g in enumerate(gl):
            idx=np.nonzero(Wt[:,k]>1e-4)[0]
            g.remove(list(range(nv)))
            for i in idx: g.add([int(i)],float(Wt[i,k]),'REPLACE')
        log('repose weights smoothed x%d'%RSM)
    mod=me.modifiers.new('A','ARMATURE'); mod.object=tmp
    bpy.context.view_layer.objects.active=tmp; bpy.ops.object.mode_set(mode='POSE')
    # root translate so hips head matches
    maxdeg=0
    for b in ORDER:
        bpy.context.view_layer.update()
        pb=tmp.pose.bones[b]; M=pb.matrix.copy(); head=M.translation.copy()
        if b=='DEF-spine':
            M.translation=Vector(ref[b]['h']); pb.matrix=M; bpy.context.view_layer.update(); M=pb.matrix.copy(); head=M.translation.copy()
        dcur=(Vector(src_def[b]['t'])-Vector(src_def[b]['h'])) if False else (M.to_3x3()@Vector((0,1,0)))
        dref=Vector(ref[b]['t'])-Vector(ref[b]['h'])
        q=dcur.rotation_difference(dref); maxdeg=max(maxdeg,math.degrees(q.angle))
        R=q.to_matrix().to_4x4()
        pb.matrix=Matrix.Translation(head)@R@Matrix.Translation(-head)@M
    bpy.context.view_layer.update(); bpy.ops.object.mode_set(mode='OBJECT')
    log('repose to reference: max bone swing %.1f deg'%maxdeg)
    bpy.context.view_layer.objects.active=me; bpy.ops.object.modifier_apply(modifier='A')
    bpy.data.objects.remove(tmp,do_unlink=True)
# ---- weld, holes, decimate
bpy.context.view_layer.objects.active=me
bm=bmesh.new(); bm.from_mesh(me.data)
n0=len(bm.verts); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
def bstats(bm):
    bnd=[e for e in bm.edges if e.is_boundary]; nm=[e for e in bm.edges if not e.is_manifold and not e.is_boundary]
    return len(bnd),len(nm)
b0=bstats(bm)
bnd=[e for e in bm.edges if e.is_boundary]
# collapse 2-edge cracks (two boundary edges sharing both verts loops): merge verts of tiny loops
res=bmesh.ops.holes_fill(bm,edges=bnd,sides=64)
bmesh.ops.triangulate(bm,faces=res['faces'])
b1=bstats(bm)
# small boundary remains -> weld at 0.3mm
bnd=[e for e in bm.edges if e.is_boundary]
vs=list({v for e in bnd for v in e.verts})
if vs: bmesh.ops.remove_doubles(bm,verts=vs,dist=3e-4)
bmesh.ops.dissolve_degenerate(bm,dist=1e-6,edges=bm.edges)
b2=bstats(bm)
bm.to_mesh(me.data); bm.free()
log('weld %d->%d verts; boundary/nonmanifold edges before %s, after fill %s, after crack weld %s'%(n0,len(me.data.vertices),b0,b1,b2))
me.data.polygons.foreach_set('use_smooth',[True]*len(me.data.polygons))
try: me.data.free_normals_split()
except Exception: pass
if me.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
if os.environ.get('DUMP_SRC'):
    import numpy as _np
    _d=bmesh.new(); _d.from_mesh(me.data); bmesh.ops.triangulate(_d,faces=_d.faces[:]); _ul=_d.loops.layers.uv.active
    _vi={v:i for i,v in enumerate(_d.verts)}
    _V=_np.array([v.co[:] for v in _d.verts],_np.float32); _T=_np.array([[_vi[v] for v in f.verts] for f in _d.faces],_np.int32)
    _U=_np.array([[l[_ul].uv[:] for l in f.loops] for f in _d.faces],_np.float32)
    _np.savez_compressed(os.environ['DUMP_SRC'],V=_V,T=_T,U=_U); log('dumped source surface %s verts %d tris %d bbox z %.3f..%.3f'%(os.environ['DUMP_SRC'],len(_V),len(_T),_V[:,2].min(),_V[:,2].max()))
    raise SystemExit(0)
UVFIX=os.environ.get('UVFIX')=='1'
if UVFIX:
    # round 2: keep the pre-decimation mesh to re-project UVs afterwards (collapse across welded UV seams mixes islands)
    from mathutils.bvhtree import BVHTree
    _sb=bmesh.new(); _sb.from_mesh(me.data); bmesh.ops.triangulate(_sb,faces=_sb.faces[:]); _sb.faces.ensure_lookup_table()
    _uvl=_sb.loops.layers.uv.active
    SRC_TRI=[(tuple(l.vert.co.copy() for l in f.loops), tuple(Vector((l[_uvl].uv[0],l[_uvl].uv[1],0.0)) for l in f.loops)) for f in _sb.faces]
    SRC_BVH=BVHTree.FromBMesh(_sb); _sb.free()
t0=sum(len(p.vertices)-2 for p in me.data.polygons)
dm=me.modifiers.new('D','DECIMATE'); dm.ratio=TRI/t0; dm.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier='D')
t1=sum(len(p.vertices)-2 for p in me.data.polygons)
bm=bmesh.new(); bm.from_mesh(me.data); b3=bstats(bm); bm.free()
log('decimate %d -> %d tris, %d verts; boundary/nonman %s'%(t0,t1,len(me.data.vertices),b3))
if UVFIX:
    from mathutils.geometry import barycentric_transform
    uvd=me.data.uv_layers.active.data; nre=0
    for pl in me.data.polygons:
        loc,nrm,fi,dd=SRC_BVH.find_nearest(pl.center)
        if fi is None: continue
        (a,b,c),(ua,ub,uc)=SRC_TRI[fi]
        for li in pl.loop_indices:
            p=me.data.vertices[me.data.loops[li].vertex_index].co
            q=barycentric_transform(p,a,b,c,ua,ub,uc); uvd[li].uv=(q[0],q[1]); nre+=1
    del SRC_TRI, SRC_BVH
    log('UV re-projection from pre-decimation mesh: %d loops'%nre)
# ---- game skeleton (mixamorig names) from reference
P='mixamorig:'
G={}
def seg(n,h,t,roll,par): G[n]=dict(h=h,t=t,roll=roll,par=par)
R_=ref
seg(P+'Hips',R_['DEF-spine']['h'],R_['DEF-spine']['t'],R_['DEF-spine']['roll'],None)
seg(P+'Spine',R_['DEF-spine.001']['h'],R_['DEF-spine.001']['t'],R_['DEF-spine.001']['roll'],P+'Hips')
seg(P+'Spine1',R_['DEF-spine.002']['h'],R_['DEF-spine.002']['t'],R_['DEF-spine.002']['roll'],P+'Spine')
seg(P+'Spine2',R_['DEF-spine.003']['h'],R_['DEF-spine.003']['t'],R_['DEF-spine.003']['roll'],P+'Spine1')
seg(P+'Neck',R_['DEF-spine.004']['h'],R_['DEF-spine.005']['t'],R_['DEF-spine.004']['roll'],P+'Spine2')
seg(P+'Head',R_['DEF-spine.006']['h'],R_['DEF-spine.006']['t'],R_['DEF-spine.006']['roll'],P+'Neck')
for s,side in (('L','Left'),('R','Right')):
    seg(P+side+'Shoulder',R_['DEF-shoulder.'+s]['h'],R_['DEF-shoulder.'+s]['t'],R_['DEF-shoulder.'+s]['roll'],P+'Spine2')
    seg(P+side+'Arm',R_['DEF-upper_arm.'+s]['h'],R_['DEF-upper_arm.%s.001'%s]['t'],R_['DEF-upper_arm.'+s]['roll'],P+side+'Shoulder')
    seg(P+side+'ForeArm',R_['DEF-forearm.'+s]['h'],R_['DEF-forearm.%s.001'%s]['t'],R_['DEF-forearm.'+s]['roll'],P+side+'Arm')
    seg(P+side+'Hand',R_['DEF-hand.'+s]['h'],R_['DEF-hand.'+s]['t'],R_['DEF-hand.'+s]['roll'],P+side+'ForeArm')
    seg(P+side+'UpLeg',R_['DEF-thigh.'+s]['h'],R_['DEF-thigh.%s.001'%s]['t'],R_['DEF-thigh.'+s]['roll'],P+'Hips')
    seg(P+side+'Leg',R_['DEF-shin.'+s]['h'],R_['DEF-shin.%s.001'%s]['t'],R_['DEF-shin.'+s]['roll'],P+side+'UpLeg')
    seg(P+side+'Foot',R_['DEF-foot.'+s]['h'],R_['DEF-foot.'+s]['t'],R_['DEF-foot.'+s]['roll'],P+side+'Leg')
    seg(P+side+'ToeBase',R_['DEF-toe.'+s]['h'],R_['DEF-toe.'+s]['t'],R_['DEF-toe.'+s]['roll'],P+side+'Foot')
MERGE={'DEF-spine':'Hips','DEF-pelvis.L':'Hips','DEF-pelvis.R':'Hips','DEF-spine.001':'Spine','DEF-spine.002':'Spine1','DEF-spine.003':'Spine2','DEF-spine.004':'Neck','DEF-spine.005':'Neck','DEF-spine.006':'Head'}
for s,side in (('L','Left'),('R','Right')):
    MERGE.update({'DEF-shoulder.'+s:side+'Shoulder','DEF-upper_arm.'+s:side+'Arm','DEF-upper_arm.%s.001'%s:side+'Arm','DEF-forearm.'+s:side+'ForeArm','DEF-forearm.%s.001'%s:side+'ForeArm','DEF-hand.'+s:side+'Hand',
      'DEF-thigh.'+s:side+'UpLeg','DEF-thigh.%s.001'%s:side+'UpLeg','DEF-shin.'+s:side+'Leg','DEF-shin.%s.001'%s:side+'Leg','DEF-foot.'+s:side+'Foot','DEF-toe.'+s:side+'ToeBase'})
# ---- separate hand/forearm fused to hip/thigh: min edge cut in the zone below the elbow
from mathutils.geometry import intersect_point_line
from collections import deque
def segd(p,h,t):
    q,f=intersect_point_line(p,h,t); f=max(0.0,min(1.0,f)); return (p-(h+(t-h)*f)).length
def seg_of(n,ext=0.0):
    h=Vector(G[P+n]['h']); t=Vector(G[P+n]['t']); return (h, t+(t-h).normalized()*ext)
def maxflow_cut(nodes,adj,S,T):
    # unit-capacity undirected edges; returns set reachable from S in residual
    idx={v:i for i,v in enumerate(nodes)}; N=len(nodes)+2; s=N-2; t=N-1
    cap={}; g=[[] for _ in range(N)]
    def add(u,v,c):
        if (u,v) not in cap: g[u].append(v); g[v].append(u); cap[(u,v)]=0; cap.setdefault((v,u),0)
        cap[(u,v)]+=c
    for a in nodes:
        for b in adj[a]:
            if a<b and b in idx: add(idx[a],idx[b],1); add(idx[b],idx[a],1)
    BIG=10**6
    for a in S: add(s,idx[a],BIG)
    for b in T: add(idx[b],t,BIG)
    flow=0
    while True:
        par=[-1]*N; par[s]=s; q=deque([s])
        while q and par[t]==-1:
            u=q.popleft()
            for v in g[u]:
                if par[v]==-1 and cap[(u,v)]>0: par[v]=u; q.append(v)
        if par[t]==-1: break
        v=t; m=BIG
        while v!=s: u=par[v]; m=min(m,cap[(u,v)]); v=u
        v=t
        while v!=s: u=par[v]; cap[(u,v)]-=m; cap[(v,u)]+=m; v=u
        flow+=m
        if flow>2000: break
    seen={s}; q=deque([s])
    while q:
        u=q.popleft()
        for v in g[u]:
            if v not in seen and cap[(u,v)]>0: seen.add(v); q.append(v)
    return flow,{nodes[i] for i in seen if i<len(nodes)}
SEP_LOG=[]; CAP_INNER=[]; CAP_RING=[]
RA=float(os.environ.get('RA','0.045')); RB=float(os.environ.get('RB','0.09'))
bm=bmesh.new(); bm.from_mesh(me.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uvl=bm.loops.layers.uv.active
csl=bm.faces.layers.int.get('cside') or bm.faces.layers.int.new('cside')
cfl=bm.faces.layers.int.get('capf') or bm.faces.layers.int.new('capf')
nrl=bm.verts.layers.int.get('nearcut') or bm.verts.layers.int.new('nearcut')
split_all=[]
def maxflow_cut2(nodes,adj,S,T,inf_edge):
    idx={v:i for i,v in enumerate(nodes)}; N=len(nodes)+2; s_=N-2; t_=N-1
    cap={}; g=[[] for _ in range(N)]
    def add(u,v,c):
        if (u,v) not in cap: g[u].append(v); g[v].append(u); cap[(u,v)]=0; cap.setdefault((v,u),0)
        cap[(u,v)]+=c
    BIG=10**6
    for a in nodes:
        for b in adj[a]:
            if a<b and b in idx:
                c=BIG if inf_edge(a,b) else 1
                add(idx[a],idx[b],c); add(idx[b],idx[a],c)
    for a in S: add(s_,idx[a],BIG)
    for b in T: add(idx[b],t_,BIG)
    flow=0
    while flow<5000:
        par=[-1]*N; par[s_]=s_; q=deque([s_])
        while q and par[t_]==-1:
            u=q.popleft()
            for v in g[u]:
                if par[v]==-1 and cap[(u,v)]>0: par[v]=u; q.append(v)
        if par[t_]==-1: break
        v=t_; m=BIG
        while v!=s_: u=par[v]; m=min(m,cap[(u,v)]); v=u
        v=t_
        while v!=s_: u=par[v]; cap[(u,v)]-=m; cap[(v,u)]+=m; v=u
        flow+=m
    seen={s_}; q=deque([s_])
    while q:
        u=q.popleft()
        for v in g[u]:
            if v not in seen and cap[(u,v)]>0: seen.add(v); q.append(v)
    return flow,{nodes[i] for i in seen if i<len(nodes)}
NOCUT=os.environ.get('NOCUT')=='1'  # skin states: no arm/body graph-cut (it left flaps); geometric heat-bleed cleanup instead
for side in (() if NOCUT else ('Left','Right')):
    ARMS=[seg_of(side+'Arm'),seg_of(side+'ForeArm'),seg_of(side+'Hand',0.09)]
    BODY=[seg_of('Hips'),seg_of('Spine'),seg_of('Spine1'),seg_of('Spine2'),seg_of(side+'UpLeg')]
    sgn=1 if side=='Left' else -1
    def radius(h,t,pred):
        ds=[]
        for v in bm.verts:
            q,f=intersect_point_line(v.co,h,t)
            if 0.15<f<0.85 and pred(v.co,q): ds.append((v.co-q).length)
        ds=[d for d in ds if d<0.25]; ds.sort()
        return ds[int(len(ds)*0.9)] if ds else 0.05
    _mar=float(os.environ.get('MIN_ARM_R','0')); RAD_A=[max(_mar,radius(h,t,lambda c,q:(c.x-q.x)*sgn>0.0)) for h,t in ARMS]
    RAD_B=[radius(h,t,lambda c,q:(c.y-q.y)<0.0) for h,t in BODY]
    SEP_LOG.append('%s radii arm %s body %s'%(side,[round(x,3) for x in RAD_A],[round(x,3) for x in RAD_B]))
    shz=G[P+side+'Arm']['h'][2]-float(os.environ.get('SHZ','0.15'))
    globals().setdefault('SHZ_SIDE',{})[side]=shz
    sg=1 if side=='Left' else -1
    cand=[v.index for v in bm.verts if v.co.x*sg>0.0]
    dA={i:min(segd(bm.verts[i].co,h,t)/r for (h,t),r in zip(ARMS,RAD_A)) for i in cand}
    dB={i:min(segd(bm.verts[i].co,h,t)/r for (h,t),r in zip(BODY,RAD_B)) for i in cand}
    nodes=[i for i in cand if bm.verts[i].co.z<shz and dA[i]<3.0]
    ns=set(nodes); idx={v:k for k,v in enumerate(nodes)}; N=len(nodes)+2; s_=N-2; t_=N-1
    LAM=float(os.environ.get('LAM','0.35'))
    cap={}; g=[[] for _ in range(N)]
    def add(u,v,c):
        if (u,v) not in cap: g[u].append(v); g[v].append(u); cap[(u,v)]=0.0; cap.setdefault((v,u),0.0)
        cap[(u,v)]+=c
    bm.normal_update()
    def nearest_on(p,segs):
        best=None
        for h,t in segs:
            q,f=intersect_point_line(p,h,t); f=max(0.0,min(1.0,f)); c=h+(t-h)*f; dd=(p-c).length
            if best is None or dd<best[0]: best=(dd,c)
        return best[1]
    NA=NB=NN=0
    for i in nodes:
        v=bm.verts[i]; n=v.normal
        ra=(v.co-nearest_on(v.co,ARMS)); rb=(v.co-nearest_on(v.co,BODY))
        fa=n.dot(ra.normalized()) if ra.length>1e-6 else 0; fb=n.dot(rb.normalized()) if rb.length>1e-6 else 0
        arm_ok=dA[i]<1.15 and fa>-0.2
        body_ok=dB[i]<1.15 and fb>-0.2 and not (fa>0.3 and dA[i]<1.0)
        DW=float(os.environ.get('DW','2.0'))
        if arm_ok and not body_ok: ca,cb=0.0,DW; NA+=1
        elif body_ok and not arm_ok: ca,cb=DW,0.0; NB+=1
        else: ca=0.5*dA[i]/(dA[i]+dB[i]); cb=0.5-ca; NN+=1
        u=idx[i]
        # source=arm: edge s->u carries cost of labelling body; u->t carries cost of labelling arm
        m=min(ca,cb); add(s_,u,cb-m); add(u,t_,ca-m)
        for e in bm.verts[i].link_edges:
            j=e.other_vert(bm.verts[i]).index
            if j in ns:
                if i<j: add(u,idx[j],LAM); add(idx[j],u,LAM)
            else:
                armfix = (j in dA) and bm.verts[j].co.z>=shz and dA[j]<dB[j]
                if armfix: add(s_,u,LAM)
                else: add(u,t_,LAM)
    flow=0.0; it=0
    while it<200000:
        par=[-1]*N; par[s_]=s_; q=deque([s_])
        while q and par[t_]==-1:
            u=q.popleft()
            for v in g[u]:
                if par[v]==-1 and cap[(u,v)]>1e-9: par[v]=u; q.append(v)
        if par[t_]==-1: break
        v=t_; m=1e18
        while v!=s_: u=par[v]; m=min(m,cap[(u,v)]); v=u
        v=t_
        while v!=s_: u=par[v]; cap[(u,v)]-=m; cap[(v,u)]+=m; v=u
        flow+=m; it+=1
    seen={s_}; q=deque([s_])
    while q:
        u=q.popleft()
        for v in g[u]:
            if v not in seen and cap[(u,v)]>1e-9: seen.add(v); q.append(v)
    R={nodes[k] for k in seen if k<len(nodes)}
    # --- label cleanup (round 2): arm side only near the arm axis, and only islands connected to the arm above the zone;
    # body islands enclosed by the arm side go to the arm. Removes the slivers that became flaps on the skin states.
    ARMAX=float(os.environ.get('ARMAX','0'))
    if ARMAX>0:
        n0=len(R)
        R={i for i in R if dA[i]<ARMAX}
        def outside_kind(i):
            k=set()
            for e in bm.verts[i].link_edges:
                j=e.other_vert(bm.verts[i]).index
                if j in ns: continue
                k.add('arm' if ((j in dA) and bm.verts[j].co.z>=shz and dA[j]<dB[j]) else 'body')
            return k
        OK={i:outside_kind(i) for i in nodes}
        def flood(cands, seeds):
            seen_=set(seeds); st=list(seeds)
            while st:
                i=st.pop()
                for e in bm.verts[i].link_edges:
                    j=e.other_vert(bm.verts[i]).index
                    if j in cands and j not in seen_: seen_.add(j); st.append(j)
            return seen_
        Rk=flood(R,[i for i in R if 'arm' in OK[i]])
        Bset=ns-Rk
        Bk=flood(Bset,[i for i in Bset if 'body' in OK[i]])
        if len(Rk)==0 and n0>0 and os.environ.get('KEEPIFEMPTY','0')=='1':
            SEP_LOG.append('%s label cleanup: no arm seed above zone -> keeping distance-filtered arm labels (%d)'%(side,n0))
        else:
            R=Rk|(Bset-Bk)
        SEP_LOG.append('%s label cleanup: arm %d -> %d (dropped islands %d, enclosed body->arm %d)'%(side,n0,len(R),len(R)-len(Rk) if False else n0-len(Rk),len(Bset-Bk)))
    Sset=[]; Tset=[]
    sp=set(); side_f={}
    for i in nodes:
        for f in bm.verts[i].link_faces:
            if f.index in side_f: continue
            k=sum(1 for v in f.verts if v.index in R); side_f[f.index]=(k*2>=len(f.verts))
    for i in nodes:
        for e in bm.verts[i].link_edges:
            lf=e.link_faces
            if len(lf)==2 and lf[0].index in side_f and lf[1].index in side_f and side_f[lf[0].index]!=side_f[lf[1].index]: sp.add(e)
    # mark all zone faces with their side (weights enforced on every zone vertex)
    for fi,armside in side_f.items():
        f=bm.faces[fi]
        if all(v.index in ns for v in f.verts): f[csl]=(1 if side=='Left' else 2) if armside else -1
    split_all+=sorted(sp,key=lambda e:e.index)  # deterministic order
    SEP_LOG.append('%s: nodes %d (arm %d body %d amb %d) augment %d flow %.1f split %d armside %d'%(side,len(nodes),NA,NB,NN,it,flow,len(sp),len(R)))
    ARMSIDE_ALL=globals().setdefault('ARMSIDE_ALL',[]); ARMSIDE_ALL+=[bm.verts[i].co.copy() for i in R]
if split_all:
    bmesh.ops.split_edges(bm,edges=split_all)
    bm.verts.index_update(); bm.edges.index_update(); bm.faces.index_update()
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    vuv={}
    for f in bm.faces:
        for l in f.loops: vuv.setdefault(l.vert.index,l[uvl].uv.copy())
    bndl=[e for e in bm.edges if e.is_boundary]; bnd=set(bndl)
    loops=[]
    for e in bndl:
        if e not in bnd: continue
        bnd.discard(e); comp={e}; st=[e]
        while st:
            x=st.pop()
            for v in x.verts:
                for y in v.link_edges:
                    if y in bnd: bnd.discard(y); comp.add(y); st.append(y)
        loops.append(sorted(comp,key=lambda e:e.index))
    capf=[]; nf=0; mixed=0
    for lp in loops:
        if len(lp)<3: continue
        vs=set(v for e in lp for v in e.verts); nb={v:[e.other_vert(v) for e in lp if v in e.verts] for v in vs}
        if any(len(x)!=2 for x in nb.values()): SEP_LOG.append('nonsimple loop %d'%len(lp)); continue
        sides={e.link_faces[0][csl] for e in lp}
        if len(sides)>1: mixed+=1
        start=min(vs,key=lambda v:v.index); order=[start]; prev=None; cur=start
        while True:
            nx=nb[cur][0] if nb[cur][0]!=prev else nb[cur][1]
            if nx==start: break
            order.append(nx); prev,cur=cur,nx
        e0=[e for e in lp if order[0] in e.verts and order[1] in e.verts][0]; fl=e0.link_faces[0]
        lo=[l for l in fl.loops if l.vert==order[0]][0]
        if lo.link_loop_next.vert==order[1]: order.reverse()
        try: f=bm.faces.new(order); nf+=1
        except Exception as ex: SEP_LOG.append('face fail %s'%ex); continue
        # cap side = majority non-zero side of the faces around the loop (the neighbour face can be unlabelled)
        from collections import Counter as _C
        cnt_=_C(ff[csl] for e in lp for ff in e.link_faces if ff[csl]!=0)
        lab=cnt_.most_common(1)[0][0] if cnt_ else -1
        f[csl]=lab
        res=bmesh.ops.poke(bm,faces=[f]); capf+=res['faces']
        for f2 in res['faces']: f2[csl]=lab
    # shape caps: subdivide spokes, project onto the limb/body cylinder, relax; constant UV per cap face
    for f in capf: f[cfl]=1
    bm.edges.index_update()
    spokes=[e for e in sorted({e for f in capf for e in f.edges},key=lambda e:e.index) if all(ff[cfl]==1 for ff in e.link_faces) and len(e.link_faces)==2]
    bmesh.ops.subdivide_edges(bm,edges=spokes,cuts=2,use_grid_fill=True)
    bm.verts.index_update(); bm.faces.index_update(); bm.faces.ensure_lookup_table()
    capfaces=[f for f in bm.faces if f[cfl]==1]
    for _ in range(20):  # subdivided cap faces may lose the side label: flood it from labelled cap neighbours
        ch=0
        for f in capfaces:
            if f[csl]!=0: continue
            nl=[ff[csl] for e in f.edges for ff in e.link_faces if ff is not f and ff[cfl]==1 and ff[csl]!=0]
            if nl: f[csl]=max(set(nl),key=nl.count); ch+=1
        if not ch: break
    SEP_LOG.append('unlabelled cap faces %d'%sum(1 for f in capfaces if f[csl]==0))
    inner=[v for v in sorted({v for f in capfaces for v in f.verts},key=lambda v:v.index) if all(ff[cfl]==1 for ff in v.link_faces)]
    ringl=[v for v in sorted({v for f in capfaces for v in f.verts},key=lambda v:v.index) if any(ff[cfl]!=1 for ff in v.link_faces)]
    SEGS={1:[seg_of('LeftArm'),seg_of('LeftForeArm'),seg_of('LeftHand',0.09)],2:[seg_of('RightArm'),seg_of('RightForeArm'),seg_of('RightHand',0.09)]}
    BSEG=[seg_of('Hips'),seg_of('Spine'),seg_of('Spine1'),seg_of('Spine2'),seg_of('LeftUpLeg'),seg_of('RightUpLeg')]
    def proj(v,segs):
        best=None
        for h,t in segs:
            q,f=intersect_point_line(v.co,h,t); f=max(0.0,min(1.0,f)); c=h+(t-h)*f; dd=(v.co-c).length
            if best is None or dd<best[0]: best=(dd,c,(t-h).normalized())
        dd,c,ax=best
        rs=[(r.co-c).length for r in ringl if abs((r.co-c).dot(ax))<0.03 and (r.co-c).length<0.3]
        if not rs or dd<1e-6: return
        rad=sorted(rs)[len(rs)//2]; v.co=c+(v.co-c).normalized()*rad
    CAPFLAT=os.environ.get('CAPFLAT')=='1'  # round 2: body-side caps relaxed flat (no cylinder projection -> no radial streaks)
    for it_ in range(12 if CAPFLAT else 6):
        for v in inner:
            nb=[e.other_vert(v) for e in v.link_edges]
            v.co=v.co*0.4+sum((x.co for x in nb),Vector())*(0.6/len(nb))
        for v in inner:
            c=v.link_faces[0][csl]
            if CAPFLAT and c<0: continue
            proj(v, SEGS.get(c,BSEG))
    for f in capfaces:
        f.smooth=True
        cc=f.calc_center_median(); rv=min(ringl,key=lambda r:(r.co-cc).length)
        for l in f.loops: l[uvl].uv=vuv.get(rv.index, l[uvl].uv)
    # round 2: one uniform UV per cap (ring vertex whose basecolor is closest to the ring median colour) instead of
    # per-face nearest-ring UVs, which painted stripes across the caps.
    import numpy as np
    bimg=next((im for im in bpy.data.images if 'basecolor' in im.name.lower() and im.size[0]>0), None)
    if bimg is not None:
        bw,bh_=bimg.size; px=np.empty(bw*bh_*4,dtype=np.float32); bimg.pixels.foreach_get(px); px=px.reshape(bh_,bw,4)[:,:,:3]
    def colat(uv):
        if bimg is None: return np.zeros(3)
        x=int((uv[0]%1.0)*(bw-1)); y=int((uv[1]%1.0)*(bh_-1)); return px[y,x]
    capset=set(f.index for f in capfaces); ringset=set(v.index for v in ringl); done=set(); ncomp=0
    for f0 in capfaces:
        if f0.index in done: continue
        comp=[f0]; done.add(f0.index); st=[f0]
        while st:
            x=st.pop()
            for ed in x.edges:
                for g in ed.link_faces:
                    if g.index in capset and g.index not in done: done.add(g.index); st.append(g); comp.append(g)
        rv_=sorted({v.index for g in comp for v in g.verts if v.index in ringset and v.index in vuv})
        if not rv_: continue
        cols=np.array([colat(vuv[i]) for i in rv_]); med=np.median(cols,axis=0)
        best=rv_[int(np.argmin(((cols-med)**2).sum(1)))]
        for g in comp:
            g.smooth=True
            for l in g.loops: l[uvl].uv=vuv[best]
        ncomp+=1
    SEP_LOG.append('uniform cap UVs: %d caps'%ncomp)
    capf=capfaces
    bm.verts.index_update()
    CAP_INNER=[(v.index,v.link_faces[0][csl]) for v in inner]; CAP_RING=[(v.index,[f[csl] for f in v.link_faces if f[cfl]!=1]) for v in ringl]
    _CAPCO={v.index:v.co.copy() for v in list(inner)+list(ringl)}
    SEP_LOG.append('loops %s caps %d (tris %d) mixed-side loops %d; cap inner verts %d'%(sorted(len(l) for l in loops)[-8:],nf,len(capf),mixed,len(inner)))
bm.to_mesh(me.data); bm.free()
if os.environ.get('DEBUGCUT'):
    ca_=me.data.color_attributes.new('cutcol','BYTE_COLOR','CORNER')
    cs_=me.data.attributes['cside'].data
    for pl in me.data.polygons:
        c=cs_[pl.index].value; col=(0.9,0.2,0.2,1) if c>0 else ((0.2,0.3,0.9,1) if c<0 else (0.7,0.7,0.7,1))
        for li in pl.loop_indices: ca_.data[li].color=col
bm=bmesh.new(); bm.from_mesh(me.data); log('fusion separation: %s; boundary/nonman now %s'%('; '.join(SEP_LOG),bstats(bm))); bm.free()
# round 3: delete detached fragments (hand/cloth shards severed by the cut, floating islands) = every loose part
# except the largest, when smaller than LOOSEMAX faces
LOOSEMAX=int(os.environ.get('LOOSEMAX','0'))
if LOOSEMAX>0:
    bm=bmesh.new(); bm.from_mesh(me.data); bm.faces.ensure_lookup_table()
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
    kill=[f for c in comps[1:] if len(c)<LOOSEMAX for f in c]
    ntri=sum(len(f.verts)-2 for f in kill); nc=sum(1 for c in comps[1:] if len(c)<LOOSEMAX)
    bmesh.ops.delete(bm,geom=kill,context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(me.data); bm.free()
    log('loose parts: %d total, deleted %d small parts (%d tris); kept sizes %s'%(len(comps),nc,ntri,[len(c) for c in comps[:1]]+[len(c) for c in comps[1:] if len(c)>=LOOSEMAX]))
    if os.environ.get('CAPREMAP','0')=='1' and CAP_INNER:
        from mathutils.kdtree import KDTree as _KD
        _kd=_KD(len(me.data.vertices))
        for _v in me.data.vertices: _kd.insert(_v.co,_v.index)
        _kd.balance()
        def _rm(lst):
            out=[]
            for vi,c in lst:
                co,j,d=_kd.find(_CAPCO[vi])
                if d<1e-6: out.append((j,c))
            return out
        _a=len(CAP_INNER)+len(CAP_RING); CAP_INNER=_rm(CAP_INNER); CAP_RING=_rm(CAP_RING)
        log('cap index remap after loose deletion: %d -> %d entries'%(_a,len(CAP_INNER)+len(CAP_RING)))
# round 3: trim boxes (rest pose, metres) "x0,x1,y0,y1,z0,z1;..." e.g. torn-cloth sliver on the damaged right thigh
TRIM=os.environ.get('TRIM','')
_bb=[v.co for v in me.data.vertices]; log('trim-stage bbox x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f, obj loc %s scale %s'%(min(c.x for c in _bb),max(c.x for c in _bb),min(c.y for c in _bb),max(c.y for c in _bb),min(c.z for c in _bb),max(c.z for c in _bb),tuple(me.location),tuple(me.scale)))
if TRIM:
    bm=bmesh.new(); bm.from_mesh(me.data); nk=0
    for box in TRIM.split(';'):
        x0,x1,y0,y1,z0,z1=map(float,box.split(','))
        kv=[v for v in bm.verts if x0<=v.co.x<=x1 and y0<=v.co.y<=y1 and z0<=v.co.z<=z1]
        nk+=len(kv); bmesh.ops.delete(bm,geom=kv,context='VERTS')
    bm.to_mesh(me.data); bm.free(); log('trim: deleted %d verts in %s'%(nk,TRIM))
# round 3: SKINSHARD=1 -> hand-skin faces that stayed on the body part (rest-pose palms touch the thighs; VM found
# ~1.3k skin tris weighted to the upper legs) are deleted from the body and the hole is closed with a uniform cloth UV.
if os.environ.get('SKINSHARD','0')=='1':
    import numpy as np
    bimg=next((im for im in bpy.data.images if 'basecolor' in im.name.lower() and im.size[0]>0), None)
    bw,bh_=bimg.size; px=np.empty(bw*bh_*4,dtype=np.float32); bimg.pixels.foreach_get(px); px=px.reshape(bh_,bw,4)[:,:,:3]*255.0
    bm=bmesh.new(); bm.from_mesh(me.data); bm.faces.ensure_lookup_table(); uvl=bm.loops.layers.uv.active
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
    body=max(comps,key=len)
    def segd(p,h,t):
        d=t-h; u=max(0.0,min(1.0,(p-h).dot(d)/d.length_squared)); return (p-(h+d*u)).length
    hands=[(Vector(G[P+s+'Hand']['h']),Vector(G[P+s+'Hand']['t'])+(Vector(G[P+s+'Hand']['t'])-Vector(G[P+s+'Hand']['h'])).normalized()*0.10) for s in ('Left','Right')]
    def fcol(f):
        return np.mean([px[int((l[uvl].uv[1]%1.0)*(bh_-1)),int((l[uvl].uv[0]%1.0)*(bw-1))] for l in f.loops],axis=0)
    def isskin(c): return c[0]>150 and c[0]>c[1]+10 and c[1]>c[2]+5 and c[0]-c[2]>40
    kill=[]
    for f in body:
        cc=f.calc_center_median()
        if cc.z>1.15 or min(segd(cc,h,t) for h,t in hands)>0.13: continue
        if all(isskin(px[int((l[uvl].uv[1]%1.0)*(bh_-1)),int((l[uvl].uv[0]%1.0)*(bw-1))]) for l in f.loops): kill.append(f)
    # grow by one ring of skin-ish neighbours so no single skin triangles stay behind
    ks=set(kill)
    for f in list(kill):
        for e in f.edges:
            for g in e.link_faces:
                if g not in ks and g in set(body) and isskin(fcol(g)): ks.add(g)
    kill=list(ks); nk=sum(len(f.verts)-2 for f in kill)
    bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.edges.ensure_lookup_table()
    bnd=[e for e in bm.edges if e.is_boundary]
    res=bmesh.ops.holes_fill(bm,edges=bnd,sides=400); nf=res['faces']
    tri=bmesh.ops.triangulate(bm,faces=nf); nf=tri['faces']
    # uniform UV per filled patch: UV of the ring loop whose colour is closest to the ring's median (cloth) colour
    nfs=set(nf); done=set(); npatch=0
    for f0 in nf:
        if f0 in done: continue
        comp=[f0]; done.add(f0); st=[f0]
        while st:
            x=st.pop()
            for e in x.edges:
                for g in e.link_faces:
                    if g in nfs and g not in done: done.add(g); st.append(g); comp.append(g)
        ringuv=[]
        for g in comp:
            for v in g.verts:
                for l in v.link_loops:
                    if l.face not in nfs: ringuv.append(l[uvl].uv.copy())
        if not ringuv: continue
        cols=np.array([px[int((u[1]%1.0)*(bh_-1)),int((u[0]%1.0)*(bw-1))] for u in ringuv]); ok=[i for i in range(len(cols)) if not isskin(cols[i])] or list(range(len(cols)))
        med=np.median(cols[ok],axis=0); best=ringuv[ok[int(np.argmin(((cols[ok]-med)**2).sum(1)))]]
        for g in comp:
            g.smooth=True
            for l in g.loops: l[uvl].uv=best
        npatch+=1
    bm.to_mesh(me.data); bm.free()
    log('skinshard: deleted %d hand-skin tris from body part, filled %d patches (%d faces), boundary edges left %d'%(nk,npatch,len(nf),sum(1 for e in me.data.edges if False)))
arm=build_arm('Armature',G,{n:G[n]['par'] for n in G})
# delivered weights merged into game groups (always computed; used if WMODE=deliv)
gi={g.index:g.name for g in me.vertex_groups}
deliv=[]
for v in me.data.vertices:
    acc={}
    for g in v.groups:
        n=MERGE.get(gi[g.group])
        if n and g.weight>0: acc[P+n]=acc.get(P+n,0)+g.weight
    deliv.append(acc)
for g in list(me.vertex_groups): me.vertex_groups.remove(g)
bpy.ops.object.select_all(action='DESELECT')
me.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
zero=-1
if WMODE=='heat':
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    zero=sum(1 for v in me.data.vertices if sum(g.weight for g in v.groups)<1e-6)
    for hs in (10.0, 100.0):
        if zero < len(me.data.vertices)*0.05: break
        # bone heat has absolute tolerances: retry the solve at a larger scale, then restore 1:1
        log('heat failed (%d zero) - retry at scale %g'%(zero,hs))
        bpy.ops.object.select_all(action='DESELECT'); me.select_set(True); bpy.context.view_layer.objects.active=me
        bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
        for md in list(me.modifiers):
            if md.type=='ARMATURE': me.modifiers.remove(md)
        for g in list(me.vertex_groups): me.vertex_groups.remove(g)
        me.scale=(hs,hs,hs); arm.scale=(hs,hs,hs); bpy.context.view_layer.update()
        me.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        me.parent=None; me.scale=(1,1,1); arm.scale=(1,1,1); bpy.context.view_layer.update()
        me.parent=arm; me.matrix_parent_inverse.identity(); me.matrix_world.identity() if False else None
        bpy.context.view_layer.update()
        zero=sum(1 for v in me.data.vertices if sum(g.weight for g in v.groups)<1e-6)
    log('heat weights: zero-weight verts %d / %d'%(zero,len(me.data.vertices)))
    if zero>0:
        # fill zero verts from delivered
        for i,v in enumerate(me.data.vertices):
            if sum(g.weight for g in v.groups)<1e-6:
                for n,w in deliv[i].items():
                    vg=me.vertex_groups.get(n) or me.vertex_groups.new(name=n); vg.add([i],w,'REPLACE')
else:
    bpy.ops.object.parent_set(type='ARMATURE_NAME')
    for n in G:
        if not me.vertex_groups.get(n): me.vertex_groups.new(name=n)
    for i,acc in enumerate(deliv):
        s=sum(acc.values()) or 1
        for n,w in acc.items(): me.vertex_groups[n].add([i],w/s,'REPLACE')
# normalize + limit 4
bpy.context.view_layer.objects.active=me
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
# enforce cut sides: body side loses arm weights, arm side keeps only arm-chain weights
if 'cside' in me.data.attributes:
    cs=me.data.attributes['cside'].data; vside={}
    for pl in me.data.polygons:
        c=cs[pl.index].value
        if c==0: continue
        for vi in pl.vertices:
            if c<0: vside[vi]=-1
            elif vside.get(vi,0)>=0: vside[vi]=c
    # unlabelled verts below the cut zone top are body: they can carry heat bleed from arms held close to the body
    nb_=0
    for v in (() if NOCUT else me.data.vertices):
        if v.index in vside: continue
        sd='Left' if v.co.x>0 else 'Right'
        if v.co.z < SHZ_SIDE.get(sd,-9): vside[v.index]=-1; nb_+=1
    log('unlabelled low verts treated as body: %d'%nb_)
    names={g.index:g.name for g in me.vertex_groups}
    fixed=0
    for vi,c in vside.items():
        v=me.data.vertices[vi]; ws={names[g.group]:g.weight for g in v.groups}
        if c<0:
            keep={n:w for n,w in ws.items() if not ('ForeArm' in n or 'Hand' in n or n.endswith('LeftArm') or n.endswith('RightArm'))}
            if keep and sum(keep.values())<0.5: keep={}  # mostly-arm heat on a body-side vertex: nearest body bone below
        else:
            sd='Left' if c==1 else 'Right'
            keep={n:w for n,w in ws.items() if n in (P+sd+'Arm',P+sd+'ForeArm',P+sd+'Hand')}
            if sum(keep.values())<0.5:
                # heat gave this arm-side vertex mostly body weight: use the nearest arm-chain bones instead
                dd=sorted((segd(v.co,Vector(G[P+sd+b]['h']),Vector(G[P+sd+b]['t'])),P+sd+b) for b in ('Arm','ForeArm','Hand'))
                keep={nm:1.0/max(d,1e-3)**4 for d,nm in dd[:2] if d<dd[0][0]+0.04}
        if not keep:
            sd='Left' if v.co.x>0 else 'Right'
            cands=['Hips','Spine','Spine1','Spine2',sd+'Shoulder',sd+'UpLeg']
            dd=sorted((segd(v.co,Vector(G[P+n]['h']),Vector(G[P+n]['t'])),P+n) for n in cands)
            keep={nm:1.0/max(d,1e-3)**4 for d,nm in dd[:3] if d<dd[0][0]+0.05}  # soft blend of the nearest body bones
        if keep.keys()!=ws.keys():
            fixed+=1; t=sum(keep.values())
            for n in ws: me.vertex_groups[n].remove([vi])
            for n,w in keep.items():
                (me.vertex_groups.get(n) or me.vertex_groups.new(name=n)).add([vi],w/t,'REPLACE')
    log('cut-side weight enforcement: %d labelled verts, %d fixed'%(len(vside),fixed))
if NOCUT:
    # strip arm-chain weights from body-surface verts below the armpit (heat bleed where arms rest against the body).
    # a vertex is arm surface if it is close to the arm chain and its normal points away from the arm axis.
    names={g.index:g.name for g in me.vertex_groups}; ARMR=float(os.environ.get('ARMR','0.075'))
    SHZN=float(os.environ.get('SHZ','0.07')); nstrip=0
    for v in me.data.vertices:
        sd='Left' if v.co.x>0 else 'Right'
        if v.co.z >= G[P+sd+'Arm']['h'][2]-SHZN: continue
        ws={names[g.group]:g.weight for g in v.groups}
        armn=[n for n in ws if n in (P+sd+'Arm',P+sd+'ForeArm',P+sd+'Hand')]
        if not armn: continue
        best=None
        for b,ext in (('Arm',0),('ForeArm',0),('Hand',0.09)):
            h=Vector(G[P+sd+b]['h']); t=Vector(G[P+sd+b]['t'])
            if ext: t=t+(t-h).normalized()*ext
            q,f=intersect_point_line(v.co,h,t); f=max(0.0,min(1.0,f)); c=h+(t-h)*f; d=(v.co-c).length
            if best is None or d<best[0]: best=(d,c)
        d,c=best; rv=(v.co-c)
        armish = d<ARMR and (d<1e-6 or v.normal.dot(rv/d)>0.25)
        if armish: continue
        keep={n:w for n,w in ws.items() if n not in armn}
        if not keep or sum(keep.values())<0.3:
            cands=['Hips','Spine','Spine1','Spine2',sd+'Shoulder',sd+'UpLeg']
            dd=sorted((segd(v.co,Vector(G[P+n]['h']),Vector(G[P+n]['t'])),P+n) for n in cands)
            keep={nm:1.0/max(dx,1e-3)**4 for dx,nm in dd[:3] if dx<dd[0][0]+0.05}
        t_=sum(keep.values())
        for n in ws: me.vertex_groups[n].remove([v.index])
        for n,w in keep.items(): (me.vertex_groups.get(n) or me.vertex_groups.new(name=n)).add([v.index],w/t_,'REPLACE')
        nstrip+=1
    log('NOCUT heat-bleed cleanup: %d body verts lost arm weights'%nstrip)
# cap interior verts: weights = inverse-distance mix of the 6 nearest ring verts on the same side
if CAP_INNER:
    from mathutils.kdtree import KDTree
    names={g.index:g.name for g in me.vertex_groups}
    bys={}
    for vi,sides in CAP_RING:
        for c in set(sides): bys.setdefault(c,[]).append(vi)
    kds={}
    for c,lst in bys.items():
        kd=KDTree(len(lst))
        for vi in lst: kd.insert(me.data.vertices[vi].co,vi)
        kd.balance(); kds[c]=kd
    nfix=0
    for vi,c in CAP_INNER:
        if c not in kds: continue
        acc={}
        for co,j,d in kds[c].find_n(me.data.vertices[vi].co,6):
            w=1.0/(d+1e-4)
            for g in me.data.vertices[j].groups: acc[names[g.group]]=acc.get(names[g.group],0)+w*g.weight
        t=sum(acc.values())
        if t<=0: continue
        for g in list(me.data.vertices[vi].groups): me.vertex_groups[g.group].remove([vi])
        for n,w in acc.items():
            if w/t>0.01: me.vertex_groups[n].add([vi],w/t,'REPLACE')
        nfix+=1
    log('cap interior weights from ring: %d verts'%nfix)
# smooth weights in a band around the top end of the cut zone (armpit side) so the arm/body transition is spread
SMIT=int(os.environ.get('SMIT','12')); SHZV=float(os.environ.get('SHZ','0.15'))
if SMIT>0:
    names={g.index:g.name for g in me.vertex_groups}; gid={g.name:g.index for g in me.vertex_groups}
    nbr={}
    for e in me.data.edges:
        a,b=e.vertices; nbr.setdefault(a,[]).append(b); nbr.setdefault(b,[]).append(a)
    band=set()
    for side in ('Left','Right'):
        sg=1 if side=='Left' else -1; shz=G[P+side+'Arm']['h'][2]-SHZV
        ah=Vector(G[P+side+'Arm']['h'])
        for v in me.data.vertices:
            if v.co.x*sg>0.02 and shz-0.07<v.co.z<shz+0.05 and (v.co-ah).length<0.25: band.add(v.index)
    WB={i:{names[g.group]:g.weight for g in me.data.vertices[i].groups} for i in set(band)|{j for i in band for j in nbr.get(i,[])}}
    for it_ in range(SMIT):
        NWB={}
        for i in band:
            acc={}
            for n,w in WB[i].items(): acc[n]=acc.get(n,0)+0.5*w
            nb=[j for j in nbr.get(i,[]) if j in WB]
            for j in nb:
                for n,w in WB[j].items(): acc[n]=acc.get(n,0)+0.5*w/len(nb)
            t=sum(acc.values()) or 1; NWB[i]={n:w/t for n,w in acc.items() if w/t>0.002}
        WB.update(NWB)
    for i in band:
        for g in list(me.data.vertices[i].groups): me.vertex_groups[g.group].remove([i])
        for n,w in WB[i].items(): me.vertex_groups[n].add([i],w,'REPLACE')
    log('armpit-band weight smoothing: %d verts x %d it'%(len(band),SMIT))
    bpy.context.view_layer.objects.active=me
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
mm=[m for m in me.modifiers if m.type=='ARMATURE'][0]; mm.object=arm
me.name='char_luna_'+STATE
# ---- clips: world-delta retarget from Mixamo rifle FBX
MAP=[n for n in G]
def rot3(m): return m.to_3x3().normalized()
srcs={}
for c in ['idle','walk','run','aim','fire']:
    n0=set(bpy.data.objects); a0=set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath='/workspace/project2/mixamo/anims/rifle_%s.fbx'%c)
    new=[o for o in bpy.data.objects if o not in n0]
    sa=[o for o in new if o.type=='ARMATURE'][0]; act=[a for a in bpy.data.actions if a not in a0][0]
    for o in new:
        if o.type=='MESH': bpy.data.objects.remove(o,do_unlink=True)
    srcs[c]=(sa,act)
TR={n:rot3(arm.matrix_world@arm.data.bones[n].matrix_local) for n in MAP}
hipH=Vector(G[P+'Hips']['h'])
for c,(sa,act) in srcs.items():
    sa.animation_data_create(); sa.animation_data.action=act
    SR={n:rot3(sa.matrix_world@sa.data.bones[n].matrix_local) for n in MAP}
    A={}
    for n in MAP:
        dt=TR[n]@Vector((0,1,0)); ds=SR[n]@Vector((0,1,0)); A[n]=dt.rotation_difference(ds).to_matrix()
    srest=sa.matrix_world@sa.data.bones[P+'Hips'].head_local
    ratio=hipH.z/srest.z
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
    na=bpy.data.actions.new(c); na.id_root='OBJECT'; na.use_fake_user=True
    frames={}; hx=[]
    for f in range(f0,f1+1):
        bpy.context.scene.frame_set(f)
        Wd={}
        for n in MAP:
            Sw=rot3(sa.matrix_world@sa.pose.bones[n].matrix)
            Wd[n]=Sw@SR[n].inverted()@A[n]@TR[n]
        hp=(sa.matrix_world@sa.pose.bones[P+'Hips'].head)-srest
        frames[f]=(Wd,hp*ratio); hx.append(hp*ratio)
    # remove horizontal linear drift so the clip stays in place
    n_=len(hx); d0=hx[0]; d1=hx[-1]
    prev={}
    for k,f in enumerate(range(f0,f1+1)):
        Wd,hp=frames[f]
        t=k/max(1,n_-1); drift=d0.lerp(d1,t); hp=Vector((hp.x-drift.x,hp.y-drift.y,hp.z))
        for n in MAP:
            b=arm.data.bones[n]
            if b.parent:
                rr=rot3(b.parent.matrix_local.inverted()@b.matrix_local)
                basis=(Wd[b.parent.name]@rr).inverted()@Wd[n]
            else:
                basis=rot3(b.matrix_local).inverted()@Wd[n]
            q=basis.to_quaternion()
            if n in prev and prev[n].dot(q)<0: q.negate()
            prev[n]=q
            dp='pose.bones["%s"].rotation_quaternion'%n
            for i in range(4):
                fc=na.fcurves.find(dp,index=i) or na.fcurves.new(dp,index=i,action_group=n)
                fc.keyframe_points.insert(f,q[i],options={'FAST'})
            if not b.parent:
                loc=rot3(b.matrix_local).inverted()@hp
                dp2='pose.bones["%s"].location'%n
                for i in range(3):
                    fc=na.fcurves.find(dp2,index=i) or na.fcurves.new(dp2,index=i,action_group=n)
                    fc.keyframe_points.insert(f,loc[i],options={'FAST'})
    for fc in na.fcurves: fc.update()
    log('clip %s frames %d-%d hip ratio %.3f'%(c,f0,f1,ratio))
for c,(sa,act) in srcs.items():
    bpy.data.objects.remove(sa,do_unlink=True)
for a in list(bpy.data.actions):
    if a.name not in ('idle','walk','run','aim','fire'): bpy.data.actions.remove(a)
arm.animation_data_create()
for c in ['idle','walk','run','aim','fire']:
    tr=arm.animation_data.nla_tracks.new(); tr.name=c; st=tr.strips.new(c,1,bpy.data.actions[c]); tr.mute=True
arm.animation_data.action=None
for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
# ---- textures
mat=me.data.materials[0]; mat.name='luna_%s_mat'%STATE
TEX={'basecolor':2048,'normal':1024,'rm':1024}
for im in bpy.data.images:
    for k,sz in TEX.items():
        if im.name.endswith(k) and im.size[0]>sz:
            im.scale(sz,sz); log('texture %s -> %d'%(im.name,sz))
    if im.name.endswith('basecolor'): im.name='luna_%s_basecolor'%STATE
    elif im.name.endswith('normal'): im.name='luna_%s_normal'%STATE
    elif im.name.endswith('rm'): im.name='luna_%s_rm'%STATE
OB=os.environ.get('OUTBLEND',W+'/luna_%s.blend'%STATE); bpy.ops.wm.save_as_mainfile(filepath=OB,compress=True)
log('saved '+OB)
print('PIPE_DONE')
