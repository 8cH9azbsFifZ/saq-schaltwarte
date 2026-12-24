# SPDX-License-Identifier: GPL-3.0-or-later
import os,sys,math,glob,json,base64
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,'build');os.makedirs('tex',exist_ok=True)
from spec import *
from playwright.sync_api import sync_playwright
ff=''
for w in (500,600,700):
    p=glob.glob(f'node_modules/@fontsource/sofia-sans-condensed/files/sofia-sans-condensed-latin-{w}-normal.woff2')[0]
    q=glob.glob(f'node_modules/@fontsource/sofia-sans-condensed/files/sofia-sans-condensed-latin-ext-{w}-normal.woff2')[0]
    ff+=f"@font-face{{font-family:S;font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(open(p,'rb').read()).decode()})}}"
def dial(m):
    S=500;px,py=0,230;ra=500 # Drehpunkt unter der Mitte, Skalenradius
    P=lambda f,r:(px+r*math.sin(math.radians(-A+2*A*f)),py-r*math.cos(math.radians(-A+2*A*f)))
    o=[]
    def tick(v,r2,w): 
        a=P(frac(m,v),ra);b=P(frac(m,v),r2);o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" stroke-width="{w}"/>')
    if m.get('ticks'): maj=m['ticks'];mi=m['minor']
    else:
        n=round((m['max']-m['min'])/m['step']);maj=[m['min']+i*m['step'] for i in range(n+1)]
        mi=[a+m['step']*j/m['sub'] for a in maj[:-1] for j in range(1,m['sub'])]
    for v in mi: tick(v,ra+22,5)
    for v in maj: tick(v,ra+40,10)
    a=P(0,ra);b=P(1,ra)
    o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}A{ra} {ra} 0 0 1 {b[0]:.1f} {b[1]:.1f}" stroke-width="6" fill="none"/>')
    if m['mark'] is not None:
        f=frac(m,m['mark']);a=P(f,ra+48);b=P(f-.022,ra+92);c=P(f+.022,ra+92)
        o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}L{c[0]:.1f} {c[1]:.1f}Z" fill="#b3201a" stroke="none"/>')
    for v in maj:
        if m['id']=='ia' and v in(5,30,75,150): continue
        t=P(frac(m,v),ra-52);s=f'{v:g}'.replace('-','−')
        o.append(f'<text x="{t[0]:.1f}" y="{t[1]+26:.1f}" font-size="{84 if len(s)<4 else 66}" font-weight="600">{s}</text>')
    o.append(f'<text x="0" y="40" font-size="66" font-weight="700" letter-spacing="3">{m["unit"]}</text>')
    o.append('<text x="0" y="385" font-size="36" font-weight="500" letter-spacing="2">SAQ GRIMETON</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-500 -500 1000 1000" width="640" height="640" text-anchor="middle" font-family="S" stroke="#17140f" fill="none"><rect x="-500" y="-500" width="1000" height="1000" fill="#efe9d8" stroke="none"/>'+''.join(o).replace('<text','<text stroke="none" fill="#17140f"')+'</svg>'
def plate(t):
    w=max(2.2,min(3.5,len(t)*.165+.5)) if len(t)<20 else len(t)*.18+.7
    return w,f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*200:.0f}" height="96"><rect width="100%" height="100%" fill="#fff"/><text x="50%" y="66" font-family="S" font-weight="700" font-size="52" letter-spacing="3" text-anchor="middle" textLength="{min(w*200-44,len(t)*30):.0f}" lengthAdjust="spacingAndGlyphs">{t}</text></svg>'
W={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME') or None,args=['--no-sandbox']);g=b.new_page(viewport={'width':1300,'height':800})
    g.set_content(f'<style>{ff}*{{margin:0}}svg{{display:block}}</style><div id=d></div>')
    def shot(svg,fn):
        g.evaluate('s=>{d.innerHTML=s;return document.fonts.ready}',svg);g.locator('svg').screenshot(path=fn)
    g.evaluate('()=>Promise.all([500,600,700].map(w=>document.fonts.load(w+" 20px S","ÄÖ1")))')
    for m in meters: shot(dial(m),f'tex/d_{m["id"]}.png')
    for t in {m['plate'] for m in meters+controls if m.get('plate')}|{x for v in titles.values() for x in v}|{'TANK 1','TANK 2','RESERV'}:
        w,s=plate(t);W[t]=w;shot(s,'tex/p_'+str(abs(sum(ord(c)*(i+1) for i,c in enumerate(t))))+'.png')
json.dump(W,open('tex/w.json','w'))
