// SPDX-License-Identifier: GPL-3.0-or-later
// Morsegeber für Schaltwarte und Antennenansicht: Text -> Folge von Zeichen und Pausen, im Takt abgespielt.
const MORSE={A:'.-',B:'-...',C:'-.-.',D:'-..',E:'.',F:'..-.',G:'--.',H:'....',I:'..',J:'.---',K:'-.-',L:'.-..',M:'--',N:'-.',O:'---',P:'.--.',Q:'--.-',R:'.-.',S:'...',T:'-',U:'..-',V:'...-',W:'.--',X:'-..-',Y:'-.--',Z:'--..',
0:'-----',1:'.----',2:'..---',3:'...--',4:'....-',5:'.....',6:'-....',7:'--...',8:'---..',9:'----.','.':'.-.-.-',',':'--..--','?':'..--..','/':'-..-.','=':'-...-','+':'.-.-.','-':'-....-',':':'---...','!':'-.-.--','@':'...-.-',Å:'.--.-',Ä:'.-.-',Ö:'---.',Ü:'..--'};
// '=' ist das Trennzeichen BT, '+' das Schlusszeichen AR; '@' steht in den Telegrammen des Vereins für das Verkehrsende SK.
const SCHLEIFE='VVV VVV VVV DE SAQ',WPM=15;
// Geber(wpm): start(text, endlos), stop(), takt(dt) -> 1 solange Taste unten; text() = zuletzt gesendete Zeichen
// Für den Lochstreifen: folge() = Elemente [Taste unten, Dauer in Punktlängen, Zeichen-Index], beginn(k) = Anfang von Element k,
// ort() = Punktlängen seit Textbeginn, dauer() = Länge des ganzen Textes, pos() = Index des laufenden Zeichens, fertig() = bis zum Ende gesendet
function Geber(wpm=WPM){
  const punkt=1.2/wpm;let q=null,i=0,r=0,t='',endlos=false,u0=[],lang=0,ende=false;
  return{
    start(text,immer){t=text.toUpperCase();const f=[];
      for(let j=0;j<t.length;j++){const c=MORSE[t[j]];if(!c){f.push([0,4,j]);continue}for(const z of c)f.push([1,z==='.'?1:3,j],[0,1,j]);f.push([0,2,j])}
      f.push([0,immer?10:4,t.length]);q=f.some(x=>x[0])?f:null;i=0;r=q?q[0][1]:0;endlos=!!immer;ende=false;u0=[];lang=0;for(const x of f){u0.push(lang);lang+=x[1]}},
    stop(){q=null;ende=false},aktiv:()=>!!q,endlos:()=>endlos&&!!q,
    takt(dt){if(!q)return 0;r-=dt/punkt;while(r<=0){if(++i>=q.length){if(!endlos){q=null;ende=true;return 0}i=0}r+=q[i][1]}return q[i][0]},
    text(n=24){if(!q)return'';const p=q[i][2];return t.slice(Math.max(0,p-n+1),p+1)},
    folge:()=>q,beginn:k=>u0[k],ort:()=>q?u0[i]+q[i][1]-r:-1,dauer:()=>q?lang:0,pos:()=>q?q[i][2]:-1,zeichen:()=>t,fertig:()=>ende,sekunden:()=>lang*punkt};
}
if(typeof module!=='undefined')module.exports={MORSE,Geber,SCHLEIFE,WPM};
