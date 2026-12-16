import test from 'node:test';
import assert from 'node:assert/strict';
import {evaluate} from '../contributions/15_neuromorphic_sensing/experiments/eval_davis_event_activity.mjs';
import {analyze} from '../contributions/17_topological_semantic_maps/experiments/eval_matterport_connectivity.mjs';
const stream=duration=>Array.from({length:50000},(_,i)=>`${i*duration/49999} 0 0 1`).join('\n');
test('C15 rejects empty temporal split',()=>assert.throws(()=>evaluate(stream(0)),/duration/));
test('C15 rejects excessive temporal allocation',()=>assert.throws(()=>evaluate(stream(11)),/duration/));
test('C15 valid fixture yields finite Brier',()=>{
 const r=evaluate(stream(.15));
 assert.equal(r.events,50000);
 assert.ok(r.results.every(x=>Number.isFinite(x.metrics.markov.brier)));
});
const pose=x=>[1,0,0,x,0,1,0,0,0,0,1,0,0,0,0,1];
const graph=path=>({path,blob:'fixture',bytes:1,rows:[{included:true,pose:pose(0),unobstructed:[false,true]},{included:true,pose:pose(1),unobstructed:[true,false]}]});
test('C17 rejects duplicated building',()=>assert.throws(()=>analyze([graph('a'),graph('a')]),/distinct/));
test('C17 rejects nonboolean adjacency',()=>{
 const a=graph('a');a.rows[0].unobstructed[1]='false';
 assert.throws(()=>analyze([a,graph('b')]),/adjacency/);
});
test('C17 valid disjoint graphs',()=>assert.equal(analyze([graph('a'),graph('b')]).test_macro_f1_calibrated,1));
