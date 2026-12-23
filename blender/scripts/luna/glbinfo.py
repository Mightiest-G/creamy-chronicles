import json,struct,sys
def info(p):
    b=open(p,'rb').read()
    L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L])
    tris=0
    for m in j.get('meshes',[]):
        for pr in m['primitives']:
            if 'indices' in pr: tris+=j['accessors'][pr['indices']]['count']//3
            else: tris+=j['accessors'][pr['attributes']['POSITION']]['count']//3
    pos=[]
    for m in j.get('meshes',[]):
        for pr in m['primitives']:
            a=j['accessors'][pr['attributes']['POSITION']]; pos.append((a.get('min'),a.get('max')))
    skins=[len(s['joints']) for s in j.get('skins',[])]
    jn=[]
    for s in j.get('skins',[])[:1]:
        jn=[j['nodes'][i].get('name') for i in s['joints']]
    anims=[(a.get('name'),len(a['channels'])) for a in j.get('animations',[])]
    imgs=[(im.get('name'),im.get('mimeType'), j['bufferViews'][im['bufferView']]['byteLength'] if 'bufferView' in im else im.get('uri')) for im in j.get('images',[])]
    names=[n.get('name') for n in j['nodes'] if 'mesh' in n]
    other=[n.get('name') for n in j['nodes'] if 'mesh' not in n and 'skin' not in n][:0]
    print(p.split('/')[-1], 'tris',tris,'meshes',names,'skins',skins,'anims',anims)
    print('  pos', pos[:3]); print('  imgs', imgs)
    print('  joints', jn[:80])
    print('  extUsed', j.get('extensionsUsed'), 'morph', [len(pr.get('targets',[])) for m in j['meshes'] for pr in m['primitives']][:4])
for p in sys.argv[1:]: info(p)
