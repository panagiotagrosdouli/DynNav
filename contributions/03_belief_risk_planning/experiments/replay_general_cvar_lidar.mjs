import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,basename} from "node:path";
import {planCVaR} from "../code/general_robust_cvar.mjs";
function reconstruct(raw,site){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.length!==site.scans)throw Error("Scan count mismatch");
 const prior=new Map();
 for(const s of scans.slice(0,Math.floor(scans.length/2))){
  const obs=new Map();let x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);
  for(let i=0;i<s.range.length;i+=2){
   const r=s.range[i];if(r<=.05)continue;
   const a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);
   let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;
   while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}
  }
  for(const [k,h] of obs){const z=prior.get(k)||[0,0];z[h]++;prior.set(k,z)}
 }
 const cells=[...prior].filter(([k,z])=>z[0]+z[1]>=3&&(z[1]+1)/(z[0]+z[1]+2)<=.35).map(([k,z])=>{const [x,y]=k.split(",").map(Number),score=(z[1]+1)/(z[0]+z[1]+2);return {x,y,lo:score,hi:score}});
 if(cells.length!==site.eligible_free_cells)throw Error("Traversable cell count mismatch");
 return cells;
}
function evaluate(raw,site,cert){
 const cells=reconstruct(raw,site),bounds={maxLayerStates:20000,maxThresholdRuns:2000};
 const prior=new Map(cert.records.map(t=>[JSON.stringify([t.start,t.goal]),t]));
 if(cert.source_sha!==site.sha||prior.size!==site.trials.length)throw Error("Certificate/source mismatch");
 const baseline=[],sweep=[];
 const settings=[[1,0],[4,.5],[20,0],[40,.95]];
 let selected=0;
 for(const t of site.trials){
  const c=prior.get(JSON.stringify([t.start,t.goal]));if(!c)throw Error("Missing query");
  const r=planCVaR(cells,t.start,t.goal,{lambda:10,alpha:.9,...bounds});
  if(!t.distance){if(r.status!=="unreachable"||c.status!=="blocked")throw Error("Reachability mismatch");baseline.push({start:t.start,goal:t.goal,result:r});continue}
  if(r.lower===null||c.upper_bound<r.lower-1e-8||c.lower_bound>r.upper+1e-8)throw Error("Archived certificate outside interval");
  baseline.push({start:t.start,goal:t.goal,archived_optimum:c.upper_bound,absolute_upper_difference:Math.abs(r.upper-c.upper_bound),result:r});
  if(selected<6){
   selected++;
   for(const [lambda,alpha] of settings){const v=planCVaR(cells,t.start,t.goal,{lambda,alpha,...bounds});sweep.push({start:t.start,goal:t.goal,lambda,alpha,result:v})}
  }
 }
 const reachable=baseline.filter(x=>x.archived_optimum!==undefined);
 const summaries=settings.map(([lambda,alpha])=>{const a=sweep.filter(x=>x.lambda===lambda&&x.alpha===alpha);return {lambda,alpha,queries:a.length,certified:a.filter(x=>x.result.status==="certified_within_1e-8").length,budget:a.filter(x=>x.result.status==="budget_gap").length,relaxation:a.filter(x=>x.result.status==="relaxation_gap").length,maxGap:Math.max(...a.map(x=>x.result.upper-x.result.lower))}});
 return {site:site.site,source_sha:site.sha,scans:site.scans,cells:cells.length,attempted:baseline.length,reachable:reachable.length,blocked:baseline.length-reachable.length,certified:reachable.filter(x=>x.result.status==="certified_within_1e-8").length,archivedObjectiveMatches:reachable.filter(x=>x.absolute_upper_difference<=1e-8).length,maxObjectiveDifference:Math.max(...reachable.map(x=>x.absolute_upper_difference)),sweepSummaries:summaries,baseline,sweep};
}
const manifest=JSON.parse(readFileSync("evidence/c03_two_site_lidar_risk_2026-12-10.json","utf8")),cert=JSON.parse(readFileSync("contributions/03_belief_risk_planning/results/layered_cvar_certificate_2026-12-10.json","utf8"));
if(!process.argv[2])throw Error("Usage: node script.mjs <raw-data-dir> [output]");
const sites=manifest.sites.map(s=>{const b=readFileSync(join(process.argv[2],basename(s.path)));if(b.length!==s.bytes||createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==s.sha)throw Error("Raw source identity mismatch");return evaluate(b.toString("utf8"),s,cert.sites.find(c=>c.site===s.site))});
const result={scope:"New raw-source replay of complete pinned preprocessed LiDAR mirror files, same historical maps/queries, not independent site confirmation. Connector Git blob identity and ASCII byte length matched; standalone runner checks Git blob SHA-1 locally. Risk point scores are not calibrated collision probabilities. Parameter sweep uses first six reachable queries per site in archived order; no later labels used. No native timing or ROS execution.",sites};if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(result,null,2)+"\n");else console.log(JSON.stringify(result,null,2));
