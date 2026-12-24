# SPDX-License-Identifier: GPL-3.0-or-later
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
samp=int(sys.argv[1]);pct=int(sys.argv[2])
import json as J
from scene import *
import time
hall_lights();hall_cam();hall();S.cycles.samples=samp;S.render.resolution_percentage=pct
fr=[track(hall,i) for i in range(6)]
def show(k):
    for j,g in enumerate(fr):
        for o in g:o.hide_render=j!=k
show(0);bpy.context.view_layer.update();t=time.time()
S.render.filepath=OUT+'hall.png';bpy.ops.render.render(write_still=True);print('FULL',time.time()-t,flush=True)
geo={}
def bx(id,x0,x1,z0,z1,y,**k):
    a=proj(x0,y,z1);b=proj(x1,y,z0);geo[id]=dict(x=a[0],y=a[1],w=round(b[0]-a[0]),h=round(b[1]-a[1]),**k)
for i,cx in enumerate((-10.6,-8.4,-6.2)):
    bx(f'tank{i+1}',cx-1,cx+1,.1,7.6,-3.1);bx(f'g{i+1}',cx-.165,cx+.165,1.32,5.68,-3.34)
bx('motor',-3.9,.1,2.4,8.8,-1.5);bx('gear',1.6,4.1,2.3,7.6,-1.5);bx('gen',5.9,9.6,2.4,9.3,-1.5)
rots=dict(r1=(-4.45,-3.05,4.6,6.75),r2=(.55,1.62,4.3,6.95),r3=(4.12,5.1,4.5,6.8))
for id,(a,b,c,d) in rots.items():
    bx(id,a,b,c,d,-.4,n=6)
    if pct<100:continue
    g=geo[id];x0,y0,x1,y1=int(g['x']),int(g['y']),int(g['x']+g['w']),int(g['y']+g['h']);geo[id]=dict(x=x0,y=y0,w=x1-x0,h=y1-y0,n=6)
    S.render.use_border=True;S.render.use_crop_to_border=True
    S.render.border_min_x=x0/2400;S.render.border_max_x=x1/2400;S.render.border_min_y=1-y1/1350;S.render.border_max_y=1-y0/1350
    for k in range(1,6):show(k);S.render.filepath=OUT+f'hall_{id}_{k}.png';bpy.ops.render.render(write_still=True)
json.dump(geo,open(OUT+'hall.json','w'));print('DONE',time.time()-t)
