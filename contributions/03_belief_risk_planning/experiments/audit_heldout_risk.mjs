// Secondary audit of archived real-LiDAR route results, not raw replay.
import fs from 'node:fs';
function audit(j) {
 return j.sites.map(s=>{
  const valid=s.trials.filter(t=>{if(Boolean(t.distance)!==Boolean(t.risk))throw Error("reachability mismatch");return t.distance});
  if(valid.length!==s.reachable||s.trials.length!==s.query_attempts)throw Error("count mismatch");
  const a={site:s.site,attempts:s.trials.length,valid:valid.length};
  for(const m of ["distance","risk"]){
   for(const t of valid){const z=t[m];if(z.later_observed+z.later_unknown!==z.steps||z.later_occupied>z.later_observed)throw Error("partition mismatch");}
   const sums=Object.fromEntries(["steps","prior_score","later_observed","later_occupied","later_unknown"].map(k=>[k,valid.reduce((x,t)=>x+t[m][k],0)]));
   a[m]={...sums,occupied_per_observed:sums.later_observed?sums.later_occupied/sums.later_observed:null,unknown_fraction:sums.steps?sums.later_unknown/sums.steps:null,any_occupied:valid.filter(t=>t[m].later_occupied>0).length};
  }
  a.paired={improved:valid.filter(t=>t.risk.later_occupied<t.distance.later_occupied).length,worse:valid.filter(t=>t.risk.later_occupied>t.distance.later_occupied).length,tied:valid.filter(t=>t.risk.later_occupied===t.distance.later_occupied).length,lower_prior:valid.filter(t=>t.risk.prior_score<t.distance.prior_score-1e-8).length};
  a.brier_skill=1-s.brier.prior/s.brier.prior_prevalence;
  return a;
 });
}
const input=process.argv[2] || 'evidence/c03_two_site_lidar_risk_2026-12-10.json';
console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(input,'utf8'))),null,2));
