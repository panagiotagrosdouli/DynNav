import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function audit(candidate,certificate,dfs){
 const tol=1e-8,weight=10, methods=["distance","additive","candidate","dfs"];
 function index(rows,key){const m=new Map();for(const x of rows){const k=key(x);if(m.has(k))throw Error("Duplicate key "+k);m.set(k,x)}return m}
 const key=t=>JSON.stringify([t.start,t.goal]);
 function match(a,b){if(a.size!==b.size||[...a.keys()].some(k=>!b.has(k)))throw Error("Unmatched keys")}
 function objective(t){if(!t||!Number.isSafeInteger(t.steps)||t.steps<=0||!Number.isFinite(t.cvar90)||t.cvar90<0||t.cvar90>1)throw Error("Invalid route objective");const v=t.steps+weight*t.cvar90;if(t.objective!==undefined&&(!Number.isFinite(t.objective)||Math.abs(v-t.objective)>tol))throw Error("Objective mismatch");return v}
 const ci=index(candidate.sites,s=>s.site),li=index(certificate.sites,s=>s.site),di=index(dfs.sites,s=>s.site);match(ci,li);match(ci,di);
 return [...ci].map(([site,c])=>{
  const l=li.get(site),d=di.get(site);
  if(!c.sha||c.sha!==l.source_sha||c.sha!==d.sha||c.scans!==l.scans||c.scans!==d.scans)throw Error("Map identity mismatch");
  const cm=index(c.trials,key),lm=index(l.records,key),dm=index(d.trials||d.records,key);match(cm,lm);match(cm,dm);
  const rows=[];let blocked=0;
  for(const [k,t] of cm){
   const b=lm.get(k),f=dm.get(k);
   if([t,b,f].every(x=>x.status==="blocked")){blocked++;continue}
   if([t,b,f].some(x=>x.status==="blocked"))throw Error("Reachability mismatch");
   const lo=b.lower_bound,hi=b.upper_bound;
   if(!Number.isFinite(lo)||!Number.isFinite(hi)||lo<=0||hi<lo-tol||b.status!=="certified_within_1e-8"||hi-lo>tol)throw Error("Uncertified interval");
   if(Math.abs(objective({steps:b.solution_steps,cvar90:b.solution_cvar})-hi)>tol||t.baseline.steps!==b.shortest_steps||f.shortest_path.steps!==b.shortest_steps)throw Error("Certificate/baseline mismatch");
   const plans={distance:t.baseline,additive:t.additive,candidate:t.selected["10"],dfs:f.solution};
   const results={};
   for(const m of methods){const v=objective(plans[m]);if(v<lo-tol)throw Error("Feasible objective below lower bound");results[m]={objective:v,gap_lower:Math.max(0,v-hi),gap_upper:Math.max(0,v-lo),relative_gap_upper:Math.max(0,v-lo)/lo,steps:plans[m].steps,cvar90:plans[m].cvar90}}
   if(results.candidate.objective>Math.min(results.distance.objective,results.additive.objective)+tol)throw Error("Candidate fails library baseline");
   rows.push({start:t.start,goal:t.goal,lower:lo,upper:hi,methods:results});
  }
  if(rows.length!==c.reachable||rows.length!==d.reachable||rows.length!==l.reachable||blocked+rows.length!==cm.size)throw Error("Denominator mismatch");
  const mean=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
  const summary=Object.fromEntries(methods.map(m=>{
   const a=rows.map(t=>t.methods[m]);
   return [m,{matched:rows.length,within_tolerance:a.filter(x=>x.gap_upper<=tol).length,mean_gap_lower:mean(a.map(x=>x.gap_lower)),mean_gap_upper:mean(a.map(x=>x.gap_upper)),max_gap_upper:Math.max(...a.map(x=>x.gap_upper)),mean_relative_gap_upper:mean(a.map(x=>x.relative_gap_upper)),max_relative_gap_upper:Math.max(...a.map(x=>x.relative_gap_upper))}];
  }));
  const wins={};for(const m of ["additive","dfs","distance"]){const delta=rows.map(t=>t.methods.candidate.objective-t.methods[m].objective);wins[m]={better:delta.filter(x=>x< -tol).length,tied:delta.filter(x=>Math.abs(x)<=tol).length,worse:delta.filter(x=>x>tol).length}}
  return {site,source_sha:c.sha,attempts:cm.size,matched:rows.length,blocked,summary,candidate_vs:wins,rows};
 });
}
function selftest(){
 const a={steps:2,cvar90:.2},b={steps:2,cvar90:.1},q={start:"0,0",goal:"2,0"};
 const common={site:"fixture",scans:3,reachable:1};
 const c={sites:[{...common,sha:"x",trials:[{...q,baseline:a,additive:b,selected:{"10":b}}]}]};
 const l={sites:[{...common,source_sha:"x",records:[{...q,status:"certified_within_1e-8",lower_bound:3,upper_bound:3,solution_steps:2,solution_cvar:.1,shortest_steps:2}]}]};
 const d={sites:[{...common,sha:"x",records:[{...q,shortest_path:a,solution:a}]}]};
 const out=audit(c,l,d)[0];
 if(out.summary.candidate.within_tolerance!==1||out.summary.distance.mean_gap_upper!==1||out.candidate_vs.dfs.better!==1)throw Error("Known answer failed");
 for(const bad of [{...l.sites[0],source_sha:"y"},{...l.sites[0],records:[{...l.sites[0].records[0],lower_bound:4,upper_bound:4}]},{...l.sites[0],records:[]}]){let reject=false;try{audit(c,{sites:[bad]},d)}catch{reject=true}if(!reject)throw Error("Invalid data accepted")}
 return 4;
}
const sources=["contributions/03_belief_risk_planning/results/real_lidar_candidate_cvar_2026-12-10.json","contributions/03_belief_risk_planning/results/layered_cvar_certificate_2026-12-10.json","contributions/03_belief_risk_planning/results/real_lidar_exact_cvar_2026-12-10.json"];
const bytes=sources.map(p=>readFileSync(p));
const result={sources,sha256:bytes.map(b=>createHash("sha256").update(b).digest("hex")),scope:"Matched archived objective comparison on identical recorded-LiDAR derived static grids, lambda=10 and spatial CVaR90 of prior occupancy scores. Stored certificates used as references, not independently recomputed. Not stochastic collision CVaR, physical safety, native timing or independent validation.",self_checks:selftest(),sites:audit(...bytes.map(b=>JSON.parse(b)))};
if(process.argv[2])writeFileSync(process.argv[2],JSON.stringify(result,null,2)+"\n");else console.log(JSON.stringify(result,null,2));
