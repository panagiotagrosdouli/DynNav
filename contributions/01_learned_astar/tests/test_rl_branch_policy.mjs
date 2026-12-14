import assert from 'node:assert/strict';
import {study} from '../experiments/eval_rl_branch_policy.mjs';
import {selectGlobal} from '../code/global_certified_landmarks.mjs';
import {probability} from '../code/rl_branch_policy.mjs';
const a=study({small:true}),b=study({small:true});
assert.deepEqual(a,b);assert.equal(a.exactChecks,12);assert.equal(a.budgetChecks,24);
const args={n:3,k:1,costs:[0],lowerBound:()=>1,evaluate:()=>({status:'found',cost:0,expanded:1,path:[0]})};
for(const invalid of [-1,2,NaN,null])assert.throws(()=>selectGlobal({...args,branchChoice:()=>invalid}));
assert.throws(()=>selectGlobal({...args,branchChoice:()=>0,branchPriority:()=>0}));
assert.throws(()=>probability([NaN],[1]));
for(const pick of [0,1]){
 const r=selectGlobal({...args,tiePruning:true,branchChoice:()=>pick});
 assert.equal(r.best.mask,1);assert.equal(r.certified,true);
}
console.log(JSON.stringify({status:'passed',exactChecks:a.exactChecks,budgetChecks:a.budgetChecks,deterministicReplay:true},null,2));
