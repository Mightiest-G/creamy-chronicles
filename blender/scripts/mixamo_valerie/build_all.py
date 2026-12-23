# One GLB: 4 state meshes on the Mixamo skeleton, meter units, idle/walk/run/aim/fire.
import bpy, bmesh, json, math
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
BIN="/workspace/tools/blender-4.2.3-linux-x64/blender"
SRCBLEND="/workspace/project2/mixamo/valerie_mixamo_v4.blend"
ORIG="/workspace/project2/mixamo/source_assets/char_valerie_binds.glb"
OUT="/workspace/project2/source/Creamy_Chronicles/assets/char/char_valerie_all.glb"
R={}
bpy.ops.wm.open_mainfile(filepath=SRCBLEND)
sc=bpy.context.scene
arm=bpy.data.objects["Valerie_Rig"]; intact=bpy.data.objects["state_intact"]
arm.data.pose_position='REST'; arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=True
bpy.context.view_layer.update()
def evbbox(o):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh(); vs=[e.matrix_world@v.co for v in m.vertices]; e.to_mesh_clear()
    return [(min(v[i] for v in vs),max(v[i] for v in vs)) for i in range(3)]
mixbb=evbbox(intact)
JW={n:arm.matrix_world@arm.data.bones["mixamorig:"+n].head_local for n in
    ["RightShoulder","RightArm","RightForeArm","RightHand","RightHandMiddle1","LeftShoulder","LeftArm","LeftForeArm","LeftHand","LeftHandMiddle1"]}
JW_NECK=arm.matrix_world@arm.data.bones["mixamorig:Neck"].head_local
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=ORIG)
new=[o for o in bpy.data.objects if o not in before]
def find(prefix): return [o for o in new if o.name.split(".")[0]==prefix][0]
oi=find("state_intact"); ob=[oi.matrix_world@v.co for v in oi.data.vertices]
origbb=[(min(v[i] for v in ob),max(v[i] for v in ob)) for i in range(3)]
OFF=Vector([(mixbb[i][0]+mixbb[i][1])/2-(origbb[i][0]+origbb[i][1])/2 for i in range(2)]+[mixbb[2][0]-origbb[2][0]])
R["offset"]=tuple(round(c,5) for c in OFF)
states={n:find(n) for n in ["state_damaged","state_underwear","state_nude"]}
bpy.data.objects.remove(oi,do_unlink=True)
for n,o in states.items():
    o.name=n; o.data.name=n+"_mesh"
    for c in o.users_collection: c.objects.unlink(o)
    sc.collection.objects.link(o)
    o.matrix_world=Matrix.Translation(OFF)@o.matrix_world
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)

# ---------- nude: re-pose fused arms into the skeleton's A-pose before weight transfer ----------
nude=states["state_nude"]
def ycenter(vs,x,z,r=0.04):
    s=[v.y for v in vs if abs(v.x-x)<r and abs(v.z-z)<r]; return (min(s)+max(s))/2 if s else 0.0
NUDE=dict(sh_in=(-0.08,0.55),sh=(-0.24,0.53),el=(-0.32,0.33),wr=(-0.36,0.08),tip=(-0.39,-0.01))
def build_tmp_rig(obj):
    vs=[v.co for v in obj.data.vertices]
    a=bpy.data.armatures.new("tmp"); rig=bpy.data.objects.new("tmp_rig",a); sc.collection.objects.link(rig)
    for x in bpy.context.selected_objects: x.select_set(False)
    rig.select_set(True); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
    eb=a.edit_bones
    def P(x,z): z=z+OFF.z; x=x+OFF.x; return Vector((x,ycenter(vs,x,z),z))
    def nb(n,h,t,par=None,conn=False):
        b=eb.new(n); b.head=h; b.tail=t
        if par: b.parent=eb[par]; b.use_connect=conn
    nb("Hips",P(0,0.05),P(0,0.25)); nb("Spine",P(0,0.25),P(0,0.45),"Hips",True); nb("Chest",P(0,0.45),P(0,0.60),"Spine",True)
    nb("Head",P(0,0.60),P(0,0.95),"Chest",True)
    for side,sx in (("Right",1),("Left",-1)):
        f=lambda k:(NUDE[k][0]*sx,NUDE[k][1])
        nb(side+"Shoulder",P(*f("sh_in")),P(*f("sh")),"Chest")
        nb(side+"UpperArm",P(*f("sh")),P(*f("el")),side+"Shoulder",True)
        nb(side+"LowerArm",P(*f("el")),P(*f("wr")),side+"UpperArm",True)
        nb(side+"Hand",P(*f("wr")),P(*f("tip")),side+"LowerArm",True)
    for side,sx in (("Right",-1),("Left",1)):
        nb(side+"UpLeg",P(sx*0.15,-0.02),P(sx*0.15,-0.45),"Hips"); nb(side+"Leg",P(sx*0.15,-0.45),P(sx*0.135,-0.88),side+"UpLeg",True)
    bpy.ops.object.mode_set(mode='OBJECT'); return rig
def heat_weight(obj,rig):
    proxy=obj.copy(); proxy.data=obj.data.copy(); sc.collection.objects.link(proxy)
    bm=bmesh.new(); bm.from_mesh(proxy.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4); bm.to_mesh(proxy.data); bm.free()
    for x in bpy.context.selected_objects: x.select_set(False)
    proxy.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    pv=proxy.data.vertices; R["nude_proxy_unweighted"]=sum(1 for v in pv if not v.groups)
    kd=KDTree(len(pv))
    for v in pv: kd.insert(v.co,v.index)
    kd.balance(); names={g.index:g.name for g in proxy.vertex_groups}
    groups={n:obj.vertex_groups.new(name=n) for n in names.values()}
    for v in obj.data.vertices:
        _,j,_=kd.find(v.co)
        for g in pv[j].groups: groups[names[g.group]].add([v.index],g.weight,'REPLACE')
    bpy.data.objects.remove(proxy,do_unlink=True)
    m=obj.modifiers.new("tmp_arm",'ARMATURE'); m.object=rig
REPOSE_NUDE=False
if REPOSE_NUDE:
  rig=build_tmp_rig(nude); heat_weight(nude,rig)
if REPOSE_NUDE:
  def aim_to(bname,target_tail):
      pb=rig.pose.bones[bname]; M=pb.matrix.copy(); head=M.translation
      q=M.col[1].xyz.normalized().rotation_difference((target_tail-head).normalized())
      N=(q.to_matrix()@M.to_3x3()).to_4x4(); N.translation=head; pb.matrix=N; bpy.context.view_layer.update()
  bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='POSE')
  for side in ("Right","Left"):
      aim_to(side+"Shoulder",JW[side+"Arm"])
      aim_to(side+"UpperArm",JW[side+"ForeArm"])
      aim_to(side+"LowerArm",JW[side+"Hand"])
      aim_to(side+"Hand",JW[side+"HandMiddle1"])
  bpy.ops.object.mode_set(mode='OBJECT')
  for x in bpy.context.selected_objects: x.select_set(False)
  nude.select_set(True); bpy.context.view_layer.objects.active=nude
  bpy.ops.object.modifier_apply(modifier="tmp_arm")
  for vg in list(nude.vertex_groups): nude.vertex_groups.remove(vg)
  bpy.data.objects.remove(rig,do_unlink=True)
  
# ---------- weight transfer from skinned intact (rest pose) ----------
def nude_heat(o):
    # heat-weight nude on a copy of the Mixamo skeleton WITHOUT arm/hand bones (arms are fused behind the back)
    tmp=arm.copy(); tmp.data=arm.data.copy(); tmp.animation_data_clear(); sc.collection.objects.link(tmp)
    for x in bpy.context.selected_objects: x.select_set(False)
    tmp.select_set(True); bpy.context.view_layer.objects.active=tmp; bpy.ops.object.mode_set(mode='EDIT')
    for b in list(tmp.data.edit_bones):
        if any(k in b.name for k in ("Shoulder","Arm","Hand","weapon","End","Toe")): tmp.data.edit_bones.remove(b)
    bpy.ops.object.mode_set(mode='OBJECT')
    R["nude_heat_bones"]=[b.name for b in tmp.data.bones]
    proxy=o.copy(); proxy.data=o.data.copy(); sc.collection.objects.link(proxy)
    bm=bmesh.new(); bm.from_mesh(proxy.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4); bm.to_mesh(proxy.data); bm.free()
    for x in bpy.context.selected_objects: x.select_set(False)
    proxy.select_set(True); tmp.select_set(True); bpy.context.view_layer.objects.active=tmp
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    pv=proxy.data.vertices; R["nude_proxy_unweighted"]=sum(1 for v in pv if not any(g.weight>1e-4 for g in v.groups))
    kd=KDTree(len(pv))
    for v in pv: kd.insert(proxy.matrix_world@v.co,v.index)
    kd.balance(); names={g.index:g.name for g in proxy.vertex_groups}
    groups={n:o.vertex_groups.new(name=n) for n in names.values()}
    for v in o.data.vertices:
        _,j,_=kd.find(o.matrix_world@v.co)
        for g in pv[j].groups: groups[names[g.group]].add([v.index],g.weight,'REPLACE')
    bpy.data.objects.remove(proxy,do_unlink=True); bpy.data.objects.remove(tmp,do_unlink=True)
    # loose bits (hand stubs etc.) that heat could not reach: copy weights of nearest weighted vertex
    wv=[v for v in o.data.vertices if any(g.weight>1e-4 for g in v.groups)]
    zv=[v for v in o.data.vertices if not any(g.weight>1e-4 for g in v.groups)]
    kd2=KDTree(len(wv))
    for i,v in enumerate(wv): kd2.insert(v.co,i)
    kd2.balance(); gn={g.index:g for g in o.vertex_groups}
    for v in zv:
        _,i,_=kd2.find(v.co)
        for g in wv[i].groups: gn[g.group].add([v.index],g.weight,'REPLACE')
    R["nude_filled_from_nearest"]=len(zv)
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
for n,o in states.items():
    if n=="state_nude":
        nude_heat(o)
        R[n+"_unweighted"]=sum(1 for v in o.data.vertices if not any(g.weight>1e-4 for g in v.groups))
        mw=o.matrix_world.copy(); o.parent=arm; o.matrix_world=mw
        am=o.modifiers.new("Armature",'ARMATURE'); am.object=arm
        continue
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    for g in intact.vertex_groups: o.vertex_groups.new(name=g.name)
    m=o.modifiers.new("dt",'DATA_TRANSFER'); m.object=intact; m.use_vert_data=True
    m.data_types_verts={'VGROUP_WEIGHTS'}; m.vert_mapping='POLYINTERP_NEAREST'
    m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'
    bpy.ops.object.modifier_apply(modifier="dt")
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
    if n=="state_nude":
        # nude arms are sculpted fused behind the back: keep them rigid with the torso (no arm bones)
        armg=[g for g in o.vertex_groups if any(k in g.name for k in ("Shoulder","Arm","Hand"))]
        tg=o.vertex_groups["mixamorig:Spine1"]; moved=0
        ai={g.index for g in armg}
        for v in o.data.vertices:
            w=sum(g.weight for g in v.groups if g.group in ai)
            if w>0:
                moved+=1; cur=next((g.weight for g in v.groups if g.group==tg.index),0)
                for g in armg: g.remove([v.index])
                tg.add([v.index],cur+w,'REPLACE')
        R["nude_arm_verts_rigid"]=moved
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
    if n=="state_damaged":
        from mathutils.bvhtree import BVHTree
        dg=bpy.context.evaluated_depsgraph_get(); ie=intact.evaluated_get(dg); im=ie.to_mesh()
        ico=[ie.matrix_world@v.co for v in im.vertices]; ib=BVHTree.FromPolygons(ico,[tuple(p.vertices) for p in im.polygons]); ie.to_mesh_clear()
        head=o.vertex_groups["mixamorig:Head"]; neckz=JW_NECK.z-0.06; hv=[]
        for v in o.data.vertices:
            p=o.matrix_world@v.co
            if p.z>neckz:
                loc,nrm,_,d=ib.find_nearest(p,0.5)
                if loc is not None and d>0.012: hv.append(v.index)
        for g in list(o.vertex_groups): g.remove(hv)
        head.add(hv,1.0,'REPLACE'); R["damaged_hair_head_only_verts"]=len(hv)
        # pull hanging strands up/in: anything below Zc is compressed toward the head
        hc=arm.matrix_world@arm.data.bones["mixamorig:Head"].head_local; Zc=JW_NECK.z+0.10; moved=0
        for i in hv:
            v=o.data.vertices[i]; p=o.matrix_world@v.co
            right=p.x<hc.x-0.05; zc=Zc+(0.10 if right else 0.0)
            if p.z<zc:
                t=min(1.0,(zc-p.z)/0.25); k=0.6 if right else 0.35
                q=p.copy(); q.z=zc-(zc-p.z)*0.35
                q.x=hc.x+(p.x-hc.x)*(1-k*t); q.y=hc.y+(p.y-hc.y)*(1-k*t)
                v.co=o.matrix_world.inverted()@q; moved+=1
        R["damaged_hair_pulled_verts"]=moved
        # trim the front strands on her right (rifle-stock side) that hang below the brow
        eyez=hc.z+0.10; trim=set()
        import numpy as _np
        _im=[nd.image for nd in o.data.materials[0].node_tree.nodes if nd.type=='TEX_IMAGE' and nd.image and any(l.to_socket.name=="Base Color" for l in nd.outputs[0].links)][0]
        _px=_np.empty(_im.size[0]*_im.size[1]*4,dtype=_np.float32); _im.pixels.foreach_get(_px); _px=_px.reshape(_im.size[1],_im.size[0],4)
        _uv=o.data.uv_layers.active.data; vlum={}
        for lp in o.data.loops:
            u,v_=_uv[lp.index].uv; c=_px[min(_im.size[1]-1,int(v_*_im.size[1])),min(_im.size[0]-1,int(u*_im.size[0]))]
            l=0.3*c[0]+0.59*c[1]+0.11*c[2]; vlum[lp.vertex_index]=max(vlum.get(lp.vertex_index,0),l)
        for i in hv:
            p=o.matrix_world@o.data.vertices[i].co
            if p.z<hc.z+0.03 and p.x<hc.x-0.04 and p.y<hc.y+0.03 and vlum.get(i,1)<0.2 and abs(_px[0,0,0]-_px[0,0,0])==0: trim.add(i)
        # strands falling over the eye/cheek: hair-only, off the skin surface, dark, in front of the face between cheek and brow
        hvs=set(hv); trim2=set()
        # whole strand islands (welded connectivity) that hang over the eye/cheek; never partial cuts, never bright parts (eyes)
        _co=_np.array([v.co[:] for v in o.data.vertices]); _key=_np.round(_co/2e-4).astype(_np.int64)
        _,_inv=_np.unique(_key,axis=0,return_inverse=True); _inv=_inv.ravel()
        _par=list(range(_inv.max()+1))
        def _f(x):
            while _par[x]!=x: _par[x]=_par[_par[x]]; x=_par[x]
            return x
        for e in o.data.edges:
            ra,rb=_f(_inv[e.vertices[0]]),_f(_inv[e.vertices[1]])
            if ra!=rb: _par[ra]=rb
        isl={}
        for i in range(len(o.data.vertices)): isl.setdefault(_f(_inv[i]),[]).append(i)
        big=set()
        for r_,vs in isl.items():
            if len(vs)>3000: big.update(vs)   # hair cap/strand mass; eyes and small parts are separate islands
        moved2=0
        for i in hvs:
            if i not in big or vlum.get(i,1)>=0.2: continue
            v=o.data.vertices[i]; p=o.matrix_world@v.co
            if 1.55<p.z<1.69 and p.y<hc.y-0.05 and 0.04<abs(p.x-hc.x)<0.15:
                t=min(1.0,(hc.y-0.05-p.y)/0.04)*min(1.0,(1.69-p.z)/0.03)
                sx=1 if p.x>=hc.x else -1
                q=p+Vector((sx*0.035*t,0.035*t,0.0)); v.co=o.matrix_world.inverted()@q; moved2+=1
        cand=[moved2]
        R["damaged_eye_strand_islands"]=cand
        R["damaged_eye_strand_verts_pulled"]=cand[0]
        bm_=bmesh.new(); bm_.from_mesh(o.data); bm_.verts.ensure_lookup_table()
        bmesh.ops.delete(bm_,geom=[bm_.verts[i] for i in (trim|trim2)],context='VERTS'); bm_.to_mesh(o.data); bm_.free(); o.data.update()
        fr=len(trim)
        R["damaged_front_strands_verts"]=fr
    R[n+"_unweighted"]=sum(1 for v in o.data.vertices if not any(g.weight>1e-4 for g in v.groups))
    mw=o.matrix_world.copy(); o.parent=arm; o.matrix_world=mw
    am=o.modifiers.new("Armature",'ARMATURE'); am.object=arm
for x in bpy.context.selected_objects: x.select_set(False)
intact.select_set(True); bpy.context.view_layer.objects.active=intact
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)

# ---------- nude rebuilt from the skinned underwear body ----------
import numpy as np
old=states["state_nude"]; old.name="state_nude_old"; old.hide_render=True; old.hide_set(True)
uw=states["state_underwear"]
nu=uw.copy(); nu.data=uw.data.copy(); nu.name="state_nude"; nu.data.name="state_nude_mesh"; sc.collection.objects.link(nu)
nu.data.materials[0]=uw.data.materials[0]   # (replaced by a copy "Nude_body" below) # identical texture set to underwear: cheek/hair/skin untouched
me=nu.data; uvl=me.uv_layers.active.data
def arr(im):
    a_=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32); im.pixels.foreach_get(a_); return a_.reshape(im.size[1],im.size[0],4)
bimg=[nd.image for nd in uw.data.materials[0].node_tree.nodes if nd.type=='TEX_IMAGE' and nd.image and any(l.to_socket.name=="Base Color" for l in nd.outputs[0].links)][0]
base=arr(bimg); Hh,Ww=base.shape[:2]
def face_stats(poly):
    # sample texels over the face (vertices + centroid + edge mids)
    uvs=[uvl[li].uv.copy() for li in poly.loop_indices]; c=sum(uvs,uvs[0]*0)/len(uvs)
    pts=uvs+[c]+[(u+c)/2 for u in uvs]+[(uvs[k]+uvs[(k+1)%len(uvs)])/2 for k in range(len(uvs))]+[uvs[k]*0.8+c*0.2 for k in range(len(uvs))]
    cols=np.array([base[min(Hh-1,int(v*Hh)),min(Ww-1,int(u*Ww)),:3] for u,v in pts])
    lum=cols@np.array([0.3,0.59,0.11]); return cols.mean(0),lum.min(),lum.std()
# ===== nude v8: same mesh/material set as underwear; garments repainted in TEXTURE space from neighbouring skin (3D-aware), anatomy painted per texel =====
import scipy.ndimage as ndi
from scipy.spatial import cKDTree
import bmesh as _bm
mw=nu.matrix_world; mwi=mw.inverted()
uvl=me.uv_layers.active.data
def _weld(me_):
    c_=np.array([v.co[:] for v in me_.vertices]); k_=np.round(c_/2e-4).astype(np.int64)
    _,iv=np.unique(k_,axis=0,return_inverse=True); return iv.ravel()
def _wpos(): return np.array([(mw@v.co)[:] for v in me.vertices])
lumf=lambda c:c[...,0]*0.3+c[...,1]*0.59+c[...,2]*0.11
# --- A. garment vertices (texture is dark at the vertex) inside the torso band; smooth only their interior ---
W=_wpos(); iv=_weld(me); U_=iv.max()+1
vl=np.ones(len(me.vertices))
for lp in me.loops:
    u,v=uvl[lp.index].uv; c=base[min(Hh-1,int(v*Hh)),min(Ww-1,int(u*Ww)),:3]; vl[lp.vertex_index]=min(vl[lp.vertex_index],lumf(c))
band=(W[:,2]>0.55)&(W[:,2]<1.45)
gU=np.zeros(U_,bool); np.logical_or.at(gU,iv,(vl<0.22)&band)
nbr=[set() for _ in range(U_)]
for e in me.edges:
    a_,b_=iv[e.vertices[0]],iv[e.vertices[1]]
    if a_!=b_: nbr[a_].add(b_); nbr[b_].add(a_)
ring1=np.zeros(U_,bool)
for u in np.where(gU)[0]:
    for w_ in nbr[u]: ring1[w_]=True
ring1&=~gU
inner=[u for u in range(U_) if (gU[u] or ring1[u]) and nbr[u]]   # garment verts incl. hem border + one skin ring (removes hem steps)
wgt=np.where(gU,0.5,0.25)
P=np.zeros((U_,3)); P[iv]=np.array([v.co[:] for v in me.vertices])
P0w=np.zeros(U_); P0w[iv]=W[:,2]
for _it in range(int(__import__('os').environ.get('NUDE_SMOOTH','16'))):
    Pn=P.copy()
    for u in inner:
        if _it>=8 and P0w[u]<1.05: continue      # panty region: 3 passes only (keeps buttock/crotch shape), bra: all passes
        lam=wgt[u]*(1.0 if _it%2==0 else -1.06)      # Taubin lambda/mu: removes the bra edges without shrinking the volume
        Pn[u]=P[u]+(P[list(nbr[u])].mean(0)-P[u])*lam
    P=Pn
P0=np.zeros((U_,3)); P0[iv]=np.array([v.co[:] for v in me.vertices])
# (3) panty hem band: extra volume-preserving relax along the old leg-opening edge (removes the residual crease)
hem=np.zeros(U_,bool)
for u in np.where(gU)[0]:
    if P0w[u]<1.05 and any(not gU[w_] for w_ in nbr[u]): hem[u]=True
for _ in range(3):
    h2=hem.copy()
    for u in np.where(hem)[0]:
        for w_ in nbr[u]: h2[w_]=True
    hem=h2
hem&=(P0w<1.05)&(P0w>0.6)
hU=np.where(hem)[0]
for _it in range(24):
    Pn=P.copy()
    for u in hU: Pn[u]=P[u]+(P[list(nbr[u])].mean(0)-P[u])*(0.5 if _it%2==0 else -0.53)
    P=Pn
R["nude_hem_relaxed_verts"]=int(len(hU))
# (4) chest: restore the underwear bust volume - outward-only displacement toward the original (bra) surface, smoothed so no bra edges come back
ch=np.where((gU|ring1)&(P0w>1.05))[0]
D=np.zeros((U_,3)); cen=np.zeros(3)
for u in ch:
    d=P0[u]-P[u]; nrm=P[u]-P[list(nbr[u])].mean(0); ln=np.linalg.norm(nrm)
    if ln>1e-9 and d@nrm>0: D[u]=d
chs=set(ch.tolist())
for _ in range(12):
    Dn=D.copy()
    for u in ch: Dn[u]=0.5*D[u]+0.5*D[[w_ for w_ in nbr[u]]].mean(0)
    D=Dn
P[ch]+=D[ch]*1.15
for _it in range(4):
    Pn=P.copy()
    for u in ch: Pn[u]=P[u]+(P[list(nbr[u])].mean(0)-P[u])*(0.3 if _it%2==0 else -0.32)
    P=Pn
R["nude_chest_restored_verts"]=int(len(ch)); R["nude_chest_mean_push_mm"]=round(float(np.linalg.norm(D[ch],axis=1).mean()*1000*mw.to_scale()[0]),2)
for vi in range(len(me.vertices)): me.vertices[vi].co=P[iv[vi]]
me.update(); R["nude_garment_verts"]=int(gU.sum()); R["nude_smoothed_verts"]=len(inner)
bm=_bm.new(); bm.from_mesh(me); _bm.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4)
bnd=[e for e in bm.edges if e.is_boundary and 1.0<(mw@((e.verts[0].co+e.verts[1].co)/2)).z<1.42 and (mw@e.verts[0].co).y<-0.03]
_sv=list({v for e in bnd for v in e.verts})
_near=[v for v in bm.verts if any((v.co-w.co).length<0.006/mw.to_scale()[0] for w in _sv)]
_bm.ops.remove_doubles(bm,verts=_near,dist=0.0045/mw.to_scale()[0])     # close the pre-existing slit under the bra strap
bnd=[e for e in bm.edges if e.is_boundary and 1.0<(mw@((e.verts[0].co+e.verts[1].co)/2)).z<1.42 and (mw@e.verts[0].co).y<-0.03]
nf=_bm.ops.holes_fill(bm,edges=bnd,sides=12)["faces"] if bnd else []
uvL=bm.loops.layers.uv.active
for f in nf:
    for lp in f.loops:
        src=[l for l in lp.vert.link_loops if l.face not in nf]
        if src: lp[uvL].uv=src[0][uvL].uv.copy()
R["nude_holes_filled"]=len(nf); R["nude_hole_edges_after_weld"]=len(bnd)
bm.to_mesh(me); bm.free(); me.update()
# --- B. landmarks (rest, world) ---
W=_wpos()
bh=lambda n:(arm.matrix_world@arm.data.bones[n].head_local)
HIP=bh("mixamorig:Hips"); SP2=bh("mixamorig:Spine2"); SP1=bh("mixamorig:Spine1")
NIP=[]
for sx in (1,-1):
    m_=(W[:,2]>SP1.z)&(W[:,2]<SP2.z+0.15)&(sx*(W[:,0]-HIP.x)>0.04)&(sx*(W[:,0]-HIP.x)<0.2)
    i=np.where(m_)[0][np.argmin(W[m_,1])]; NIP.append(Vector(W[i]))
mid=(np.abs(W[:,0]-HIP.x)<0.007)&(W[:,2]>HIP.z-0.30)&(W[:,2]<HIP.z+0.05)
ic=np.where(mid)[0][np.argmin(W[mid,2])]; CR=Vector(W[ic])
_sl=(np.abs(W[:,2]-(CR.z-0.03))<0.008)&(np.abs(W[:,1]-CR.y)<0.04)&(np.abs(W[:,0]-HIP.x)<0.09)
_xl=W[_sl,0]; _inL=_xl[_xl>CR.x].min() if (_xl>CR.x).any() else CR.x; _inR=_xl[_xl<CR.x].max() if (_xl<CR.x).any() else CR.x
MIDX=float((_inL+_inR)/2)
_bm_=(np.abs(W[:,0]-MIDX)<0.008)&(W[:,1]>CR.y+0.01)&(W[:,2]>CR.z)&(W[:,2]<CR.z+0.10)
_ia=np.where(_bm_)[0]; _ia=_ia[np.argmin(np.abs(np.linalg.norm(W[_ia]-np.array(CR[:]),axis=1)-0.035))]; AN=Vector(W[_ia])
R["anat_landmarks"]=dict(nipL=[round(x,3) for x in NIP[0]],nipR=[round(x,3) for x in NIP[1]],crotch=[round(x,3) for x in CR],anus=[round(x,3) for x in AN],midx=round(MIDX,4))
# --- C. local subdivision + soft shaping (geometry) ---
def _region(p): return min((p-NIP[0]).length,(p-NIP[1]).length)<0.05 or ((p-CR).length<0.11 and abs(p.x-MIDX)<0.06) or (p.y>CR.y and CR.z<p.z<CR.z+0.19 and abs(p.x-MIDX)<0.05)
for it in range(2):
    bm=_bm.new(); bm.from_mesh(me)
    es=[e for e in bm.edges if _region(mw@((e.verts[0].co+e.verts[1].co)/2)) and (mw@e.verts[0].co-mw@e.verts[1].co).length>0.004]
    _bm.ops.subdivide_edges(bm,edges=es,cuts=1,use_grid_fill=True)
    _bm.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    bm.to_mesh(me); bm.free(); me.update()
W=_wpos(); iv=_weld(me); U_=iv.max()+1
vn=np.array([v.normal[:] for v in me.vertices]); acc=np.zeros((U_,3)); np.add.at(acc,iv,vn); acc/=np.linalg.norm(acc,axis=1,keepdims=True)+1e-9
WP=np.zeros((U_,3)); WP[iv]=W; disp=np.zeros(U_)
sm=lambda e0,e1,x: np.clip((x-e0)/(e1-e0),0,1)**2*(3-2*np.clip((x-e0)/(e1-e0),0,1))
for u in range(U_):
    p=Vector(WP[u])
    for N_ in NIP:
        r=(p-N_).length
        if r<0.035: disp[u]+=0.006*np.exp(-(r/0.005)**2)+0.0012*(1-sm(0.02,0.027,r))
    if (p-CR).length<0.11 and abs(p.x-MIDX)<0.05:
        x=p.x-MIDX
        if p.y<=CR.y+0.004:
            s=(p-CR).length; along=sm(-0.005,0.008,s)*(1-sm(0.075,0.09,s))
            disp[u]+=(0.0045*np.exp(-((abs(x)-0.011)/0.007)**2)-0.0065*np.exp(-(x/0.0035)**2))*along
        else:
            r=(p-AN).length; disp[u]+=-0.0070*np.exp(-(r/0.0055)**2)
    if p.y>CR.y and CR.z<p.z<CR.z+0.17 and abs(p.x-MIDX)<0.03:   # gluteal cleft (the panty shell had none)
        fz=sm(CR.z+0.005,CR.z+0.03,p.z)*(1-sm(CR.z+0.12,CR.z+0.17,p.z))
        disp[u]+=-0.010*np.exp(-((p.x-MIDX)/0.008)**2)*fz
for vi in range(len(me.vertices)):
    u=iv[vi]
    if disp[u]!=0: me.vertices[vi].co=mwi@(Vector(W[vi])+Vector(acc[u])*float(disp[u]))
me.update(); R["anat_displaced_verts"]=int((disp!=0).sum())
inv_=iv
# --- D. texture-space repaint at TEX px ---
TEX=int(__import__('os').environ.get('NUDE_TEX','1024'))
mat0=uw.data.materials[0]; mat=mat0.copy(); mat.name="Nude_body"; me.materials[0]=mat
imgs={}
for nd in mat.node_tree.nodes:
    if nd.type=='TEX_IMAGE' and nd.image: imgs[nd.name]=nd
def up(im):
    a_=arr(im); f=TEX/a_.shape[0]
    return np.clip(np.stack([ndi.zoom(a_[...,k],f,order=1) for k in range(4)],-1),0,1)
T={k:up(nd.image) for k,nd in imgs.items()}
bkey=[k for k,nd in imgs.items() if any(l.to_socket.name=="Base Color" for l in nd.outputs[0].links)][0]
nkey=[k for k,nd in imgs.items() if any(l.to_node.type=='NORMAL_MAP' for l in nd.outputs[0].links)]
# rasterise triangles in the torso band: per texel 3D rest position
W=_wpos(); me.calc_loop_triangles()
Pm=np.full((TEX,TEX,3),np.nan,np.float32)
for lt in me.loop_triangles:
    vs=lt.vertices; pz=W[list(vs),2]
    if pz.max()<0.5 or pz.min()>1.5: continue
    uv=np.array([uvl[l].uv[:] for l in lt.loops])*TEX-0.5; p3=W[list(vs)]
    x0,y0=np.floor(uv.min(0)).astype(int); x1,y1=np.ceil(uv.max(0)).astype(int)
    x0=max(x0,0); y0=max(y0,0); x1=min(x1,TEX-1); y1=min(y1,TEX-1)
    if x1<x0 or y1<y0: continue
    gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); q=np.stack([gx.ravel(),gy.ravel()],1).astype(float)
    a,b,c=uv; v0=b-a; v1=c-a; den=v0[0]*v1[1]-v1[0]*v0[1]
    if abs(den)<1e-12: continue
    w1=((q[:,0]-a[0])*v1[1]-v1[0]*(q[:,1]-a[1]))/den; w2=(v0[0]*(q[:,1]-a[1])-(q[:,0]-a[0])*v0[1])/den; w0=1-w1-w2
    ins=(w0>=-0.02)&(w1>=-0.02)&(w2>=-0.02)
    if ins.any():
        pp=w0[ins,None]*p3[0]+w1[ins,None]*p3[1]+w2[ins,None]*p3[2]
        Pm[gy.ravel()[ins],gx.ravel()[ins]]=pp
    # conservative coverage: texels touched by thin triangles / edges (sliver hems would otherwise keep garment texels)
    n=int(max(np.abs(b-a).max(),np.abs(c-a).max(),np.abs(c-b).max())*3)+2
    t=np.linspace(0,1,n)
    for (A,PA),(Bv,PB) in (((a,p3[0]),(b,p3[1])),((b,p3[1]),(c,p3[2])),((c,p3[2]),(a,p3[0]))):
        e2=A[None]+(Bv-A)[None]*t[:,None]; e3=PA[None]+(PB-PA)[None]*t[:,None]
        xi=np.clip(np.round(e2[:,0]).astype(int),0,TEX-1); yi=np.clip(np.round(e2[:,1]).astype(int),0,TEX-1)
        nn=np.isnan(Pm[yi,xi,0]); Pm[yi[nn],xi[nn]]=e3[nn]
has=~np.isnan(Pm[...,0])
B0=T[bkey]; L=lumf(B0)
mx3=B0[...,:3].max(-1); sat=(mx3-B0[...,:3].min(-1))/(mx3+1e-6)
bandm=has&(Pm[...,2]>0.55)&(Pm[...,2]<1.45)
core=bandm&((L<0.24)|((sat<0.30)&(L<0.6)))
core=ndi.binary_opening(core,iterations=1)|(bandm&(L<0.18))
mask=core.copy()
for _ in range(6): mask=mask|(ndi.binary_dilation(mask)&bandm&((sat<0.45)|(L<0.35)))
mask=ndi.binary_dilation(mask,iterations=2)&has
clean=has&~ndi.binary_dilation(mask,iterations=2)&(L>0.40)&(sat>0.45)
np.save("/tmp/nude_mask.npy",np.stack([mask,clean,has],0)); np.save("/tmp/nude_base.npy",B0[...,:3])
R["nude_tex_mask_px"]=int(mask.sum()); R["nude_tex_clean_px"]=int(clean.sum())
cy,cx=np.where(clean)
tree=cKDTree(Pm[cy,cx])
# hem/seam lines: texels near the garment that are darker or greyer than the local skin field join the mask
_mt=cKDTree(Pm[mask][::3]); _cand=bandm&~mask; _cy,_cx=np.where(_cand)
_dd,_=_mt.query(Pm[_cy,_cx],k=1,distance_upper_bound=0.07)
near=np.zeros_like(mask); near[_cy[np.isfinite(_dd)],_cx[np.isfinite(_dd)]]=True     # 3D proximity (adjacent UV islands are far apart in the atlas)
ny,nx_=np.where(near); d0,k0=tree.query(Pm[ny,nx_],k=32); w0_=np.exp(-(d0/0.03)**2)+1e-6; w0_/=w0_.sum(1,keepdims=True)
fc=(B0[cy,cx,:3][k0]*w0_[...,None]).sum(1); fL=lumf(fc); fS=(fc.max(1)-fc.min(1))/(fc.max(1)+1e-6)
_d2,_=cKDTree(Pm[mask&(Pm[...,2]<1.05)][::2]).query(Pm[ny,nx_],k=1,distance_upper_bound=0.025)
bad=(L[ny,nx_]<fL-0.02)|(sat[ny,nx_]<fS-0.06)|(L[ny,nx_]<0.30)|np.isfinite(_d2)
pz=np.zeros_like(mask); pz[ny[np.isfinite(_d2)],nx_[np.isfinite(_d2)]]=True
mask[ny[bad],nx_[bad]]=True; mask=ndi.binary_closing(mask,iterations=1)&has
R["nude_tex_hem_px"]=int(bad.sum())
my,mx_=np.where(mask); d,k=tree.query(Pm[my,mx_],k=48)
w=np.exp(-(d/0.035)**2)+1e-6; w/=w.sum(1,keepdims=True)
# soft blend at the mask border (distance in px inside the mask)
dist=ndi.distance_transform_edt(~(clean|(has&~mask&(sat>0.40)&(L>0.30)))); alpha=np.maximum(np.clip((dist[my,mx_]-0.5)/2.5,0,1),pz[my,mx_].astype(float))[:,None]   # feather only towards real skin, never towards the atlas background
for key,img in T.items():
    if key in nkey:
        fl=(ndi.binary_dilation(mask,iterations=10)&has)|near|mask      # garment-hem normal detail (also on adjacent islands, 3D proximity) goes flat
        img[fl]=img[fl]*0.0+np.array([0.5,0.5,1.0,1.0]); continue
    else: fill=(img[cy,cx][k]*w[...,None]).sum(1)
    img[my,mx_]=img[my,mx_]*(1-alpha)+fill*alpha
# gutter padding: texels just outside the filled islands (sampled by bilinear/mip filtering) take the nearest filled colour
# island borders: texels within 2 px of the atlas background are antialiased with black in the source; re-pad them (and the gutter) from interior texels
interior=ndi.binary_erosion(has,iterations=2)
zone=ndi.binary_dilation(bandm|mask,iterations=5)
Lb=lumf(T[bkey]); src_=zone&(interior|(has&(Lb>=0.40)))     # thin islands keep their own good texels
gut=zone&~src_
_,(iy,ix)=ndi.distance_transform_edt(~src_,return_indices=True)
gy_,gx_=np.where(gut)
for key,img in T.items(): img[gy_,gx_]=img[iy[gy_,gx_],ix[gy_,gx_]]
R["nude_tex_gutter_px"]=int(gut.sum())
# --- E. anatomy colour per texel (3D functions; stylized, readable at camp distance) ---
Bc=T[bkey]; Pt=Pm[has]; idx=np.where(has)
def _paint(sel,mul,a):
    if not sel.any(): return
    yy,xx=idx[0][sel],idx[1][sel]; c=Bc[yy,xx,:3]; Bc[yy,xx,:3]=c*(1-a[sel,None])+c*np.array(mul)*a[sel,None]
for N_ in NIP:
    r=np.linalg.norm(Pt-np.array(N_[:]),axis=1)
    _paint(r<0.03,[0.60,0.42,0.40],(1-sm(0.019,0.025,r))*0.95)
    _paint(r<0.012,[0.62,0.50,0.50],(1-sm(0.006,0.009,r)))
xr=Pt[:,0]-MIDX; s=np.linalg.norm(Pt-np.array(CR[:]),axis=1); front=Pt[:,1]<=CR.y+0.004
along=sm(-0.006,0.008,s)*(1-sm(0.075,0.09,s))*front*(np.abs(xr)<0.04)
_paint(along>0,[0.60,0.38,0.40],along*np.exp(-(xr/0.016)**2)*0.95)          # labia/inner tone
_paint(along>0,[0.26,0.12,0.15],along*np.exp(-(xr/0.0050)**2))              # cleft line
ra=np.linalg.norm(Pt-np.array(AN[:]),axis=1)*(~front)+front*9
_paint(ra<0.028,[0.48,0.30,0.31],(1-sm(0.011,0.018,ra)))
_paint(ra<0.012,[0.40,0.24,0.26],(1-sm(0.004,0.008,ra)))
# --- E2. look bible: "small shrapnel scar on left hip" (character's left = +X); stylized, lighter pink, slightly raised ---
_LUL=arm.matrix_world@arm.data.bones["mixamorig:LeftUpLeg"].head_local
_hs=(Pt[:,0]>HIP.x+0.06)&(Pt[:,0]<_LUL.x+0.12)&(np.abs(Pt[:,2]-(_LUL.z+0.07))<0.012)&(Pt[:,1]<_LUL.y-0.0)
_ci=np.where(_hs)[0][np.argmax(Pt[_hs,0]-0.6*np.abs(Pt[_hs,1]-(_LUL.y-0.05)))]
SC=Pt[_ci].copy()
_nb=Pt[np.linalg.norm(Pt-SC,axis=1)<0.02]; _c=_nb-_nb.mean(0); _n=np.linalg.svd(_c,full_matrices=False)[2][2]
if _n@(SC-np.array([HIP.x,HIP.y,SC[2]]))<0: _n=-_n
_a1=np.cross(_n,[0,0,1.0]); _a1/=np.linalg.norm(_a1); _a1=_a1*np.cos(0.6)+np.array([0,0,1.0])*np.sin(0.6); _a1-=_n*(_a1@_n); _a1/=np.linalg.norm(_a1); _a2=np.cross(_n,_a1)
_d=Pt-SC; _s=_d@_a1; _t=_d@_a2; _h=np.abs(_d@_n)
_off=0.0030*np.sin(_s*220)+0.0015*np.sin(_s*560+1.3)                # jagged centre line
_wd=0.0048+0.0016*np.sin(_s*380+0.7)+0.0010*np.cos(_s*900)          # irregular width
_main=(1-sm(0.020,0.027,np.abs(_s)))*(1-sm(_wd*0.6,_wd,np.abs(_t-_off)))
_nick=(1-sm(0.0025,0.0045,np.hypot(_s-0.009,_t+0.010)))*0.9          # small secondary fragment nick
_hb=(1-sm(0.0035,0.006,np.hypot(_s+0.016,_t-0.008)))*0.8
SCAR=np.maximum(_main,np.maximum(_nick,_hb))*(_h<0.02)
_sel=SCAR>0.01
if _sel.any():
    yy,xx=idx[0][_sel],idx[1][_sel]; a_=SCAR[_sel,None]
    for key in [bkey]+[k for k in T if 'emit' in imgs[k].image.name]:
        c=T[key][yy,xx,:3]; T[key][yy,xx,:3]=c*(1-a_*0.9)+np.clip(c*np.array([1.30,1.08,1.10])+np.array([0.16,0.06,0.08]),0,1)*a_*0.9
    _rim=(SCAR>0.01)&(SCAR<0.5); yy2,xx2=idx[0][_rim],idx[1][_rim]
    Bc[yy2,xx2,:3]*=np.array([0.97,0.95,0.95])          # very faint rim
    Hm=np.zeros((TEX,TEX),np.float32); Hm[idx]=SCAR
    Hm=ndi.gaussian_filter(Hm,0.7); gy,gx=np.gradient(Hm)
    for key in nkey:
        nm_=T[key]; m_=Hm>0.005
        nv=np.stack([-gx*1.5,-gy*1.5,np.ones_like(gx)],-1); nv/=np.linalg.norm(nv,axis=-1,keepdims=True)
        base_n=nm_[...,:3]*2-1; out=base_n+nv-np.array([0,0,1.0]); out/=np.linalg.norm(out,axis=-1,keepdims=True)
        nm_[m_,:3]=out[m_]*0.5+0.5
R["nude_scar"]=dict(center=[round(float(x),3) for x in SC],texels=int(_sel.sum()))
anat=np.zeros((TEX,TEX),bool); anat[idx]=(np.minimum(np.linalg.norm(Pt-np.array(NIP[0][:]),axis=1),np.linalg.norm(Pt-np.array(NIP[1][:]),axis=1))<0.035)|(np.linalg.norm(Pt-np.array(CR[:]),axis=1)<0.12)
g2=ndi.binary_dilation(anat,iterations=5)&~has
_,(iy,ix)=ndi.distance_transform_edt(~anat,return_indices=True); gy_,gx_=np.where(g2); Bc[gy_,gx_]=Bc[iy[gy_,gx_],ix[gy_,gx_]]
# --- E3. look bible (nude): "neat black landing strip" + "the beginning of an arousal flush across collarbones and breast tops" ---
_fr=Pt[:,1]<CR.y+0.012
_xs=Pt[:,0]-MIDX; _zs=Pt[:,2]-CR.z
_hw=0.010*(0.75+0.25*sm(0.04,0.08,_zs))                  # slightly tapered towards the top
_strip=_fr*(1-sm(_hw*0.5,_hw*1.1,np.abs(_xs)))*sm(0.035,0.055,_zs)*(1-sm(0.095,0.12,_zs))
_tex=0.80+0.20*np.sin(_xs*1900+np.sin(_zs*300)*2.0)   # fine vertical hair-strand texture
_paint(_strip>0.01,[0.10,0.08,0.08],_strip*_tex*0.92)
_nc=(NIP[0]+NIP[1])/2
_fz=Pt[:,2]-_nc.z
_fl=sm(-0.01,0.04,_fz)*(1-sm(0.13,0.19,_fz))*(1-sm(0.11,0.17,np.abs(Pt[:,0]-_nc.x)))*(Pt[:,1]<_nc.y+0.05)
_blot=0.75+0.25*np.sin(Pt[:,0]*95+1.1)*np.sin(_fz*80+0.4)            # soft, slightly patchy
_paint(_fl>0.01,[1.12,0.78,0.76],_fl*_blot*0.6)
for _ek in [k for k in T if 'emit' in imgs[k].image.name]:
    pass   # emission maps are near-black on skin; flush/strip live in base colour only
R["nude_bible"]=dict(strip_texels=int((_strip>0.01).sum()),flush_texels=int((_fl>0.01).sum()))
# --- E4. head/hair: exact underwear texels (no upscale blending, no gutter fill) -> removes nude-only forehead cracks / orange hair specks ---
_hm=np.zeros((TEX,TEX),bool)
for lt in me.loop_triangles:
    vs=list(lt.vertices)
    if W[vs,2].min()<1.42: continue
    uv=np.array([uvl[l].uv[:] for l in lt.loops])*TEX-0.5
    x0,y0=np.maximum(np.floor(uv.min(0)).astype(int)-1,0); x1,y1=np.minimum(np.ceil(uv.max(0)).astype(int)+1,TEX-1)
    gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); q=np.stack([gx.ravel(),gy.ravel()],1).astype(float)
    a,b,c=uv; v0=b-a; v1=c-a; den=v0[0]*v1[1]-v1[0]*v0[1]
    if abs(den)<1e-12: continue
    w1=((q[:,0]-a[0])*v1[1]-v1[0]*(q[:,1]-a[1]))/den; w2=(v0[0]*(q[:,1]-a[1])-(q[:,0]-a[0])*v0[1])/den; w0=1-w1-w2
    ins=(w0>=-0.15)&(w1>=-0.15)&(w2>=-0.15); _hm[gy.ravel()[ins],gx.ravel()[ins]]=True
_hm=ndi.binary_dilation(_hm,iterations=2)&~has     # head islands + their gutters, never the torso texels we painted
for key,nd in imgs.items():
    a_=arr(nd.image); f=TEX//a_.shape[0]; T[key][_hm]=np.repeat(np.repeat(a_,f,0),f,1)[_hm]
R["nude_head_texels_from_underwear"]=int(_hm.sum())
# --- F. write images ---
for key,nd in imgs.items():
    im=bpy.data.images.new("nude_"+nd.image.name.split(".")[0],TEX,TEX,alpha=True)
    im.colorspace_settings.name=nd.image.colorspace_settings.name
    im.pixels.foreach_set(T[key].astype(np.float32).ravel()); im.pack(); nd.image=im
me.update()

# weld normals across UV seams so split islands shade continuously
me.update()
vn=np.array([v.normal[:] for v in me.vertices]); acc=np.zeros((inv_.max()+1,3))
np.add.at(acc,inv_,vn); acc/=np.linalg.norm(acc,axis=1,keepdims=True)+1e-9
me.normals_split_custom_set_from_vertices([tuple(acc[inv_[i]]) for i in range(len(me.vertices))])
states["state_nude"]=nu

# ---------- damaged: collision-driven cleanup (hair strands outside the rifle, jacket under the rifle) ----------
def _damaged_fix():
    from mathutils.bvhtree import BVHTree
    o=states["state_damaged"]; rifle=bpy.data.objects["prop_story_rifle"]; me=o.data
    _pp=arm.data.pose_position; arm.data.pose_position='POSE'
    _mute=[(t,t.mute) for t in arm.animation_data.nla_tracks]
    for t,_ in _mute: t.mute=True
    rm=rifle.data; RP=[]
    for e in rm.edges:
        a,b=rm.vertices[e.vertices[0]].co,rm.vertices[e.vertices[1]].co; n=max(1,int((a-b).length/0.015))
        RP+=[a.lerp(b,i/n) for i in range(n+1)]
    gname={g.index:g.name for g in o.vertex_groups}
    D=[max([(g.weight,gname[g.group]) for g in v.groups] or [(0,"")])[1] for v in me.vertices]
    isHead=[("Head" in d) for d in D]; isArm=[any(k in d for k in ("ForeArm","Hand")) for d in D]
    hair=set(i for i,v in enumerate(me.vertices) if isHead[i] and len(v.groups)==1)
    headP=[tuple(p.vertices) for p in me.polygons if all(isHead[i] for i in p.vertices)]
    bodyP=[tuple(p.vertices) for p in me.polygons if not any(isArm[i] for i in p.vertices)]
    co=np.array([v.co[:] for v in me.vertices]); key=np.round(co/2e-4).astype(np.int64)
    _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); groups={}
    for i in range(len(inv)): groups.setdefault(inv[i],[]).append(i)
    nb={}
    for e in me.edges:
        a,b=inv[e.vertices[0]],inv[e.vertices[1]]
        if a!=b: nb.setdefault(a,set()).add(b); nb.setdefault(b,set()).add(a)
    BN=("Hips","Spine","Spine1","Spine2","Neck","Head","LeftShoulder","RightShoulder","LeftUpLeg","RightUpLeg")
    rep={}
    for it in range(10):
        pullH={}; pushB={}; nh=0; nb_=0
        for clip in ["idle","walk","run","aim","fire"]:
            a=bpy.data.actions[clip]; arm.animation_data.action=a
            f0,f1=int(a.frame_range[0]),int(math.ceil(a.frame_range[1]))
            for f in range(f0,f1+1):
                sc.frame_set(f); bpy.context.view_layer.update()
                dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
                pc=[oe.matrix_world@v.co for v in m.vertices]; oe.to_mesh_clear()
                HT=BVHTree.FromPolygons(pc,headP); BT=BVHTree.FromPolygons(pc,bodyP)
                hb=arm.pose.bones["mixamorig:Head"]; HC=arm.matrix_world@((hb.head+hb.tail)/2)
                C=[arm.matrix_world@arm.pose.bones["mixamorig:"+b].head for b in BN]
                Hp=arm.matrix_world@hb.matrix; Hr=arm.matrix_world@arm.data.bones["mixamorig:Head"].matrix_local; Mi=(Hr@Hp.inverted()).to_3x3()
                for p0 in RP:
                    p=rifle.matrix_world@p0
                    loc,n,fi,d=BT.find_nearest(p,0.08)
                    if loc is not None and (p-loc).dot(n)<-0.003:
                        c=min(C,key=lambda c:(c-loc).length); no=n if n.dot(loc-c)>=0 else -n
                        if (p-loc).dot(no)<-0.003 and (p-c).length<(loc-c).length:
                            nb_+=1; depth=-(p-loc).dot(no)+0.006
                            for j in bodyP[fi]:
                                if j in hair:
                                    w=pc[j]-HC; dv=Mi@(-w*0.25)
                                    if j not in pullH or dv.length>pullH[j].length: pullH[j]=dv
                                else:
                                    pushB[j]=max(pushB.get(j,0),depth)
        rep[f"iter{it}"]=dict(head_hits=nh,body_hits=nb_,hair_verts=len(pullH),body_verts=len(pushB))
        if not pullH and not pushB: break
        mwi=o.matrix_world.inverted().to_3x3()
        U={}
        for j,dv in pullH.items():
            u=inv[j]
            if u not in U or dv.length>U[u].length: U[u]=dv
        for fac in (0.7,0.45,0.25):
            add={}
            for u,dv in list(U.items()):
                for w_ in nb.get(u,()):
                    if w_ not in U and any(k in hair for k in groups[w_]): add[w_]=dv*fac
            for w_,dv in add.items(): U.setdefault(w_,dv)
        for u,dv in U.items():
            for k in groups[u]:
                if k in hair: me.vertices[k].co+=mwi@dv
        if pushB:
            Ub={}
            for j,dd in pushB.items(): Ub[inv[j]]=max(Ub.get(inv[j],0),dd)
            for fac in (0.6,0.3):
                add={}
                for u,dd in list(Ub.items()):
                    for w_ in nb.get(u,()):
                        if w_ not in Ub and not any(k in hair for k in groups[w_]): add[w_]=max(add.get(w_,0),dd*fac)
                for w_,dd in add.items(): Ub.setdefault(w_,dd)
            # inward = toward the nearest trunk bone in REST space
            Cr=[arm.matrix_world@arm.data.bones["mixamorig:"+b].head_local for b in BN]
            for u,dd in Ub.items():
                k0=groups[u][0]; pw=o.matrix_world@me.vertices[k0].co
                c=min(Cr,key=lambda c:(c-pw).length); dirw=(c-pw); dirw.z=0 if abs(dirw.z)<abs(dirw.x)+abs(dirw.y) else dirw.z
                dv=mwi@(dirw.normalized()*dd)
                for k in groups[u]: me.vertices[k].co+=dv
        me.update()
    R["damaged_fix"]=rep
    arm.animation_data.action=None; arm.data.pose_position=_pp
    for t,m_ in _mute: t.mute=m_
_damaged_fix()

# ---------- all states: remove true rifle/body triangle intersections (mesh-vs-mesh) by local inward dents ----------
def _overlap_fix(name):
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import intersect_point_line
    o=bpy.data.objects[name]; me=o.data; rifle=bpy.data.objects["prop_story_rifle"]
    _pp=arm.data.pose_position; arm.data.pose_position='POSE'
    _mute=[(t,t.mute) for t in arm.animation_data.nla_tracks]
    for t,_ in _mute: t.mute=True
    gname={g.index:g.name for g in o.vertex_groups}
    D=[max([(g.weight,gname[g.group]) for g in v.groups] or [(0,"")])[1] for v in me.vertices]
    isHead=[("Head" in d) for d in D]; isArm=[any(k in d for k in ("ForeArm","Hand")) for d in D]
    bodyP=[tuple(p.vertices) for p in me.polygons if not any(isArm[i] for i in p.vertices) and not all(isHead[i] for i in p.vertices)]
    rm=rifle.data; rpolys=[tuple(p.vertices) for p in rm.polygons]
    co=np.array([v.co[:] for v in me.vertices]); key=np.round(co/2e-4).astype(np.int64)
    _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); groups={}
    for i in range(len(inv)): groups.setdefault(inv[i],[]).append(i)
    nb={}
    for e in me.edges:
        a,b=inv[e.vertices[0]],inv[e.vertices[1]]
        if a!=b: nb.setdefault(a,set()).add(b); nb.setdefault(b,set()).add(a)
    mwi=o.matrix_world.inverted()
    rep={}
    for it in range(8):
        hitv=set(); n_ov=0
        for clip in ["idle","walk","run","aim","fire"]:
            a=bpy.data.actions[clip]; arm.animation_data.action=a
            for f in range(int(a.frame_range[0]),int(math.ceil(a.frame_range[1]))+1):
                sc.frame_set(f); bpy.context.view_layer.update()
                dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
                pc=[oe.matrix_world@v.co for v in m.vertices]; oe.to_mesh_clear()
                BT=BVHTree.FromPolygons(pc,bodyP); RT=BVHTree.FromPolygons([rifle.matrix_world@v.co for v in rm.vertices],rpolys)
                for ri,bi in RT.overlap(BT):
                    n_ov+=1; hitv.update(bodyP[bi])
        rep[f"iter{it}"]=dict(tri_overlaps=n_ov,verts=len(hitv))
        if not hitv: break
        U={inv[j]:1.0 for j in hitv}
        for fac in (0.6,0.3):
            add={}
            for u,w0 in list(U.items()):
                for w_ in nb.get(u,()):
                    if w_ not in U: add[w_]=max(add.get(w_,0),w0*fac)
            for w_,w0 in add.items(): U.setdefault(w_,w0)
        for u,w0 in U.items():
            k0=groups[u][0]; bn=D[k0]
            if not bn: continue
            b=arm.data.bones[bn]; h=arm.matrix_world@b.head_local; t=arm.matrix_world@b.tail_local
            pw=o.matrix_world@me.vertices[k0].co
            q,_=intersect_point_line(pw,h,t); d=(q-pw)
            if d.length<1e-5: continue
            dv=mwi.to_3x3()@(d.normalized()*0.006*w0)
            for k in groups[u]: me.vertices[k].co+=dv
        me.update()
    R[name+"_overlap_fix"]=rep
    arm.animation_data.action=None; arm.data.pose_position=_pp
    for t,m_ in _mute: t.mute=m_
for _n in ["state_intact","state_damaged","state_underwear","state_nude"]: _overlap_fix(_n)

# ---------- run clip (walk retimed x1.6) ----------
walk=bpy.data.actions["walk"]
if bpy.data.actions.get("run"):
    R["run_source"]="mixamo rifle_run.fbx"; _fcs=[]
else:
    R["run_source"]="walk retimed x1.6"; run=walk.copy(); run.name="run"; run.use_fake_user=True; _fcs=run.fcurves
k=1/1.6
for fc in _fcs:
    for kp in fc.keyframe_points:
        for p in (kp.co,kp.handle_left,kp.handle_right): p.x=1+(p.x-1)*k
    fc.update()

# ---------- meter units: scale location fcurves, apply transforms ----------
rifle=bpy.data.objects["prop_story_rifle"]; muz=bpy.data.objects["muzzle"]; hg=bpy.data.objects["handguard"]
arm.data.pose_position='POSE'; arm.animation_data.action=bpy.data.actions["aim"]; sc.frame_set(20); bpy.context.view_layer.update()
pre=dict(muzzle=muz.matrix_world.translation.copy(),hg=hg.matrix_world.translation.copy(),bb=evbbox(intact),bbn=evbbox(states["state_nude"]))
S=arm.scale.x
for a in bpy.data.actions:
    for fc in a.fcurves:
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                for p in (kp.co,kp.handle_left,kp.handle_right): p.y*=S
            fc.update()
kids=[o for o in bpy.data.objects if o.parent==arm]
world={o.name:o.matrix_world.copy() for o in kids}
for x in bpy.context.selected_objects: x.select_set(False)
arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.context.view_layer.update()
for o in kids:  # re-seat children at their old world matrices, then bake their scale into mesh data
    o.matrix_world=world[o.name]
bpy.context.view_layer.update()
for o in kids:
    if o.type!='MESH': continue
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    if o is rifle:
        cw={c.name:c.matrix_world.copy() for c in o.children}
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        bpy.context.view_layer.update()
        for c in o.children: c.matrix_world=cw[c.name]
    else:
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.context.view_layer.update()
sc.frame_set(20); bpy.context.view_layer.update()
post=dict(muzzle=muz.matrix_world.translation.copy(),hg=hg.matrix_world.translation.copy(),bb=evbbox(intact),bbn=evbbox(states["state_nude"]))
R["unit_check"]=dict(muzzle_moved=round((pre["muzzle"]-post["muzzle"]).length,4),hg_moved=round((pre["hg"]-post["hg"]).length,4),
  intact_bb_pre=[tuple(round(x,3) for x in p) for p in pre["bb"]],intact_bb_post=[tuple(round(x,3) for x in p) for p in post["bb"]],
  nude_bb_post=[tuple(round(x,3) for x in p) for p in post["bbn"]])
R["scales"]={o.name:tuple(round(s,4) for s in o.scale) for o in [arm,rifle,intact]+list(states.values())}
for n in ["state_intact","state_damaged","state_underwear","state_nude"]:
    o=bpy.data.objects[n]; arm.data.pose_position='REST'; bpy.context.view_layer.update()
    R[n+"_rest_height"]=round(evbbox(o)[2][1]-evbbox(o)[2][0],3)
arm.data.pose_position='POSE'
# NLA rebuild
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
for a in bpy.data.actions:
    t=arm.animation_data.nla_tracks.new(); t.name=a.name; t.strips.new(a.name,int(a.frame_range[0]),a); t.mute=True
arm.animation_data.action=None
R["actions"]=[(a.name,tuple(a.frame_range)) for a in bpy.data.actions]
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
for x in bpy.context.view_layer.objects: x.select_set(False)
old=bpy.data.objects.get("state_nude_old")
if old: old.hide_set(False)
keep=[arm]+[o for o in bpy.data.objects if o.parent==arm and o.name!="state_nude_old"]+[bpy.data.objects["muzzle"],bpy.data.objects["handguard"]]
for x in keep: x.select_set(True)
R["exported_objects"]=[x.name for x in keep]
# ---------- look bible: "small beauty mark under her left eye", every state (each has its own face texture) ----------
def _beauty_mark(o,mode='paint'):
    me_=o.data; mw_=o.matrix_world; uvl_=me_.uv_layers.active.data
    mat_=me_.materials[0]; nds=[nd for nd in mat_.node_tree.nodes if nd.type=='TEX_IMAGE' and nd.image]
    bnd=[nd for nd in nds if any(l.to_socket.name=="Base Color" for l in nd.outputs[0].links)][0]
    tgt=[bnd]+[nd for nd in nds if 'emit' in nd.image.name]
    Wv=np.array([(mw_@v.co)[:] for v in me_.vertices]); me_.calc_loop_triangles()
    A0=arr(bnd.image); S_=A0.shape[0]; P_=np.full((S_,S_,3),np.nan,np.float32)
    HD=arm.matrix_world@arm.data.bones["mixamorig:Head"].head_local
    for lt in me_.loop_triangles:
        vs=list(lt.vertices); p3=Wv[vs]
        if p3[:,2].min()<HD.z or p3[:,1].max()>HD.y+0.02: continue
        uv=np.array([uvl_[l].uv[:] for l in lt.loops])*S_-0.5
        x0,y0=np.maximum(np.floor(uv.min(0)).astype(int),0); x1,y1=np.minimum(np.ceil(uv.max(0)).astype(int),S_-1)
        if x1<x0 or y1<y0: continue
        gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); q=np.stack([gx.ravel(),gy.ravel()],1).astype(float)
        a,b,c=uv; v0=b-a; v1=c-a; den=v0[0]*v1[1]-v1[0]*v0[1]
        if abs(den)<1e-12: continue
        w1=((q[:,0]-a[0])*v1[1]-v1[0]*(q[:,1]-a[1]))/den; w2=(v0[0]*(q[:,1]-a[1])-(q[:,0]-a[0])*v0[1])/den; w0=1-w1-w2
        ins=(w0>=-0.05)&(w1>=-0.05)&(w2>=-0.05)
        P_[gy.ravel()[ins],gx.ravel()[ins]]=w0[ins,None]*p3[0]+w1[ins,None]*p3[1]+w2[ins,None]*p3[2]
    hs=~np.isnan(P_[...,0]); yy,xx=np.where(hs); Pq=P_[hs]; C=A0[hs][:,:3]
    Lq=lumf(C); sq=(C.max(1)-C.min(1))/(C.max(1)+1e-6)
    scl=(Lq>0.70)&(sq<0.25)&(Pq[:,0]>HD.x+0.008)&(Pq[:,0]<HD.x+0.09)&(Pq[:,2]>HD.z+0.03)&(Pq[:,2]<HD.z+0.15)
    global _EYE
    if scl.sum()>=3 and _EYE is None:
        E=Pq[scl]; _EYE=(np.median(E,0),E[:,0].max()-E[:,0].min(),np.percentile(E[:,2],5))
    if _EYE is None: R["beauty_mark_"+o.name]="eye not found"; return
    ec,ew,eb=_EYE      # same rest geometry for every state: eye found on the first state is reused
    tx,tz=ec[0]+0.15*ew,eb-0.30*ew
    if mode=='eye': return
    global _MOLE
    reg=(Pq[:,2]>eb-0.04)&(Pq[:,2]<eb-0.002)&(Pq[:,0]>ec[0]-0.02)&(Pq[:,0]<ec[0]+0.035)&(Pq[:,1]<ec[1]+0.02)
    if reg.sum()>20:
        dk=reg&(Lq<0.55*np.median(Lq[reg]))
        if 1<=dk.sum()<=60 and np.linalg.norm(Pq[dk]-Pq[dk].mean(0),axis=1).max()<0.008:
            if _MOLE is None: _MOLE=Pq[dk].mean(0)
            R["beauty_mark_"+o.name]=dict(existing_in_texture=True,pos=[round(float(x),4) for x in Pq[dk].mean(0)],texels=int(dk.sum())); return
    if mode=='detect': return
    if _MOLE is not None: tx,tz=_MOLE[0],_MOLE[2]
    cand=np.where((np.abs(Pq[:,0]-tx)<0.004)&(np.abs(Pq[:,2]-tz)<0.004))[0]
    if not len(cand): R["beauty_mark_"+o.name]="no surface"; return
    M=Pq[cand[np.argmin(Pq[cand,1])]]
    from mathutils.geometry import barycentric_transform, area_tri
    _mi=mw_.inverted(); _org=_mi@Vector((float(tx),float(ec[1])-0.3,float(tz))); _dir=(_mi.to_3x3()@Vector((0,1,0))).normalized()
    from mathutils.bvhtree import BVHTree as _BT
    _bt=_BT.FromPolygons([v.co for v in me_.vertices],[tuple(pp.vertices) for pp in me_.polygons])
    def _hit(z):
        lo,_n,f,_d=_bt.ray_cast(_mi@Vector((float(tx),float(ec[1])-0.3,float(z))),_dir)
        if lo is None: return None
        pl=me_.polygons[f]; li=list(pl.loop_indices); vv=[me_.vertices[me_.loops[t].vertex_index].co for t in li]
        bb=None
        for k in range(1,len(li)-1):
            w=barycentric_transform(lo,vv[0],vv[k],vv[k+1],Vector((0,0,0)),Vector((1,0,0)),Vector((0,1,0)))
            sc_=min(w[0],w[1],1-w[0]-w[1])
            if bb is None or sc_>bb[0]:
                uu=barycentric_transform(lo,vv[0],vv[k],vv[k+1],*[Vector((uvl_[t].uv[0],uvl_[t].uv[1],0)) for t in (li[0],li[k],li[k+1])]); bb=(sc_,uu)
        uu=bb[1]; c=A0[min(S_-1,max(0,int(uu[1]*S_))),min(S_-1,max(0,int(uu[0]*S_))),:3]
        Lc=float(lumf(c)); sc=float((c.max()-c.min())/(c.max()+1e-6))
        return lo,f,(sc>0.35 and 0.25<Lc<0.9)
    from mathutils.geometry import barycentric_transform
    run=0; zf=None; z=float(ec[2])
    while z>ec[2]-0.06:                 # walk down from the eye centre until we are clearly on cheek skin (below lashes/lower lid)
        h=_hit(z)
        run=run+1 if (h and h[2]) else 0
        if run==3: zf=z+0.003; break
        z-=0.0015
    # the four source heads are not identically placed; heights picked per state from a marker probe render (proof/bm/dbg2_faces.png): just below the lower lashes
    if o.name in ("state_underwear","state_nude"):
        # the source underwear texture already carries the bible's mole under the left eye (nude inherits it); don't add a second one
        R["beauty_mark_"+o.name]=dict(existing_in_source_texture=True); return
    tx,tz={"state_intact":(0.095,1.600),"state_damaged":(0.082,1.583)}[o.name]   # lower-outer under the left eye, matching the underwear mole
    loc,nrm,fi,_dd=_bt.ray_cast(_mi@Vector((float(tx),float(ec[1])-0.3,float(tz))),_dir)
    if loc is None: R["beauty_mark_"+o.name]="ray miss"; return
    M=np.array((mw_@loc)[:])
    poly=me_.polygons[fi]; lv=list(poly.loop_indices)
    best=None
    for k in range(1,len(lv)-1):       # fan triangles of the polygon: pick the one containing loc
        tri=[lv[0],lv[k],lv[k+1]]; vv=[me_.vertices[me_.loops[t].vertex_index].co for t in tri]
        uvs=[Vector((uvl_[t].uv[0],uvl_[t].uv[1],0)) for t in tri]
        u=barycentric_transform(loc,vv[0],vv[1],vv[2],uvs[0],uvs[1],uvs[2])
        bw=barycentric_transform(loc,vv[0],vv[1],vv[2],Vector((0,0,0)),Vector((1,0,0)),Vector((0,1,0)))
        a3=area_tri(*[mw_@v for v in vv]); a2=area_tri(*uvs)*S_*S_
        sc_=min(bw[0],bw[1],1-bw[0]-bw[1])
        if best is None or sc_>best[3]: best=(u,a3,a2,sc_)
    u0,a3,a2,_=best; ts=float(np.sqrt(a3/max(a2,1e-9)))     # metres per texel at the mark
    rad=float(np.clip(max(0.0032,0.6*ts),0.0032,0.005)); rpx=max(rad/ts,1.6)
    cx,cy=u0[0]*S_-0.5,u0[1]*S_-0.5
    gx,gy=np.meshgrid(np.arange(S_),np.arange(S_)); rr=np.hypot(gx-cx,gy-cy)
    al=(1-sm(rpx*0.55,rpx*1.1,rr))*0.92; sel=al>0.01
    for nd in tgt:
        A=arr(nd.image) if nd is not bnd else A0
        c=A[sel][:,:3]; A[...,:3][sel]=c*(1-al[sel,None])+c*np.array([0.26,0.18,0.17])*al[sel,None]
        old=nd.image; im2=bpy.data.images.new(old.name.split(".png")[0]+"_bm",old.size[0],old.size[1],alpha=True)
        im2.colorspace_settings.name=old.colorspace_settings.name
        im2.pixels.foreach_set(A.astype(np.float32).ravel()); im2.pack(); nd.image=im2     # new packed image: file-backed images would re-pack the unmodified PNG
    R["beauty_mark_"+o.name]=dict(pos=[round(float(x),4) for x in M],uv=[round(u0[0],4),round(u0[1],4)],radius_mm=round(rad*1000,1),radius_px=round(float(rpx),2),texels=int(sel.sum()),eye_w_mm=round(float(ew)*1000,1),texel_mm=round(ts*1000,2))
_EYE=None; _MOLE=None
_beauty_mark(bpy.data.objects["state_intact"],'eye')            # eye anchor (intact has clean sclera texels)
for _n in ["state_underwear","state_nude"]: _beauty_mark(bpy.data.objects[_n],'detect')   # reuse an existing painted mole as the anchor if the source art has one
R["beauty_mole_anchor"]=None if _MOLE is None else [round(float(x),4) for x in _MOLE]
for _n in ["state_intact","state_damaged","state_underwear","state_nude"]: _beauty_mark(bpy.data.objects[_n])
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_tangents=True,export_skins=True,use_selection=True,export_vertex_color='MATERIAL')
bpy.ops.wm.save_as_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")   # save again so the blend matches the exported GLB (beauty marks are painted after the first save)
open('/tmp/all.json','w').write(json.dumps(R,indent=0))
