# Raycast pixels (900x900 render coords) from a g3_zoom_render view; print body-frame coords of the hit
import bpy, os, numpy as np
from mathutils import Vector
os.environ.setdefault('POSES','rest')
src=open('/workspace/project2/maya_repair/work/g6/scripts/g3_zoom_render.py').read()
src=src.replace("bpy.ops.render.render(write_still=True)","PICKVIEW(k)")
VIEW=os.environ['VIEW']; PIX=[tuple(map(float,p.split('/'))) for p in os.environ['PIX'].split(',')]
Zb=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz')
def PICKVIEW(k):
    if k!=VIEW: return
    sc=bpy.context.scene; cam=sc.camera; dg=bpy.context.evaluated_depsgraph_get()
    fr=[cam.matrix_world@c for c in cam.data.view_frame(scene=sc)]  # tr, br, bl, tl
    tr,br,bl,tl=fr
    bo=bpy.data.objects['char_maya']; be=bo.evaluated_get(dg); me=be.to_mesh()
    for (px,py) in PIX:
        a=px/900; b=py/900
        pt=tl+(tr-tl)*a+(bl-tl)*b; d=(pt-cam.location).normalized()
        hit,loc,nrm,fi,ob,mat=sc.ray_cast(dg,cam.location,d)
        if not hit: print('PICK',px,py,'miss'); continue
        poly=me.polygons[fi] if ob.name=='char_maya' else None
        if poly is None: print('PICK',px,py,'obj',ob.name); continue
        vi=min(poly.vertices,key=lambda i:(me.vertices[i].co-ob.matrix_world.inverted()@loc).length)
        co=bo.matrix_world@bo.data.vertices[vi].co; dd=np.array(co)-Zb['crotch']
        print('PICK',px,py,'v',vi,'fw/sd/z',round(dd@Zb['f']*1000),round(dd@Zb['u']*1000),round((co.z-Zb['crotch'][2]+0.529)*1000),'backface',nrm.dot(d)>0)
exec(src)
