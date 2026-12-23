# render one frame per clip: -- blend prefix [states]
import bpy,sys,math; sys.path.insert(0,"/workspace/project2/tripo_nude/work"); import rh
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm=bpy.data.objects["Valerie_Rig"]; show=a[2].split(",") if len(a)>2 else ["state_nude"]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=not (o.name in show or o.name=="prop_story_rifle")
sc=rh.setup(16,(600,800))
FR={"idle":30,"walk":12,"run":8,"aim":60,"fire":4}
views=a[3].split(",") if len(a)>3 else ["q","b"]
for clip,f in FR.items():
    arm.animation_data.action=bpy.data.actions[clip]; sc.frame_set(f)
    hip=arm.matrix_world@arm.pose.bones["mixamorig:Hips"].head
    for v in views:
        d={"q":(0.8,-1,0.25),"b":(-0.7,1,0.25),"f":(0,-1,0.1),"s":(1,0,0.1)}[v]
        rh.shot(f"{a[1]}_{clip}_{v}.png",(hip.x,hip.y,1.0),d,2.5,lens=50)
