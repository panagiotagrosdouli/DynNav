import assert from 'node:assert/strict';
import {study} from '../experiments/eval_online_storage.mjs';
import {makeOnlineRescueTable,makeRescueTable} from '../code/global_certified_landmarks.mjs';
const a=study({small:true}),b=study({small:true});
assert.deepEqual(a,b);assert.equal(a.exactChecks,10);assert.equal(a.budgetChecks,30);
const h=new Map([[0,100],[3,40],[7,10]]);
const ref=makeRescueTable(8,h,1),t=makeOnlineRescueTable(8,h,1,{cacheEntries:0,maxBytes:265});
for(let i=0;i<1000;i++)assert.equal(t.get(i%256),ref.get(i%256));
assert.equal(t.stats.promotions,1);assert.equal(t.stats.peakTypedBytes,265);assert.equal(t.stats.payloadBytes,256);
const limited=makeOnlineRescueTable(8,h,1,{cacheEntries:0,maxBytes:264});
for(let i=0;i<1000;i++)assert.equal(limited.get(i%256),ref.get(i%256));
assert.equal(limited.stats.promotions,0);
assert.throws(()=>makeOnlineRescueTable(8,h,1,{maxBytes:8}));
assert.equal(makeOnlineRescueTable(8,h,150,{maxBytes:0}).get(255),150);
const cached=makeOnlineRescueTable(8,h,1,{cacheEntries:1});
assert.equal(cached.get(0),150);assert.equal(cached.get(1),100);assert.equal(cached.get(1),100);assert.equal(cached.stats.cacheHits,1);
assert.throws(()=>cached.get(256));
for(const [total,mode] of [[255,'dense8'],[256,'dense16'],[65535,'dense16'],[65536,'dense32']]){
 const wide=makeOnlineRescueTable(4,new Map(Array.from({length:16},(_,i)=>[i,i===0?total-15:1])),1);
 assert.equal(wide.stats.mode,mode);assert.equal(wide.get(0),total);assert.equal(wide.get(15),total-15);
}
console.log(JSON.stringify({status:'passed',exactChecks:a.exactChecks,budgetChecks:a.budgetChecks,boundChecks:a.boundChecks,componentChecks:a.componentChecks},null,2));
