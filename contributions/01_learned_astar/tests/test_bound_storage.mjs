import assert from 'node:assert/strict';
import {study} from '../experiments/eval_bound_storage.mjs';
import {makeRescueTable} from '../code/global_certified_landmarks.mjs';
const a=study({small:true}),b=study({small:true});
assert.deepEqual(a,b);assert.equal(a.exactChecks,8);assert.equal(a.budgetChecks,24);
for(const [total,mode] of [[255,'dense8'],[256,'dense16'],[65535,'dense16'],[65536,'dense32']]){
 const h=new Map([[0,total-1],[65535,1]]);
 for(const storage of ['adaptive','sparse','auto']){
  const t=makeRescueTable(16,h,1,{storage,cacheEntries:2});
  if(storage==='adaptive')assert.equal(t.stats.mode,mode);
  for(const m of [0,1,65535,3,0,2,65534,65534])assert.equal(t.get(m),m?total-1:total);
 }
}
const c=makeRescueTable(16,new Map([[0,5]]),5,{storage:'auto'});
assert.equal(c.stats.mode,'constant');assert.equal(c.stats.payloadBytes,0);assert.equal(c.get(65535),5);
const s=makeRescueTable(4,new Map([[0,2],[3,4]]),1,{storage:'sparse',cacheEntries:1});
assert.equal(s.get(0),6);assert.equal(s.get(1),2);assert.equal(s.get(0),6);assert.equal(s.get(0),6);assert.equal(s.stats.cacheHits,1);
assert.throws(()=>makeRescueTable(16,new Map([[65536,1]]),1));
assert.throws(()=>makeRescueTable(16,new Map([[0,2147483646],[1,1]]),1));
assert.throws(()=>s.get(-1));
console.log(JSON.stringify({status:'passed',exactChecks:a.exactChecks,budgetChecks:a.budgetChecks,boundChecks:a.boundChecks,deterministicReplay:true},null,2));
