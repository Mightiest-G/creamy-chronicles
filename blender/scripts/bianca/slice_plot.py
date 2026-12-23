import bpy,sys
import json
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0]); o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
out=[]
ZS=[float(x) for x in A[2].split(',')] if len(A)>2 else [0.66,0.74,0.82]
for k,z in enumerate(ZS):
    for e in me.edges:
        a=me.vertices[e.vertices[0]].co; b=me.vertices[e.vertices[1]].co
        if (a.z-z)*(b.z-z)<0:
            t=(z-a.z)/(b.z-a.z); p=a+(b-a)*t
            arm=any(('Hand' in VG[g.group] or 'Arm' in VG[g.group]) for g in me.vertices[e.vertices[0]].groups if g.weight>0.3)
            out.append((k,p.x,p.y,int(arm)))
json.dump(out,open(A[1],'w'))
