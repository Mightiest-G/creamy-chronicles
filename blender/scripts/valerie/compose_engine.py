from PIL import Image,ImageDraw,ImageFont
P="/workspace/project2/tripo_nude/proof/"
F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",28); Fs=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",20)
a=Image.open("/tmp/f_front.png"); b=Image.open("/tmp/f_back.png")
c=Image.new("RGB",(1600,1800+60)); c.paste(a,(0,60)); c.paste(b,(0,960))
d=ImageDraw.Draw(c); d.rectangle((0,0,1600,60),fill=(30,32,36))
d.text((12,4),"three.js r169, game renderer + lights (ACES, sRGB, hemi 1.05, sun 1.35, fog) — temp test copy, NOT the game",fill="white",font=Fs)
d.text((12,30),"idle t=1.0 s, state_nude shown with the game's showState() rule",fill=(200,200,200),font=Fs)
for (x,y,t) in ((480,90,"BEFORE v12"),(900,90,"AFTER v15"),(470,990,"AFTER v15"),(880,990,"BEFORE v12")): d.text((x,y),t,fill=(255,230,120),font=F)
c.save(P+"engine_threejs_game_lighting.png"); print(c.size)
