# proof renders from the EXPORTED GLB scene: textured, camera-relative 3-point light, auto-fit framing
# -- scene.blend outdir
import bpy,sys,math,os,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a=sys.argv[sys.argv.index("--")+1:]; OUT=os.path.dirname(a[1]) or "."
bpy.ops.wm.open_mainfile(filepath=a[0])
sc=bpy.context.scene; arm=bpy.data.objects["Valerie_Rig"]; body=bpy.data.objects["state_nude"]; rifle=bpy.data.objects["prop_story_rifle"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=o.name not in ("state_nude","prop_story_rifle")
# check material is textured
for m in body.data.materials:
    tex=[n.image.name for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    print("MAT",m.name,tex)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(os.environ.get('SAMPLES','48')); sc.cycles.use_denoising=True
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0.0
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.film_transparent=False
w=bpy.data.worlds.new("pw"); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.62,0.64,0.68,1); bg.inputs[1].default_value=0.55
cam=bpy.data.objects.new("pcam",bpy.data.cameras.new("pcam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.01
L={}
for n,e,s in (("key",4.0,0.5),("fill",1.6,0.8),("rim",3.0,0.3),("top",1.0,1.0)):
    ld=bpy.data.lights.new(n,'SUN'); ld.energy=e; ld.angle=math.radians(8*s); ob=bpy.data.objects.new(n,ld); sc.collection.objects.link(ob); L[n]=ob
def aim(ob,d): ob.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler()
def pts(with_rifle):
    dg=bpy.context.evaluated_depsgraph_get(); P=[]
    for o in ([body,rifle] if with_rifle else [body]):
        e=o.evaluated_get(dg); m=e.to_mesh(); co=np.array([v.co[:] for v in m.vertices]); e.to_mesh_clear()
        M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]; P.append(co[::7])
    return np.concatenate(P)
def shot(path,d,res,with_rifle=True,ortho=False,margin=0.06,lens=70):
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100
    P=pts(with_rifle); c=Vector(((P.min(0)+P.max(0))/2).tolist()); d=Vector(d).normalized()
    side=d.cross(Vector((0,0,1))).normalized(); up=side.cross(d).normalized()
    # camera-relative lights: key from camera-right/up, fill camera-left/low, rim from behind, top
    aim(L["key"],(d*1.0+side*0.8+Vector((0,0,0.9)))); aim(L["fill"],(d*1.0-side*0.9+Vector((0,0,0.1)))); aim(L["rim"],(-d+side*0.3+Vector((0,0,0.6)))); aim(L["top"],(0,0,1))
    if ortho:
        cam.data.type='ORTHO'; cam.location=c+d*5; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
        R=np.array(cam.matrix_world.inverted())
        Q=P@R[:3,:3].T+R[:3,3]; ar=res[0]/res[1]
        cx,cy=(Q[:,0].min()+Q[:,0].max())/2,(Q[:,1].min()+Q[:,1].max())/2
        wid,hei=np.ptp(Q[:,0]),np.ptp(Q[:,1])
        cam.data.ortho_scale=(max(hei,wid/ar) if ar<1 else max(wid,hei*ar))/(1-2*margin)  # ORTHO_DONE
        cam.location=cam.location+cam.matrix_world.to_3x3()@Vector((cx,cy,0))
    else:
        cam.data.type='PERSP'; cam.data.lens=lens; cam.data.sensor_fit='AUTO'
        lo,hi=0.5,20.0
        for _ in range(40):
            D=(lo+hi)/2; cam.location=c+d*D; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
            V=np.array([world_to_camera_view(sc,cam,Vector(p.tolist()))[:2] for p in P[::3]])
            # recentre
            off=(V.min(0)+V.max(0))/2-0.5
            if (V.min()<margin) or (V.max()>1-margin): lo=D
            else: hi=D
        D=hi; cam.location=c+d*D; bpy.context.view_layer.update()
        V=np.array([world_to_camera_view(sc,cam,Vector(p.tolist()))[:2] for p in P[::3]]); off=(V.min(0)+V.max(0))/2-0.5
        # shift camera laterally to centre the subject, then refit once
        cam.data.shift_x=off[0]*(1 if res[0]>=res[1] else res[0]/res[1]); cam.data.shift_y=off[1]*(res[1]/res[0] if res[0]>=res[1] else 1)
        bpy.context.view_layer.update()
        V=np.array([world_to_camera_view(sc,cam,Vector(p.tolist()))[:2] for p in P]); print("FIT",path,V.min(0).round(3),V.max(0).round(3))
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
    cam.data.shift_x=cam.data.shift_y=0

# views: -- blend outprefix clip frame "dx,dy,dz;dx,dy,dz" [W,H] [zoom_centre x,y,z radius]   clip=rest for rest pose
import json
clip,fr=a[2],int(a[3]); dirs=[tuple(map(float,d.split(","))) for d in a[4].split(";")]
res=tuple(map(int,a[5].split(","))) if len(a)>5 else (800,1000)
if clip=="rest":
    arm.animation_data.action=None
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    rifle.hide_render=True
else:
    arm.animation_data.action=bpy.data.actions[clip]
sk=body.data.shape_keys
NS=os.environ.get("NORMSTR")
if NS is not None:
    for m in body.data.materials:
        for nd in m.node_tree.nodes:
            if nd.type=='NORMAL_MAP': nd.inputs['Strength'].default_value=float(NS)
if os.environ.get("EMIT"):
    for m in body.data.materials:
        nt=m.node_tree; p=nt.nodes.get("Principled BSDF"); out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
        em=nt.nodes.new('ShaderNodeEmission'); src=p.inputs['Base Color'].links[0].from_socket
        nt.links.new(src,em.inputs['Color']); nt.links.new(em.outputs[0],out.inputs['Surface'])
    for L_ in L.values(): L_.data.energy=0
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=0
    sc.view_settings.view_transform='Standard'
if os.environ.get("NOTEX"):
    for m in body.data.materials:
        p=m.node_tree.nodes.get("Principled BSDF")
        for l in list(p.inputs['Base Color'].links): m.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value=(0.6,0.35,0.25,1)
W=json.loads(os.environ.get("SKW","{}"))
if sk:
    for kb in sk.key_blocks[1:]: kb.value=float(W.get(kb.name,0.0))
sc.frame_set(fr); bpy.context.view_layer.update()
if len(a)>6:
    c=Vector(tuple(map(float,a[6].split(",")))); R=float(a[7])
    def pts(with_rifle):
        return np.array([[c.x+dx*R,c.y+dy*R,c.z+dz*R] for dx in (-1,1) for dy in (-1,1) for dz in (-1,1)])
PJ=os.environ.get("PROJ")
for k,d in enumerate(dirs):
    shot(f"{a[1]}_{k}.png",d,res,not rifle.hide_render)
    RY=os.environ.get("RAY")
    if RY:
        from bpy_extras import view3d_utils
        dg=bpy.context.evaluated_depsgraph_get(); e=body.evaluated_get(dg); m=e.to_mesh(); Q=np.array([v.co[:] for v in m.vertices]); e.to_mesh_clear()
        P0=np.array([v.co[:] for v in body.data.vertices]); fr=cam.data.view_frame(scene=sc); M=cam.matrix_world
        for s_ in RY.split(";"):
            px,py=map(float,s_.split(",")); u=px/res[0]; v=1-py/res[1]
            # frame corners: [0]=top-right,[1]=bottom-right,[2]=bottom-left,[3]=top-left (camera space)
            tr,br,bl,tl=fr; pt=bl+(br-bl)*u+(tl-bl)*v
            if cam.data.type=='ORTHO': o_=M@Vector((pt.x,pt.y,0)); d_=(M.to_3x3()@Vector((0,0,-1))).normalized()
            else: o_=M.translation; d_=((M@pt)-o_).normalized()
            mi=body.matrix_world.inverted(); hit,loc,nrm,fi=e.ray_cast(mi@o_,(mi.to_3x3()@d_).normalized())
            if hit:
                i=int(np.argmin(np.linalg.norm(Q-np.array(loc[:]),axis=1))); print("RAY",s_,"vert",i,"rest",P0[i].round(4))
            else: print("RAY",s_,"miss")
    if PJ:
        P0=np.array([v.co[:] for v in body.data.vertices]); dg=bpy.context.evaluated_depsgraph_get(); e=body.evaluated_get(dg); m=e.to_mesh()
        Q=np.array([v.co[:] for v in m.vertices]); e.to_mesh_clear(); M=np.array(body.matrix_world)
        for s_ in PJ.split(";"):
            p=np.array(list(map(float,s_.split(",")))); i=int(np.argmin(np.linalg.norm(P0-p,axis=1))); w=M[:3,:3]@Q[i]+M[:3,3]
            uv=world_to_camera_view(sc,cam,Vector(w.tolist())); print("PROJ",k,s_,"px",round(uv.x*res[0]),round((1-uv.y)*res[1]),"depth",round(uv.z,3))
