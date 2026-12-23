import os
from PIL import Image, ImageDraw
B='/workspace/project2/cast300k/luna/preview/'; V=B+'vm/'; os.makedirs(V,exist_ok=True)
ST=['intact','damaged','underwear','nude']; P=['rest','idle','walk','aim']
def save(im,name,maxkb=290):
    q=85
    while True:
        im.save(V+name,'JPEG',quality=q,optimize=True)
        if os.path.getsize(V+name)<maxkb*1024 or q<=40: break
        q-=5
    print(name,os.path.getsize(V+name)//1024,'KB',im.size,'q',q)
def grid(items,cols,w,h,title):
    hh=22; rows=(len(items)+cols-1)//cols
    W=Image.new('RGB',(cols*w,rows*(h+hh)+26),(20,20,24)); d=ImageDraw.Draw(W); d.text((6,6),title,fill=(240,240,240))
    for i,(f,lab) in enumerate(items):
        x=(i%cols)*w; y=26+(i//cols)*(h+hh)
        im=Image.open(f).convert('RGB'); 
        if im.size[0]!=im.size[1]: im=im.crop(((im.size[0]-im.size[1])//2,0,(im.size[0]+im.size[1])//2,im.size[1]))
        W.paste(im.resize((w,h)),(x,y+hh)); d.text((x+4,y+5),lab,fill=(200,220,255))
    return W
for s in ST:
    I=B+'ingame/'; K=B+'blender/'+s+'/'
    save(grid([(I+'%s_%s_%s.png'%(s,p,v),'%s %s'%(p,v)) for p in P for v in ['front','back','side']],6,300,300,'Luna %s - in-game (rest/idle/walk/aim x front/back/side)'%s),'luna_%s_ingame_full.jpg'%s)
    save(grid([(I+'%s_%s_%s.png'%(s,p,v),'%s %s'%(p,v)) for p in ['rest','aim'] for v in ['underarm','ual_tight','uar_tight','hands','crotch_tight']],5,300,300,'Luna %s - in-game tight (underarm, L/R armpit, hands, crotch)'%s),'luna_%s_ingame_tight.jpg'%s)
    save(grid([(K+'%s_full_%s.png'%(p,v),'%s %s'%(p,v)) for p in P for v in ['front','back','side']],6,300,300,'Luna %s - Blender (rest/idle/walk/aim x front/back/side)'%s),'luna_%s_blender_full.jpg'%s)
    T=['armpitL_front','armpitR_front','armpitR_side','handL','handR','crotch_front','crotch_back','crotch_below']
    save(grid([(K+'%s_%s.png'%(p,v),'%s %s'%(p,v)) for p in ['rest','aim'] for v in T],8,260,260,'Luna %s - Blender tight: armpits (R side = sleeve crease), hands, crotch'%s),'luna_%s_blender_tight.jpg'%s)
    save(grid([(K+'%s_cap%d.png'%(p,i),'%s cap%d'%(p,i)) for p in ['rest','aim'] for i in range(1,7)],6,300,300,'Luna %s - Blender: arm/body separation cap closeups (the closed-hole spots), largest first'%s),'luna_%s_blender_caps.jpg'%s)
items=[]
for s in ST:
    for p,v in [('rest','front'),('rest','back'),('rest','side'),('aim','front'),('aim','side')]: items.append((B+'ingame/%s_%s_%s.png'%(s,p,v),'%s %s %s'%(s,p,v)))
save(grid(items,5,300,300,'Luna overview (in-game): intact / damaged / underwear / nude'),'luna_OVERVIEW_best.jpg')
