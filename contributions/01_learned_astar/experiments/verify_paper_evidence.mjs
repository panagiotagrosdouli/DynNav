import fs from 'node:fs';
import path from 'node:path';
function verify(head,policy,prior){
 const check=(v,m)=>{if(!v)throw Error(m)};
 const close=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<1e-8*Math.max(1,Math.abs(b));
 const key=r=>JSON.stringify([r.start,r.goal]);
 const int=x=>Number.isSafeInteger(x)&&x>=0;
 const ks=[0,4,8,16],modes=["classic","neural","fifo","oracle"];
 let count=0,searches=0,policyRows=0;const sites=[];
 check(head.physical_trials===0,"physical scope");check(head.folds.length===2&&prior.folds.length===2&&policy.folds.length===2,"fold count");
 for(const f of head.folds){
 const old=prior.folds.find(x=>x.test===f.site),pf=policy.folds.find(x=>x.site===f.site);
 check(old&&pf&&pf.train_site!==pf.site,"site identity");check(f.trials.length===288&&f.summary.length===4&&pf.budgets.length===4&&old.trials.length===72,"shape");
 const oldMap=new Map(old.trials.map(t=>[key(t),t]));check(oldMap.size===72,"duplicate prior");
 const site={site:f.site,budgets:[]};
 for(const k of ks){
 const rows=f.trials.filter(t=>t.k===k),s=f.summary.find(x=>x.k===k),pb=pf.budgets.find(x=>x.k===k);
 check(rows.length===72&&new Set(rows.map(key)).size===72&&s?.queries===72&&pb?.rows.length===72,"query identity");
 const pm=new Map(pb.rows.map(t=>[key(t),t]));check(pm.size===72,"duplicate policy");
 for(const t of rows){
 const o=oldMap.get(key(t)),q=pm.get(key(t));check(o&&q&&o.oracle===t.cost,"matched oracle");
 check([t.cost,t.mandatory,t.plateauStates,t.minPlateau,t.lower,t.headroom].every(int)&&t.cost>0&&t.minPlateau>0&&t.minPlateau<=t.plateauStates&&t.lower===t.mandatory+t.minPlateau,"analytic accounting");
 for(const m of modes){const z=t[m];check(z&&[z.cost,z.expanded,z.below,z.plateau,z.neural_calls].every(int)&&z.cost===t.cost&&z.below===t.mandatory&&z.expanded===z.below+z.plateau&&z.plateau<=t.plateauStates&&z.expanded>=t.lower,"search accounting");searches++;}
 check(t.oracle.expanded===t.lower&&t.headroom===t.classic.expanded-t.lower,"oracle headroom");
 check(t.classic.expanded===o[k===0?"manhattan":"alt"+k].expanded&&t.neural.expanded===o[k===0?"neural_tie":"alt"+k+"_neural_tie"].expanded,"prior controls");
 check(Number.isFinite(q.predicted_fractional_saving)&&typeof q.use_neural==="boolean"&&q.use_neural===(q.predicted_fractional_saving>.05)&&q.classic===t.classic.expanded&&q.neural===t.neural.expanded&&q.oracle===t.oracle.expanded&&q.selected===(q.use_neural?q.neural:q.classic)&&q.selected_neural_calls===(q.use_neural?t.neural.neural_calls:0),"policy accounting");
 const dx=Math.abs(t.start[0]-t.goal[0])/100,dy=Math.abs(t.start[1]-t.goal[1])/100,features=[1,dx,dy,Math.min(dx,dy),Math.max(dx,dy)];
 check(pb.weights.length===5&&close(q.predicted_fractional_saving,pb.weights.reduce((a,w,i)=>a+w*features[i],0)),"policy prediction");
 count++;policyRows++;}
 const sum=fn=>rows.reduce((a,t)=>a+fn(t),0),base=sum(t=>t.classic.expanded),oracle=sum(t=>t.oracle.expanded),neural=sum(t=>t.neural.expanded),ps=fn=>pb.rows.reduce((a,t)=>a+fn(t),0);
 for(const m of modes)check(close(s["mean_"+m],sum(t=>t[m].expanded)/72),"summary mean "+m);
 check(close(s.mandatory_fraction,sum(t=>t.mandatory)/base)&&close(s.maximum_tiebreak_saving_fraction,1-oracle/base)&&s.zero_headroom_queries===rows.filter(t=>t.headroom===0).length&&s.neural_wins===rows.filter(t=>t.neural.expanded<t.classic.expanded).length&&s.neural_losses===rows.filter(t=>t.neural.expanded>t.classic.expanded).length,"summary headroom");
 check(pb.classical_total_expansions===base&&pb.oracle_total_expansions===oracle&&pb.always_neural_total_expansions===neural&&pb.selected_total_expansions===ps(t=>t.selected)&&pb.selected_neural_calls===ps(t=>t.selected_neural_calls)&&pb.selected_neural===pb.rows.filter(t=>t.use_neural).length&&close(pb.selected_saving_pct,100*(1-ps(t=>t.selected)/base)),"policy aggregate");
 site.budgets.push({k,queries:72,classic_mean:base/72,oracle_mean:oracle/72,maximum_saving_pct:100*(1-oracle/base),zero_headroom:s.zero_headroom_queries,policy_saving_pct:pb.selected_saving_pct});
 }sites.push(site);}
 return {classification:"retained_report_internal_consistency_only",query_budget_combinations:count,search_records:searches,policy_records:policyRows,sites};
}
function selfTest(head,policy,prior){
 const cases=[
 ["altered search cost",h=>h.folds[0].trials[0].classic.cost++],
 ["altered analytical floor",h=>h.folds[0].trials[0].lower++],
 ["altered summary",h=>h.folds[0].summary[0].mean_oracle++],
 ["duplicate query",h=>h.folds[0].trials[1]=h.folds[0].trials[0]]
 ];
 let rejected=[];
 for(const [name,mutate] of cases){
  const copy=JSON.parse(JSON.stringify(head));mutate(copy);
  let failed=false;try{verify(copy,policy,prior);}catch{failed=true;}
  if(!failed)throw Error("Accepted corrupted report: "+name);
  rejected.push(name);
 }
 const copy=JSON.parse(JSON.stringify(policy));copy.folds[0].budgets[0].rows[0].selected++;
 let failed=false;try{verify(head,copy,prior);}catch{failed=true;}
 if(!failed)throw Error("Accepted corrupted policy selection");
 rejected.push("altered policy selection");
 return rejected;
}
const root=process.argv[2]??'results';
const read=name=>JSON.parse(fs.readFileSync(path.join(root,name),'utf8'));
const head=read('tiebreak_headroom_2026-12-12.json');
const policy=read('cross_site_tiebreak_policy_2026-12-12.json');
const prior=read('alt_residual_learning_2026-12-12.json');
const result=verify(head,policy,prior);
if(process.argv.includes('--self-test'))result.mutation_tests_rejected=selfTest(head,policy,prior);
console.log(JSON.stringify(result,null,2));
