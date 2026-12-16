import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {evaluate} from './train_leaky_event_forecast.mjs';

export function checkReceipt(report) {
  assert.equal(report.events,50000);
  assert.deepEqual(report.cuts,[0,102,136,170]);
  assert.equal(report.discarded_events,78);
  assert.deepEqual(report.reports.map(r=>r.horizon_ms),[1,3,5]);
  for(const row of report.reports) {
    for(let i=0;i<row.splits.length;i++){
      const s=row.splits[i];
      assert(s.first_history_bin>=report.cuts[i]);
      assert(s.last_target_bin<report.cuts[i+1]);
      assert.equal(s.cell_examples,s.origins*432);
    }
    for(const model of Object.values(row.models)){
      assert(model.final_loss<model.initial_loss);
      assert(model.weights.every(Number.isFinite));
      assert(model.sd.every(v=>Number.isFinite(v)&&v>0));
    }
    for(const m of Object.values(row.metrics)){
      for(const [split,index] of [['calibration',1],['test',2]]){
        const x=m[split];
        assert.equal(x.n,row.splits[index].cell_examples);
        assert.equal(x.tp+x.fp+x.tn+x.fn,x.n);
        assert(Number.isFinite(x.brier)&&x.brier>=0&&x.brier<=1);
        assert(Number.isFinite(x.nll)&&x.nll>=0);
      }
    }
  }
}

test('retained receipt and temporal accounting',()=>{
  const report=JSON.parse(fs.readFileSync(new URL('../results/agent02_leaky_event_forecast.json',import.meta.url),'utf8'));
  checkReceipt(report);
});
test('malformed or too-short stream rejected',()=>{
  assert.throws(()=>evaluate('0 0 0 0'),/invalid event stream/);
  assert.throws(()=>evaluate(Array.from({length:101},(_,i)=>i/1e6+' 0 0 1').join('\n')),/duration/);
});
