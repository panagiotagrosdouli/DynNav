// Shared-cell CVaR regret. See docs/SHARED_CELL_REGRET_2026-12-14.md.
function pairGap(a,b,alpha){
 if(!Number.isFinite(alpha)||alpha<0||alpha>=1||!Array.isArray(a)||!Array.isArray(b)||!a.length||!b.length||a.some(x=>typeof x!=="string"||!x)||b.some(x=>typeof x!=="string"||!x))throw Error("invalid route or alpha");
 const A=new Set(a),B=new Set(b);
 if(A.size!==a.length||B.size!==b.length)throw Error("simple routes required");
 const common=a.filter(x=>B.has(x)).length,onlyA=a.length-common,beta=1-alpha;
 let gap=-Infinity,kstar=0;
 for(let k=0;k<=common;k++){
  const g=Math.min(1,(onlyA+k)/(beta*a.length))-Math.min(1,k/(beta*b.length));
  if(g>gap){gap=g;kstar=k}
 }
 return {riskGap:gap,common,onlyA,witnessShared:kstar};
}
function selectShared(routes,lambda,alpha){
 if(!Array.isArray(routes)||!routes.length||!Number.isFinite(lambda)||lambda<0||!Number.isFinite(alpha)||alpha<0||alpha>=1)throw Error("invalid configuration");
 if(routes.some(r=>typeof r.name!=="string"||!r.name||!Array.isArray(r.cells))||new Set(routes.map(r=>r.name)).size!==routes.length)throw Error("invalid candidates");
 for(const r of routes)pairGap(r.cells,r.cells,alpha);
 const scores=routes.map(a=>{
  const pairs=routes.filter(b=>b!==a).map(b=>{const p=pairGap(a.cells,b.cells,alpha);return {other:b.name,...p,objectiveGap:a.cells.length-b.cells.length+lambda*p.riskGap}});
  return {name:a.name,steps:a.cells.length,sharedRegret:Math.max(0,...pairs.map(p=>p.objectiveGap)),independentRegret:Math.max(0,...routes.filter(b=>b!==a).map(b=>a.cells.length-b.cells.length+lambda)),pairs};
 });
 if(scores.some(x=>!Number.isFinite(x.independentRegret)||x.sharedRegret>x.independentRegret+1e-10))throw Error("bound violation");
 const choose=key=>[...scores].sort((a,b)=>a[key]-b[key]||a.steps-b.steps||a.name.localeCompare(b.name))[0].name;
 return {sharedWinner:choose("sharedRegret"),independentWinner:choose("independentRegret"),scores};
}
export {pairGap,selectShared};
