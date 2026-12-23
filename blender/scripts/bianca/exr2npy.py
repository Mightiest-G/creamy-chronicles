import bpy,sys,numpy as np
A=sys.argv[sys.argv.index('--')+1:]
im=bpy.data.images.load(A[0]); w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a)
np.save(A[1],a.reshape(h,w,4)[::-1].copy()); print('OK',w,h)
