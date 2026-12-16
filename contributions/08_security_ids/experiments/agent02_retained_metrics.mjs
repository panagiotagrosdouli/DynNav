// Recompute aggregate diagnostics, not raw-data replay.
import fs from 'node:fs';
import crypto from 'node:crypto';
export function derive(nav,c13,c16){
 const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
 const classify=Object.fromEntries(Object.entries(nav.report.models).map(([name,v])=>{
  const {tp,fp,fn,tn}=v;if(![tp,fp,fn,tn].every(x=>Number.isSafeInteger(x)&&x>=0)||tp+fn===0||tn+fp===0)throw Error("invalid confusion counts");
  const attack=Object.entries(v.per_label).filter(([k])=>k.toLowerCase()!=="normal");
  const recall=tp/(tp+fn),fpr=fp/(fp+tn),precision=tp+fp?tp/(tp+fp):null;
  if(Math.abs(recall-v.recall)>1e-10||Math.abs(fpr-v.fpr)>1e-10)throw Error("receipt metric mismatch");
  return [name,{tp,fp,fn,tn,precision,recall,fpr,f1:2*tp/(2*tp+fp+fn),balanced_accuracy:(recall+1-fpr)/2,macro_attack_recall:avg(attack.map(([,x])=>x.alarm_rate)),per_scenario_recall:Object.fromEntries(attack.map(([k,x])=>[k,x.alarm_rate]))}];
 }));
 function pool(rows){const n=rows.reduce((s,x)=>s+x.n,0);if(!n||rows.some(x=>x.n<=0||!Number.isFinite(x.translation_rmse_m)||!Number.isFinite(x.heading_rmse_rad)))throw Error("invalid fold metric");return {n,translation_rmse_m:Math.sqrt(rows.reduce((s,x)=>s+x.n*x.translation_rmse_m**2,0)/n),heading_rmse_rad:Math.sqrt(rows.reduce((s,x)=>s+x.n*x.heading_rmse_rad**2,0)/n)};}
 const rollout={};for(const H of ["1","3","5"]){const names=Object.keys(c13.folds[0].metrics[H]);rollout[H]=Object.fromEntries(names.map(k=>[k,pool(c13.folds.map(f=>f.metrics[H][k]))]));}
 const fedavg={};for(const steps of [1,5,20]){const rows=c16.results.folds.map(f=>f.configs.find(c=>c.local_steps===steps));const names=Object.keys(rows[0].metrics);fedavg[steps]=Object.fromEntries(names.map(k=>[k,pool(rows.map(f=>f.metrics[k]))]));}
 return {C08_C25:classify,C13:rollout,C16:fedavg,scope:"Derived metrics from retained aggregate receipts, not newly trained models or independent raw-data evaluation. Shared sessions/folds are correlated; no statistical significance or independent-site generalization."};
}
const sources=[
  {
    "path": "evidence/c08_c25_real_navbot25_2026-12-14.json",
    "git_blob": "6defa7c2931ce3383602b112b016b543d419be7f"
  },
  {
    "path": "evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json",
    "git_blob": "fc5d5788fab38d1acde6757c79b088ff15402104"
  },
  {
    "path": "evidence/c16_mrclam_fedavg_robot_holdout_2026-12-10.json",
    "git_blob": "76a39388ce55608b7554ab7cf6ea4022fed4537c"
  }
];
if(process.argv[2]){const rows=sources.map(s=>{const b=fs.readFileSync(s.path);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==s.git_blob)throw Error('Historical source changed');return JSON.parse(b);});fs.writeFileSync(process.argv[2],JSON.stringify({sources,...derive(...rows)},null,2)+'\n');}
