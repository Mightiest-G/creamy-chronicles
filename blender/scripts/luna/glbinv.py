import json,struct,sys,glob,os
def imgdim(d):
    if d[:8]==b'\x89PNG\r\n\x1a\n': return struct.unpack('>II',d[16:24])
    if d[:2]==b'\xff\xd8':
        i=2
        while i<len(d):
            if d[i]!=0xFF: i+=1; continue
            m=d[i+1]
            if m in (0xC0,0xC1,0xC2): h,w=struct.unpack('>HH',d[i+5:i+9]); return (w,h)
            L=struct.unpack('>H',d[i+2:i+4])[0]; i+=2+L
    if d[:4]==b'RIFF': return ('webp',)
    return None
def info(p):
    b=open(p,'rb').read()
    L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L])
    off=20+L; bl=struct.unpack('<I',b[off:off+4])[0]; bin_=b[off+8:off+8+bl]
    tris=0; mn=[1e9]*3; mx=[-1e9]*3; nv=0
    for m in j.get('meshes',[]):
        for pr in m['primitives']:
            a=j['accessors'][pr['attributes']['POSITION']]; nv+=a['count']
            tris+= j['accessors'][pr['indices']]['count']//3 if 'indices' in pr else a['count']//3
            for k in range(3): mn[k]=min(mn[k],a['min'][k]); mx[k]=max(mx[k],a['max'][k])
    ims=[]
    for im in j.get('images',[]):
        bv=j['bufferViews'][im['bufferView']]; d=bin_[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
        ims.append('%s:%s'%(imgdim(d), round(bv['byteLength']/1e6,1)))
    sk=[len(s['joints']) for s in j.get('skins',[])]
    print(os.path.basename(p), round(os.path.getsize(p)/1e6,1),'MB tris',tris,'verts',nv,'meshes',len(j.get('meshes',[])),'mats',len(j.get('materials',[])),'skin',sk,'anims',len(j.get('animations',[])),'H(meshY)',round(mx[1]-mn[1],3),'W',round(mx[0]-mn[0],3),'D',round(mx[2]-mn[2],3),'imgs',ims)
for p in sorted(glob.glob('/workspace/drive_nov24/ex/Creamy-*/*/*.glb')): info(p)
