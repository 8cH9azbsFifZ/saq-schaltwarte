// SPDX-License-Identifier: GPL-3.0-or-later
// Prüft das Stationsmodell: Verriegelung, Hochlauf, Frequenz und Kompensation.
const a=require('assert'),{S,V,START,step,motorSperre}=require('../docs/sim.js');
const lauf=(t,k)=>{for(let i=0;i<t*50;i++)step(.02,typeof k==='function'?k(i):k)};
Object.assign(S,START);lauf(2,0);
a(motorSperre().includes('oil pump'));
Object.assign(S,{sw_oil:1,sw_wat:1,sw_air:1});lauf(4,0);a.equal(motorSperre(),'');
S.sw_a=1;lauf(6,0);Object.assign(S,{sw_500:1,wexc:.8,sw_motor:1});lauf(15,0);
S.w1=.6;S.sw_reg=1;lauf(15,0);a(Math.abs(V.df)<15,'Frequenz '+V.df);
Object.assign(S,{sw_field:1,sw_ant:1,w2:.6,wvar:.5,sw_send:1});lauf(5,1);a(Math.abs(V.ia-65)<3,'Antennenstrom '+V.ia);
lauf(3,0);a(V.ia<5&&V.ic>29);
const min=()=>{let m=0;lauf(20,i=>{m=Math.min(m,V.df);return Math.floor(i/10)%2});return m};
const mit=min();S.w2=0;const ohne=min();a(mit>-25&&ohne<-100,`mit ${mit}, ohne ${ohne}`);
console.log('Simulation in Ordnung');
