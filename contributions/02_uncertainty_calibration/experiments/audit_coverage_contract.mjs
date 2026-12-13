// C02.6: exact finite combinatorial controls, not robotic data.
function auditCoverageContract(){
 const levels=[50,60,75,90,95,99], assert=(ok,msg)=>{if(!ok)throw Error(msg);};
 const k=(n,q)=>Math.floor(((n+1)*q+99)/100);
 const quant=(a,q)=>{const j=k(a.length,q);return j>a.length?Infinity:[...a].sort((x,y)=>x-y)[j-1];};
 let rankChecks=0,distinctChecks=0,groupChecks=0,selectionChecks=0;
 function vectors(n){return Array.from({length:3**n},(_,i)=>Array.from({length:n},(_,j)=>Math.floor(i/3**j)%3));}
 for(let m=2;m<=8;m++)for(const a of vectors(m))for(const q of levels){
   let covered=0;for(let i=0;i<m;i++)if(a[i]<=quant(a.filter((_,j)=>j!==i),q))covered++;
   assert(covered>=k(m-1,q),"rank lower bound");rankChecks++;
 }
 for(const m of [10,20,21,32,100,101,129])for(const q of levels){
   const a=Array.from({length:m},(_,i)=>i);
   const covered=a.filter((x,i)=>x<=quant(a.filter((_,j)=>j!==i),q)).length;
   assert(covered===k(m-1,q),"distinct rank equality");distinctChecks++;
 }
 for(let a=1;a<=4;a++)for(let b=1;b<=4;b++)for(const x of vectors(a))for(const y of vectors(b))for(const q of [50,60,75,90,95,99]){
   assert(Math.max(quant(x,q),quant(y,q))>=quant([...x,...y],q),"group domination");groupChecks++;
 }
 for(let n=1;n<=40;n++)for(let accepted=0;accepted<=n;accepted++)for(let missed=0;missed<=n;missed++){
   for(let issuedMiss=Math.max(0,missed-(n-accepted));issuedMiss<=Math.min(missed,accepted);issuedMiss++){
     if(accepted)assert(issuedMiss/accepted<=Math.min(1,missed/accepted),"selection bound");
     selectionChecks++;
   }
 }
 const population=Array.from({length:20},(_,i)=>({score:i===19?1:0,gate:i===19}));
 let covered=0,issued=0,coveredIssued=0;
 for(let i=0;i<population.length;i++){
   const p=population[i],radius=quant(population.filter((_,j)=>i!==j).map(x=>x.score),95);
   if(p.score<=radius)covered++;
   if(p.gate){issued++;if(p.score<=radius)coveredIssued++;}
 }
 assert(covered===19&&issued===1&&coveredIssued===0,"selective counterexample");
 const rollingRadius=quant(Array(32).fill(0),95);
 assert(rollingRadius===0&&1>rollingRadius,"shift counterexample");
 assert(quant(Array(18).fill(0),95)===Infinity&&quant(Array(19).fill(0),95)===0,"finite threshold");
 return {kind:"exact combinatorial software controls; no recorded or simulated robot observations",rankChecks,distinctChecks,groupChecks,selectionChecks,additionalAssertions:3,selectiveCounterexample:{population:20,covered,issued,coveredIssued},shiftCounterexample:{pastScores:32,rollingRadius,nextScore:1},minimumFiniteCalibration:{90:9,95:19,99:99}};
}
console.log(JSON.stringify(auditCoverageContract(), null, 2));
