import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {graph,fit,calibrate,score,summarize} from './agent02_geometry_graph_core.mjs';

export function checkReceipt(training,calibration,result,source) {
  const splits=['train','calibration','test'].map(s=>source.manifest.filter(f=>f.split===s).map(f=>f.path));
  assert.deepEqual(splits.map(x=>x.length),[6,7,13]);
  assert.equal(new Set(splits.flat()).size,26);
  assert(source.manifest.every(f=>/^[0-9a-f]{40}$/.test(f.blob)&&Number.isSafeInteger(f.bytes)&&f.bytes>0));
  assert.deepEqual(training.training.map(x=>x.path),splits[0]);
  assert.deepEqual(calibration.buildings,splits[1]);
  assert.deepEqual(result.rows.map(x=>x.path),splits[2]);
  assert.equal(result.complete,true);
  assert.deepEqual(result.source,source.manifest.filter(f=>f.split==='test'));
  for(const [name,m] of Object.entries(training.models)){
    assert.deepEqual(m.training_buildings,splits[0]);
    assert(m.final_loss<m.initial_loss);
    assert(m.weights.every(Number.isFinite));
    assert(m.sd.every(x=>Number.isFinite(x)&&x>0));
    const selected=calibration.thresholds[name].reduce((a,b)=>b.macro_f1>a.macro_f1?b:a);
    assert.equal(calibration.selected_thresholds[name],selected.value);
  }
  assert.equal(calibration.selected_radius_m,calibration.radii.reduce((a,b)=>b.macro_f1>a.macro_f1?b:a).value);
  for(const row of result.rows){
    assert.equal(row.unordered_pairs,row.viewpoints*(row.viewpoints-1)/2);
    for(const m of Object.values(row.metrics)){
      assert.equal(m.tp+m.fn,row.reference_edges);
      assert.equal(m.tp+m.fp+m.fn+m.tn,row.unordered_pairs);
      assert.equal(m.missing_reachable_pairs+m.shorter_hop_pairs+m.longer_hop_pairs+m.equal_hop_pairs,m.reference_reachable_pairs);
      assert.equal(m.spurious_reachable_pairs+m.shorter_hop_pairs+m.longer_hop_pairs+m.equal_hop_pairs,m.predicted_reachable_pairs);
      assert(m.average_precision>=0&&m.average_precision<=1+1e-12);
      assert(m.brier===null||(Number.isFinite(m.brier)&&m.brier>=0&&m.brier<=1));
    }
  }
  assert.deepEqual(summarize(result.rows),result.summary);
}
export function checkSynthetic(){
  const coords=[[0,0,0],[1,0,0],[2,0,0],[3,0,0]];
  const rows=coords.map((p,i)=>({included:true,pose:[1,0,0,p[0],0,1,0,p[1],0,0,1,p[2],0,0,0,1],
     unobstructed:coords.map((_,j)=>Math.abs(i-j)===1)}));
  const g=graph({path:'synthetic_chain',rows});
  assert.equal(g.n,4);
  assert.equal(g.positive,3);
  assert.equal(g.pairs.length,6);
  const a=score(g,{}, {selected_radius_m:1});
  assert.equal(a.metrics.calibrated_radius.tp,3);
  assert.equal(a.metrics.calibrated_radius.fp,0);
  assert.equal(a.metrics.calibrated_radius.equal_hop_pairs,6);
  const b=score(g,{}, {selected_radius_m:2});
  assert.equal(b.metrics.calibrated_radius.fp,2);
  assert.equal(b.metrics.calibrated_radius.shorter_hop_pairs,3);
  const c=score(g,{}, {selected_radius_m:.5});
  assert.equal(c.metrics.calibrated_radius.missing_reachable_pairs,6);
  // Labels cannot affect geometric predictors.
  const changed=rows.map((r,i)=>({...r,unobstructed:r.unobstructed.map((v,j)=>i!==j&&!v)}));
  const q=graph({path:'synthetic_label_mutation',rows:changed});
  assert.deepEqual(q.pairs.map(({y,...p})=>p),g.pairs.map(({y,...p})=>p));
  const bad=structuredClone(rows);bad[0].unobstructed[1]=false;
  assert.throws(()=>graph({path:'asymmetric',rows:bad}),/asymmetric/);
  const nonfinite=structuredClone(rows);nonfinite[0].pose[3]=Infinity;
  assert.throws(()=>graph({path:'nonfinite',rows:nonfinite}),/invalid graph row/);
  assert.throws(()=>graph({path:'too_short',rows:rows.slice(0,2)}),/size/);
}
const read=name=>JSON.parse(fs.readFileSync(new URL(name,import.meta.url),'utf8'));
test('retained building splits and all metric accounting',()=>checkReceipt(
  read('../results/agent02_topology_training.json'),read('../results/agent02_topology_calibration.json'),
  read('../results/agent02_topology_test.json'),read('./agent02_topology_sources.json')));
test('known graph topology, input rejection and label independence',()=>checkSynthetic());
