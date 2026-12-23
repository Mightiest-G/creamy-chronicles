import bpy, os
from collections import Counter
bpy.ops.wm.open_mainfile(filepath=os.environ['BLEND'])
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; arm=bpy.data.objects['Armature']
names={g.index:g.name.replace('mixamorig:','') for g in me.vertex_groups}
def dom(v): 
    gs=sorted(((g.weight,names[g.group]) for g in v.groups),reverse=True); return ' '.join('%s%.2f'%(n,w) for w,n in gs[:3])
def ev():
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh(); c=[e.matrix_world@v.co for v in m.vertices]; e.to_mesh_clear(); return c
arm.animation_data.action=None; bpy.context.view_layer.update(); rest=ev()
arm.animation_data.action=bpy.data.actions[os.environ.get('CLIP','aim')]; bpy.context.scene.frame_set(int(os.environ.get('FR','62'))); po=ev()
st=[]
for e in me.data.edges:
    a,b=e.vertices; rl=(rest[a]-rest[b]).length; st.append(((po[a]-po[b]).length-rl,a,b))
st.sort(reverse=True)
cnt=Counter()
for g,a,b in st[:800]:
    va,vb=me.data.vertices[a],me.data.vertices[b]
    cnt[(dom(va).split()[0][:-4], dom(vb).split()[0][:-4])]+=1
print('PAIRS',cnt.most_common(12))
for g,a,b in st[:12]:
    print('%.1fmm'%(g*1000), [round(x,3) for x in rest[a]], dom(me.data.vertices[a]),'|',[round(x,3) for x in rest[b]], dom(me.data.vertices[b]))
