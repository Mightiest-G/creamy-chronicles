# sheet renders. env BLEND OUTDIR POSES=rest,idle,aim,walk VIEWS=all|list RES=700 NAME
import bpy, os, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['BLEND'])
OUT=os.environ['OUTDIR']; os.makedirs(OUT,exist_ok=True)
POSES=os.environ.get('POSES','rest,idle,aim,walk').split(','); RES=int(os.environ.get('RES','700'))
VIEWS=os.environ.get('VIEWS','all'); TEXT=os.environ.get('TEX','1')=='1'
FR={'idle':39,'aim':62,'walk':13,'run':2,'fire':7}
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; arm=bpy.data.objects['Armature']
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading
sh.light='STUDIO'; sh.color_type='TEXTURE' if TEXT else 'SINGLE'; sh.single_color=(0.75,0.72,0.70)
sh.show_cavity=False; sh.show_shadows=False; sh.show_backface_culling=False
sc.display.render_aa='8'
sc.render.resolution_x=RES; sc.render.resolution_y=RES; sc.render.film_transparent=False
sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); sc.world=w; w.color=(0.16,0.16,0.18)
sh.background_type='WORLD' if hasattr(sh,'background_type') else None
cd=bpy.data.cameras.new('cam'); cd.type='ORTHO'; cam=bpy.data.objects.new('cam',cd); sc.collection.objects.link(cam); sc.camera=cam
cd.clip_start=0.01; cd.clip_end=20
def bh(n): pb=arm.pose.bones['mixamorig:'+n]; return arm.matrix_world@pb.head
def bt(n): pb=arm.pose.bones['mixamorig:'+n]; return arm.matrix_world@pb.tail
def look(target,dirv,scale):
    d=Vector(dirv).normalized(); cam.location=Vector(target)-d*3.0
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cd.ortho_scale=scale
FRONT=(0,1,0); BACK=(0,-1,0); LEFTSIDE=(-1,0,0); RIGHTSIDE=(1,0,0)
def views():
    hipc=(bh('LeftUpLeg')+bh('RightUpLeg'))/2
    v={}
    c=Vector((0,0,0.82))
    v['full_front']=(c,FRONT,1.85); v['full_back']=(c,BACK,1.85); v['full_side']=(c,LEFTSIDE,1.85)
    for s,side,sd in (('L','Left',LEFTSIDE),('R','Right',RIGHTSIDE)):
        ap=bh(side+'Arm')+Vector((0,0,-0.07))
        v['armpit%s_side'%s]=(ap,sd,0.34)
        v['armpit%s_front'%s]=(ap,FRONT,0.34)
        hp=(bh(side+'Hand')+bt(side+'Hand'))/2
        v['hand%s'%s]=(hp,FRONT,0.30)
        v['hand%s_out'%s]=(hp,sd,0.30)
    cr=hipc+Vector((0,0,-0.06))
    v['crotch_front']=(cr,FRONT,0.36); v['crotch_back']=(cr,BACK,0.36)
    v['crotch_below']=(cr,(0,0.35,1),0.36)
    # round 3: VM-style aim-tight (rifle + both hands + head) and hip close-ups
    ch=(bh('RightHand')+bh('LeftHand'))/2*0.5+bh('Neck')*0.5
    v['tight_front']=(ch,FRONT,0.75); v['tight_side']=(ch,RIGHTSIDE,0.75); v['tight_lside']=(ch,LEFTSIDE,0.75)
    v['tight_top']=(ch,(0,0.15,-1),0.75); v['tight_34']=(ch,(0.7,0.7,-0.15),0.75); v['tight_34l']=(ch,(-0.7,0.7,-0.15),0.75)
    hd=bh('Head')+Vector((0,0,0.04))
    v['sight_face']=(hd+Vector((0,-0.03,-0.03)),FRONT,0.34); v['sight_rear']=(hd+Vector((0,-0.15,-0.06)),(0.25,-1,-0.12),0.42)
    v['sight_rside']=(hd+Vector((0,-0.05,-0.05)),RIGHTSIDE,0.38); v['sight_top']=(hd+Vector((0,-0.08,-0.05)),(0,0.1,-1),0.42)
    hp_=hipc+Vector((0,0,-0.02))
    v['hips_front']=(hp_,FRONT,0.62); v['hips_back']=(hp_,BACK,0.62); v['hips_rside']=(hp_,RIGHTSIDE,0.62); v['hips_lside']=(hp_,LEFTSIDE,0.62)
    return v

import bmesh
CAPS=int(os.environ.get('CAPS','6'))
def cap_views():
    """closeups of the faces that closed the arm/body separation cuts (caps); centroids from the posed mesh"""
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh()
    if 'capf' not in me.data.attributes: e.to_mesh_clear(); return {}
    cf=me.data.attributes['capf'].data
    bm=bmesh.new(); bm.from_mesh(m); bm.faces.ensure_lookup_table()
    cl=bm.faces.layers.int.get('capf')
    seen=set(); comps=[]
    for f in bm.faces:
        if f.index in seen or cf[f.index].value!=1: continue
        st=[f]; seen.add(f.index); comp=[f]
        while st:
            x=st.pop()
            for ed in x.edges:
                for g in ed.link_faces:
                    if g.index not in seen and cf[g.index].value==1: seen.add(g.index); st.append(g); comp.append(g)
        comps.append(comp)
    comps.sort(key=lambda c:-sum(g.calc_area() for g in c))
    out={}
    for i,c in enumerate(comps[:CAPS]):
        ctr=sum((g.calc_center_median() for g in c),Vector())/len(c); nrm=sum((g.normal*g.calc_area() for g in c),Vector()).normalized()
        a=sum(g.calc_area() for g in c)
        out['cap%d'%(i+1)]=(arm.matrix_world@ctr, -(nrm), max(0.16,min(0.4,(a**0.5)*4)))
    bm.free(); e.to_mesh_clear(); return out
sel=None if VIEWS=='all' else set(VIEWS.split(','))
for p in POSES:
    if p=='rest': arm.animation_data.action=None; [setattr(pb,'rotation_quaternion',(1,0,0,0)) for pb in arm.pose.bones]; [setattr(pb,'location',(0,0,0)) for pb in arm.pose.bones]
    else: arm.animation_data.action=bpy.data.actions[p]; sc.frame_set(FR[p])
    bpy.context.view_layer.update()
    vv=views()
    if p in ('rest','aim'): vv.update(cap_views())
    for name,(t,d,s) in vv.items():
        if sel and name not in sel: continue
        look(t,d,s); sc.render.filepath=os.path.join(OUT,'%s_%s.png'%(p,name)); bpy.ops.render.render(write_still=True)
print('RENDER_DONE')
