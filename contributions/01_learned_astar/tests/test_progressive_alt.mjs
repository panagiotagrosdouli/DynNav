import {createPlanner} from '../code/optimal_grid_planner.mjs';
function test(createPlanner){
 let cases=0;
 for(let mask=0;mask<512;mask++){
  const g=Array.from({length:9},(_,i)=>(mask>>i)&1),p=createPlanner(3,3,g,{landmarkCount:4}),order=p.landmarkIds.map((_,i)=>i);
  for(let s=0;s<9;s++)for(let t=0;t<9;t++){
   const base=p.plan(s,t,{mode:'euclidean'}),eager=p.planProgressive(s,t,{trace:true});
   const signature=q=>JSON.stringify([q.status,q.cost,q.path,q.expanded]);
   if(signature(base)!==signature(eager))throw Error('eager mismatch');
   for(const certify of [false,true])for(const initial of [0,Math.min(1,order.length)]){
    const q=p.planProgressive(s,t,{order:[...order].reverse(),initial,batch:1,certify,trace:true});
    if(signature(q)!==signature(base)||JSON.stringify(q.expansionOrder)!==JSON.stringify(eager.expansionOrder)||q.terms>eager.terms)throw Error('progressive mismatch');cases++;
   }
  }
 }
 return {status:'passed',synthetic_progressive_checks:cases};
}
console.log(JSON.stringify(test(createPlanner),null,2));
