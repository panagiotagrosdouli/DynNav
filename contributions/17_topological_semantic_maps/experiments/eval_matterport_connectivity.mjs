import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
export function analyze(input){
 if(!Array.isArray(input)||input.length<2||new Set(input.map(x=>x.path)).size!==input.length)throw Error('Need distinct training and test building files');
 const thresholds=[0.5,1,1.5,2,2.5,3,3.5,4,4.5,5,6,8];
 function graph(rows){
  if(!Array.isArray(rows)||!rows.length)throw Error('Empty graph');
  for(const r of rows){
   if(!r||typeof r.included!=='boolean'||!Array.isArray(r.unobstructed)||r.unobstructed.length!==rows.length||!r.unobstructed.every(x=>typeof x==='boolean'))throw Error('Invalid adjacency or inclusion');
   if(!Array.isArray(r.pose)||r.pose.length!==16||!r.pose.every(Number.isFinite))throw Error('Invalid pose');
  }
  const active=rows.map((r,i)=>r.included?i:-1).filter(i=>i>=0);
  if(active.length<2)throw Error('Insufficient included viewpoints');
  const pts=active.map(i=>{const p=rows[i].pose;if(p.length!==16||![p[3],p[7],p[11]].every(Number.isFinite))throw Error("pose");return [p[3],p[7],p[11]]});
  const pairs=[];for(let a=0;a<active.length;a++)for(let b=a+1;b<active.length;b++){let i=active[a],j=active[b];if(rows[i].unobstructed[j]!==rows[j].unobstructed[i])throw Error("asymmetry");pairs.push({a,b,d:Math.hypot(...pts[a].map((x,k)=>x-pts[b][k])),edge:!!rows[i].unobstructed[j]});}
  return {n:active.length,pairs};
 }
 function metrics(g,t){let tp=0,fp=0,fn=0,tn=0;let a=Array.from({length:g.n},(_,i)=>i),b=a.slice();function root(p,i){while(p[i]!==i){p[i]=p[p[i]];i=p[i];}return i;}for(const x of g.pairs){let pred=x.d<=t;if(x.edge)a[root(a,x.a)]=root(a,x.b);if(pred)b[root(b,x.a)]=root(b,x.b);if(x.edge&&pred)tp++;else if(pred)fp++;else if(x.edge)fn++;else tn++;}
 let rfp=0,rfn=0;for(const x of g.pairs){let truth=root(a,x.a)===root(a,x.b),pred=root(b,x.a)===root(b,x.b);rfp+=+(!truth&&pred);rfn+=+(truth&&!pred);}
 return {tp,fp,fn,tn,precision:tp+fp?tp/(tp+fp):0,recall:tp+fn?tp/(tp+fn):0,f1:2*tp+fp+fn?2*tp/(2*tp+fp+fn):0,reachability_fp:rfp,reachability_fn:rfn,reference_components:new Set(a.map((_,i)=>root(a,i))).size,predicted_components:new Set(b.map((_,i)=>root(b,i))).size};
 }
 const graphs=input.map(x=>graph(x.rows));let split=Math.floor(graphs.length/2);
 const scores=thresholds.map(t=>({radius_m:t,train_macro_f1:graphs.slice(0,split).reduce((s,g)=>s+metrics(g,t).f1,0)/split}));let best=scores.reduce((a,b)=>b.train_macro_f1>a.train_macro_f1?b:a);
 let results=graphs.map((g,i)=>({path:input[i].path,blob:input[i].blob,source_bytes:input[i].bytes,split:i<split?"train":"test",viewpoints:g.n,reference_edges:g.pairs.filter(x=>x.edge).length,unordered_pairs:g.pairs.length,fixed_2m:metrics(g,2),calibrated_radius:metrics(g,best.radius_m)}));
 let tests=results.slice(split);return {protocol:"Sorted scan IDs, take index 0,7,14,...,84; first floor(n/2) train, remaining test. Fixed grid of distance thresholds; train macro F1 selects first maximizer. 3D Euclidean distance only; compare reference unobstructed adjacency and graph reachability. Exploratory subset, not preregistered or semantic labels.",train_count:split,test_count:tests.length,threshold_scores:scores,selected_radius_m:best.radius_m,test_macro_f1_fixed_2m:tests.reduce((s,x)=>s+x.fixed_2m.f1,0)/tests.length,test_macro_f1_calibrated:tests.reduce((s,x)=>s+x.calibrated_radius.f1,0)/tests.length,results};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
const manifest=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const input=manifest.results.map(f=>{const raw=fs.readFileSync(path.join(process.argv[3],f.path));const sha=crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');if(sha!==f.blob||raw.length!==f.source_bytes)throw Error('Source identity mismatch: '+f.path);return {path:f.path,blob:sha,bytes:raw.length,rows:JSON.parse(raw)};});
const actual=analyze(input);for(const [k,v] of Object.entries(actual))if(JSON.stringify(v)!==JSON.stringify(manifest[k]))throw Error('Replay mismatch: '+k);console.log(JSON.stringify(actual,null,2));
}
