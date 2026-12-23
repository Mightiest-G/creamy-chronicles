# swap the packed base/normal images of the r2 materials in place: -- in out base.jpg normal.jpg
import bpy,sys
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for key,path,nc in (("base",a[2],False),("normal",a[3],True)):
    im=[i for i in bpy.data.images if i.users and (("normal" in i.name)==nc) and i.name.startswith("tripo_nude_") and i.name.endswith("_r2")]
    for i in im:
        i.unpack(method='REMOVE') if i.packed_file else None
        i.filepath=path; i.reload(); i.pack(); print("swapped",i.name,"<-",path)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
