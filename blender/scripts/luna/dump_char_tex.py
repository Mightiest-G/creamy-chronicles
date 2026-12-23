# dump the character material's base/rm/normal images of a GLB to PNGs: dump_char_tex.py IN.glb OUTDIR
import sys,json,struct,io,os
from PIL import Image
b=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n; bl=struct.unpack('<I',b[o:o+4])[0]; bin_=b[o+8:o+8+bl]
os.makedirs(sys.argv[2],exist_ok=True)
mi=[i for i,m in enumerate(j['materials']) if 'rifle' not in m.get('name','').lower()][0]; m=j['materials'][mi]; pb=m['pbrMetallicRoughness']
src=lambda t: j['textures'][t['index']]['source']
for k,t in (('basecolor',pb['baseColorTexture']),('rm',pb.get('metallicRoughnessTexture')),('normal',m.get('normalTexture'))):
    if not t: continue
    im=j['images'][src(t)]; bv=j['bufferViews'][im['bufferView']]
    I=Image.open(io.BytesIO(bin_[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB'); I.save(os.path.join(sys.argv[2],k+'.png')); print(k,I.size)
