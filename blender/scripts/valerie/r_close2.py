# idle stock/breast close-up at a world centre: -- blend clip frame cx,cy,cz prefix dist
import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=not (o.name in ("state_nude","prop_story_rifle"))
sc=rh.setup(48,(700,700)); arm.animation_data.action=bpy.data.actions[a[1]]; sc.frame_set(int(a[2]))
c=[float(x) for x in a[3].split(",")]
for n,d in {"side":(-1,-0.3,0.2),"top":(-0.2,-0.3,1)}.items(): rh.shot(f"{a[4]}_{n}.png",c,d,float(a[5]),lens=50)
