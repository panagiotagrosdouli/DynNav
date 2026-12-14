import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {neighbors,bfs,replacement} from "../code/replacement_distance.mjs";
function selftest(){
 const all=Array.from({length:9},(_,i)=>`${i%3},${Math.floor(i/3)}`);let pairs=0,deletions=0;
 for(let mask=1;mask<512;mask++){const f=new Set(all.filter((_,i)=>mask&(1<<i)));
 for(const a of f)for(const b of f){if(a===b)continue;const r=replacement(f,a,b),p=bfs(f,a,b);pairs++;if(!p){if(r.status!=="unreachable")throw Error("unreachable mismatch");continue}
 let w=p.length-1,cut=[];for(const v of f){if(v===a||v===b)continue;const q=bfs(f,a,b,v);deletions++;if(!q)cut.push(v);else w=Math.max(w,q.length-1)}
 if(r.worst_steps!==(cut.length?null:w)||r.finite_worst_steps!==w||JSON.stringify(r.mandatory.sort())!==JSON.stringify(cut.sort()))throw Error("oracle mismatch");
 }}
 return {grid_masks:511,ordered_pairs:pairs,all_vertex_deletion_checks:deletions};
}
function parse(raw){
 const scans=[];let previous=-Infinity;
 for(const line of raw.split(/\r?\n/)){const a=line.trim().split(/\s+/);if(a[0]!=="FLASER")continue;const n=Number(a[1]),r=a.slice(2,2+n).map(Number),[x,y,theta]=a.slice(2+n,5+n).map(Number),t=Number(a[8+n]);
 if(n!==181||r.length!==n||![x,y,theta,t,...r].every(Number.isFinite)||r.some(v=>v<0)||t<previous)throw Error("invalid FLASER");previous=t;scans.push({x,y,theta,t,r});}
 if(scans.length!==237)throw Error("scan count");return scans;
}
function makeMap(scans,res){
 const m=new Map();let beams=0;
 for(const s of scans){const obs=new Map(),x=Math.floor(s.x/res),y=Math.floor(s.y/res);
 for(let i=0;i<s.r.length;i+=2){const r=s.r[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.r.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/res),Y=Math.floor((s.y+d*Math.sin(a))/res);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;beams++;
 while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}
 for(const [k,h] of obs){const z=m.get(k)||[0,0];z[h]++;m.set(k,z)}}
 return {m,beams};
}
function evaluate(raw){
 const scans=parse(raw),cut=Math.floor(scans.length/2),res=.25,prior=makeMap(scans.slice(0,cut),res),later=makeMap(scans.slice(cut),res);
 const enough=z=>z&&z[0]+z[1]>=3,prob=z=>(z[1]+1)/(z[0]+z[1]+2),free=new Set([...prior.m].filter(([k,z])=>enough(z)&&prob(z)<=.35).map(([k])=>k));
 const labels=new Map([...free].map(k=>{const z=later.m.get(k);return [k,enough(z)&&prob(z)>=.65?"occupied":enough(z)&&prob(z)<=.35?"free":"unknown"]}));
 const optimistic=new Set([...free].filter(k=>labels.get(k)!=="occupied")),strict=new Set([...free].filter(k=>labels.get(k)==="free"));
 const candidates=[...new Set(scans.slice(0,cut).map(s=>`${Math.floor(s.x/res)},${Math.floor(s.y/res)}`).filter(k=>free.has(k)))],n=Math.min(10,candidates.length),anchors=Array.from({length:n},(_,i)=>candidates[Math.floor(i*(candidates.length-1)/Math.max(1,n-1))]);
 const rows=[];
 for(const a of anchors)for(const b of anchors){if(a===b)continue;const r=replacement(free,a,b),op=bfs(optimistic,a,b),st=bfs(strict,a,b);if(st&&!op||op&&r.steps===null)throw Error("graph nesting");
 rows.push({base:a,goal:b,...r,observed_block_steps:op?op.length-1:null,common_free_steps:st?st.length-1:null,observed_block_endpoints_eligible:optimistic.has(a)&&optimistic.has(b),common_free_endpoints_eligible:strict.has(a)&&strict.has(b),observed_occupied_on_prior_path:r.path?r.path.filter(k=>labels.get(k)==="occupied").length:null,unknown_on_prior_path:r.path?r.path.filter(k=>labels.get(k)==="unknown").length:null});
 }
 const valid=rows.filter(r=>r.steps!==null),finite=valid.filter(r=>r.status==="finite"),known=valid.filter(r=>r.observed_block_steps!==null);
 const budget=[1,1.25,1.5,2].map(factor=>({factor,nominal_eligible:valid.length,single_closure_eligible:finite.filter(r=>r.worst_steps<=factor*r.steps+1e-10).length,observed_block_eligible:known.filter(r=>r.observed_block_steps<=factor*r.steps+1e-10).length,strict_eligible:valid.filter(r=>r.common_free_steps!==null&&r.common_free_steps<=factor*r.steps+1e-10).length}));
 const partition={free:0,occupied:0,unknown:0};for(const l of labels.values())partition[l]++;
 return {scans:scans.length,scan_split:[cut,scans.length-cut],beams:[prior.beams,later.beams],prior_free:free.size,later_partition:partition,anchor_candidates:candidates.length,anchors,attempted:rows.length,reachable:valid.length,single_closure_finite:finite.length,single_closure_disconnectable:valid.length-finite.length,max_finite_detour_ratio:finite.length?Math.max(...finite.map(r=>r.worst_steps/r.steps)):null,mean_finite_detour_ratio:finite.length?finite.reduce((s,r)=>s+r.worst_steps/r.steps,0)/finite.length:null,observed_block_endpoints_eligible:valid.filter(r=>r.observed_block_endpoints_eligible).length,observed_block_connected:known.length,strict_endpoints_eligible:valid.filter(r=>r.common_free_endpoints_eligible).length,strict_connected:valid.filter(r=>r.common_free_steps!==null).length,prior_paths_touching_observed_occupied:valid.filter(r=>r.observed_occupied_on_prior_path>0).length,budget,rows};
}
const source={"repo":"Swepz/occupancy-grid-lidar","ref":"aa660985d01f4ec3ebb9405a328950db4f3ad533","path":"data/input/orebro.gfs.log","blob":"377161a5cec7cdb59786646d859eb4b49c02c2fa","bytes":291105,"catalog":"https://www.ipb.uni-bonn.de/datasets/","credit":"Henrik Andreasson, Per Larsson, Tom Duckett"};const b=readFileSync(process.argv[2]);if(b.length!==source.bytes||createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==source.blob)throw Error("source identity mismatch");const out={scope:"New C04 external-site exploratory replay of the pinned Orebro GFS corrected/processed laser log; chronological scan split, static point-cell graph and protected endpoints. Single internal cell removal is a hypothetical stress test, not a measured physical closure. Later labels are sensor-derived, not independent truth.",source,source_sha256:createHash("sha256").update(b).digest("hex"),tests:selftest(),result:evaluate(b.toString("utf8"))};if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(out,null,2)+"\n");else console.log(JSON.stringify(out,null,2));
