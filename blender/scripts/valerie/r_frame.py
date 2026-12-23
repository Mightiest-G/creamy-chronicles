# -- blend clip frame prefix cx,cy,cz dist views(name:dx,dy,dz;...) [hide_rifle]
import bpy,sys; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=not (o.name in ("state_nude","prop_story_rifle"))
sc=rh.setup(16,(700,700)); arm.animation_data.action=bpy.data.actions[a[1]]; sc.frame_set(int(a[2]))
c=[float(x) for x in a[4].split(",")]; dist=float(a[5])
for v in a[6].split(";"):
    n,d=v.split(":"); d=[float(x) for x in d.split(",")]
    rh.shot(f"{a[3]}_{n}.png",c,d,dist,lens=50)
