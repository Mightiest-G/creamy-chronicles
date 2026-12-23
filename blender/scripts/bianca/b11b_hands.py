# B11: CC0 MakeHuman hands, aligned per finger to Bianca's Mixamo bones, stub fitted to her forearm, boolean-union
import bpy,bmesh,json,math,sys,collections
from mathutils import Vector,Matrix
from mathutils.geometry import intersect_point_line as ipl
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
MH_OBJ='/home/box/.config/blender/4.2/extensions/user_default/mpfb/data/3dobjs/base.obj'
MH_VG='/home/box/.config/blender/4.2/extensions/user_default/mpfb/data/mesh_metadata/basemesh_vertex_groups.json'
BN=json.load(open('/workspace/project2/bianca_repair/work/bones.json'))
def H(n): return Vector(BN[n][0])
def T(n): return Vector(BN[n][1])
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['body_lo']
groups=json.load(open(MH_VG))
bpy.ops.wm.obj_import(filepath=MH_OBJ,forward_axis='Y',up_axis='Z')
mh=[o for o in bpy.data.objects if o.type=='MESH' and o!=body][0]
pts=[mh.matrix_world@v.co for v in mh.data.vertices]
span=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
bpy.ops.object.select_all(action='DESELECT'); mh.select_set(True); bpy.context.view_layer.objects.active=mh
if span[1]>span[2]: mh.rotation_euler=(math.radians(90),0,0)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
def jw(key):
    idx=[i for a,b in groups[key] for i in range(a,b+1)]
    return sum((mh.data.vertices[i].co for i in idx),Vector())/len(idx)
print('MH height',max(v.co.z for v in mh.data.vertices)-min(v.co.z for v in mh.data.vertices),'L hand',jw('joint-l-hand'))
MAP=[('finger-1','Thumb'),('finger-2','Index'),('finger-3','Middle'),('finger-4','Ring'),('finger-5','Pinky')]
def extract(pre):
    wrist=jw(f'joint-{pre}-hand'); tip=jw(f'joint-{pre}-finger-3-4'); axis=(tip-wrist).normalized()
    cloud=[jw(k) for k in groups if k.startswith(f'joint-{pre}-hand') or k.startswith(f'joint-{pre}-finger')]
    hl=(tip-wrist).length; cut=wrist-axis*0.30*hl
    bm=bmesh.new(); bm.from_mesh(mh.data); bm.verts.ensure_lookup_table()
    keep=set(i for i,v in enumerate(bm.verts) if i<=13379 and ((v.co-cut).dot(axis)>=-0.02*hl and min((v.co-q).length for q in cloud)<=0.6*hl))
    # connected component through tip
    start=min(keep,key=lambda i:(bm.verts[i].co-tip).length); comp=set(); st=[start]
    while st:
        i=st.pop()
        if i in comp or i not in keep: continue
        comp.add(i); st.extend(e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in comp],context='VERTS')
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=1e-6,plane_co=cut,plane_no=axis,clear_inner=True)
    me=bpy.data.meshes.new('mh_'+pre); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('mh_'+pre,me); bpy.context.collection.objects.link(o)
    jp={'wrist':wrist,'tip':tip,'thumb':jw(f'joint-{pre}-finger-1-4'),'axis':axis,'cut':cut}
    for f,_ in MAP: jp[f]=[jw(f'joint-{pre}-{f}-{k}') for k in (1,2,3,4)]
    return o,jp
def frame(a,b,ref):
    ax=(b-a); L=max(ax.length,1e-8); ax=ax/L
    sd=ref-ref.dot(ax)*ax
    if sd.length<1e-6: sd=Vector((0,0,1))-ax.z*ax
    sd.normalize(); up=ax.cross(sd).normalized(); sd=up.cross(ax).normalized(); return ax,sd,up,L
def place(o,jp,side):
    hh=H(side+'Hand'); fa=H(side+'ForeArm'); d=(hh-fa).normalized()
    mtip=T(side+'HandMiddle3'); mth=T(side+'HandThumb3')
    scl=(mtip-hh).length/(jp['tip']-jp['wrist']).length
    rot=jp['axis'].rotation_difference((mtip-hh).normalized())
    ts=rot@(jp['thumb']-jp['wrist']); b=(mtip-hh).normalized(); ts-=ts.dot(b)*b; td=mth-hh; td-=td.dot(b)*b
    rot=ts.normalized().rotation_difference(td.normalized())@rot; R=rot.to_matrix()
    X=lambda p: hh+scl*(R@(p-jp['wrist']))
    for v in o.data.vertices: v.co=X(v.co)
    out={k:(X(v) if isinstance(v,Vector) and k!='axis' else [X(q) for q in v] if isinstance(v,list) else v) for k,v in jp.items()}
    print(side,'scale',round(scl,3)); return out
def align(o,jp,side):
    hh=H(side+'Hand'); dst={f:[H(f'{side}Hand{mx}1'),H(f'{side}Hand{mx}2'),H(f'{side}Hand{mx}3'),T(f'{side}Hand{mx}3')] for f,mx in MAP}
    src={f:jp[f] for f,_ in MAP}
    dors=(src['finger-1'][0]-src['finger-5'][0]).cross(src['finger-3'][0]-jp['wrist']).normalized()
    segs=[(src[f][i],src[f][i+1],dst[f][i],dst[f][i+1]) for f,_ in MAP for i in range(3)]
    segs+=[(jp['wrist'],src[f][0],hh,dst[f][0]) for f,_ in MAP]
    for v in o.data.vertices:
        p=v.co.copy(); sc=[]
        for sa,sb,da,db in segs:
            q,t=ipl(p,sa,sb); t=min(1,max(0,t)); sc.append(((p-(sa+(sb-sa)*t)).length,sa,sb,da,db))
        sc.sort(key=lambda x:x[0]); acc=Vector(); ws=0
        for dd,sa,sb,da,db in sc[:3]:
            sax,ss,su,sl=frame(sa,sb,dors); dax,ds,du,dl=frame(da,db,dors)
            loc=((p-sa).dot(sax)/sl,(p-sa).dot(ss),(p-sa).dot(su))
            w=1/(dd*dd+1e-7); acc+=(da+dax*(loc[0]*dl)+ds*loc[1]+du*loc[2])*w; ws+=w
        v.co=acc/ws
# body BVH for stub fitting
dg=bpy.context.evaluated_depsgraph_get(); bvh=BVHTree.FromObject(body,dg)
hands=[]
for pre,side in (('l','Left'),('r','Right')):
    o,jp=extract(pre); jp=place(o,jp,side); align(o,jp,side)
    hh=H(side+'Hand'); fa=H(side+'ForeArm'); d=(hh-fa).normalized()
    # radial stub fit (b11b): stub hugs her forearm (1.004 r(t)) for t<-0.024, constant 1.01 r(-0.024) to -0.012, blends to MH wrist by +0.012
    fitted=0
    for v in o.data.vertices:
        t=(v.co-hh).dot(d)
        if t>0.012: continue
        axp=hh+d*t; rv=v.co-axp; rv-=rv.dot(d)*d
        if rv.length<1e-6: continue
        rdir=rv.normalized(); m=hh+d*min(t,-0.024)
        hit=bvh.ray_cast(m+rdir*0.002,rdir,0.07)
        if hit[0] is None: continue
        rb=min(max((hit[0]-m).dot(rdir),0.022),0.05)*(1.004 if t< -0.024 else 1.01)
        k=1.0 if t< -0.012 else max(0.0,1-(t+0.012)/0.024); k=k*k*(3-2*k) if k<1 else 1
        v.co=axp+rdir*((1-k)*rv.length+k*rb); fitted+=1
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    nb=sum(1 for e in bm.edges if e.is_boundary); bm.to_mesh(o.data); bm.free()
    print(side,'MH hand verts',len(o.data.vertices),'stub fitted',fitted,'open edges after cap',nb)
    hands.append(o)
bpy.data.objects.remove(mh,do_unlink=True)

def trim_body(side,tc=-0.022,R=0.05,L=0.08):
    hh=H(side+'Hand'); fa=H(side+'ForeArm'); d=(hh-fa).normalized()
    # probe: nearest non-arm body distance to the cutter axis
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=R,depth=L,location=hh+d*(tc+L/2))
    c=bpy.context.active_object; c.rotation_mode='QUATERNION'; c.rotation_quaternion=Vector((0,0,1)).rotation_difference(d)
    bpy.context.view_layer.update()
    m=body.modifiers.new('t','BOOLEAN'); m.operation='DIFFERENCE'; m.solver='EXACT'; m.object=c
    bpy.context.view_layer.objects.active=body; bpy.ops.object.modifier_apply(modifier='t')
    bpy.data.objects.remove(c,do_unlink=True)
    bm=bmesh.new(); bm.from_mesh(body.data); nb=sum(1 for e in bm.edges if e.is_boundary)
    # warn if cutter touched anything off-axis (thigh)
    near=[v.co for v in bm.verts if abs((v.co-(hh+d*tc)).dot(d))<0.0005 and ((v.co-hh)-((v.co-hh).dot(d))*d).length>0.045]
    bm.free(); print(side,'trim boundary',nb,'cap rim verts beyond r0.045',len(near))
for side in ('Left','Right'): trim_body(side)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.blend','_parts.blend'))
for o in hands:
    m=body.modifiers.new('u','BOOLEAN'); m.operation='UNION'; m.solver='EXACT'; m.object=o
    bpy.context.view_layer.objects.active=body; bpy.ops.object.modifier_apply(modifier='u')
    o.hide_render=True; o.hide_set(True)
for p in body.data.polygons: p.use_smooth=True
bm=bmesh.new(); bm.from_mesh(body.data)
st=dict(v=len(bm.verts),f=len(bm.faces),tris=sum(len(f.verts)-2 for f in bm.faces),bound=sum(1 for e in bm.edges if e.is_boundary),nonman=sum(1 for e in bm.edges if not e.is_manifold),vol=bm.calc_volume(signed=True))
bm.free(); print('STATS',json.dumps(st))
for o in hands: bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
