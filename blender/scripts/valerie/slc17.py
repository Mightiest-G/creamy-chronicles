import numpy as np, trimesh, sys
sys.argv=[sys.argv[0]]
import slc
d=np.load("dump.npz"); f=np.load("dump_v17f.npz")
F=f['F'][f['M']<=2]  # body skin mats only
M=trimesh.Trimesh(d['V'],F,process=False)
for z in np.arange(0.02,1.66,0.05):
    print(f"z={z:.2f}", "  ".join(f"[c({c[0]:+.3f},{c[1]:+.3f}) x{a:+.3f}..{b:+.3f} y{e:+.3f}..{ff:+.3f} A{A*1e4:.0f}]" for c,a,b,e,ff,A in slc.slice_(z,M) if A>1e-4))
