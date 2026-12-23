import os, glob
from PIL import Image, ImageDraw
B='/workspace/project2/cast300k/luna/preview/'; V=B+'vm/'; os.makedirs(V,exist_ok=True)
I=B+'ingame_r4/'; I3=B+'ingame_r3/'
ST=['intact','damaged','underwear','nude']
def save(im,name,maxkb=290):
    q=85
    while True:
        im.save(V+name,'JPEG',quality=q,optimize=True)
        if os.path.getsize(V+name)<maxkb*1024 or q<=35: break
        q-=5
    if os.path.getsize(V+name)>=300*1024:
        im=im.resize((im.size[0]*3//4,im.size[1]*3//4)); return save(im,name,maxkb)
    print(name,os.path.getsize(V+name)//1024,'KB',im.size,'q',q)
def grid(items,cols,w,h,title):
    hh=22; items=[(f,l) for f,l in items if os.path.exists(f)]; rows=(len(items)+cols-1)//cols
    W=Image.new('RGB',(cols*w,rows*(h+hh)+26),(20,20,24)); d=ImageDraw.Draw(W); d.text((6,6),title,fill=(240,240,240))
    for i,(f,lab) in enumerate(items):
        x=(i%cols)*w; y=26+(i//cols)*(h+hh)
        im=Image.open(f).convert('RGB')
        if im.size[0]!=im.size[1]: im=im.crop(((im.size[0]-im.size[1])//2,0,(im.size[0]+im.size[1])//2,im.size[1]))
        W.paste(im.resize((w,h)),(x,y+hh)); d.text((x+4,y+5),lab,fill=(200,220,255))
    return W
for s in ST:
    K=B+'blender_r4/'+s+'/'
    save(grid([(I+'%s_%s_%s.png'%(s,p,v),'%s %s'%(p,v)) for p in ['idle','walk','aim'] for v in ['front','back','side']],3,330,330,'Luna %s r4 - in-game (idle/walk/aim x front/back/side), baked rifle'%s),'r4_luna_%s_ingame_full.jpg'%s)
    save(grid([(I+'%s_%s_%s.png'%(s,p,v),'%s %s'%(p,v)) for p in ['idle','aim'] for v in ['hands','uar_tight','crotch_tight']],3,330,330,'Luna %s r4 - in-game tight (hands+rifle, R armpit, hips)'%s),'r4_luna_%s_ingame_tight.jpg'%s)
    save(grid([(K+'%s_full_%s.png'%(p,v),'%s %s'%(p,v)) for p in ['rest','idle','walk','aim'] for v in ['front','back','side']],6,280,280,'Luna %s r4 - Blender (rest/idle/walk/aim x front/back/side)'%s),'r4_luna_%s_blender_full.jpg'%s)
    save(grid([(K+'aim_%s.png'%v,'aim %s'%v) for v in ['tight_front','tight_side','tight_lside','tight_top','tight_34','tight_34l']]+[(K+'idle_%s.png'%v,'idle %s'%v) for v in ['tight_front','tight_side']],4,300,300,'Luna %s r4 - Blender VM-style aim-tight: rifle, both hands, head (+ idle)'%s),'r4_luna_%s_blender_aimtight.jpg'%s)
    save(grid([(K+'%s_%s.png'%(p,v),'%s %s'%(p,v)) for p in ['aim','idle'] for v in ['hips_front','hips_back','hips_rside','hips_lside']],4,300,300,'Luna %s r4 - Blender hip close-ups (aim, idle)'%s),'r4_luna_%s_blender_hips.jpg'%s)
    save(grid([(K+'%s_%s.png'%(p,v),'%s %s'%(p,v)) for p in ['rest','aim'] for v in ['armpitL_front','armpitR_front','armpitR_side','armpitL_side','handL','handR']],6,260,260,'Luna %s r4 - Blender tight: armpits/flanks, hands'%s),'r4_luna_%s_blender_tight.jpg'%s)
    save(grid([(K+'%s_cap%d.png'%(p,i),'%s cap%d'%(p,i)) for p in ['rest','aim'] for i in range(1,7)],6,260,260,'Luna %s r4 - Blender: arm/body separation cap close-ups, largest first'%s),'r4_luna_%s_blender_caps.jpg'%s)

for s in ST:
    K=B+'blender_r4/'+s+'/'; K3=B+'blender_r3/'+s+'/'
    save(grid([(K+'aim_%s.png'%v,'aim %s'%v) for v in ['sight_face','sight_rside','sight_top','tight_front','tight_side','tight_34']]+[(K+'%s_sight_face.png'%p,'%s sight_face'%p) for p in ['idle','walk']],4,300,300,'Luna %s r4 - sight-line close-ups: stock seated outboard on the shoulder, face clear'%s),'r4_luna_%s_sightline.jpg'%s)
    save(grid([(K3+'aim_%s.png'%v,'BEFORE r3 aim %s'%v) for v in ['tight_front','tight_side','tight_34l']]+[(K+'aim_%s.png'%v,'AFTER r4 aim %s'%v) for v in ['tight_front','tight_side','tight_34l']]+[(K3+'walk_%s.png'%v,'BEFORE r3 walk %s'%v) for v in ['full_side','tight_side','tight_top']]+[(K+'walk_%s.png'%v,'AFTER r4 walk %s'%v) for v in ['full_side','tight_side','tight_top']],6,260,260,'Luna %s before (r3) / after (r4): aim stock + walk carry'%s),'r4_luna_%s_before_after.jpg'%s)
for s in ['underwear','nude']:
    K=B+'blender_r4/'+s+'/'; K3=B+'blender_r3/'+s+'/'
    save(grid([(K3+'aim_%s.png'%v,'BEFORE r3 %s'%v) for v in ['armpitL_front','armpitL_side','tight_34l','tight_lside']]+[(K+'aim_%s.png'%v,'AFTER r4 %s'%v) for v in ['armpitL_front','armpitL_side','tight_34l','tight_lside']],4,300,300,'Luna %s L shoulder/armpit in aim: before (r3) / after (r4: rigid flank + cap weights + cap normals)'%s),'r4_luna_%s_shoulder_before_after.jpg'%s)
items=[]
for s in ST:
    K=B+'blender_r4/'+s+'/'
    items+= [(I+'%s_aim_front.png'%s,'%s aim front (game)'%s),(I+'%s_aim_side.png'%s,'%s aim side (game)'%s),(I+'%s_idle_side.png'%s,'%s idle side (game)'%s),(K+'aim_tight_side.png','%s aim tight (Blender)'%s),(K+'aim_hips_rside.png','%s aim R hip (Blender)'%s)]
save(grid(items,5,300,300,'Luna r4 overview: intact / damaged / underwear / nude - baked rifle, stock at shoulder, support hand on handguard'),'luna_OVERVIEW_best.jpg')
