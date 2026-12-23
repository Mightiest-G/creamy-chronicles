import itertools,json,subprocess,sys,os,concurrent.futures as cf
B='/workspace/tools/blender-4.2.3-linux-x64/blender'; W='/workspace/project2/bianca_repair/work/'
clips=sys.argv[1].split(','); grid=json.loads(sys.argv[2]); OUTF=sys.argv[3]
jobs=[]
for c in clips:
    G=grid.get(c,grid); keys=list(G)
    for k,vals in enumerate(itertools.product(*[G[x] for x in keys])):
        d=dict(zip(keys,vals)); p={x:v for x,v in d.items() if x not in ('ox','oy','oz','olx','oly','olz')}
        p['O']=[d.get('ox',0),d.get('oy',0),d.get('oz',0)]; p['OL']=[d.get('olx',0),d.get('oly',0),d.get('olz',0)]
        jobs.append((c,k,p))
def run(j):
    c,k,p=j; bl=f'/tmp/tune/{c}_{k}.blend'
    subprocess.run([B,'-b','--python',W+'b16e_armfix.py','--',os.environ.get('BASE',W+'b16b.blend'),bl,json.dumps({c:p})],capture_output=True)
    env=dict(os.environ,CLIPS=c)
    r1=subprocess.run([B,'-b','--python',W+'t_selfcol.py','--',bl,f'/tmp/tune/{c}_{k}_s.json','3'],capture_output=True,text=True,env=env).stdout
    r2=subprocess.run([B,'-b','--python',W+'t_rifle.py','--',bl,f'/tmp/tune/{c}_{k}_r.json','3'],capture_output=True,text=True,env=env).stdout
    S=json.load(open(f'/tmp/tune/{c}_{k}_s.json'))[c]; R=json.load(open(f'/tmp/tune/{c}_{k}_r.json'))[c]
    os.remove(bl)
    return dict(clip=c,k=k,p=p,self_max=S['max_depth_mm'],self_n=S['penetrating_vert_frames'],hand_in=R['hand_in_body_max_mm'],rifle_in=R['rifle_in_body_max_mm'],rifle_n=R['rifle_in_body_verts'],lh=R['left_hand_to_rifle_max_mm'],worst=R.get('worst'),self_wf=S.get('worst_frame'))
with cf.ThreadPoolExecutor(int(os.environ.get('NP','4'))) as ex:
    with open(OUTF,'a') as fo:
        for r in ex.map(run,jobs):
            fo.write(json.dumps(r)+'\n'); fo.flush(); print(json.dumps(r),flush=True)
