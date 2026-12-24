// SPDX-License-Identifier: GPL-3.0-or-later
// Modell der Station. Liest S (Schalter, Steller) und die Taster B, schreibt V (alle Messwerte).
// Belegte Eckwerte (doku/quellen.md): 2300 V zweiphasig, Anlauf mit etwa 150 A bei 1200 bis 1300 V am Motor,
// 75 bis 80 A bei etwa 600 U/min nach rund 3 Minuten, mit erregtem 500-V-Generator 2300 V, Sollwert etwa 2000 V,
// 711,3 U/min am Motor = 2115 U/min am Generator = 17 200 Hz, Antennenstrom am Instrument 60 bis 65 A,
// Auslauf etwa 9 Minuten. Alles andere ist so gewählt, dass diese Werte herauskommen.
const START={sw_main:0,sw_wat:0,sw_circ:0,sw_oil:0,sw_motor:0,sw_dc:0,wexc:.15,w250:.8,w1:0,w2:.2,sw_field:0,wtrim:.5,sw_reg:0,sw_air:0,sw_ant:0,wvar:.32,sw_loop:0};
const LAUF={sw_main:1,sw_wat:1,sw_circ:1,sw_oil:0,sw_motor:1,sw_dc:1,wexc:.8,w250:.8,w1:.55,w2:.55,sw_field:1,wtrim:.5,sw_reg:1,sw_air:1,sw_ant:1,wvar:.5,sw_loop:1};
const S={...LAUF},V={},M={n:0,pw:0,pa:0,g:0,u5:0,u2:0,ife:0,reg:0,ia:0,mag:0,heat:0,trip:''};
const NS=750,NSOLL=711.3,GEAR=2115/711.3,HZ=GEAR*488/60,FSOLL=17200;      // Synchrondrehzahl, Soll, Getriebe, Hz je U/min
const J=2900,T0=2013,R1=.15,X=8.27,XM=75,WS=2*Math.PI*NS/60;                // Trägheit kg m², Leerlauf-Lastmoment Nm, Ersatzschaltbild
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),ease=(x,z,dt,t)=>x+(z-x)*(1-Math.exp(-dt/t));
const B={b1u:0,b1d:0,b2u:0,b2d:0,b3u:0,b3d:0};                               // gehaltene Taster
const pmech=()=>26*Math.min(1,(M.n/560)**1.6);                               // eingebaute Ölpumpe an der Welle
function motorSperre(){
  if(!S.sw_main)return'Close the main switch first.';
  if(M.pw<30)return'Cooling water pressure is below 30 psi. Start the cooling-water pump.';
  if(!S.sw_circ)return'The circulation pumps of the liquid rheostats are off.';
  if(Math.max(M.pa,pmech())<12)return'No oil pressure. Start the auxiliary oil pump.';
  if(S.w1>.05)return'The start rheostat is not at the bottom. Lower the liquid level first.';
  return'';
}
function stopp(grund){S.sw_main=0;M.trip=grund||''}
function step(dt,key){
  const net=S.sw_main?1:0;
  if(!net){S.sw_motor=0;S.sw_dc=0}                                            // Unterspannungsauslösung
  for(const[k,up,dn]of[['w1','b1u','b1d'],['w2','b2u','b2d'],['wvar','b3u','b3d']])if(net)S[k]=clamp(S[k]+(B[up]-B[dn])*dt*(k==='wvar'?.04:.06),0,1);
  // Hilfsbetriebe
  M.pw=ease(M.pw,net&&S.sw_wat?36:0,dt,2.5);M.pa=ease(M.pa,net&&S.sw_oil?22:0,dt,1.5);
  const poil=Math.max(M.pa,pmech());
  if(S.sw_motor&&poil<6){S.sw_motor=0;M.trip='Main motor tripped: no oil pressure.'}
  // Gleichstrom-Umformer 125/250 V und 500 V
  M.g=ease(M.g,net&&S.sw_dc?1:0,dt,S.sw_dc?3.5:6);
  M.u2=ease(M.u2,312.5*S.w250*M.g,dt,.6);M.u5=ease(M.u5,625*S.wexc*M.g,dt,.9);
  // Drehzahlregler: Gleichstrom durch die Drosseln (Transduktoren) vor dem Motor
  const f=M.n*HZ,soll=FSOLL+(S.wtrim-.5)*120,auto=!!(S.sw_reg&&M.u5>300&&S.sw_motor&&M.n>640);
  M.reg=auto?clamp(M.reg-(f-soll)*.006*dt,-3,3):ease(M.reg,0,dt,1.5);
  const ist=clamp(6.5*M.u5/500+(auto?M.reg-clamp((f-soll)*.03,-1.5,1.5):0),0,10);
  const um=S.sw_motor?2300*(.54+.46*clamp(ist/9.3,0,1)):0;
  // Hochfrequenzgenerator und Antenne
  M.ife=ease(M.ife,S.sw_field?6*M.u2/250:0,dt,1.2);
  const emf=(M.ife/6)*(M.n/NSOLL),relais=M.u5>300&&M.u2>150,down=!!(key&&relais);
  const det=(S.wvar-.5)*14+(f-FSOLL)/260,res=1/Math.sqrt(1+det*det);
  M.ia=ease(M.ia,S.sw_ant&&emf>.02?(down?65*emf*res:2.5*emf):0,dt,.012);     // Anstieg etwa 12 ms
  M.mag=ease(M.mag,relais&&!down?22:relais?1.2:0,dt,.01);
  // Antriebsmotor: Schleifringläufer, Läuferwiderstand über die Flüssigkeitsanlasser
  const s=Math.max(.0005,1-M.n/NS),G=.326+.34*S.w1+(down?.40*S.w2:0),r2=1/G,z=Math.hypot(R1+r2/s,X);
  const i2=um/z,Tm=2*i2*i2*r2/s/WS,w=M.n*2*Math.PI/60;
  const pAnt=80e3*(M.ia/65)**2,pEl=15e3*emf*emf+(S.sw_ant&&emf>.02?(down?20e3:25e3)*emf*emf:0)+pAnt;
  const Tl=T0*(.07+.93*(M.n/NSOLL)**2)*(M.n>.5?1:0)+(w>1?pEl/Math.max(w,20):0);
  M.n=clamp(M.n+(Tm-Tl)/J*dt*30/Math.PI,0,NS);if(!S.sw_motor&&M.n<1.5)M.n=0;
  const im=um?Math.hypot(i2*(R1+r2/s)/z,i2*X/z+um/XM):0;
  // Wärme der Tastrelais ohne Gebläse
  M.heat=clamp(M.heat+dt*((down?1:0)*(S.sw_air?0:.05)-(S.sw_air?.1:.01)),0,1);
  const il=im+9*M.g+(net?2+(S.sw_wat?4:0)+(S.sw_circ?3:0)+(S.sw_oil?2:0)+(S.sw_air?3:0):0);
  const bell=net&&(M.pw<30||poil<12)?1:0;
  Object.assign(V,{ul:net?2300-il*.35:0,il1:il,il2:il*.985,uaux:net?440:0,im,um,u125:125*M.g*(.6+.5*S.w250),u250:M.u2,i250:M.ife+M.mag*.45+(M.u2>50?2:0),
    u500:M.u5,i500:ist+(relais?1.7:0),ist,ikr:relais?.62*M.u5/500:0,ikd:relais?(down?1.12:.08)*M.u5/500:0,nmot:M.n,ifg:3*S.wexc*M.g,
    ia:M.ia,ia2:M.ia*.97,ife:M.ife,imag:M.mag,f,df:f-FSOLL,ngen:M.n*GEAR,poil,pwat:M.pw,tank1:S.w1,tank2:S.w2,pmot:Tm*w/1000,pant:pAnt/1000,
    l_oil:pmech()>=15?1:0,l_wat:M.pw>=30?1:0,l_circ:net&&S.sw_circ?1:0,l_air:net&&S.sw_air?1:0,l_dc:M.u2>200&&M.u5>300?1:0,l_field:M.ife>3?1:0,l_ant:S.sw_ant&&relais?1:0,
    l_key:down?1:0,l_reg:auto&&Math.abs(f-soll)<15?1:0,bell,key:key?1:0,down:down?1:0,heat:M.heat,rot1:M.n,rot2:M.n*GEAR,...B,...S});
}
if(typeof module!=='undefined')module.exports={S,V,M,B,START,LAUF,step,motorSperre,stopp,NSOLL,GEAR,HZ,FSOLL};
