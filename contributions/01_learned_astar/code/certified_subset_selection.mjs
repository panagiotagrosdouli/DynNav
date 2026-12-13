function selectCertified(candidateCount,queryCount,order,evaluate,{cap=true,reorder=true}={}){
 if(!Number.isSafeInteger(candidateCount)||candidateCount<1||!Number.isSafeInteger(queryCount)||queryCount<1||!Array.isArray(order)||order.length!==candidateCount||new Set(order).size!==candidateCount||order.some(i=>!Number.isSafeInteger(i)||i<0||i>=candidateCount))throw Error("invalid selection dimensions/order");
 let best=null,work=0,calls=0,complete=0,pruned=0,capped=0;
 const floors=[],first=[],events=[];
 function run(i,q,limit){
  const a=evaluate(i,q,limit);calls++;
  if(!a||!Number.isSafeInteger(a.expanded)||a.expanded<0||a.expanded>limit)throw Error("invalid expansion result");
  work+=a.expanded;if(!Number.isSafeInteger(work))throw Error("work overflow");
  if(a.status==="expansion_limit"){if(limit===Infinity||a.expanded!==limit)throw Error("invalid capped result");return a;}
  if(a.status!=="found"||!Number.isSafeInteger(a.cost)||a.cost<0||a.expanded<a.cost+1)throw Error("requires exact reachable unit-grid path");
  return a;
 }
 const safe=n=>{if(!Number.isSafeInteger(n))throw Error("objective overflow");return n;};
 for(let q=0;q<queryCount;q++){const a=run(order[0],q,Infinity);floors.push(a.cost+1);first.push(a.expanded);}
 best={index:order[0],objective:safe(first.reduce((a,b)=>a+b,0))};complete++;
 events.push({index:order[0],status:"complete",objective:best.objective,queries:queryCount});
 const Q=Array.from({length:queryCount},(_,i)=>i);
 if(reorder)Q.sort((a,b)=>(first[b]-floors[b])-(first[a]-floors[a])||a-b);
 const suffix=Array(queryCount+1).fill(0);for(let z=queryCount-1;z>=0;z--)suffix[z]=safe(suffix[z+1]+floors[Q[z]]);
 for(const i of order.slice(1)){
  let partial=0,n=0,reason=null,lower=null;
  const threshold=best.objective-(i>best.index?1:0);
  for(let z=0;z<queryCount;z++){
   const q=Q[z],lb=safe(partial+suffix[z]);
   if(lb>threshold){reason="remaining_floor";lower=lb;break;}
   const limit=cap?threshold-partial-suffix[z+1]:Infinity;
   const a=run(i,q,limit);n++;
   if(a.status==="expansion_limit"){reason="capped_search";capped++;lower=safe(partial+a.expanded+1+suffix[z+1]);break;}
   if(a.cost+1!==floors[q])throw Error("query optimum changed");
   partial=safe(partial+a.expanded);
  }
  if(reason){if(lower<=threshold)throw Error("invalid pruning bound");pruned++;events.push({index:i,status:"pruned",reason,lower,threshold,queries:n});continue;}
  complete++;events.push({index:i,status:"complete",objective:partial,queries:n});
  if(partial<best.objective||(partial===best.objective&&i<best.index))best={index:i,objective:partial};
 }
 return {...best,work,calls,complete,pruned,capped,queryOrder:Q,events};
}
export {selectCertified};
