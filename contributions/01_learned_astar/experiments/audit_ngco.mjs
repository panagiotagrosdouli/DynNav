import fs from 'node:fs';
function audit(report){
 const conditions=[];
 for(const s of report.sites)for(const g of s.groups){
  const full=g.runs.full, gap=g.runs.gap4,fusion=g.runs.fusion4,att=g.runs.attention4;
  const rows=Object.entries(g.runs).map(([name,v])=>({name,call_saving_pct:100*(1-v.calls/full.calls),calibration_work_saving_pct:100*(1-v.work/full.work),calibration_regret_pct:v.calibration_regret_pct,same_selected_subset:v.index===full.index,mean_test_expansions:v.mean_test_expansions}));
  conditions.push({site:s.site,k:g.k,rows,fusion_vs_gap_work_saving_pct:100*(1-fusion.work/gap.work)});
 }
 return {conditions,limitations:"Work counts expanded nodes in calibration searches for each standalone policy, excluding feature extraction, model inference, preprocessing and shared cache. Not elapsed time. All four settings are reused, not independent-site replication."};
}
console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(process.argv[2],'utf8'))),null,2));
