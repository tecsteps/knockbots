"""Cycles reference EXR -> PNG through the engine's AgX and grade, to compare with a screenshot.
    ../tools/blender.sh tools/bake/reference_png.py REF.exr OUT.png [exposure contrast saturation vignette]
Engine side: node test/shot.mjs OUT.png volt/ronin/testbay shot=140 hud=0 empty=1 cam=0,2.28,7,0,1.23,0,28.6 size=1280x720
Keep the curve equal to src/render/tonemap.h."""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
EXP, CON, SAT, VIG = [float(v) for v in a[2:6]] if len(a) >= 6 else (1.1, 1.1, 1.02, .22)
i=bpy.data.images.load(a[0]); i.colorspace_settings.name='Non-Color'; w,h=i.size; p=np.empty(w*h*4,'f4'); i.pixels.foreach_get(p); c=p.reshape(h,w,4)[::-1,:,:3].astype('f8')
yy,xx=np.mgrid[0:h,0:w]; qx=(xx+.5)/w-.5; qy=((yy+.5)/h-.5)*.82; t=np.clip(((qx*qx+qy*qy)*2.1-.12)/.5,0,1); c=c*(1-VIG*(t*t*(3-2*t)))[...,None]
c=c*EXP; c=.18*np.maximum(c/.18,1e-6)**CON
A=np.array([[0.842479062253094,0.0784335999999992,0.0792237451477643],[0.0423282422610123,0.878468636469772,0.0791661274605434],[0.0423756549057051,0.0784336,0.879142973793104]])
B=np.array([[1.19687900512017,-0.0980208811401368,-0.0990297440797205],[-0.0528968517574562,1.15190312990417,-0.0989611768448433],[-0.0529716355144438,-0.0980434501171241,1.15107367264116]])
c=c@A.T; c=np.clip((np.log2(np.maximum(c,1e-10))+12.47393)/16.5,0,1); x2=c*c;x4=x2*x2
c=15.5*x4*x2-40.14*x4*c+31.96*x4-6.868*x2*c+.4298*x2+.1191*c-.00232; c=np.maximum(c,0)**1.1; l=(c@[.2126,.7152,.0722])[...,None]; c=l+SAT*1.16*(c-l); c=np.clip(c@B.T,0,1)
q=np.ones((h,w,4),'f4'); q[...,:3]=c[::-1]; o=bpy.data.images.new('o',w,h); o.colorspace_settings.name='Non-Color'; o.pixels.foreach_set(q.ravel()); o.filepath_raw=a[1]; o.file_format='PNG'; o.save()
