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
nu.data.materials[0]=uw.data.materials[0]   # identical texture set to underwear: cheek/hair/skin untouched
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
garment=[]; clean=[]
for poly in me.polygons:
    z=(nu.matrix_world@poly.center).z
    if not (0.55<z<1.45): continue
    c,lmin,lstd=face_stats(poly)
    lum=c@np.array([0.3,0.59,0.11])
    if lum<0.2 or lmin<0.25: garment.append(poly.index)
    elif lmin>0.3 and lstd<0.03 and poly.area>0: clean.append(poly.index)
# grow garment by one face ring in welded space (catches hem-border faces with dark texels)
gset=set(garment)
co_=np.array([v.co[:] for v in me.vertices]); key_=np.round(co_/2e-4).astype(np.int64)
_,inv_=np.unique(key_,axis=0,return_inverse=True); inv_=inv_.ravel()
from collections import defaultdict
v2f=defaultdict(list)
for poly in me.polygons:
    for v in poly.vertices: v2f[inv_[v]].append(poly.index)
ring=set()
for i in garment:
    for v in me.polygons[i].vertices:
        for f in v2f[inv_[v]]:
            if f not in gset:
                _,lmin,_=face_stats(me.polygons[f])
                if lmin<0.3: ring.add(f)
gset|=ring; ring2=set()
for i in list(ring):
    for v in me.polygons[i].vertices:
        for f in v2f[inv_[v]]:
            if f not in gset and face_stats(me.polygons[f])[1]<0.3: ring2.add(f)
ring|=ring2
gset|=ring
for _ in range(int(__import__('os').environ.get('NUDE_EXTRA_RINGS','2'))):
    add=set()
    for i in gset:
        for v in me.polygons[i].vertices:
            add.update(f for f in v2f[inv_[v]] if 0.55<(nu.matrix_world@me.polygons[f].center).z<1.45)
    ring|=add-gset; gset|=add
garment=sorted(gset|ring); cleanset=set(clean)-set(garment)
from mathutils.kdtree import KDTree
kd=KDTree(len(cleanset)); cl=sorted(cleanset)
for k,i in enumerate(cl): kd.insert(me.polygons[i].center,k)
kd.balance()
# skin material for the former garment faces: base colour from a smooth per-corner colour field
cc=np.array([face_stats(me.polygons[i])[0] for i in cl])
ca=me.color_attributes.new("skin_fill",'FLOAT_COLOR','CORNER')
_w=np.ones(len(me.loops)*4,dtype=np.float32); ca.data.foreach_set("color",_w)
ucache={}
for i in garment:
    for li in me.polygons[i].loop_indices:
        vi=me.loops[li].vertex_index; u=inv_[vi]
        if u not in ucache:
            p=me.vertices[vi].co
            near=kd.find_n(p,96); w=np.array([np.exp(-(d/0.10)**2) for _,_,d in near])+1e-9
            col=np.median(cc[[k for _,k,_ in near]],axis=0)*0.5+(cc[[k for _,k,_ in near]]*w[:,None]).sum(0)/w.sum()*0.5
            ucache[u]=np.where(col<=0.04045,col/12.92,((col+0.055)/1.055)**2.4)
        ca.data[li].color=(*ucache[u],1.0)
sk=bpy.data.materials.new("Nude_skin_fill"); sk.use_nodes=True; nt=sk.node_tree
bs=nt.nodes["Principled BSDF"]; at=nt.nodes.new("ShaderNodeVertexColor"); at.layer_name="skin_fill"
bs.inputs["Roughness"].default_value=0.55; bs.inputs["Metallic"].default_value=0.0
# tiling skin detail (FFT noise is periodic -> seamless tile)
N=256; rng=np.random.default_rng(7); F=np.fft.fft2(rng.normal(size=(N,N)))
fy=np.fft.fftfreq(N)[:,None]; fx=np.fft.fftfreq(N)[None,:]; fr_=np.sqrt(fx**2+fy**2)
h=np.zeros((N,N))
for f0,a in ((0.25,0.35),(0.08,0.5),(0.03,0.6)): h+=a*np.real(np.fft.ifft2(F*np.exp(-(fr_/f0)**2)))
h=(h-h.mean())/h.std()
gy,gx=np.gradient(h); st=0.35
nx,ny,nz=-gx*st,-gy*st,np.ones_like(h); L=np.sqrt(nx**2+ny**2+nz**2)
nimg=bpy.data.images.new("skin_detail_normal",N,N,alpha=False); nimg.colorspace_settings.name='Non-Color'
nimg.pixels.foreach_set(np.dstack([nx/L*0.5+0.5,ny/L*0.5+0.5,nz/L*0.5+0.5,np.ones_like(h)]).astype(np.float32).ravel()); nimg.pack()
c=np.clip(1.0+0.045*h,0,1.2)/1.045
cimg=bpy.data.images.new("skin_detail_albedo",N,N,alpha=False)
cimg.pixels.foreach_set(np.dstack([c,c*0.985,c*0.97,np.ones_like(h)]).astype(np.float32).ravel()); cimg.pack()
uvn=nt.nodes.new("ShaderNodeUVMap"); mp=nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(6,6,1)
nt.links.new(uvn.outputs["UV"],mp.inputs["Vector"])
tn=nt.nodes.new("ShaderNodeTexImage"); tn.image=nimg; nt.links.new(mp.outputs["Vector"],tn.inputs["Vector"])
nm=nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value=0.3; nt.links.new(tn.outputs["Color"],nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"],bs.inputs["Normal"])
tc=nt.nodes.new("ShaderNodeTexImage"); tc.image=cimg; nt.links.new(mp.outputs["Vector"],tc.inputs["Vector"])
mx=nt.nodes.new("ShaderNodeMix"); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs["Factor"].default_value=1.0
nt.links.new(tc.outputs["Color"],mx.inputs[6]); nt.links.new(at.outputs["Color"],mx.inputs[7]); nt.links.new(mx.outputs[2],bs.inputs["Base Color"])
me.materials.append(sk)
for i in garment: me.polygons[i].material_index=1
R["nude_garment_faces"]=len(garment); R["nude_ring_faces"]=len(ring); R["nude_clean_faces"]=len(cl)
# smooth garment geometry on WELDED positions (mesh is split at UV seams; smoothing per island would crack)
co=np.array([v.co[:] for v in me.vertices]); key=np.round(co/2e-4).astype(np.int64)
_,uid,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); U=len(uid)
P=co[uid].copy(); nbr=[set() for _ in range(U)]
for e in me.edges:
    a_,b_=inv[e.vertices[0]],inv[e.vertices[1]]
    if a_!=b_: nbr[a_].add(b_); nbr[b_].add(a_)
gU=set(inv[v] for i in garment for v in me.polygons[i].vertices)
gU=sorted(gU)
for _ in range(int(__import__('os').environ.get('NUDE_SMOOTH','12'))):
    newP=P.copy()
    for u in gU:
        if nbr[u]: newP[u]=P[u]*0.5+P[list(nbr[u])].mean(axis=0)*0.5
    P=newP
for vi in range(len(me.vertices)): me.vertices[vi].co=P[inv[vi]]
R["nude_smoothed_unique_verts"]=len(gU)
# loose parts check on welded connectivity (report only)
par=list(range(U))
def f(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for u in range(U):
    for w in nbr[u]:
        ra,rb=f(u),f(w)
        if ra!=rb: par[ra]=rb
from collections import Counter
cc=Counter(f(u) for u in range(U)); R["nude_welded_components"]=sorted(cc.values(),reverse=True)[:12]
me.update()
# ---------- nude anatomy (stylized): areolae/nipples, vulva, anus on the skin_fill region; local subdivision + vertex-colour paint + soft shaping ----------
import bmesh as _bm
from mathutils.kdtree import KDTree as _KD
mw=nu.matrix_world; mwi=mw.inverted(); SC_=mw.to_scale()[0]   # world metres per object unit
def _weld(me_):
    c_=np.array([v.co[:] for v in me_.vertices]); k_=np.round(c_/2e-4).astype(np.int64)
    _,iv=np.unique(k_,axis=0,return_inverse=True); return iv.ravel()
def _wpos(): return np.array([(mw@v.co)[:] for v in me.vertices])
W=_wpos()
bh=lambda n: mw@(arm.matrix_world@arm.data.bones[n].head_local) if False else (arm.matrix_world@arm.data.bones[n].head_local)
HIP=bh("mixamorig:Hips"); SP2=bh("mixamorig:Spine2"); SP1=bh("mixamorig:Spine1")
gface=np.array([p.material_index==1 for p in me.polygons])
gvert=np.zeros(len(me.vertices),bool)
for p in me.polygons:
    if p.material_index==1: gvert[list(p.vertices)]=True
# nipples: most forward skin_fill vertex per side in the chest band
NIP=[]
for sx in (1,-1):
    m_=(W[:,2]>SP1.z)&(W[:,2]<SP2.z+0.15)&(sx*(W[:,0]-HIP.x)>0.04)&(sx*(W[:,0]-HIP.x)<0.2)
    i=np.where(m_)[0][np.argmin(W[m_,1])]; NIP.append(Vector(W[i]))
# crotch: lowest midline skin vertex between the legs
mid=(np.abs(W[:,0]-HIP.x)<0.007)&(W[:,2]>HIP.z-0.30)&(W[:,2]<HIP.z+0.05)
ic=np.where(mid)[0][np.argmin(W[mid,2])]; CR=Vector(W[ic])
R["anat_landmarks"]=dict(nipL=[round(x,3) for x in NIP[0]],nipR=[round(x,3) for x in NIP[1]],crotch=[round(x,3) for x in CR],hips=[round(x,3) for x in HIP])
# midline x at the crotch = centre between the inner thighs just below the crotch
_sl=(np.abs(W[:,2]-(CR.z-0.03))<0.008)&(np.abs(W[:,1]-CR.y)<0.04)&(np.abs(W[:,0]-HIP.x)<0.09)
_xl=W[_sl,0]; _inL=_xl[_xl>CR.x].min() if (_xl>CR.x).any() else CR.x; _inR=_xl[_xl<CR.x].max() if (_xl<CR.x).any() else CR.x
MIDX=float((_inL+_inR)/2); R["anat_midx"]=round(MIDX,4)
_bm_=(np.abs(W[:,0]-MIDX)<0.008)&(W[:,1]>CR.y+0.01)&(W[:,2]>CR.z)&(W[:,2]<CR.z+0.10)
_ia=np.where(_bm_)[0]; _ia=_ia[np.argmin(np.abs(np.linalg.norm(W[_ia]-np.array(CR[:]),axis=1)-0.035))]; AN=Vector(W[_ia]); R["anat_anus"]=[round(x,3) for x in AN]
# local subdivision for resolution
def _region(p): 
    return min((p-NIP[0]).length,(p-NIP[1]).length)<0.05 or ((p-CR).length<0.11 and abs(p.x-HIP.x)<0.06)
el=[ (W[e.vertices[0]]-W[e.vertices[1]]) for e in me.edges if _region(Vector(W[e.vertices[0]]))]
R["anat_edge_len_before_mm"]=round(float(np.median(np.linalg.norm(el,axis=1)))*1000,1)
for it in range(int(__import__('os').environ.get('ANAT_SUBDIV','2'))):
    bm=_bm.new(); bm.from_mesh(me)
    es=[e for e in bm.edges if _region(mw@((e.verts[0].co+e.verts[1].co)/2)) and (mw@e.verts[0].co-mw@e.verts[1].co).length>0.004]
    _bm.ops.subdivide_edges(bm,edges=es,cuts=1,use_grid_fill=True)
    _bm.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])   # ngons from partial subdivision break tangent export
    bm.to_mesh(me); bm.free(); me.update()
W=_wpos(); iv=_weld(me)
# faces in the anatomy regions that kept the original texture -> skin_fill, colour sampled from that texture (keeps tone)
_cv=0; uvd=me.uv_layers.active.data
for p in me.polygons:
    if p.material_index==1: continue
    c=mw@p.center
    if not _region(c): continue
    p.material_index=1; _cv+=1
    for li in p.loop_indices:
        u_,v_=uvd[li].uv; col=base[min(Hh-1,int(v_*Hh)),min(Ww-1,int(u_*Ww)),:3]
        me.color_attributes["skin_fill"].data[li].color=(*np.where(col<=0.04045,col/12.92,((col+0.055)/1.055)**2.4),1.0)
R["anat_faces_converted_to_fill"]=_cv
el=[ (W[e.vertices[0]]-W[e.vertices[1]]) for e in me.edges if _region(Vector(W[e.vertices[0]]))]
R["anat_edge_len_after_mm"]=round(float(np.median(np.linalg.norm(el,axis=1)))*1000,1)
# welded normals
vn=np.array([v.normal[:] for v in me.vertices]); acc=np.zeros((iv.max()+1,3)); np.add.at(acc,iv,vn); acc/=np.linalg.norm(acc,axis=1,keepdims=True)+1e-9
U_=iv.max()+1; WP=np.zeros((U_,3)); WP[iv]=W
gvert=np.zeros(len(me.vertices),bool)
for p in me.polygons:
    if p.material_index==1: gvert[list(p.vertices)]=True
gU=np.zeros(U_,bool); gU[iv[gvert]]=True
# midline polylines (front / back of the crotch), arc length from crotch point
def _polyline(front):
    m_=gU&(np.abs(WP[:,0]-HIP.x)<0.01)&(np.linalg.norm(WP-np.array(CR[:]),axis=1)<0.13)&((WP[:,1]<CR.y) if front else (WP[:,1]>CR.y))
    pts=[CR]+[Vector(p) for p in WP[m_]]
    pts.sort(key=lambda p:(p-CR).length); return pts
def _arc(P,pts):
    # nearest polyline vertex distance-ordered -> cumulative chord length along ordered points
    best=None; acc_=0; prev=pts[0]; out=(9,9)
    for q in pts:
        acc_+=(q-prev).length*0.0+0; prev=q
    d=[(P-q).length for q in pts]; k=int(np.argmin(d)); return (pts[k]-CR).length, d[k]
FR=_polyline(True); BK=_polyline(False)
skin=lambda: None
dcol={}; disp=np.zeros(U_)
sm=lambda e0,e1,x: np.clip((x-e0)/(e1-e0),0,1)**2*(3-2*np.clip((x-e0)/(e1-e0),0,1))
AREOLA=np.array([0.62,0.40,0.36]); NIPC=np.array([0.55,0.32,0.30]); LAB=np.array([0.66,0.38,0.38]); INNER=np.array([0.42,0.18,0.20]); ANUS=np.array([0.55,0.33,0.32])
for u in np.where(gU)[0]:
    P=Vector(WP[u]); n=Vector(acc[u])
    for N_ in NIP:
        r=(P-N_).length
        if r<0.03:
            a=1-sm(0.017,0.022,r); dcol[u]=(AREOLA,0.75*a) if a>0 else dcol.get(u)
            if r<0.007: dcol[u]=(NIPC,0.9)
            disp[u]+=0.0045*np.exp(-(r/0.0045)**2)+0.0008*a
    if (P-CR).length<0.11 and abs(P.x-HIP.x)<0.05:
        x=P.x-MIDX
        if P.y<=CR.y+0.004:   # front: vulva along the front midline, from the crotch forward/up ~5.5 cm
            s=(P-CR).length
            along=sm(-0.005,0.008,s)*(1-sm(0.05,0.062,s))
            if along>0:
                lab=np.exp(-((abs(x)-0.009)/0.006)**2)*along; cl=np.exp(-(x/0.0035)**2)*along
                dcol[u]=(INNER,0.9*cl) if cl>0.3 else ((LAB,0.6*lab) if lab>0.05 else dcol.get(u))
                disp[u]+=0.003*lab-0.004*cl
        else:                 # back: anus ~3.5 cm behind the crotch point in the cleft
            r=(P-AN).length
            if r<0.014:
                a=1-sm(0.006,0.012,r); dcol[u]=(ANUS,0.8*a); disp[u]+=-0.003*np.exp(-(r/0.004)**2)
dcol={k:v for k,v in dcol.items() if v is not None and v[1]>0.01}
# apply shaping (welded, along normal) and paint corner colours on skin_fill faces only
for vi in range(len(me.vertices)):
    u=iv[vi]
    if disp[u]!=0: me.vertices[vi].co=mwi@(Vector(W[vi])+Vector(acc[u])*float(disp[u]))
ca=me.color_attributes["skin_fill"]; lin=lambda c:np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
npaint=0
for p in me.polygons:
    if p.material_index!=1: continue
    for li in p.loop_indices:
        u=iv[me.loops[li].vertex_index]
        if u in dcol:
            col,a=dcol[u]; c0=np.array(ca.data[li].color[:3]); tgt=lin(col)
            # keep the local skin tone: tint relative to the fill colour
            tgt=c0*(tgt/lin(np.array([0.80,0.58,0.48])))
            ca.data[li].color=(*(c0*(1-a)+tgt*a),1.0); npaint+=1
me.update()
inv_=iv   # refresh welded map for the normal weld below
R["anat_painted_corners"]=npaint; R["anat_feature_verts"]={"nip0":int(sum(1 for u in dcol if (Vector(WP[u])-NIP[0]).length<0.03)),"nip1":int(sum(1 for u in dcol if (Vector(WP[u])-NIP[1]).length<0.03)),"front":int(sum(1 for u in dcol if (Vector(WP[u])-CR).length<0.11 and WP[u][1]<=CR.y+0.004)),"back":int(sum(1 for u in dcol if (Vector(WP[u])-CR).length<0.11 and WP[u][1]>CR.y+0.004))}; R["anat_displaced_verts"]=int((disp!=0).sum())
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
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_tangents=True,export_skins=True,use_selection=True,export_vertex_color='MATERIAL')
open('/tmp/all.json','w').write(json.dumps(R,indent=0))
