# B16b: narrow eyes: eyeballs back 1.5 mm; upper lid rim down 1.6 mm, lower up 0.6 mm (falloff), keep lids >=0.5 mm in front of the eyeball sphere
import bpy,bmesh,sys,json,math
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; BACK=0.0008; UPD=0.0010; LOU=0.0004
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
EY=json.load(open('/workspace/project2/bianca_repair/work/eyes.json'))
eyev=set(i for p in me.polygons if p.material_index==1 for i in p.vertices)
st={'eye_moved':0,'lid_moved':0}
for e in EY:
    c=Vector(e['center']); f=Vector(e['f']).normalized(); up=Vector(e['up']); ex=f.cross(up).normalized(); up=ex.cross(f).normalized(); r=e['r']
    for i in eyev:
        v=me.vertices[i]
        if (v.co-c).length<r*1.05: v.co-=f*BACK; st['eye_moved']+=1
    c2=c-f*BACK
    for v in me.vertices:
        if v.index in eyev: continue
        d=v.co-c; lz=d.dot(f); lx=d.dot(ex); ly=d.dot(up); rho=math.hypot(lx,ly)
        if lz<4e-3 or rho>0.019 or rho<0.005: continue
        w=max(0.0,1-abs(rho-0.0115)/0.0075); w=w*w*(3-2*w)
        wx=max(0.0,1-max(0,abs(lx)-0.008)/0.006)
        dy=(-UPD if ly>0 else LOU)*w*wx*min(1,abs(ly)/0.004)
        p=v.co+up*dy
        # keep in front of sphere
        dd=p-c2; lz2=dd.dot(f); rr=math.hypot(dd.dot(ex),dd.dot(up))
        if rr<r:
            need=math.sqrt(r*r-rr*rr)+0.0005
            if lz2<need: p+=f*(need-lz2)
        if (p-v.co).length>1e-6: v.co=p; st['lid_moved']+=1
bm=bmesh.new(); bm.from_mesh(me); st['bound']=sum(1 for e in bm.edges if e.is_boundary); bm.free()
print('FACE',json.dumps(st))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
