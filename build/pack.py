# SPDX-License-Identifier: GPL-3.0-or-later
import json,sys,os,glob
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,'build')
from spec import *
from PIL import Image,ImageFilter,ImageDraw
geo={};tot=0
for s in('tafel','omf','rel','hf','hall'):
    if not os.path.exists(f'out/{s}.json'):continue
    geo[s]=json.load(open(f'out/{s}.json'));Image.open(f'out/{s}.png').convert('RGB').save(f'docs/img/{s}.webp',quality=86,method=6)
    for id,g in geo[s].items():
        for k in range(1,g.get('n',0)):
            im=Image.open(f'out/{s}_{id}_{k}.png').convert('RGB');w,h=im.size;F=7 if s!='hall' else 3;g['w'],g['h']=w,h
            m=Image.new('L',(w,h),0);ImageDraw.Draw(m).rectangle([F*2,F*2,w-1-F*2,h-1-F*2],fill=255);im.putalpha(m.filter(ImageFilter.GaussianBlur(F)))
            im.save(f'docs/img/{s}_{id}_{k}.webp',quality=84,method=6)
ms=[{k:m[k] for k in('id','min','max','mark') if m.get(k) is not None}|({'log':m['log']} if m.get('log') else {}) for m in meters]
sw=[c['id'] for c in controls if c['kind'] in('pistol','knife')];wh=[c['id'] for c in controls if c['kind']=='wheel']
open('docs/geo.js','w').write('// erzeugt von build/pack.py: Positionen in den Bildern (2400 x 1350) und Skalen\nconst GEO='+json.dumps(dict(geo=geo,meters=ms,switches=sw,wheels=wh),ensure_ascii=False)+';\n')
json.dump(dict(meters=ms,switches=sw,wheels=wh,extra=['key','k1','k2','c1','c2','c3','c4','rl','lg_motor','lr_motor','l_oil','l_wat','l_air']),open('docs/tags.json','w'),indent=1)
print(list(geo),sum(os.path.getsize(f) for f in glob.glob('docs/img/*'))//1024,'KB',len(glob.glob('docs/img/*')))
