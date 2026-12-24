# SPDX-License-Identifier: GPL-3.0-or-later
# gemeinsame Beschreibung aller Instrumente: Skalen fuer Zifferblatt-Textur UND Browser
import math
A=50 # halber Ausschlag in Grad
def frac(m,v):
    a,b=m['min'],m['max']
    if m.get('log'):
        k=m['log'];return math.log(1+v/k)/math.log(1+b/k)
    return (v-a)/(b-a)
def M(id,sheet,x,z,r,unit,mn,mx,step,sub,plate,mark=None,**k):
    return dict(id=id,kind='meter',sheet=sheet,x=x,z=z,r=r,unit=unit,min=mn,max=mx,step=step,sub=sub,plate=plate,mark=mark,**k)
L,C,R=-8,0,8
meters=[
 M('um','tafel',L-1.9,10.75,1.6,'VOLT',0,3000,500,5,'MOTORSPÄNNING',2200),
 M('pm','tafel',L+1.9,10.75,1.6,'KILOWATT',0,500,100,5,'MOTOREFFEKT'),
 M('im1','tafel',L-1.9,6.85,1.6,'AMPERE',0,150,50,5,'MOTORSTRÖM FAS 1'),
 M('im2','tafel',L+1.9,6.85,1.6,'AMPERE',0,150,50,5,'MOTORSTRÖM FAS 2'),
 M('n','tafel',C,10.15,2.2,'VARV / MIN',0,2500,500,5,'VARVTAL · GENERATOR',2115),
 M('df','tafel',C-1.85,5.75,1.4,'HERTZ',-100,100,50,5,'FREKVENSAVVIKELSE',0),
 M('ist','tafel',C+1.85,5.75,1.4,'AMPERE',0,20,5,5,'STYRSTRÖM'),
 M('uhf','tafel',R-1.9,10.75,1.6,'VOLT',0,3000,500,5,'HF-SPÄNNING',2000),
 M('ia','tafel',R+1.9,10.75,1.6,'AMPERE',0,200,0,0,'ANTENNSTRÖM',65,log=10,ticks=[0,5,10,20,30,50,75,100,150,200],minor=[2,4,6,8,12,14,16,18,25,35,40,45,60,70,80,90,125,175]),
 M('ife','tafel',R-1.9,6.85,1.6,'AMPERE',0,40,10,5,'FÄLTSTRÖM'),
 M('ic','tafel',R+1.9,6.85,1.6,'AMPERE',0,50,10,5,'MAGNETSTRÖM',30),
 M('u125a','omf',L-1.9,10.75,1.6,'VOLT',0,150,50,5,'LIKSPÄNNING 1',125),
 M('u125b','omf',L+1.9,10.75,1.6,'VOLT',0,150,50,5,'LIKSPÄNNING 2',125),
 M('u250','omf',L-1.9,6.85,1.6,'VOLT',0,300,100,5,'LIKSPÄNNING 1 + 2',250),
 M('i250','omf',L+1.9,6.85,1.6,'AMPERE',0,150,50,5,'LIKSTRÖM'),
 M('u500','omf',C-1.9,10.75,1.6,'VOLT',0,600,100,5,'LIKSPÄNNING 500 V',500),
 M('i500','omf',C+1.9,10.75,1.6,'AMPERE',0,30,10,5,'STYRSTRÖM TOTAL'),
 M('poil','omf',R-1.9,10.75,1.6,'KG / CM²',0,4,1,5,'OLJETRYCK',brass=1),
 M('pwat','omf',R+1.9,10.75,1.6,'KG / CM²',0,6,1,5,'KYLVATTEN',brass=1),
 M('toil','omf',R-1.9,6.85,1.6,'GRADER C',0,100,20,4,'LAGERTEMPERATUR',brass=1),
 M('twat','omf',R+1.9,6.85,1.6,'GRADER C',0,100,20,4,'VATTENTEMPERATUR',brass=1),
 M('iline','rel',L,9.6,2.2,'MILLIAMPERE',-50,50,25,5,'LINJESTRÖM GÖTEBORG'),
 M('u125k','rel',C,11.3,1.2,'VOLT',0,150,50,5,'MANÖVERSPÄNNING',125),
 M('ihf','hf',L,11.0,1.35,'AMPERE',0,150,50,5,'HF-STRÖM',100),
]
def K(id,kind,sheet,x,z,plate=None,**k): return dict(id=id,kind=kind,sheet=sheet,x=x,z=z,plate=plate,**k)
controls=[
 K('sw_motor','pistol','tafel',L,2.6,'DRIVMOTOR'),
 K('lg_motor','lamp','tafel',L-2.3,2.6,col='g'),K('lr_motor','lamp','tafel',L+2.3,2.6,col='r'),
 K('w1','wheel','tafel',C-1.85,2.1,'VÄTSKEMOTSTÅND 1',r=1.08),K('w2','wheel','tafel',C+1.85,2.1,'VÄTSKEMOTSTÅND 2',r=1.08),
 K('sw_field','knife','tafel',R-1.9,2.6,'FÄLTBRYTARE'),K('sw_send','pistol','tafel',R+1.9,2.6,'SÄNDNING'),
 K('sw_a','knife','omf',L-1.9,2.6,'OMFORMARE A'),K('sw_b','knife','omf',L+1.9,2.6,'OMFORMARE B'),
 K('wexc','wheel','omf',C,6.95,'FÄLTREOSTAT',r=1.4),
 K('sw_500','knife','omf',C-1.9,2.6,'LIKSTRÖM 500 V'),K('sw_reg','pistol','omf',C+1.9,2.6,'VARVTALSREGULATOR'),
 K('sw_oil','pistol','omf',R-2.5,2.15,'OLJEPUMP',s=.72),K('sw_wat','pistol','omf',R,2.15,'VATTENPUMP',s=.72),K('sw_air','pistol','omf',R+2.5,2.15,'FLÄKT',s=.72),
 K('l_oil','lamp','omf',R-2.5,3.78,col='r',s=.6),K('l_wat','lamp','omf',R,3.78,col='r',s=.6),K('l_air','lamp','omf',R+2.5,3.78,col='r',s=.6),
 K('rl','relay','rel',L,5.0,'LINJERELÄ'),K('sw_line','pistol','rel',L,1.95,'LINJE / LOKAL',s=.8),
 K('k1','contactor','rel',C,7.35,'NYCKELRELÄ KOMPENSERING',s=.95),K('k2','contactor','rel',C,3.15,'NYCKELRELÄ MAGNETFÖRSTÄRKARE',s=.95),
 K('c1','contactor','rel',R-2.5,9.9,'KOMP. 1',s=.86,big=1),K('c2','contactor','rel',R,9.9,'KOMP. 2',s=.86,big=1),K('c3','contactor','rel',R+2.5,9.9,'KOMP. 3',s=.86,big=1),
 K('c4','contactor','rel',R,4.4,'KOMP. 4',s=1.15,big=1),
 K('wvar','wheel','hf',R-1.9,2.6,'VARIOMETER',r=1.35),K('sw_ant','knife','hf',R+1.9,2.7,'ANTENN / JORD',s=1.1),
]
# feste, anklickbare Bauteile: Mitte + halbe Breite/Hoehe
parts=[
 dict(id='t1',sheet='hf',x=L,z=7.35,w=3.5,h=1.5),dict(id='t2',sheet='hf',x=L,z=3.0,w=3.5,h=1.5),
 dict(id='td',sheet='hf',x=C,z=9.2,w=3.5,h=2.9),dict(id='cap',sheet='hf',x=C,z=3.2,w=3.5,h=2.2),
 dict(id='vario',sheet='hf',x=R,z=8.8,w=3.2,h=3.0),
]
titles={'tafel':['DRIVMOTOR','VARVTAL','ANTENN'],'omf':['OMFORMARE','STYRNING','HJÄLPMASKINER'],'rel':['LINJE','NYCKLING','KOMPENSERING'],'hf':['SUMMATRANSFORMATORER','MAGNETFÖRSTÄRKARE','AVSTÄMNING']}
