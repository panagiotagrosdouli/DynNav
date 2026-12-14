import assert from 'node:assert/strict';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
let checks=0;
for(let mask=0;mask<512;mask++){
 const g=Array.from({length:9},(_,i)=>(mask>>i)&1);
 const b=createPlanner(3,3,g,{landmarkCount:4}),n=createPlanner(3,3,g,{landmarkCount:4,landmarkStorage:'adaptive'});
 assert.deepEqual(b.landmarkIds,n.landmarkIds);
 for(let s=0;s<9;s++)for(let t=0;t<9;t++){
  assert.deepEqual(b.plan(s,t,{mode:'euclidean'}),n.plan(s,t,{mode:'euclidean'}));
  assert.deepEqual(b.planProgressive(s,t,{initial:0,certify:true,trace:true}),n.planProgressive(s,t,{initial:0,certify:true,trace:true}));checks+=2;
 }
}
const boundaries=[];
for(const len of [128,129,32768,32769]){
 const n=createPlanner(len,1,new Uint8Array(len).fill(1),{landmarkCount:1,landmarkStorage:'adaptive'});
 const expected=len<=128?1:len<=32768?2:4;
 assert.deepEqual(n.metadata.landmarkWidths,[expected]);assert.equal(n.heuristic(0,len-1),len-1);
 boundaries.push({len,bytesPerDistance:expected});
}
assert.throws(()=>createPlanner(1,1,[1],{landmarkStorage:'invalid'}));
console.log(JSON.stringify({checks,boundaries},null,2));
