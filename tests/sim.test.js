// SPDX-License-Identifier: GPL-3.0-or-later
// Prüft das Stationsmodell entlang des belegten Anfahrablaufs (doku/quellen.md).
const a=require('assert'),{S,V,M,B,START,LAUF,step,motorSperre}=require('../docs/sim.js');
let t=0;const lauf=(s,k)=>{for(let i=0;i<s*50;i++){step(.02,typeof k==='function'?k(i):k||0);t+=.02}};
const nah=(x,z,tol,was)=>a(Math.abs(x-z)<=tol,`${was}: ${x.toFixed(1)} statt ${z} ± ${tol}`);
const kalt=()=>{Object.assign(S,START);Object.assign(M,{n:0,pw:0,pa:0,g:0,u5:0,u2:0,ife:0,reg:0,ia:0,mag:0,heat:0,trip:''});for(const k in B)B[k]=0;t=0};

// 1 Kalte Station: nichts läuft, kein Alarm ohne Netz
kalt();lauf(1);a.equal(V.ul,0);a.equal(V.bell,0);a(motorSperre().includes('main switch'));
// 2 Hauptschalter: 2300 V, Alarmglocke, weil Kühlwasser und Öldruck fehlen
S.sw_main=1;lauf(2);nah(V.ul,2300,5,'Netzspannung');a.equal(V.bell,1,'Glocke');a(motorSperre().includes('water'));
// 3 Kühlwasser über 30 psi
S.sw_wat=1;lauf(10);a(V.pwat>=30,'Wasserdruck '+V.pwat);a.equal(V.l_wat,1);a(motorSperre().includes('circulation'));
// 4 Umwälzpumpen, 5 Hilfsölpumpe: Glocke aus
S.sw_circ=1;lauf(1);a(motorSperre().includes('oil'));S.sw_oil=1;lauf(6);a.equal(V.bell,0,'Glocke aus');a.equal(motorSperre(),'');
// Anlasser nicht unten: Motor gesperrt
S.w1=.4;a(motorSperre().includes('rheostat'));S.w1=0;
// 6 Hauptmotor: etwa 150 A bei 1200 bis 1300 V
S.sw_motor=1;lauf(1);nah(V.im,150,12,'Anlaufstrom');a(V.um>1200&&V.um<1300,'Anlaufspannung '+V.um);
// 7, 8 nach etwa 3 Minuten rund 600 U/min und 75 bis 80 A; eingebaute Ölpumpe trägt
lauf(170);a(V.nmot>580&&V.nmot<640,'Drehzahl nach 3 min '+V.nmot);a(V.im>62&&V.im<85,'Strom nach 3 min '+V.im);a.equal(V.l_oil,1);
S.sw_oil=0;lauf(5);a.equal(V.bell,0,'Glocke bleibt aus');a.equal(S.sw_motor,1);
// 9 Gleichstromsätze; 500-V-Generator erregt: etwa 2000 V am Motor, Drehzahl steigt
const n0=V.nmot;S.sw_dc=1;lauf(8);S.wexc=.8;lauf(25);nah(V.u500,500,10,'500 V');nah(V.u250,250,8,'250 V');nah(V.um,2000,60,'Motorspannung');a(V.nmot>n0+40);a.equal(V.l_dc,1);
// 10 Anlasser über Taster anheben
B.b1u=1;lauf(9.2);B.b1u=0;nah(S.w1,.55,.02,'Anlasserpegel');
// 11 Feld ein, 12 Automatik: 17 200 Hz, Motorspannung um 2000 V
S.sw_field=1;lauf(8);nah(V.ife,6,.3,'Feldstrom');S.sw_reg=1;lauf(40);nah(V.f,17200,10,'Frequenz');a.equal(V.l_reg,1);a(V.um>1700&&V.um<2250,'Motorspannung '+V.um);
nah(V.nmot,711.3,.5,'Motordrehzahl');nah(V.ngen,2115,2,'Generatordrehzahl');
// 13 Gebläse, 14 Antenne: Taste auf fast kein Strom, Taste zu 60 bis 65 A
S.sw_air=1;S.sw_ant=1;S.wvar=.5;lauf(5);a(V.ia<5,'Antennenstrom Taste auf '+V.ia);a(V.imag>15,'Magnetverstärker');
S.w2=.55;lauf(8,1);nah(V.ia,65,3,'Antennenstrom');a(V.imag<3);a.equal(V.l_key,1);nah(V.f,17200,12,'Frequenz unter Last');a(V.pant>70&&V.pant<85,'Antennenleistung '+V.pant);
// Variometer verstimmt: weniger Antennenstrom
S.wvar=.3;lauf(2,1);a(V.ia<30,'verstimmt '+V.ia);S.wvar=.5;lauf(3,0);
// 15 Tasten: Frequenz bleibt mit Kompensation innerhalb ±10 Hz, ohne fällt sie stärker ab
const hub=()=>{let lo=1e9,hi=0;lauf(20,i=>{if(i>300){lo=Math.min(lo,V.f);hi=Math.max(hi,V.f)}return Math.floor(i/10)%2});return[lo-17200,hi-17200]};
const mit=hub();S.w2=0;const ohne=hub();a(mit[0]>-10&&mit[1]<10,'mit Kompensation '+mit);a(ohne[0]<mit[0]-3,`ohne Kompensation ${ohne} gegen ${mit}`);S.w2=.55;
// Laufender Zustand als Startbild: stabil
Object.assign(S,LAUF);lauf(30);nah(V.f,17200,10,'Laufzustand');
// Ohne Gebläse werden die Tastrelais warm
S.sw_air=0;lauf(15,1);a(V.heat>.5,'Relaiswärme '+V.heat);S.sw_air=1;lauf(10);a(V.heat<.1);
// Abstellen: Feld, 500 V, Motor, Gleichstrom; Alarm bei fallendem Öldruck, Hilfspumpe für den Auslauf, etwa 9 Minuten
S.sw_field=0;S.wexc=.15;S.sw_motor=0;S.sw_dc=0;S.sw_ant=0;S.sw_reg=0;lauf(300);a.equal(V.bell,1,'Ölalarm im Auslauf');S.sw_oil=1;lauf(3);a.equal(V.bell,0);
let aus=303;while(V.nmot>0&&aus<1200){lauf(5);aus+=5}a(aus>420&&aus<660,'Auslauf '+aus+' s');
// Hauptschalter aus lässt Motor und Gleichstrom abfallen
Object.assign(S,LAUF);lauf(5);S.sw_main=0;lauf(1);a.equal(S.sw_motor,0);a.equal(S.sw_dc,0);a.equal(V.ul,0);
// Ölmangel bei laufendem Motor löst aus
kalt();Object.assign(S,{sw_main:1,sw_wat:1,sw_circ:1,sw_oil:1});lauf(12);S.sw_motor=1;lauf(20);S.sw_oil=0;lauf(8);a.equal(S.sw_motor,0,'Ölauslösung');a(M.trip.includes('oil'));
// Morsegeber: Takt nach Morsenorm, Daten für den Lochstreifen, Telegramm vollständig sendbar
{const {Geber,MORSE}=require('../docs/morse.js'),{TELEGRAMM}=require('../docs/telegramm.js'),g=Geber(15);
 g.start('E T',false);a.equal(g.dauer(),18,'Dauer von "E T" in Punktlängen');
 let an=0,n=0;while(g.aktiv()&&n++<1e5)an+=g.takt(.001);nah(an*.001,.32,.01,'Tastzeit von "E T" in Sekunden');a(g.fertig(),'Text bis zum Ende gesendet');
 g.start('E',false);g.stop();a(!g.fertig(),'abgebrochen ist nicht fertig');
 a.deepEqual([...new Set([...TELEGRAMM.text.toUpperCase()].filter(c=>c!==' '&&!MORSE[c]))],[],'jedes Zeichen des Telegramms hat einen Morsecode');
 g.start(TELEGRAMM.text,false);a(g.folge().every((e,k)=>!e[0]||g.beginn(k)%2===0),'jedes Zeichen beginnt auf einem Transportloch');
 nah(g.sekunden()/60,7.6,.6,'Dauer des Telegramms in Minuten');a(/^https:\/\/alexander\.n\.se\//.test(TELEGRAMM.quelle),'Quelle des Telegramms')}
console.log('Simulation in Ordnung');
