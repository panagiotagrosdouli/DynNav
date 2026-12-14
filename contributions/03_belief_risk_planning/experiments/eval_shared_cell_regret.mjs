import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {pairGap,selectShared} from "../code/shared_cell_regret.mjs";
function selftest(){
 const U=["a","b","c","d"],sets=Array.from({length:15},(_,i)=>U.filter((_,k)=>(i+1)&(1<<k)));
 function cvar(x,alpha){const m=(1-alpha)*x.length;return Math.min(...x.map(t=>t+x.reduce((s,v)=>s+Math.max(0,v-t),0)/m))}
 let pairs=0,assignments=0,maxError=0;
 for(const a of sets)for(const b of sets)for(const alpha of [0,.25,.5,.9]){
  let exact=-Infinity;
  for(let n=0;n<81;n++){let v=n;const map={};for(const k of U){map[k]=(v%3)/2;v=Math.floor(v/3)}
   exact=Math.max(exact,cvar(a.map(k=>map[k]),alpha)-cvar(b.map(k=>map[k]),alpha));assignments++;
  }
  const value=pairGap(a,b,alpha).riskGap;maxError=Math.max(maxError,Math.abs(value-exact));if(Math.abs(value-exact)>1e-10)throw Error("oracle mismatch");pairs++;
 }
 const same=selectShared([{name:"a",cells:["x","y"]},{name:"b",cells:["y","x"]}],10,.9);
 if(same.scores.some(r=>r.sharedRegret!==0||r.independentRegret!==10))throw Error("same cells");
 if(selectShared([{name:"only",cells:["x"]}],10,.9).scores[0].sharedRegret!==0)throw Error("single candidate");
 let rejected=false;try{pairGap(["a","a"],["a"],.5)}catch{rejected=true}if(!rejected)throw Error("repeat accepted");
 return {pair_alpha_cases:pairs,ternary_assignments_evaluated:assignments,max_absolute_oracle_error:maxError,additional_checks:3};
}
function replay(data){
 const configs=[[10,0],[10,.5],[10,.9],[40,.95]];
 return data.sites.map(s=>{
  const groups=new Map();
  for(const t of s.sweep){
   const key=JSON.stringify([t.start,t.goal]);
   if(!groups.has(key))groups.set(key,{start:t.start,goal:t.goal,paths:[]});
   groups.get(key).paths.push({name:`sweep_${t.lambda}_${t.alpha}`,path:t.result.path});
  }
  const records=[];
  for(const g of groups.values()){
   const baseline=s.baseline.find(t=>t.start===g.start&&t.goal===g.goal);
   if(!baseline?.result?.path||g.paths.length!==4)throw Error("missing paired routes");
   const candidates=[{name:"baseline_10_0.9",path:baseline.result.path},...g.paths];
   const unique=new Map();
   for(const c of candidates){
    const p=c.path;
    if(!Array.isArray(p)||p.length<2||p[0]!==g.start||p.at(-1)!==g.goal||new Set(p).size!==p.length)throw Error("invalid archived path");
    for(let i=1;i<p.length;i++){
     const a=p[i-1].split(",").map(Number),b=p[i].split(",").map(Number);
     if(a.length!==2||b.length!==2||[...a,...b].some(x=>!Number.isSafeInteger(x))||Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])!==1)throw Error("non-adjacent path");
    }
    const key=JSON.stringify(p.slice(1).sort());
    if(!unique.has(key))unique.set(key,{name:c.name,cells:p.slice(1)});
   }
   const routes=[...unique.values()];
   for(const [lambda,alpha] of configs){
    const r=selectShared(routes,lambda,alpha),sw=r.scores.find(x=>x.name===r.sharedWinner),iw=r.scores.find(x=>x.name===r.independentWinner);
    records.push({start:g.start,goal:g.goal,lambda,alpha,uniqueCandidates:routes.length,sharedWinner:r.sharedWinner,independentWinner:r.independentWinner,sharedOptimum:sw.sharedRegret,independentOptimum:iw.independentRegret,sharedRegretOfIndependentWinner:iw.sharedRegret,independentBoundTightening:iw.independentRegret-sw.sharedRegret,decisionImprovement:iw.sharedRegret-sw.sharedRegret,scores:r.scores});
   }
  }
  const summary=configs.map(([lambda,alpha])=>{
   const rows=records.filter(r=>r.lambda===lambda&&r.alpha===alpha),mean=k=>rows.reduce((z,r)=>z+r[k],0)/rows.length;
   return {lambda,alpha,queries:rows.length,multiCandidate:rows.filter(r=>r.uniqueCandidates>1).length,strictBoundTightenings:rows.filter(r=>r.independentBoundTightening>1e-8).length,strictDecisionImprovements:rows.filter(r=>r.decisionImprovement>1e-8).length,meanIndependentOptimum:mean("independentOptimum"),meanSharedOptimum:mean("sharedOptimum"),meanDecisionImprovement:mean("decisionImprovement")};
  });
  return {site:s.site,queries:groups.size,summary,records};
 });
}
const source=process.argv[2]||"contributions/03_belief_risk_planning/results/general_cvar_lidar_replay_2026-12-14.json";
const bytes=readFileSync(source),blob=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
if(blob!=="ac1fa7bbf22df20799d87d8d59b47ced5f7aaad1")throw Error("source blob mismatch");
const out={source,source_blob:blob,source_sha256:createHash("sha256").update(bytes).digest("hex"),scope:"Exact finite-candidate worst-case regret for shared static cell scores in full [0,1] box, simple nonzero grid paths, common uniform spatial CVaR, start excluded. Numerical evaluation. Secondary geometry-only stress test on archived LiDAR-derived paths; no calibrated score model, new scan replay, collision or ROS evidence.",tests:selftest(),sites:replay(JSON.parse(bytes))};
if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(out,null,2)+"\n");else console.log(JSON.stringify(out,null,2));
