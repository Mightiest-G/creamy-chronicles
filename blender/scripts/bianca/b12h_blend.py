# B12h: crotch Hips blend, braid Head->Neck->Spine2 gradient, weight smoothing in armpits/crotch/braid roots
import bpy,bmesh,sys,json,collections,math
from mathutils import Vector
from mathutils.geometry import intersect_point_line as ipl
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
W='/workspace/project2/bianca_repair/work/'; BN=json.load(open(W+'bones.json'))
H=lambda n:Vector(BN[n][0])
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
G={g.name:g for g in o.vertex_groups}; VG={g.index:g.name for g in o.vertex_groups}
def setw(v,new):
    for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
    s=sum(new.values()) or 1
    for n,w in sorted(new.items(),key=lambda x:-x[1])[:4]:
        if w/s>1e-3: G[n].add([v.index],w/s,'REPLACE')
def getw(v): return {VG[g.group]:g.weight for g in v.groups}
def ss(t): t=max(0,min(1,t)); return t*t*(3-2*t)
c=collections.Counter()
# 1 crotch
for v in me.vertices:
    p=v.co
    if 0.50<p.z<0.86 and abs(p.y)<0.14 and abs(p.x)<0.07:
        wh=0.85*ss(1-(abs(p.x)-0.008)/0.05)*ss((p.z-0.50)/0.06)
        if wh<0.02: continue
        ws=getw(v); new={n:w*(1-wh) for n,w in ws.items()}; new['mixamorig:Hips']=new.get('mixamorig:Hips',0)+wh
        setw(v,new); c['crotch']+=1
# 2 braids (paths from progress notes), radius 0.03 test
paths=[[(0.06,0.04,1.47),(0.085,0.005,1.40),(0.10,-0.04,1.33),(0.125,-0.055,1.28),(0.146,-0.058,1.245)],
       [(0.01,0.10,1.45),(0.01,0.125,1.38),(0.005,0.134,1.30),(0.0,0.135,1.22),(-0.01,0.13,1.17)]]
neck=H('Neck').z
for P in paths:
    P=[Vector(q) for q in P]; seglen=[(P[i+1]-P[i]).length for i in range(len(P)-1)]; tot=sum(seglen)
    for v in me.vertices:
        best=None
        acc=0
        for i in range(len(P)-1):
            q,u=ipl(v.co,P[i],P[i+1]); u=min(1,max(0,u)); d=(v.co-(P[i]+(P[i+1]-P[i])*u)).length
            if best is None or d<best[0]: best=(d,(acc+u*seglen[i])/tot)
            acc+=seglen[i]
        d,s=best
        if d>0.028: continue
        ws=getw(v)
        if not ws: continue
        # only braid verts: currently head/neck weighted (not the body underneath)
        if ws.get('mixamorig:Head',0)+ws.get('mixamorig:Neck',0)<0.5 and s<0.6: continue
        k=ss((s-0.15)/0.85)          # 0 at root -> 1 at tip
        tgt={'mixamorig:Head':max(0,1-2*k),'mixamorig:Neck':1-abs(2*k-1),'mixamorig:Spine2':max(0,2*k-1)}
        tgt={n:w for n,w in tgt.items() if w>0}
        bl=ss((0.028-d)/0.008)
        new={n:w*(1-bl) for n,w in ws.items()}
        for n,w in tgt.items(): new[n]=new.get(n,0)+w*bl
        setw(v,new); c['braid']+=1
# 3 smoothing regions
reg=set()
for v in me.vertices:
    p=v.co
    for s in (1,-1):
        if (p-Vector((s*0.13,0.03,1.18))).length<0.09: reg.add(v.index)
    if 0.50<p.z<0.80 and abs(p.x)<0.08 and abs(p.y)<0.14: reg.add(v.index)
    if (p-Vector((0.146,-0.058,1.245))).length<0.05 or (p-Vector((-0.01,0.13,1.17))).length<0.05: reg.add(v.index)
bpy.context.view_layer.objects.active=o
for x in bpy.context.scene.objects: x.select_set(x==o)
for v in me.vertices: v.select=v.index in reg
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
me.use_paint_mask_vertex=True
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=8,expand=0.0)
me.use_paint_mask_vertex=False
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
c['smooth_region']=len(reg); c['unweighted']=sum(1 for v in me.vertices if not v.groups)
print('BLEND',json.dumps(c))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
