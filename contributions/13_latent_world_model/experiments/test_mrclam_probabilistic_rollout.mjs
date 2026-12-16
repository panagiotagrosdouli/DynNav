import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {wrap,twist,compose} from './mrclam_motion_core.mjs';

export function checkReceipt(report) {
  assert.deepEqual(report.horizons_s,[1,3,5,10]);
  assert.equal(report.eval_stride_s,10);
  assert.equal(report.draws,32);
  assert.deepEqual(report.folds.map(f=>f.test_robot),[1,2,3,4,5]);
  for(const fold of report.folds){
    assert.equal(fold.training_robots.length,3);
    assert.deepEqual([...fold.training_robots,fold.calibration_robot,fold.test_robot].sort(),[1,2,3,4,5]);
    assert(fold.train_origins>0&&fold.calibration_origins>=30&&fold.test_origins>=30);
    assert.equal(fold.innovation_pools.all.count,fold.train_origins);
    assert.equal(fold.innovation_pools.low.count+fold.innovation_pools.high.count,fold.train_origins);
    assert(fold.model.W.flat().every(Number.isFinite));
    for(const h of report.horizons_s){
      const metrics=fold.metrics[h];
      for(const [name,m] of Object.entries(metrics)){
        assert.equal(m.n,fold.test_origins);
        assert.equal(m.calibration_n,fold.calibration_origins);
        for(const key of ['translation_coverage_90','heading_coverage_90','calibration_translation_coverage','calibration_heading_coverage'])
          assert(Number.isFinite(m[key])&&m[key]>=0&&m[key]<=1);
        assert(m.calibration_translation_coverage>=.9&&m.calibration_heading_coverage>=.9);
        assert(Number.isFinite(m.mean_translation_radius_m)&&m.mean_translation_radius_m>=0);
        assert(Number.isFinite(m.mean_heading_radius_rad)&&m.mean_heading_radius_rad>=0&&m.mean_heading_radius_rad<=Math.PI+1e-12);
        if(name.includes('bootstrap')){
          assert.equal(m.translation_rmse_m,metrics.history_point.translation_rmse_m);
          assert.equal(m.heading_rmse_rad,metrics.history_point.heading_rmse_rad);
          assert(m.raw_translation_coverage>=0&&m.raw_translation_coverage<=1);
          assert(m.raw_heading_coverage>=0&&m.raw_heading_coverage<=1);
        }else{
          assert.equal(m.raw_translation_coverage,null);
          assert.equal(m.raw_heading_coverage,null);
        }
      }
    }
  }
  for(const h of report.horizons_s)for(const [name,m] of Object.entries(report.pooled[h])){
    const rows=report.folds.map(f=>f.metrics[h][name]);
    const n=rows.reduce((s,x)=>s+x.n,0);
    assert.equal(m.n,n);
    assert(Math.abs(m.translation_rmse_m-Math.sqrt(rows.reduce((s,x)=>s+x.n*x.translation_rmse_m**2,0)/n))<1e-12);
    assert(Math.abs(m.translation_coverage_90-rows.reduce((s,x)=>s+x.n*x.translation_coverage_90,0)/n)<1e-12);
  }
}

export function checkMotion(){
  assert.deepEqual(twist(2,0),[2,0,0]);
  const p=compose([1,2,Math.PI/2],[2,0,Math.PI/2]);
  assert(Math.abs(p[0]-1)<1e-12&&Math.abs(p[1]-4)<1e-12);
  assert(Math.abs(Math.abs(p[2])-Math.PI)<1e-12);
  assert(Math.abs(wrap(3*Math.PI)-Math.PI)<1e-12);
}

test('retained five-fold receipt and calibration accounting',()=>{
  const report=JSON.parse(fs.readFileSync(new URL('../results/agent02_probabilistic_rollout.json',import.meta.url),'utf8'));
  checkReceipt(report);
});
test('body-frame motion known answers',checkMotion);
