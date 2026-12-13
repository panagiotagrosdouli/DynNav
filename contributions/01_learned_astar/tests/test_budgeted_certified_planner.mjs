import assert from 'node:assert/strict';
import {study} from '../experiments/eval_budgeted_certified_planner.mjs';
import {makeBudgetedRescueTables} from '../code/global_certified_landmarks.mjs';
const a=study({small:true}),b=study({small:true});assert.deepEqual(a,b);assert.equal(a.exactChecks,6);assert.equal(a.budgetChecks,18);
const records=[{hist:new Map([[0,100],[3,40],[7,10]]),pathFloor:1}];
assert.throws(()=>makeBudgetedRescueTables(8,records,8));
assert.throws(()=>makeBudgetedRescueTables(8,records,-1));
assert.equal(makeBudgetedRescueTables(8,[{hist:new Map([[0,2]]),pathFloor:2}],0).tables[0].get(255),2);
console.log(JSON.stringify({status:'passed',exactChecks:a.exactChecks,budgetChecks:a.budgetChecks,boundChecks:a.boundChecks,routeChecks:a.routeChecks},null,2));
