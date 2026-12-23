# close-up of body vertex vi at clip/frame: -- blend clip frame vi prefix dist
import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
from mathutils import Vector
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]; body=bpy.data.objects["state_nude"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=not (o.name in ("state_nude","prop_story_rifle"))
sc=rh.setup(24,(600,600)); arm.animation_data.action=bpy.data.actions[a[1]]; sc.frame_set(int(a[2]))
dg=bpy.context.evaluated_depsgraph_get(); be=body.evaluated_get(dg); m=be.to_mesh(); c=be.matrix_world@m.vertices[int(a[3])].co; be.to_mesh_clear()
print("CENTER",c)
for n,d in {"f":(0,-1,0.15),"r":(-1,-0.3,0.2),"t":(-0.2,-0.3,1),"u":(-0.3,-0.6,-0.6)}.items():
    rh.shot(f"{a[4]}_{n}.png",c,d,float(a[5]),lens=50)
