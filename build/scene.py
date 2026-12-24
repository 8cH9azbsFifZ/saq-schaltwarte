# SPDX-License-Identifier: GPL-3.0-or-later
import bpy,math,sys,json,os,random
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'build'))
from spec import *
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
T=ROOT+'/tex/';OUT=ROOT+'/out/';os.makedirs(OUT,exist_ok=True)
W=json.load(open(T+'w.json'))
pid=lambda t:str(abs(sum(ord(c)*(i+1) for i,c in enumerate(t))))
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
import addon_utils
try: addon_utils.enable('cycles')
except Exception as e: print(e)
S.render.engine='CYCLES'
MATS={}
def mat(name,col=(.5,.5,.5),metal=0,rough=.4,coat=0,emit=None,es=0,bump=0,bscale=40,noise=None,nscale=6,img=None,aniso=0,trans=0):
    if name in MATS: return MATS[name]
    m=bpy.data.materials.new(name);
    try:m.use_nodes=True
    except Exception:pass
    nt=m.node_tree;n=nt.nodes;b=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
    if b is None:
        b=n.new('ShaderNodeBsdfPrincipled');o=n.new('ShaderNodeOutputMaterial');nt.links.new(b.outputs[0],o.inputs[0])
    I=b.inputs
    I['Base Color'].default_value=(*col,1);I['Metallic'].default_value=metal;I['Roughness'].default_value=rough;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.08
    if trans: I['Transmission Weight'].default_value=trans
    if emit: I['Emission Color'].default_value=(*emit,1);I['Emission Strength'].default_value=es
    tc=n.new('ShaderNodeTexCoord')
    if noise:
        t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=nscale;t.inputs['Detail'].default_value=9;t.inputs['Roughness'].default_value=.62
        r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.36;r.color_ramp.elements[1].position=.68
        r.color_ramp.elements[0].color=(*col,1);r.color_ramp.elements[1].color=(*noise,1)
        nt.links.new(tc.outputs['Object'],t.inputs['Vector']);nt.links.new(t.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],I['Base Color'])
    if bump:
        t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=bscale;t.inputs['Detail'].default_value=6
        u=n.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.05
        nt.links.new(tc.outputs['Object'],t.inputs['Vector']);nt.links.new(t.outputs[0],u.inputs['Height']);nt.links.new(u.outputs[0],I['Normal'])
        mr=n.new('ShaderNodeMapRange');mr.inputs['To Min'].default_value=rough*.65;mr.inputs['To Max'].default_value=min(1,rough*1.5);nt.links.new(t.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],I['Roughness'])
    if img:
        t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(img);t.interpolation='Cubic';nt.links.new(t.outputs[0],I['Base Color'])
    MATS[name]=m;return m
slate=lambda:mat('slate',(.012,.0135,.016),0,.3,.25,noise=(.04,.044,.05),nscale=1.4,bump=.07,bscale=7)
brass=lambda:mat('brass',(.78,.53,.2),1,.24,bump=.003,bscale=5)
nickel=lambda:mat('nickel',(.72,.71,.68),1,.2)
copper=lambda:mat('copper',(.86,.36,.2),1,.27,bump=.004,bscale=6)
blk=lambda:mat('blk',(.008,.008,.009),0,.22,.6)
bake=lambda:mat('bake',(.02,.009,.006),0,.18,.8)
iron=lambda:mat('iron',(.05,.055,.055),.3,.45,.15,bump=.15,bscale=30)
green=lambda:mat('green',(.042,.06,.052),0,.32,.4,bump=.12,bscale=14)
steel=lambda:mat('steel',(.55,.56,.57),1,.26,bump=.003,bscale=6)
porc=lambda:mat('porc',(.75,.72,.65),0,.1,.8)
brownp=lambda:mat('brownp',(.13,.035,.012),0,.1,.9)
wood=lambda:mat('wood',(.2,.085,.03),0,.35,.3,noise=(.33,.16,.06),nscale=3)
wall=lambda:mat('wall',(.42,.44,.40),0,.75,noise=(.5,.52,.47),nscale=1.2,bump=.25,bscale=7)
def mesh(n,v,f,m,loc=(0,0,0),smooth=True,ang=35):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update()
    if smooth:
        me.shade_smooth()
        try: me.set_sharp_from_angle(angle=math.radians(ang))
        except Exception as e: print(e)
    me.materials.append(m);o=bpy.data.objects.new(n,me);o.location=loc;S.collection.objects.link(o);return o
def lathe(prof,m,loc,axis='y',seg=72,ang=35):
    v=[];f=[];k=len(prof)
    for i in range(seg):
        a=2*math.pi*i/seg
        for r,h in prof:
            c,s=r*math.cos(a),r*math.sin(a)
            v.append({'y':(c,-h,s),'z':(c,s,h),'x':(h,c,s)}[axis])
    for i in range(seg):
        for j in range(k-1):
            a,b=i*k+j,((i+1)%seg)*k+j;f.append((a,b,b+1,a+1))
    o=mesh('lathe',v,f,m,loc,ang=ang);me=o.data
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();return o
def box(x0,x1,y0,y1,z0,z1,m,bev=.03,rot=None,piv=None):
    c=Vector(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2));h=Vector(((x1-x0)/2,(y1-y0)/2,(z1-z0)/2))
    p=Vector(piv) if piv else c
    v=[(c.x-p.x+sx*h.x,c.y-p.y+sy*h.y,c.z-p.z+sz*h.z) for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=mesh('box',v,f,m,p);
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
    if rot:o.rotation_euler=rot
    return o
def disc_tex(img,x,y,z,w,h,rnd=0,rough=.55,coat=0,name=None):
    if rnd: 
        n=96;v=[(0,0,0)]+[(w/2*math.cos(2*math.pi*i/n),0,h/2*math.sin(2*math.pi*i/n)) for i in range(n)];f=[(0,1+i,1+(i+1)%n) for i in range(n)]
    else: v=[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)];f=[(0,1,2,3)]
    o=mesh('tex',v,f,mat(name or img,(1,1,1),0,rough,coat,img=img),(x,y,z),False);uv=o.data.uv_layers.new()
    for l in o.data.loops:
        c=o.data.vertices[l.vertex_index].co;uv.data[l.index].uv=(c.x/w+.5,c.z/h+.5)
    return o
def tube(pts,r,m,cyc=False):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=4;s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for q,p in zip(s.points,pts):q.co=(*p,1)
    s.use_cyclic_u=cyc;s.use_smooth=True;c.materials.append(m);o=bpy.data.objects.new('t',c);S.collection.objects.link(o);return o
def screw(x,z,y=0,r=.11,m=None):
    lathe([(r,0),(r,.05),(r*.75,.09),(0,.1)],m or brass(),(x,y,z),seg=24)
    box(x-r*.8,x+r*.8,y-.106,y-.09,z-.015,z+.015,blk(),0,rot=(0,random.uniform(0,3),0))
def plate(t,x,z,y=0,w=0):
    w=w or W[t];h=.48;box(x-w/2,x+w/2,y-.05,y,z-h/2,z+h/2,brass(),.015)
    n='pl_'+t
    if n not in MATS:
        m=mat(n,(.7,.5,.22),1,.42);nt=m.node_tree;b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED')
        i=nt.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(T+'p_'+pid(t)+'.png');mx=nt.nodes.new('ShaderNodeValToRGB');mx.color_ramp.elements[0].color=(.01,.008,.005,1);mx.color_ramp.elements[1].color=(.8,.57,.25,1)
        nt.links.new(i.outputs[0],mx.inputs[0]);nt.links.new(mx.outputs[0],b.inputs['Base Color']);mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs['To Max'].default_value=.72;nt.links.new(i.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],b.inputs['Metallic'])
    disc_tex('',x,y-.0515,z,w-.03,h-.03,name=n)
    for s in(-1,1): screw(x+s*(w/2-.11),z,y-.045,.05)
def glassm():
    if 'glass' in MATS:return MATS['glass']
    m=mat('glass');nt=m.node_tree;n=nt.nodes;o=next(q for q in n if q.type=='OUTPUT_MATERIAL')
    tr=n.new('ShaderNodeBsdfTransparent');gl=n.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.03;fr=n.new('ShaderNodeFresnel');fr.inputs[0].default_value=1.38;mx=n.new('ShaderNodeMixShader')
    mm=n.new('ShaderNodeMath');mm.operation='MULTIPLY';mm.inputs[1].default_value=.38;nt.links.new(fr.outputs[0],mm.inputs[0]);nt.links.new(mm.outputs[0],mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(gl.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o.inputs[0]);return m
def meter(m):
    R=m['r'];x,z=m['x'],m['z'];b=m.get('brass')
    lathe([(R,0),(R,.3),(R*.985,.36),(R*.95,.39),(R*.90,.39),(R*.885,.36)],brass() if b else blk(),(x,0,z),seg=128)
    lathe([(R*.9,.36),(R*.895,.42),(R*.87,.45),(R*.84,.43),(R*.83,.36),(R*.83,.16)],nickel() if b else brass(),(x,0,z),seg=128)
    disc_tex(T+f'd_{m["id"]}.png',x,-.18,z,R*1.7,R*1.7,1)
    lathe([(R*.845,.38),(R*.7,.415),(R*.45,.44),(R*.2,.452),(0,.455)],glassm(),(x,0,z),seg=96,ang=180)
    if not b:
        for a in(45,135,225,315):screw(x+R*.945*math.cos(math.radians(a)),z+R*.945*math.sin(math.radians(a)),-.38,.045,nickel())
    plate(m['plate'],x,z-R-.4)
def lamp(c,on):
    x,z,s=c['x'],c['z'],c.get('s',1);R=.42*s
    col=(1,.03,.01) if c['col']=='r' else (.02,.85,.1)
    lathe([(R*1.45,0),(R*1.45,.12),(R*1.3,.2),(R*1.05,.24),(R,.3),(R*.98,.2)],brass(),(x,0,z))
    lens=mat(f"lens{c['col']}{int(on)}",tuple(v*(1 if on else .16) for v in col),0,.08,1,emit=col,es=(1.15 if on else 0))
    lathe([(R,.2),(R*.97,.34),(R*.8,.52),(R*.45,.64),(0,.68)],lens,(x,0,z),ang=180)
    if on:
        l=bpy.data.lights.new('l','POINT');l.color=col;l.energy=20*s;l.shadow_soft_size=.3;o=bpy.data.objects.new('l',l);o.location=(x,-1.1,z);S.collection.objects.link(o)
def pistol(c,st):
    x,z,s=c['x'],c['z'],c.get('s',1);a=math.radians([40,-40][st])
    lathe([(1.12*s,0),(1.12*s,.1),(1.06*s,.14),(0,.14)],blk(),(x,0,z),seg=96)
    lathe([(1.12*s,.09),(1.14*s,.13),(1.09*s,.17),(1.04*s,.14)],brass(),(x,0,z),seg=96)
    for q in(-1,1):
        t=math.radians(40*q);lathe([(.075*s,0),(.075*s,.02),(0,.03)],brass() ,(x-math.sin(t)*.88*s,-.14,z+math.cos(t)*.88*s),seg=20)
    lathe([(.44*s,.14),(.42*s,.42*s),(.34*s,.5*s),(0,.52*s)],brass(),(x,0,z))
    # Griff: gedrehter Stab nach oben mit Birne
    o=lathe([(0,-.5*s),(.2*s,-.46*s),(.23*s,-.3*s),(.15*s,-.1*s),(.14*s,.2*s),(.18*s,.5*s),(.235*s,.8*s),(.2*s,1.02*s),(.1*s,1.12*s),(0,1.14*s)],bake(),(x,-.62*s,z),axis='z');o.rotation_euler=(0,-a,0)
    plate(c['plate'],x,z-1.55*s-(.0 if s>.9 else .12))
def knife(c,st):
    x,z,s=c['x'],c['z'],c.get('s',1)
    box(x-1.15*s,x+1.15*s,-.14,0,z-1.35*s,z+1.45*s,mat('marble',(.62,.6,.55),0,.18,.5,noise=(.78,.76,.72),nscale=1.3),.05)
    for q in(-1,1):
        for w in(-1,1):screw(x+q*1.0*s,z+(1.3 if w>0 else -1.2)*s,-.14,.07)
    ang=math.radians([62,0][st]) # Klinge klappt nach vorn
    for q in(-.58,0,.58):
        X=x+q*s
        for zz in(.95,-.85):
            box(X-.17*s,X+.17*s,-.24,-.14,z+(zz-.2)*s,z+(zz+.2)*s,copper(),.02)
            for e in(-1,1):box(X+e*.075*s-.022*s,X+e*.075*s+.022*s,-.62*s,-.2,z+(zz-.13)*s,z+(zz+.13)*s,copper(),.01)
        b=box(X-.045*s,X+.045*s,-.62*s,-.36*s,z-.98*s,z+1.12*s,copper(),.012,rot=(ang,0,0),piv=(X,-.45*s,z-.85*s))
    piv=(x,-.45*s,z-.85*s)
    box(x-.75*s,x+.75*s,-.72*s,-.45*s,z+.28*s,z+.5*s,bake(),.05,rot=(ang,0,0),piv=piv)
    h=lathe([(0,0),(.1*s,.02*s),(.11*s,.2*s),(.17*s,.45*s),(.19*s,.7*s),(.12*s,.88*s),(0,.92*s)],bake(),piv)
    h.data.transform(Matrix.Translation((0,-.25*s,1.24*s)));h.rotation_euler=(ang,0,0)
    plate(c['plate'],x,z-1.75*s)
def wheel(c,fr):
    x,z,R=c['x'],c['z'],c['r'];a0=fr*math.radians(72/6)
    lathe([(R*.36,0),(R*.36,.1),(R*.25,.18),(R*.16,.2),(R*.13,.62),(0,.62)],brass(),(x,0,z))
    seg=96;p=[]
    rim=tube([(x+R*math.cos(2*math.pi*i/seg),-.62,z+R*math.sin(2*math.pi*i/seg)) for i in range(seg)],R*.095,blk(),True)
    lathe([(R*.24,.48),(R*.24,.7),(R*.17,.78),(R*.1,.8),(R*.09,.9),(0,.92)],brass(),(x,0,z))
    for i in range(5):
        a=a0+i*2*math.pi/5+math.pi/2
        pts=[(x+r*R*math.cos(a+.12*math.sin(r*3.1)),-.62-.05*math.sin(r*3.1),z+r*R*math.sin(a+.12*math.sin(r*3.1))) for r in [.15+.8*j/14 for j in range(15)]]
        tube(pts,R*.055,brass())
    if c['plate']:plate(c['plate'],x,z-R-.42)
def contactor(c,st):
    x,z,s=c['x'],c['z'],c.get('s',1);bm=mat('board',(.03,.03,.032),0,.5,.1,noise=(.06,.06,.062),nscale=3)
    box(x-1.35*s,x+1.35*s,-.15,0,z-1.7*s,z+1.8*s,bm,.04)
    for q in(-1,1):
        for w in(-1,1):screw(x+q*1.2*s,z+(.05+w*1.6)*s,-.15,.08)
    # Spule
    lathe([(.0,-.62*s),(.28*s,-.62*s),(.28*s,.62*s),(0,.62*s)],iron(),(x-.0,-.62*s,z-.75*s),axis='z')
    lathe([(.52*s,-.55*s),(.55*s,-.55*s),(.55*s,-.47*s),(.5*s,-.46*s)]+[((.49+.018*(i%2))*s,(-.45+.9*i/44)*s) for i in range(45)]+[(.55*s,.47*s),(.55*s,.55*s),(.28*s,.55*s)],mat('coil',(.33,.05,.02),.35,.32,.5),(x,-.62*s,z-.75*s),axis='z')
    box(x-.62*s,x+.62*s,-1.1*s,-.15,z-1.45*s,z-1.33*s,iron(),.02)
    a=math.radians([17,0][st])
    piv=(x,-.35*s,z+.0*s)
    box(x-.5*s,x+.5*s,-1.15*s,-.3*s,z-.1*s,z+.03*s,steel(),.02,rot=(-a,0,0),piv=(x,-.35*s,z-.05*s))
    # Kontakte
    for q in(-.62,.62):
        X=x+q*s
        box(X-.26*s,X+.26*s,-.3*s,-.15,z+.95*s,z+1.6*s,copper(),.03)
        k=lathe([(0,.0),(.29*s,.0),(.3*s,.05*s),(.3*s,.2*s),(.24*s,.26*s),(0,.27*s)],copper(),(X,-.28*s,z+1.15*s),seg=48)
        dy=[-.42,0][st]*s
        box(X-.13*s,X+.13*s,-.72*s,-.6*s,z-.05*s,z+1.3*s,copper(),.03,rot=(math.radians([16,2][st]),0,0),piv=(X,-.62*s,z))
        lathe([(0,0),(.27*s,0),(.3*s,.04*s),(.3*s,.14*s),(.2*s,.2*s),(0,.21*s)],copper(),(X,-.55*s+dy,z+1.15*s),seg=48)
    tube([(x-.62*s,-.66*s,z+.1*s),(x-.62*s,-.66*s,z+.1*s),(x+.62*s,-.66*s,z+.1*s)],.09*s,bake())
    if st and c['id'][0]=='k':
        for q in(-.62,.62):
            l=bpy.data.lights.new('l','POINT');l.color=(.5,.7,1);l.energy=7;l.shadow_soft_size=.05;o=bpy.data.objects.new('l',l);o.location=(x+q*s,-1.0*s,z+1.5*s);S.collection.objects.link(o)
    plate(c['plate'],x,z-1.7*s-.36)
def relay(c,st):
    x,z=c['x'],c['z']
    box(x-1.6,x+1.6,-.35,0,z-1.0,z+1.0,wood(),.08);
    for q in(-.62,.62):
        lathe([(0,-.55),(.45,-.55),(.45,-.47)]+[(.38+.014*(i%2),-.46+.92*i/50) for i in range(51)]+[(.45,.47),(.45,.55),(0,.55)],mat('silk',(.02,.12,.05),0,.45,.2),(x+q,-.8,z-.15),axis='z')
        box(x+q-.14,x+q+.14,-.94,-.66,z+.38,z+.52,steel(),.02)
    box(x-.05,x+.05,-.85,-.7,z-.1,z+.95,steel(),.01,rot=(0,math.radians([-9,9][st]),0),piv=(x,-.78,z-.1))
    for q in(-1,1):
        tube([(x+q*.32,-.78,z+.82),(x+q*1.2,-.78,z+.82)],.06,brass());lathe([(.16,0),(.16,.3),(0,.3)],brass(),(x+q*1.15,-.35,z+.82),seg=24);screw(x+q*1.35,z-.75,-.35,.13)
        lathe([(0,-.05),(.14,-.05),(.14,.05),(0,.05)],nickel(),(x+q*.34,-.78,z+.82),axis='x',seg=24)
    plate(c['plate'],x,z-1.38)
def panel(sheet):
    random.seed(4)
    aisle=sheet=='hf'
    if aisle:
        box(-14,14,0,.4,-1,15,wall(),0)
        for i in(-1,0,1):
            for q in(-1,1):box(i*8+q*3.93-.07,i*8+q*3.93+.07,-.35,0,-1,15,wood(),.02)
    else:
        box(-14,14,.5,.8,-1,15,mat('back',(.01,.01,.01)),0)
        for i in(-1,0,1):
            for a,b in (((.12,4.36),(4.44,13.38)) if (sheet=='omf' or (sheet=='tafel' and i)) else ((.12,13.38),)):
                box(i*8-3.92,i*8+3.92,0,.35,a,b,slate(),.05)
                for q in(-1,1):
                    for zz in(a+.32,b-.32):screw(i*8+q*3.68,zz,0,.13)
    for i,t in enumerate(titles[sheet]):plate(t,(i-1)*8,12.92)
def insul(x,y,z,s,m=None):
    p=[(0,0)]
    for i in range(4):p+=[(.2*s,.25*i*s),(.36*s,(.25*i+.04)*s),(.34*s,(.25*i+.1)*s),(.2*s,(.25*i+.16)*s)]
    lathe(p+[(.12*s,1.05*s),(0,1.05*s)],m or brownp(),(x,y,z),axis='z',seg=40);lathe([(0,1.0*s),(.09*s,1.0*s),(.09*s,1.35*s),(0,1.35*s)],brass(),(x,y,z),axis='z',seg=20)
def helix(x,y,z,R,L,n,r,m,axis='x'):
    N=n*28;P=[]
    for i in range(N+1):
        a=2*math.pi*i/28;t=-L/2+L*i/N;c,s=R*math.cos(a),R*math.sin(a)
        P.append((x+t,y+c,z+s) if axis=='x' else (x+c,y+s,z+t))
    return tube(P,r,m)
def hfparts():
    for z in(7.35,3.0):
        for q in(-1,1):
            box(-8+q*3.1-.14,-8+q*3.1+.14,-3.1,0,z-1.55,z+1.55,wood(),.05)
        for a in range(6):
            t=a*math.pi/3;tube([(-11,-1.6+1.08*math.cos(t),z+1.08*math.sin(t)),(-5,-1.6+1.08*math.cos(t),z+1.08*math.sin(t))],.07,wood())
        helix(-8,-1.6,z,1.25,5.5,32,.055,copper());
        lathe([(.7,-2.8),(.7,2.8)],mat('cyl',(.3,.2,.1),0,.4,.3),(-8,-1.6,z),axis='x')
    for q in(-1,1):
        x=q*1.85;box(x-1.45,x+1.45,-2.2,-.1,6.6,10.4,green(),.12)
        for i in range(7):box(x-1.25+i*.4,x-1.17+i*.4,-2.5,-2.2,6.9,10.1,green(),.02)
        box(x-1.6,x+1.6,-2.35,0,10.4,10.65,green(),.05)
        for w in(-.8,0,.8):insul(x+w,-1.2,10.65,.9)
        box(x-.5,x+.5,-2.58,-2.5,9.35,9.8,brass(),.02);lathe([(.16,0),(.16,.25),(0,.27)],brass(),(x+1.1,-2.2,6.8))
    for r in range(2):
        for i in range(3):
            x=(i-1)*2.35;z=1.35+r*2.2
            box(x-1.02,x+1.02,-1.7,-.1,z-.75,z+.6,mat('capm',(.23,.17,.09),0,.35,.4,noise=(.3,.23,.13),nscale=4),.06)
            box(x-1.07,x+1.07,-1.76,-.05,z-.45,z-.33,steel(),.02);box(x-1.07,x+1.07,-1.76,-.05,z+.2,z+.32,steel(),.02)
            for w in(-.5,.5):insul(x+w,-.9,z+.6,.5,porc())
        tube([(-2.9,-.9,1.35+r*2.2+1.27),(2.9,-.9,1.35+r*2.2+1.27)],.05,copper())
    for q in(-1,1):box(8+q*2.75-.13,8+q*2.75+.13,-3.5,0,5.75,11.8,wood(),.04)
    for zz in(5.85,11.7):box(8-2.9,8+2.9,-3.6,0,zz-.13,zz+.13,wood(),.04)
    helix(8,-1.9,8.8,1.62,4.9,26,.07,copper(),'z')
    lathe([(.09,-3),(.09,3)],brass(),(8,-1.9,8.8),axis='x',seg=20)
    tube([(8-1.62,-1.9,11.2),(8-2.35,-1.9,11.35),(8-2.35,-1.9,15)],.09,copper())
def lights(hall=False):
    w=bpy.data.worlds.new('w');S.world=w
    try:w.use_nodes=True
    except Exception:pass
    bg=next((n for n in w.node_tree.nodes if n.type=='BACKGROUND'),None)
    bg.inputs[0].default_value=(.55,.62,.75,1);bg.inputs[1].default_value=.16
    def area(loc,rot,sx,sy,e,col):
        l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=e;l.color=col;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=rot;S.collection.objects.link(o);return o
    def aim(loc,to):return (Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    # drei hohe Hallenfenster von links oben, warme Lampen von rechts
    for i,(px,e) in enumerate(((-30,2600),(-20,2300),(-10,1500))):
        L0=(px,-26,20);area(L0,aim(L0,(0,0,6)),5,12,e*1.7,(.86,.93,1))
    L0=(22,-22,17);area(L0,aim(L0,(4,0,6)),5,5,2600,(1,.74,.45))
    L0=(0,-30,30);area(L0,aim(L0,(0,0,6)),24,4,1700,(1,.95,.88))
def camera(hall=False):
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);S.collection.objects.link(o)
    d=62;o.location=(0,-d,6.75);o.rotation_euler=(math.pi/2,0,0);c.sensor_width=36;c.lens=36*d/24.0
    if hall:o.location=(0,-d,6.75);c.shift_y=0
    S.camera=o;S.render.resolution_x=2400;S.render.resolution_y=1350;S.render.resolution_percentage=100
    S.view_settings.view_transform='AgX'
    try:S.view_settings.look='AgX - Medium High Contrast'
    except Exception as e:print(e)
    S.view_settings.exposure=.35
    cy=S.cycles;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.max_bounces=6;cy.glossy_bounces=4;cy.transparent_max_bounces=8;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.03;cy.caustics_reflective=False;cy.caustics_refractive=False;cy.sample_clamp_indirect=4
    S.render.threads_mode='AUTO';S.render.image_settings.file_format='PNG'
KF=dict(lamp=lamp,pistol=pistol,knife=knife,wheel=wheel,contactor=contactor,relay=relay)
def build(sheet):
    panel(sheet)
    for m in meters:
        if m['sheet']==sheet:meter(m)
    if sheet=='hf':hfparts()
def track(fn,*a):
    b=set(S.objects);fn(*a);return [o for o in S.objects if o not in b]
def proj(x,y,z):
    v=world_to_camera_view(S,S.camera,Vector((x,y,z)));return [round(v.x*2400,1),round((1-v.y)*1350,1)]
def hall(fr=None):
    """Maschinensatz in Seitenansicht. fr=None: feste Teile, sonst drehende Teile in Phase fr"""
    Y=0
    if fr is not None:
        a0=math.radians(fr*10)
        for x,r in((1.08,.95),(4.62,.78)):
            lathe([(0,-.36),(r*.95,-.36),(r,-.31),(r,-.05),(r*.96,-.02),(r*.96,.02),(r,.05),(r,.31),(r*.95,.36),(0,.36)],steel(),(x,Y,5.6),axis='x')
            for i in range(6):
                a=a0+i*math.pi/3
                box(x-.44,x+.44,Y-.13,Y+.13,5.6+r*.93-.1,5.6+r*.93+.12,brass(),.03,rot=(a,0,0),piv=(x,Y,5.6))
        # Schleifringe mit Marke
        for i in range(3):
            x=-4.05+i*.34;lathe([(.0,-.11),(.62,-.11),(.65,-.08),(.65,.08),(.62,.11),(0,.11)],copper(),(x,Y,5.6),axis='x')
            box(x-.12,x+.12,-.1,.1,5.6+.62,5.6+.7,iron(),.02,rot=(a0+i*.35,0,0),piv=(x,0,5.6))
        return
    # Halle
    fl=mat('floor',(.3,.26,.2),0,.16,.35,noise=(.37,.33,.26),nscale=1.2);fd=mat('floord',(.045,.045,.05),0,.16,.35)
    N=1.6
    for i in range(-11,11):
        for j in range(-7,4):
            box(i*N,i*N+N-.03,j*N,j*N+N-.03,-.1,0,fd if (i+j)%2 else fl,0)
    box(-18,18,-14,7,-.3,-.03,blk(),0)
    box(-18,18,6.4,6.8,0,22,wall(),0);box(-18,18,6.28,6.4,0,3.6,mat('dado',(.1,.16,.15),0,.3,.3),0);box(-18,18,6.22,6.4,3.6,3.78,wood(),.02)
    gl=mat('win',(.6,.7,.8),0,.4,emit=(.62,.78,1),es=1.5)
    for x in(-8,0,8):
        box(x-1.75,x+1.75,6.2,6.42,6.2,15.6,wood() if 0 else mat('frame',(.55,.53,.46),0,.4,.2),.04)
        for i in range(4):
            for j in range(9):box(x-1.55+i*.79,x-1.55+i*.79+.71,6.14,6.22,6.4+j*1.0,7.32+j*1.0,gl,0)
    # Grundrahmen
    box(-4.9,11.4,-2.0,2.0,.02,.5,iron(),.05);box(-4.7,11.2,-1.8,1.8,.5,2.0,green(),.08);box(-4.9,11.4,-2.0,2.0,2.0,2.3,iron(),.05)
    for i in range(12):lathe([(.12,0),(.12,.12),(0,.14)],steel(),(-4.4+i*1.4,-1.82,1.2),seg=6)
    lathe([(.3,-5.0),(.3,11.0)],steel(),(0,Y,5.6),axis='x')
    def bearing(x,w=.55,r=.85):
        box(x-w,x+w,-1.0,1.0,2.3,4.9,green(),.1);lathe([(0,-w*.95),(r*.8,-w*.95),(r,-w*.75),(r,w*.75),(r*.8,w*.95),(0,w*.95)],green(),(x,Y,5.6),axis='x')
        box(x-w*1.05,x+w*1.05,-r*1.1,r*1.1,5.5,5.68,iron(),.02)
        lathe([(.17,0),(.2,.1),(.2,.34),(.12,.42),(0,.42)],brass(),(x,Y,5.6+r*.97),axis='z');lathe([(.21,0),(.21,.05),(.17,.07),(0,.05)],brass(),(x,-r*.93,5.0))
    bearing(-4.75,.34,.75);bearing(.45,.3,.72)
    # Motor
    p=[(1.2,-2.05),(2.15,-2.05),(2.35,-1.9),(2.35,-1.6),(2.62,-1.55),(2.7,-1.45)]
    lathe(p+[(2.7,1.45),(2.62,1.55),(2.35,1.6),(2.35,1.9),(2.15,2.05),(1.2,2.05)],green(),(-1.75,Y,5.6),axis='x',seg=96)
    for x in(-1.1,-.55,0,.55,1.1):lathe([(2.6,-.07),(2.82,-.06),(2.82,.06),(2.6,.07)],iron(),(-1.75+x,Y,5.6),axis='x',seg=96)
    box(-3.5,0,-1.7,1.7,2.3,3.5,green(),.1);tube([(-1.75+.42*math.cos(t/20*math.pi),0,8.35+.42*math.sin(t/20*math.pi)*1.4) for t in range(21)],.1,steel())
    box(-2.35,-1.15,-2.95,-2.6,5.0,5.9,brass(),.03)
    # Getriebe
    box(1.65,4.05,-1.75,1.75,2.3,5.55,green(),.16);box(1.55,4.15,-1.85,1.85,5.5,5.75,iron(),.04)
    o=lathe([(0,-1.18),(1.7,-1.18),(1.82,-1.06),(1.82,1.06),(1.7,1.18),(0,1.18)],green(),(2.85,Y,5.7),axis='x',seg=96)
    for i in range(6):lathe([(.1,0),(.1,.14),(0,.16)],steel(),(1.85+i*.4,-1.8,5.75),seg=6,axis='z')
    lathe([(.42,0),(.42,.1),(.36,.16),(.3,.1),(0,.1)],brass(),(2.85,-1.75,4.1));disc_tex('',2.85,-1.87,4.1,.6,.6,1,name=mat('sight',(.35,.17,.02),0,.05,1).name)
    # Generator
    x=7.75
    bearing(5.45,.32,.72);bearing(10.55,.36,.78)
    lathe([(.9,-1.35),(2.6,-1.35),(2.75,-1.2),(3.35,-1.15),(3.45,-1.05),(3.45,-.35),(3.3,-.25),(3.3,.25),(3.45,.35),(3.45,1.05),(3.35,1.15),(2.75,1.2),(2.6,1.35),(.9,1.35)],green(),(x,Y,5.75),axis='x',seg=128)
    for i in range(32):
        a=i*2*math.pi/32
        for q in(-.7,.7):lathe([(.1,0),(.1,.2),(.05,.24),(0,.24)],brass(),(0,0,0),axis='z',seg=12).matrix_world=Matrix.Translation((x+q,0,5.75))@Matrix.Rotation(a,4,'X')@Matrix.Translation((0,0,3.42))
    for q in(-1,1):tube([(x+q*1.32,-1.2-2.0*math.sin(t/24*math.pi)*.9,5.75-2.7*math.cos(t/24*math.pi)) for t in range(25)],.1,copper())
    tube([(x-1.32,-1.2,3.05),(x-1.32,-1.9,2.7),(x-1.32,-1.9,2.45),(11.6,-1.9,2.45),(11.6,-1.9,.3)],.1,copper())
    box(6.2,9.3,-1.9,1.9,2.3,3.3,green(),.1);box(x-.6,x+.6,-3.62,-3.4,5.3,6.1,brass(),.03)
    # Fluessigkeitswiderstaende
    for i,cx in enumerate((-10.6,-8.4,-6.2)):
        lathe([(0,.1),(.92,.1),(.95,.15),(.95,6.6),(1.02,6.65),(1.02,6.85),(.9,6.9),(0,6.9)],mat('tank',(.2,.215,.215),.2,.35,.3,bump=.1,bscale=12),(cx,-2.2,0),axis='z',seg=96)
        for zz in(.35,2.4,4.5):lathe([(.94,zz),(.99,zz+.02),(.99,zz+.2),(.94,zz+.22)],iron(),(cx,-2.2,0),axis='z',seg=96)
        for w in range(3):
            a=w*2.09+.5;insul(cx+.5*math.cos(a),-2.2+.4*math.sin(a),6.9,.55,porc())
            tube([(cx+.5*math.cos(a),-2.2+.4*math.sin(a),7.6),(cx+.5*math.cos(a),-2.2+.4*math.sin(a),9.3+.25*w),(cx+.5*math.cos(a),6,9.3+.25*w)],.055,copper())
        # Schauglas
        box(cx-.3,cx+.3,-3.3,-3.12,1.0,6.0,brass(),.04);box(cx-.17,cx+.17,-3.34,-3.28,1.3,5.7,mat('tubebg',(.02,.03,.035),0,.12,.8),.01)
        for zz in(1.05,5.95):lathe([(.2,0),(.2,.2),(.12,.26),(0,.26)],brass(),(cx,-3.25,zz),seg=6)
        plate(['TANK 1','TANK 2','RESERV'][i],cx,.75,-3.17,1.5)
def hall_lights():
    lights()
    for o in list(S.objects):
        if o.type=='LIGHT':o.location.y-=2
def hall_cam():
    camera();o=S.camera;o.location=(0,-48,15.5);o.rotation_euler=(Vector((0,0,6.15))-Vector(o.location)).to_track_quat('-Z','Y').to_euler();o.data.lens=36*48.5/24.0*1.0
