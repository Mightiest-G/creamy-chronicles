import bpy,sys
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
print("OBJS",[(o.name,o.type) for o in bpy.data.objects]); print("ACTS",[x.name for x in bpy.data.actions])
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; arm.name="Valerie_Rig"
# R3: morph-weight channels import as separate shape-key actions ("<clip>_state_nude_tripo_mesh"), and the animated
# node becomes an EMPTY "state_nude" with the mesh as child -> keep bone actions as the clip names, mesh named state_nude
for act in bpy.data.actions:
    for n in ("idle","walk","run","aim","fire"):
        if act.name.startswith(n) and act.name.endswith("_Valerie_Rig"): act.name=n
e=bpy.data.objects.get("state_nude")
if e and e.type=='EMPTY':
    kids=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith("state_nude_")]
    if kids: e.name="state_nude_node"; kids[0].name="state_nude"
if not arm.animation_data: arm.animation_data_create()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
