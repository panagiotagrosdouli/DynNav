// Run with node --test ...; real-data replay is separate and hash-bound.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {experiment} from './train_navwareset_forecast.mjs';

export function checkReceipt(report) {
  assert.equal(report.frames,2498);
  assert.deepEqual(report.cuts,[0,1498,1998,2498]);
  for(const row of report.reports) {
    const d=row.trained.diffusion;
    assert.equal(d.beta.length,48);
    assert.equal(d.denoisers.length,d.beta.length);
    assert(d.beta.every(x=>Number.isFinite(x)&&x>0&&x<1));
    const alpha=d.beta.reduce((p,b)=>p*(1-b),1);
    assert(alpha<=1e-5);
    assert(Math.abs(d.terminal_alpha_bar-alpha)<1e-15);
    assert(Math.abs(d.terminal_signal_amplitude-Math.sqrt(alpha))<1e-12);
    assert(Number.isFinite(d.training_mean_conditional_kl_to_standard_normal_upper_bound_nats));
    assert(d.training_mean_conditional_kl_to_standard_normal_upper_bound_nats>=0);
    assert(row.splits.every((s,i)=>s.first_history>=report.cuts[i]&&s.last_target<report.cuts[i+1]));
    for(const m of Object.values(row.occupancy)) {
      assert(Number.isFinite(m.brier)&&m.brier>=0&&m.brier<=1);
      assert(Number.isFinite(m.nll)&&m.nll>=0);
      assert.equal(m.tp+m.fn,row.splits[2].examples);
    }
  }
}

test('retained schedule, split boundaries and occupancy accounting',()=>{
  const report=JSON.parse(fs.readFileSync(new URL('../results/navwareset_forecast_agent02.json',import.meta.url),'utf8'));
  checkReceipt(report);
});
test('malformed input is rejected',()=>assert.throws(()=>experiment('bad'),/schema/));
