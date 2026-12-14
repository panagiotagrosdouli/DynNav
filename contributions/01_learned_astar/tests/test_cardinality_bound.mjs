import assert from 'node:assert/strict';
import {study} from '../experiments/eval_cardinality_bound.mjs';
import {cardinalityLowerBound,selectGlobal} from '../code/global_certified_landmarks.mjs';
const a=study({small:true}),b=study({small:true});
assert.deepEqual(a,b);assert.equal(a.exactChecks,10);assert.equal(a.budgetChecks,30);assert.ok(a.branchAudits>0);
// Disjoint rescue sets, one remaining slot, two queries; joint bound exceeds independent minima.
const floor=(m,q)=>10-4*Number(Boolean(m&(1<<q)));
assert.equal(cardinalityLowerBound(0,3,1,2,floor,[6,6]),16);
assert.throws(()=>cardinalityLowerBound(1,1,1,2,floor,[6,6]));
const args={n:3,k:1,costs:[0],lowerBound:()=>1,evaluate:()=>({status:'found',cost:0,expanded:1,path:[0]})};
assert.throws(()=>selectGlobal({...args,splitStrategy:'bad'}));
assert.equal(selectGlobal({...args,cardinalityBound:true,splitStrategy:'strong',tiePruning:true}).best.mask,1);
console.log(JSON.stringify({status:'passed',exactChecks:a.exactChecks,budgetChecks:a.budgetChecks,branchAudits:a.branchAudits,deterministicReplay:true},null,2));
