import bpy,sys; sys.path.insert(0,'/workspace/project2/bianca_repair/work'); import rlib
bpy.ops.wm.open_mainfile(filepath='/workspace/project2/bianca_repair/work/b2_src_scaled.blend')
b=bpy.data.objects['BiancaBody']; rlib.setup(); rlib.set_clay(b)
P='/workspace/project2/bianca_repair/work/prev/src_'
import os; os.makedirs('/workspace/project2/bianca_repair/work/prev',exist_ok=True)
zs=[v.co.z for v in b.data.vertices]
rlib.shot(P+'full.png',(0,0,0.83),(0,-3.0,0.1),lens=50,res=(500,900))
rlib.shot(P+'face.png',(0.0,-0.05,1.52),(0,-0.55,0.02),lens=70)
rlib.shot(P+'pubis.png',(0.0,-0.05,0.80),(0,-0.55,-0.05),lens=70)
rlib.shot(P+'pubis_low.png',(0.0,0.0,0.76),(0,-0.35,-0.35),lens=60)
rlib.shot(P+'shoulderR.png',(-0.17,-0.02,1.33),(-0.25,-0.5,0.05),lens=70)
rlib.shot(P+'handR.png',(-0.27,0.0,0.85),(-0.45,-0.25,0.0),lens=70)
rlib.shot(P+'handL.png',(0.27,0.0,0.85),(0.45,-0.25,0.0),lens=70)
