// SPDX-License-Identifier: GPL-3.0-or-later
// Vereinfachtes Modell der Station. Liest S (Schalter, Handräder, Taste) und schreibt V (alle Messwerte).
const START={sw_oil:0,sw_wat:0,sw_air:0,sw_a:0,sw_b:0,sw_500:0,sw_reg:0,sw_motor:0,sw_field:0,sw_send:0,sw_ant:0,sw_line:0,wexc:.3,w1:.15,w2:.2,wvar:.2};
const LAUF={sw_oil:1,sw_wat:1,sw_air:1,sw_a:1,sw_b:0,sw_500:1,sw_reg:1,sw_motor:1,sw_field:1,sw_send:1,sw_ant:1,sw_line:0,wexc:.8,w1:.6,w2:.6,wvar:.5};
const S={...LAUF},V={},M={a:0,b:0,n:0,reg:0,oil:0,wat:0,to:20,tw:11,u5:0};
const NSYNC=2230,clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),ease=(x,z,dt,t)=>x+(z-x)*(1-Math.exp(-dt/t));
function motorSperre(){
  if(M.oil<1.2)return'Zuerst die Ölpumpe einschalten und auf Druck warten.';
  if(M.wat<1.5)return'Zuerst die Kühlwasserpumpe einschalten und auf Druck warten.';
  if(S.w1>.35)return'Flüssigkeitswiderstand 1 steht zu hoch. Zum Anfahren unter 35 % stellen.';
  return'';
}
function step(dt,key){
  M.a=ease(M.a,S.sw_a?1:0,dt,1.4);M.b=ease(M.b,S.sw_b?1:0,dt,1.4);
  const g=Math.max(M.a,M.b),u=125*g,dc=2*u>180;
  M.oil=ease(M.oil,S.sw_oil?2:0,dt,1.2);M.wat=ease(M.wat,S.sw_wat?3:0,dt,1);
  if(S.sw_motor&&M.oil<.6)S.sw_motor=0;               // Schutz: kein Öl, kein Lauf
  M.u5=ease(M.u5,S.sw_500&&dc?625*S.wexc*g:0,dt,.8);
  const w=M.n/NSYNC,down=!!(key&&S.sw_send&&dc),field=S.sw_field?25*g:0;
  const uhf=2000*(M.n/2115)*(field/25),det=(S.wvar-.5)*7+(M.n-2115)*488/60/90;
  const res=1/Math.sqrt(1+det*det),emf=uhf/2000;
  const ia=S.sw_ant&&uhf>20?(down?65*emf*res:dc?3.2*emf:65*emf*res):0;
  const last=.55*(ia/65)**2,T=.25*w*w+last;
  // Regler: gleicht nur feine Fehler aus
  const on=S.sw_reg&&M.u5>400&&S.sw_motor,err=(2115-M.n)/2115;
  M.reg=on&&M.n>1700?clamp(M.reg+err*dt*9,-.35,.35):ease(M.reg,0,dt,.4);
  const G=(8.1*S.w1+(down?17.7*S.w2:0)+.05)*(1+(on?clamp(M.reg+err*14,-.45,.45):0));
  const Tm=S.sw_motor?Math.min(1.35,G*(1-w)):0;
  M.n=clamp(M.n+NSYNC*(Tm-T-(S.sw_motor?0:.02))*dt/3.2,0,2300);if(!S.sw_motor&&M.n<4)M.n=0;
  const pm=Tm*180,um=S.sw_motor?2200*(1-.04*Math.min(1,Tm)):0,im=um?Math.hypot(pm*1000/(2*um)/.93,14):0;
  M.to=ease(M.to,20+30*w,dt,45);M.tw=ease(M.tw,11+(S.sw_motor?17*Math.min(1,Tm):0),dt,40);
  const ic=dc&&!down?30*g:0,ist=on?clamp(10+M.reg*18+err*120,1,19):0,line=S.sw_line?(key?30:-30):0;
  Object.assign(V,{um,pm,im1:im,im2:im*.985,n:M.n,df:M.n*488/60-17200,ist,uhf,ia,ife:field,ic,u125a:u,u125b:u*.996,u250:u*1.996,
    i250:g*(9+field+ic*1.4),u500:M.u5,i500:ist*1.35,poil:M.oil,pwat:M.wat,toil:M.to,twat:M.tw,iline:line,u125k:u,ihf:ia*.62,
    lg_motor:!S.sw_motor&&!motorSperre()?1:0,lr_motor:S.sw_motor,l_oil:S.sw_oil,l_wat:S.sw_wat,l_air:S.sw_air,
    rl:key?1:0,k1:down?1:0,k2:dc&&!down?1:0,c1:down?1:0,c2:down?1:0,c3:down?1:0,c4:down?1:0,key:key?1:0,...S});
}
if(typeof module!=='undefined')module.exports={S,V,M,START,LAUF,step,motorSperre};
