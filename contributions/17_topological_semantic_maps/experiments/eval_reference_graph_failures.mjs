// node eval_reference_graph_failures.mjs <source-root> <prior-manifest> <output>
import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
function analyze(input){
 const thresholds=[0.5,1,1.5,2,2.5,3,3.5,4,4.5,5,6,8];
 function graph(rows){
  const active=rows.map((r,i)=>r.included?i:-1).filter(i=>i>=0);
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
function evaluate(input){
 const active=input.rows.map((r,i)=>r.included?i:-1).filter(i=>i>=0),n=active.length,nb=active.map((u,i)=>active.map((v,j)=>i!==j&&input.rows[u].unobstructed[v]?j:-1).filter(x=>x>=0));for(let i=0;i<n;i++)for(let j of nb[i])if(!nb[j].includes(i))throw Error("asymmetry");
 function comps(skip=-1,edge=null){const seen=new Set(),groups=[];for(let i=0;i<n;i++){if(i===skip||seen.has(i))continue;let q=[i];seen.add(i);for(let k=0;k<q.length;k++)for(let j of nb[q[k]]){if(j===skip||seen.has(j)||edge&&((q[k]===edge[0]&&j===edge[1])||(q[k]===edge[1]&&j===edge[0])))continue;seen.add(j);q.push(j)}groups.push(q)}return groups}
 const pairs=gs=>gs.reduce((s,g)=>s+g.length*(g.length-1)/2,0),original=comps(),base=pairs(original),vertices=[],edges=[];
 for(let i=0;i<n;i++){const c=comps(i),surviving=base-(original.find(g=>g.includes(i)).length-1),loss=surviving-pairs(c);if(loss<0||((loss>0)!==(c.length>original.length)))throw Error("articulation invariant");vertices.push({vertex:i,loss,components:c.length});}
 for(let i=0;i<n;i++)for(let j of nb[i])if(i<j){const c=comps(-1,[i,j]),loss=base-pairs(c);if(loss<0||((loss>0)!==(c.length>original.length)))throw Error("bridge invariant");edges.push({edge:[i,j],loss,components:c.length})}
 return {path:input.path,n,edges:edges.length,components:original.length,connected_pairs:base,articulation_vertices:vertices.filter(v=>v.loss>0).length,bridges:edges.filter(v=>v.loss>0).length,worst_vertex_loss:Math.max(...vertices.map(v=>v.loss)),worst_edge_loss:Math.max(0,...edges.map(v=>v.loss)),vertex_trials:vertices,edge_trials:edges};
}
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));const inputs=prior.results.map(f=>{const b=fs.readFileSync(path.join(process.argv[2],f.path));if(b.length!==f.source_bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.blob)throw Error('source');return {path:f.path,blob:f.blob,bytes:b.length,rows:JSON.parse(b)};});for(const [k,v] of Object.entries(analyze(inputs)))if(JSON.stringify(v)!==JSON.stringify(prior[k]))throw Error('prior replay mismatch');fs.writeFileSync(process.argv[4],JSON.stringify(inputs.map(evaluate),null,2)+'\n');
