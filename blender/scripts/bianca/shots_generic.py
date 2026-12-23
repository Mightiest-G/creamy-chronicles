# usage: blender -b --python shots_generic.py -- file.blend objname prefix
import bpy,sys; sys.path.insert(0,'/workspace/project2/bianca_repair/work'); import rlib
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=(o.name!=a[1])
b=bpy.data.objects[a[1]]; rlib.setup()
if len(a)<4 or a[3]!='tex': rlib.set_clay(b)
P=a[2]
S=dict(face=((0.0,-0.05,1.52),(0,-0.55,0.02),70),face34=((0.0,-0.05,1.52),(-0.35,-0.45,0.02),70),
 pubis=((0.0,-0.05,0.80),(0,-0.55,-0.05),70),pubis_low=((0.0,0.0,0.76),(0,-0.35,-0.35),60),
 under=((0.0,-0.03,0.70),(0,-0.12,-0.6),45),under_front=((0.0,-0.06,0.76),(0,-0.45,-0.30),55),side_crotch=((0.0,-0.03,0.74),(-0.6,-0.05,-0.05),50),
 full=((0,0,0.83),(0,-3.0,0.1),50),fullback=((0,0,0.83),(0,3.0,0.1),50),fullside=((0,0,0.83),(-3.0,0,0.1),50),forearmR=((-0.24,-0.02,0.95),(-0.35,-0.35,0.05),60),
 cr_front=((0.0,-0.08,0.77),(0,-0.40,0.02),70),cr_low=((0.0,-0.075,0.76),(0,-0.32,-0.22),70),cr_under=((0.0,-0.04,0.72),(0.0,-0.10,-0.40),60),cr_34=((0.0,-0.075,0.76),(-0.28,-0.28,-0.12),70),anus=((0.0,0.035,0.58),(0.0,0.20,-0.35),60),eyes=((0.037,-0.07,1.505),(0.12,-0.30,0.0),70),
 back_low=((0.0,0.05,0.80),(0,0.35,-0.40),60),
 shoulderR=((-0.17,-0.02,1.33),(-0.25,-0.5,0.05),70),handR=((-0.27,0.0,0.85),(-0.45,-0.25,0.0),70),handL=((0.27,0.0,0.85),(0.45,-0.25,0.0),70))
only=a[4].split(',') if len(a)>4 else list(S)
for k in only:
    t,off,l=S[k]; rlib.shot(P+k+'.png',t,off,lens=l)
