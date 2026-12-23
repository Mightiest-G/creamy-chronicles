import sys,json
d=json.load(open(sys.argv[1]))
for n,o in d.items():
    print(n)
    for c in ['walk','run','aim','fire']: print(' ',c,{k.replace('_min_mm','_mm'):v[0] if v[0]==v[1] else v for k,v in o[c].items() if k.startswith(('head','torso')) and k.endswith(('_in','_min_mm'))})
