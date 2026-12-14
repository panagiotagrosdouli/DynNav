import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function summarize(j){
 return j.sites.map(s=>{
  const pairs=s.trials.filter(t=>t.distance&&t.risk);
  if(pairs.length!==s.reachable||!pairs.length)throw Error("paired denominator");
  const mean=(method,key)=>pairs.reduce((a,t)=>{const x=t[method];if(![x.steps,x.later_occupied,x.later_observed,x.later_unknown].every(Number.isSafeInteger)||x.steps<=0||x.later_occupied<0||x.later_occupied>x.later_observed||x.later_unknown<0||x.later_observed+x.later_unknown!==x.steps)throw Error("invalid counts");return a+x[key]/x.steps;},0)/pairs.length;
  const d=mean("distance","later_occupied"),r=mean("risk","later_occupied"),ud=mean("distance","later_unknown"),ur=mean("risk","later_unknown"),delta=r-d;
  return {site:s.site,valid:pairs.length,attempted:s.query_attempts,observed_occupied_visit_fraction:{distance:d,risk:r},unknown_visit_fraction:{distance:ud,risk:ur},delta_if_all_unknown_free:delta,robust_sign_under_independent_caps:delta<0?"reduction":delta>0?"increase":"none",max_common_cap_before_sign_unidentified:delta<0?(ur>0?-delta/ur:null):delta>0?(ud>0?delta/ud:null):0,conditional_bounds:[0,.01,.025,.05,.1,.25,.5,1].map(q=>({q,lower:delta-q*ud,upper:delta+q*ur})),shared_q_diagnostic:[0,.05,.1,.25,.5,1].map(q=>({q,delta:delta+q*(ur-ud)}))};
 });
}
function selftest(){
 const a={steps:4,later_observed:2,later_occupied:1,later_unknown:2};
 const b={steps:4,later_observed:3,later_occupied:0,later_unknown:1};
 const row=summarize({sites:[{site:"fixture",trials:[{distance:a,risk:b}],reachable:1,query_attempts:1}]})[0];
 if(row.delta_if_all_unknown_free!==-.25||row.max_common_cap_before_sign_unidentified!==1||row.conditional_bounds.at(-1).lower!==-.75||row.conditional_bounds.at(-1).upper!==0)throw Error("fixture");
 return 1;
}
const source=process.argv[2]||"evidence/c03_two_site_lidar_risk_2026-12-10.json";
const bytes=readFileSync(source);
const blob=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
if(blob!=="588eaa898c0622e0c73eadf7c87d22466a5c316d")throw Error("source blob mismatch");
const output={source,source_blob:blob,source_sha256:createHash("sha256").update(bytes).digest("hex"),scope:"Exploratory conditional partial identification of route-weighted occupied-visit fraction; hypothetical upper cap q on the weighted unknown-visit occupancy of each method separately. Not a calibrated probability, confidence interval, physical collision result or independent confirmation.",self_tests:selftest(),sites:summarize(JSON.parse(bytes))};
if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(output,null,2)+"\n");else console.log(JSON.stringify(output,null,2));
