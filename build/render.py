# SPDX-License-Identifier: GPL-3.0-or-later
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sheet=sys.argv[1];samp=int(sys.argv[2]);test=len(sys.argv)>3
from scene import *
import time
lights();camera();build(sheet);S.cycles.samples=samp
cs=[c for c in controls if c['sheet']==sheet];st={}
for c in cs:
    n=6 if c['kind']=='wheel' else 2;st[c['id']]=[track(KF[c['kind']],c,i) for i in range(n)]
    for k in range(n):
        for o in st[c['id']][k]:o.hide_render=k!=0
bpy.context.view_layer.update()
if test:S.render.resolution_percentage=int(sys.argv[3])
nur=os.environ.get('NUR','').split(',') if os.environ.get('NUR') else None
S.render.filepath=OUT+sheet+'.png';t=time.time()
if not nur:bpy.ops.render.render(write_still=True)
print('FULL',sheet,time.time()-t,flush=True)
geo={}
for m in meters:
    if m['sheet']==sheet:
        a=proj(m['x'],-.18,m['z']);b=proj(m['x']+m['r']*.85,-.18,m['z']);geo[m['id']]=dict(x=a[0],y=a[1],r=round(b[0]-a[0],1))
for p in parts:
    if p['sheet']==sheet:
        a=proj(p['x']-p['w'],-1,p['z']+p['h']);b=proj(p['x']+p['w'],-1,p['z']-p['h']);geo[p['id']]=dict(x=a[0],y=a[1],w=round(b[0]-a[0]),h=round(b[1]-a[1]))
EXT=dict(lamp=(1.9,1.9,1.9),pistol=(1.5,1.5,1.35),knife=(1.55,2.6,1.65),wheel=(1.35,1.35,1.35),contactor=(1.6,2.1,1.85),relay=(1.8,1.25,1.15))
for c in cs:
    e=EXT[c['kind']];s=c.get('s',1)*(c.get('r',1) if c['kind']=='wheel' else 1)
    a=proj(c['x']-e[0]*s,-.4,c['z']+e[1]*s);b=proj(c['x']+e[0]*s,-.4,c['z']-e[2]*s)
    x0,y0,x1,y1=[int(v) for v in(a[0],a[1],b[0],b[1])];geo[c['id']]=dict(x=x0,y=y0,w=x1-x0,h=y1-y0,n=len(st[c['id']]))
    if (test and len(sys.argv)<5) or (nur and c['id'] not in nur):continue
    S.render.use_border=True;S.render.use_crop_to_border=True
    S.render.border_min_x=x0/2400;S.render.border_max_x=x1/2400;S.render.border_min_y=1-y1/1350;S.render.border_max_y=1-y0/1350
    for k in range(1,len(st[c['id']])):
        for j,g in enumerate(st[c['id']]):
            for o in g:o.hide_render=j!=k
        S.render.filepath=OUT+f'{sheet}_{c["id"]}_{k}.png';bpy.ops.render.render(write_still=True)
    for j,g in enumerate(st[c['id']]):
        for o in g:o.hide_render=j!=0
print('DONE',time.time()-t)
json.dump(geo,open(OUT+sheet+'.json','w'))
