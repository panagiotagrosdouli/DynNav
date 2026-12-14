import assert from 'node:assert/strict';
import {study} from '../experiments/eval_learned_global_order.mjs';
import {rankPredict} from '../code/learned_global_order.mjs';
const a=study({small:true}),b=study({small:true});
assert.deepEqual(a,b);
assert.equal(a.trainingOverlap,0);
assert.equal(a.exactChecks,24);
assert.equal(a.budgetChecks,48);
for(const model of [a.models.linear,...a.models.mlp]){
 assert.ok(Number.isFinite(model.finalMSE));
 assert.throws(()=>rankPredict(model,[NaN]));
}
console.log(JSON.stringify({status:'passed',exactChecks:a.exactChecks,budgetChecks:a.budgetChecks,deterministicReplay:true},null,2));
