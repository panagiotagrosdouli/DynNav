import {readFileSync, writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function audit(data) {
  function bounds(t) {
    const {steps,later_observed:o,later_occupied:y,later_unknown:u}=t;
    if (![steps,o,y,u].every(Number.isSafeInteger)||steps<=0||y<0||o<y||u<0||o+u!==steps) throw Error("Invalid route counts");
    return {fraction:[y/steps,(y+u)/steps],any:[Number(y>0),Number(y+u>0)]};
  }
  function difference(a,b) {return [a[0]-b[1],a[1]-b[0]];}
  function mean(rows) {return [0,1].map(i=>rows.reduce((s,r)=>s+r[i],0)/rows.length);}
  return data.sites.map(s=>{
    const valid=s.trials.filter(t=>t.distance&&t.risk);
    if(valid.length!==s.reachable||!valid.length)throw Error("Invalid paired denominator");
    if(new Set(valid.map(t=>JSON.stringify([t.start,t.goal]))).size!==valid.length)throw Error("Duplicate query");
    const rows=valid.map(t=>{
      const a=bounds(t.risk),b=bounds(t.distance);
      return {start:t.start,goal:t.goal,risk_minus_distance_fraction:difference(a.fraction,b.fraction),risk_minus_distance_any:difference(a.any,b.any)};
    });
    const fraction=mean(rows.map(r=>r.risk_minus_distance_fraction));
    const any=mean(rows.map(r=>r.risk_minus_distance_any));
    const sign=xs=>xs[1]<0?"robust_reduction":xs[0]>0?"robust_increase":"not_identified";
    return {site:s.site,attempted:s.query_attempts,valid:valid.length,excluded:s.query_attempts-valid.length,mean_paired_fraction_difference_bounds:fraction,mean_paired_any_difference_bounds:any,fraction_sign:sign(fraction),any_sign:sign(any),rows};
  });
}
function selftest(){
 const a={steps:2,later_observed:1,later_occupied:0,later_unknown:1};
 const b={steps:2,later_observed:2,later_occupied:2,later_unknown:0};
 const s=audit({sites:[{site:"fixture",trials:[{start:"a",goal:"b",risk:a,distance:b}],reachable:1,query_attempts:1}]})[0];
 if(JSON.stringify(s.mean_paired_fraction_difference_bounds)!=="[-1,-0.5]"||JSON.stringify(s.mean_paired_any_difference_bounds)!=="[-1,0]")throw Error("Known answer failed");
 let rejected=false;try{audit({sites:[{site:"fixture",trials:[{start:"a",goal:"b",risk:{...a,steps:3},distance:b}],reachable:1,query_attempts:1}]})}catch{rejected=true}if(!rejected)throw Error("Invalid count accepted");
 return 2;
}
const source = process.argv[2] || "evidence/c03_two_site_lidar_risk_2026-12-10.json";
const bytes = readFileSync(source);
const out = {source, source_sha256:createHash("sha256").update(bytes).digest("hex"), scope:"secondary analysis of archived recorded-LiDAR derived route counts; worst-case bounds under arbitrary unobserved route-visit labels, not collision or physical execution; route-weighted, not cell-weighted; conservative since shared-cell constraints are not imposed; no population inference", self_tests:selftest(),sites:audit(JSON.parse(bytes))};
if(process.argv[3]) writeFileSync(process.argv[3],JSON.stringify(out,null,2)+"\n");
else console.log(JSON.stringify(out,null,2));
