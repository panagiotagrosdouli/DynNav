import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function evaluate(raw){
const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
if(scans.length<100||scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan format");
const resolution=.25,cap=8,beamStride=2,key=(x,y)=>`${x},${y}`,cell=(x,y)=>[Math.floor(x/resolution),Math.floor(y/resolution)];
function trace(x,y,X,Y){let pts=[],dx=Math.abs(X-x),dy=-Math.abs(Y-y),sx=x<X?1:-1,sy=y<Y?1:-1,err=dx+dy;while(true){pts.push(key(x,y));if(x===X&&y===Y)return pts;let e=2*err;if(e>=dy){err+=dy;x+=sx;}if(e<=dx){err+=dx;y+=sy;}}}
function map(rows){let m=new Map(),beams=0;for(let s of rows){let obs=new Map(),[x,y]=cell(s.x,s.y);for(let i=0;i<s.range.length;i+=beamStride){let r=s.range[i];if(r<=.05)continue;let angle=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,cap),[X,Y]=cell(s.x+d*Math.cos(angle),s.y+d*Math.sin(angle)),path=trace(x,y,X,Y);beams++;for(let j=0;j<path.length;j++){let hit=+(j===path.length-1&&r<cap);if(hit||!obs.has(path[j]))obs.set(path[j],hit);}}for(let [k,v] of obs){let z=m.get(k)||[0,0];z[v]++;m.set(k,z);}}return {m,beams};}
const cutoff=Math.floor(scans.length/2),prior=map(scans.slice(0,cutoff)),later=map(scans.slice(cutoff));
const prob=z=>(z[1]+1)/(z[0]+z[1]+2),enough=z=>z&&z[0]+z[1]>=3;
function reachable(start,g){if(!g.has(start))return new Set();let q=[start],seen=new Set(q);for(let i=0;i<q.length;i++){let [x,y]=q[i].split(",").map(Number);for(let n of [key(x+1,y),key(x-1,y),key(x,y+1),key(x,y-1)])if(g.has(n)&&!seen.has(n)){seen.add(n);q.push(n);}}return seen;}
const results=[];
for(let threshold of [.25,.35,.45]){
const free=new Set([...prior.m].filter(([k,z])=>enough(z)&&prob(z)<=threshold).map(([k])=>k));
const status={free:0,occupied:0,unknown:0},optimistic=new Set(),strict=new Set();
for(let k of free){let z=later.m.get(k);if(enough(z)&&prob(z)>=1-threshold){status.occupied++;}else if(enough(z)&&prob(z)<=threshold){status.free++;optimistic.add(k);strict.add(k);}else{status.unknown++;optimistic.add(k);}}
if(status.free+status.occupied+status.unknown!==free.size)throw Error("partition");
const candidates=[...new Set(scans.slice(0,cutoff).map(s=>key(...cell(s.x,s.y))).filter(k=>free.has(k)))];
const anchors=[];for(let i=0;i<Math.min(10,candidates.length);i++){let idx=Math.floor(i*(candidates.length-1)/Math.max(1,Math.min(10,candidates.length)-1)),anchor=candidates[idx];let a=reachable(anchor,free),b=reachable(anchor,optimistic),c=reachable(anchor,strict);if([...c].some(k=>!b.has(k))||[...b].some(k=>!a.has(k)))throw Error("subset");anchors.push({anchor,prior:a.size,observed_block_only:b.size,common_free_only:c.size,observed_block_anchor_admissible:optimistic.has(anchor),common_free_anchor_admissible:strict.has(anchor),observed_block_loss_fraction:1-b.size/a.size,common_free_loss_fraction:1-c.size/a.size});}
const avg=k=>anchors.length?anchors.reduce((s,a)=>s+a[k],0)/anchors.length:null;
results.push({threshold,prior_free:free.size,later_status:status,anchors,mean_observed_block_loss_fraction:avg("observed_block_loss_fraction"),mean_common_free_loss_fraction:avg("common_free_loss_fraction"),anchors_with_observed_block_loss:anchors.filter(a=>a.observed_block_only<a.prior).length,anchors_with_common_free_loss:anchors.filter(a=>a.common_free_only<a.prior).length});
}
return {scans:scans.length,scan_counts:[cutoff,scans.length-cutoff],beams:[prior.beams,later.beams],resolution_m:resolution,beam_stride:beamStride,max_range_m:cap,results};
}
const manifest=[{"site":"Intel Research Lab","path":"DataSet/intel.json","sha":"3017aff0d227860e611cff1370e3d43d3d2488be"},{"site":"MIT CSAIL","path":"DataSet/csail.json","sha":"70e4652a40b1f28e9f2f221b98655bdeafefc587"}];
const reports=manifest.map(f=>{let b=fs.readFileSync(path.join(process.argv[2],path.basename(f.path)));if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,bytes:b.length,...evaluate(b.toString('utf8'))};});
const report={"sources":{"mirror":"YoloPopo/SLAM-Scan-Matching","ref":"5a09426d33afbf64db3a18c85d98af24d18ae11c","original_catalog":"https://www.ipb.uni-bonn.de/datasets/","mirror_terms":"repository software license does not establish original dataset license; raw data not redistributed"},"limitations":["same preprocessed mirror data as C03, not independent evidence across contributions; original logs and supplied pose provenance not independently verified","fixed exploratory ray and occupancy settings, sensitivity across 3 symmetric thresholds; unobserved and ambiguous distinct from occupied","connectivity loss is model-dependent, no measured physical return outcome or action-triggered change","anchor cells sampled from earlier observed poses; correlated anchors and grids; no inferential confidence intervals","point-cell model, no footprint or physical risk guarantee; original C04 integration and standalone CLI/CI pending"],"physical_robot_trials":0};
report.sites=reports;fs.writeFileSync(process.argv[3],JSON.stringify(report,null,2)+'\n');
