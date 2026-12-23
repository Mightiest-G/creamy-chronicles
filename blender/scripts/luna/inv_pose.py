import bpy, glob, os, json
from mathutils import Vector
from mathutils.geometry import intersect_point_line
OUT='/workspace/project2/cast300k/logs/inv_pose.json'
res={}
for p in sorted(glob.glob('/workspace/drive_nov24/ex/Creamy-*/rigged/*.glb')):
    k=os.path.basename(p)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=p)
    me=max([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:len(o.data.polygons))
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    gi={g.index:g.name for g in me.vertex_groups}
    acc={}; zero=0; nmax=0
    mw=me.matrix_world
    for v in me.data.vertices:
        gs=[(g.weight,gi[g.group]) for g in v.groups if g.weight>0]
        if not gs: zero+=1; continue
        nmax=max(nmax,len(gs))
        w,n=max(gs)
        a=acc.setdefault(n,[Vector(),0,[1e9,1e9,1e9],[-1e9,-1e9,-1e9]]); c=mw@v.co; a[0]+=c; a[1]+=1
        for i in range(3): a[2][i]=min(a[2][i],c[i]); a[3][i]=max(a[3][i],c[i])
    out={'zero_w':zero,'max_infl':nmax,'bones':{}}
    for n,(s,c,mn,mx) in acc.items():
        cen=s/c
        b=arm.data.bones.get(n); off=None
        if b:
            h=arm.matrix_world@b.head_local; t=arm.matrix_world@b.tail_local
            q,f=intersect_point_line(cen,h,t); f=max(0,min(1,f)); q=h+(t-h)*f; off=round((cen-q).length*1000,1)
        out['bones'][n]=dict(n=c,cen=[round(x,3) for x in cen],min=[round(x,3) for x in mn],max=[round(x,3) for x in mx],off_mm=off)
    res[k]=out; print('DONE',k,zero,nmax,flush=True)
json.dump(res,open(OUT,'w'),indent=1)
print('ALL_DONE')
