import {createPlanner} from '../code/optimal_grid_planner.mjs';
function subsetTests(createPlanner){
 let calls=0;
 for(let mask=0;mask<512;mask++){
 const g=Array.from({length:9},(_,i)=>(mask>>i)&1),p=createPlanner(3,3,g,{landmarkCount:4}),k=p.landmarkIds.length,sets=[[],Array.from({length:k},(_,i)=>i),Array.from({length:k},(_,i)=>i).filter(i=>i%2===1)];
 for(let s=0;s<9;s++)for(let t=0;t<9;t++){
 const q=p.plan(s,t);
 for(const landmarkIndices of sets){
  const r=p.plan(s,t,{mode:'euclidean',landmarkIndices});
  if(r.cost!==q.cost||r.status!==q.status)throw Error('subset status/cost');
  if(r.status==='found'&&(r.path.length!==r.cost+1||r.path[0]!==s||r.path.at(-1)!==t||r.path.some((v,i)=>!g[v]||(i&&Math.abs(v%3-r.path[i-1]%3)+Math.abs(Math.floor(v/3)-Math.floor(r.path[i-1]/3))!==1))))throw Error('subset path');
  calls++;
 }
 }
 }
 const p=createPlanner(2,2,[1,1,1,1],{landmarkCount:2});
 for(const indices of [[0,0],[-1],[2],[.5],"0"]){let failed=false;try{p.plan(0,3,{landmarkIndices:indices});}catch{failed=true;}if(!failed)throw Error('bad subset accepted');}
 return {status:'passed',synthetic_subset_checks:calls};
}
console.log(JSON.stringify(subsetTests(createPlanner),null,2));
