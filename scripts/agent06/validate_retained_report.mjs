// Structural checks of retained C19/C27 aggregate evidence; not raw-data validation.
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';

const methods = ['raw_term_frequency', 'development_fitted_tfidf'];
const near = (a,b) => Number.isFinite(a) && Number.isFinite(b) && Math.abs(a-b) <= 1e-12;
const count = x => Number.isSafeInteger(x) && x >= 0;
function validate(j) {
  const c = j.results.C19, pairs = new Map();
  for (const r of c.per_building) {
    assert(methods.includes(r.method) && typeof r.scan === 'string' && r.scan.length > 0);
    assert(count(r.queries) && r.queries > 0 && r.candidates === r.queries);
    assert(count(r.top1) && count(r.top5) && r.top1 <= r.top5 && r.top5 <= r.queries);
    const n = r.queries, missed = n-r.top5, middle = r.top5-r.top1;
    if (n <= 5) assert.equal(missed,0,'all candidates fit in top 5');
    const lo = r.top1 + middle/Math.min(5,n) + missed/n;
    const hi = r.top1 + middle/2 + missed/6;
    assert(Number.isFinite(r.reciprocal_rank) && r.reciprocal_rank >= lo-1e-12 && r.reciprocal_rank <= hi+1e-12,'impossible reciprocal-rank sum');
    if (!pairs.has(r.scan)) pairs.set(r.scan,new Map());
    const p=pairs.get(r.scan); assert(!p.has(r.method),'duplicate method/building'); p.set(r.method,r);
  }
  assert.equal(pairs.size,c.test_buildings);
  assert(pairs.size > 0);
  for (const p of pairs.values()) assert(p.size === 2 && p.get(methods[0]).queries === p.get(methods[1]).queries,'unpaired building');
  const totals={};
  for (const method of methods) {
    const rows=[...pairs.values()].map(p=>p.get(method));
    const n=rows.reduce((s,r)=>s+r.queries,0);
    const sums=Object.fromEntries(['top1','top5','reciprocal_rank'].map(k=>[k,rows.reduce((s,r)=>s+r[k],0)]));
    const m=c.metrics[method]; assert.equal(n,m.queries);
    for (const [k,v] of [['recall_at_1',sums.top1/n],['recall_at_5',sums.top5/n],['mrr',sums.reciprocal_rank/n]]) assert(near(m[k],v),`inconsistent ${method} ${k}`);
    assert(near(c.random_expected_recall_at_1,pairs.size/n),'inconsistent random baseline');
    totals[method]={queries:n,...sums};
  }
  const v=j.results.C27;
  for (const split of ['train','test']) assert(count(v[`${split}_cases`]) && v[`${split}_cases`]>0 && count(v[`${split}_positives`]) && v[`${split}_positives`] <= v[`${split}_cases`]);
  const tr=v.train_robots,te=v.test_robots;
  assert(Array.isArray(tr)&&Array.isArray(te)&&tr.length>0&&te.length>0&&[...tr,...te].every(x=>Number.isSafeInteger(x)&&x>0));
  assert.equal(new Set([...tr,...te]).size,tr.length+te.length,'overlapping or duplicate robot IDs');
  for(const [name,m] of Object.entries(v.models)) {
    assert.equal(m.test.n,v.test_cases);assert.equal(m.test.positives,v.test_positives);
    assert(Number.isFinite(m.test.brier)&&m.test.brier>=0&&m.test.brier<=1);
    assert(Number.isFinite(m.test.accuracy)&&m.test.accuracy>=0&&m.test.accuracy<=1);
    if(name==='prevalence') assert(near(m.train_probability,v.train_positives/v.train_cases));
    if(m.per_robot) {
      assert.deepEqual(m.per_robot.map(r=>r.robot).sort((a,b)=>a-b),[...te].sort((a,b)=>a-b));
      assert(m.per_robot.every(r=>count(r.n)&&r.n>0&&count(r.positives)&&r.positives<=r.n&&Number.isFinite(r.brier)&&r.brier>=0&&r.brier<=1&&Number.isFinite(r.accuracy)&&r.accuracy>=0&&r.accuracy<=1));
      assert.equal(m.per_robot.reduce((s,r)=>s+r.n,0),v.test_cases);
      assert.equal(m.per_robot.reduce((s,r)=>s+r.positives,0),v.test_positives);
      for(const metric of ['brier','accuracy']) assert(near(m.per_robot.reduce((s,r)=>s+r.n*r[metric],0)/v.test_cases,m.test[metric]),`inconsistent ${name} ${metric}`);
    }
  }
  return {c19:{buildings:pairs.size,totals},c27:{train_cases:v.train_cases,train_positives:v.train_positives,test_cases:v.test_cases,test_positives:v.test_positives,robot_disjoint:true,positive_class_evaluation_supported:v.test_positives>0&&v.test_positives<v.test_cases}};
}
function tests(j) {
  const checks = [
    ['aggregate recall tampering', x=>{x.results.C19.metrics[methods[0]].recall_at_1=0}],
    ['aggregate MRR tampering', x=>{x.results.C19.metrics[methods[0]].mrr=0}],
    ['impossible reciprocal rank', x=>{x.results.C19.per_building[0].reciprocal_rank=0}],
    ['duplicate pair', x=>{x.results.C19.per_building.push(x.results.C19.per_building[0])}],
    ['missing pair', x=>{x.results.C19.per_building.pop()}],
    ['incorrect random baseline', x=>{x.results.C19.random_expected_recall_at_1=0}],
    ['overlapping robot IDs', x=>{x.results.C27.test_robots[0]=x.results.C27.train_robots[0]}],
    ['invalid positive counts', x=>{x.results.C27.test_positives=x.results.C27.test_cases+1}],
    ['inconsistent model denominator', x=>{x.results.C27.models.distance_only.test.n++}],
    ['inconsistent weighted Brier', x=>{x.results.C27.models.distance_only.per_robot[0].brier=1}],
    ['incorrect prevalence baseline', x=>{x.results.C27.models.prevalence.train_probability=1}],
  ];
  return checks.map(([name,mutate])=>{const x=structuredClone(j);mutate(x);assert.throws(()=>validate(x),undefined,name);return name;});
}
const input=process.argv[2];if(!input)throw Error('Usage: node scripts/agent06/validate_retained_report.mjs INPUT [OUTPUT]');
const raw=fs.readFileSync(input),j=JSON.parse(raw);
const report={scope:'Structural retained-aggregate verification only; no raw acquisition, independent ground truth or physical validation.',input_sha256:crypto.createHash('sha256').update(raw).digest('hex'),checks:validate(j),passed_negative_control_tests:tests(j)};
const output=JSON.stringify(report,null,2)+'\n';if(process.argv[3])fs.writeFileSync(process.argv[3],output);else process.stdout.write(output);
