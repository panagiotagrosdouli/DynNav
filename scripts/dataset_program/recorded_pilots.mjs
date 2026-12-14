// Run with Node 22: node scripts/dataset_program/recorded_pilots.mjs [output.json]
// No raw datasets are redistributed. Source hashes are checked before evaluation.
import {createHash} from 'node:crypto';
import {writeFileSync,mkdirSync} from 'node:fs';
import {dirname} from 'node:path';
function evaluateR2R(raws){
  const [dev,held]=raws.map(JSON.parse);
  const scans=new Set(dev.map(r=>r.scan));
  if(held.some(r=>scans.has(r.scan)))throw Error("building leakage");
  const tokenize=s=>s.toLowerCase().match(/[a-z0-9]+/g)||[];
  const tokens=s=>{const m=new Map();for(const t of tokenize(s))m.set(t,(m.get(t)||0)+1);return m};
  const df=new Map();let n=0;
  for(const r of dev){if(r.instructions.length!==3)continue;for(const q of r.instructions){n++;for(const t of new Set(tokenize(q)))df.set(t,(df.get(t)||0)+1)}}
  const vector=(s,idf)=>{const a=tokens(s);let norm=0;for(const [k,v] of a){const x=idf?(df.has(k)?(1+Math.log(v))*(1+Math.log((1+n)/(1+df.get(k)))):0):v;a.set(k,x);norm+=x*x}norm=Math.sqrt(norm)||1;for(const [k,v] of a)a.set(k,v/norm);return a};
  const dot=(a,b)=>{let r=0;for(const [k,v] of a)r+=v*(b.get(k)||0);return r};
  const groups=new Map();
  for(const r of held){if(r.instructions.length!==3||!r.path.length)throw Error("invalid annotation");if(!groups.has(r.scan))groups.set(r.scan,[]);groups.get(r.scan).push(r)}
  const rows=[];
  for(const [scan,rs] of groups){
    for(const idf of [false,true]){
      const catalog=rs.map(r=>({id:r.path_id,vec:vector(r.instructions.slice(1).join(" "),idf)}));
      const ranks=rs.map(r=>{const q=vector(r.instructions[0],idf);const sorted=catalog.map(c=>({id:c.id,score:dot(q,c.vec)})).sort((a,b)=>b.score-a.score||a.id-b.id);return sorted.findIndex(c=>c.id===r.path_id)+1});
      rows.push({scan,method:idf?"development_fitted_tfidf":"raw_term_frequency",queries:ranks.length,candidates:rs.length,top1:ranks.filter(x=>x===1).length,top5:ranks.filter(x=>x<=5).length,reciprocal_rank:ranks.reduce((a,x)=>a+1/x,0)});
    }
  }
  const metrics={};
  for(const method of ["raw_term_frequency","development_fitted_tfidf"]){let r=rows.filter(x=>x.method===method),n=r.reduce((a,x)=>a+x.queries,0);metrics[method]={queries:n,recall_at_1:r.reduce((a,x)=>a+x.top1,0)/n,recall_at_5:r.reduce((a,x)=>a+x.top5,0)/n,mrr:r.reduce((a,x)=>a+x.reciprocal_rank,0)/n}}
  return {scope:"Actual human-authored R2R paraphrase retrieval within each unseen building. Catalog includes two alternate human instructions for each candidate route, query is first instruction. Not LLM generation, grounding, executable waypoint prediction or navigation.",development_documents:n,development_buildings:scans.size,test_buildings:groups.size,random_expected_recall_at_1:groups.size/held.length,metrics,per_building:rows};
}
function evaluateMotion(raws){
  const rows=raws.map(raw=>raw.split("\n").filter(x=>x.trim()&&!x.startsWith("#")).map(x=>x.trim().split(/\s+/).map(Number)));
  for(const r of rows)if(r.some((p,i)=>p.length!==4||!p.every(Number.isFinite)||(i&&p[0]<=r[i-1][0])))throw Error("invalid pose data");
  const start=Math.ceil(Math.max(...rows.map(r=>r[0][0]))),end=Math.floor(Math.min(...rows.map(r=>r.at(-1)[0])));
  const samples=rows.map(r=>{let i=0;const m=new Map();for(let t=start;t<=end;t++){while(i+1<r.length&&r[i+1][0]<t)i++;const a=r[i],b=r[i+1];if(!b||a[0]>t||b[0]<t||b[0]-a[0]>.25)continue;const w=(t-a[0])/(b[0]-a[0]);m.set(t,[a[1]+w*(b[1]-a[1]),a[2]+w*(b[2]-a[2])])}return m});
  const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
  const med=a=>{const b=[...a].sort((a,b)=>a-b),i=Math.floor(b.length/2);return b.length%2?b[i]:(b[i-1]+b[i])/2};
  const forecasts=[];
  for(let t=start+1;t<end;t++){
    if(!samples.every(m=>m.has(t-1)&&m.has(t)&&m.has(t+1)))continue;
    const past=samples.map(m=>dist(m.get(t-1),m.get(t))),future=samples.map(m=>dist(m.get(t),m.get(t+1)));
    const md=med(past),mad=med(past.map(v=>Math.abs(v-md)))+1e-8,retained=past.filter(v=>Math.abs(v-md)<=3*mad);
    forecasts.push({t,mean:avg(past),median:md,mad_filtered_median:med(retained.length?retained:past),removed:past.length-retained.length,actual:avg(future)});
  }
  const cutoff=Math.floor((start+end)/2),train=forecasts.filter(x=>x.t<cutoff),test=forecasts.filter(x=>x.t>cutoff);
  if(!train.length||!test.length)throw Error("empty motion split");
  const constant=avg(train.map(x=>x.actual));
  const scores={};
  for(const key of ["mean","median","mad_filtered_median","train_mean"]){const errors=test.map(x=>(key==="train_mean"?constant:x[key])-x.actual);scores[key]={mae_m_s:avg(errors.map(Math.abs)),rmse_m_s:Math.sqrt(avg(errors.map(e=>e*e)))}}
  const examples=[];
  for(let k=0;k<samples.length;k++){let m=samples[k];for(let t=start+10;t<=end-10;t+=20){if(!Array.from({length:21},(_,j)=>t-10+j).every(u=>m.has(u)))continue;const home=m.get(t-10),cur=m.get(t),d=dist(home,cur);if(d<=.3)continue;let travel=0;for(let j=t-9;j<=t;j++)travel+=dist(m.get(j-1),m.get(j));let future=Math.min(...Array.from({length:10},(_,i)=>dist(home,m.get(t+i+1))));examples.push({robot:k+1,time:t,x:[d,travel,dist(m.get(t-1),cur),d-dist(home,m.get(t-1))],y:future<=.3?1:0})}}
  const tr=examples.filter(x=>x.robot<=3),te=examples.filter(x=>x.robot>3);
  if(!tr.length||!te.length)throw Error("empty revisit split");
  const sigmoid=x=>1/(1+Math.exp(-Math.max(-40,Math.min(40,x))));
  const prevalence=avg(tr.map(x=>x.y));
  const fit=indices=>{let mean=indices.map(i=>avg(tr.map(x=>x.x[i]))),sd=indices.map((i,j)=>Math.sqrt(avg(tr.map(x=>(x.x[i]-mean[j])**2)))||1);const features=r=>[1,...indices.map((i,j)=>(r.x[i]-mean[j])/sd[j])];let w=Array(indices.length+1).fill(0);for(let it=0;it<1000;it++){let g=w.map(()=>0);for(const r of tr){let x=features(r),e=sigmoid(x.reduce((s,v,j)=>s+v*w[j],0))-r.y;for(let j=0;j<w.length;j++)g[j]+=e*x[j]}w=w.map((v,j)=>v-.1*(g[j]/tr.length+(j?.01*v:0)))}return {mean,sd,w,predict:r=>sigmoid(features(r).reduce((s,v,j)=>s+v*w[j],0))}};
  const metrics=(set,p)=>({n:set.length,positives:set.reduce((s,x)=>s+x.y,0),brier:avg(set.map(r=>(p(r)-r.y)**2)),accuracy:avg(set.map(r=>Number((p(r)>=.5)===Boolean(r.y))))});
  let models={prevalence:{test:metrics(te,()=>prevalence),train_probability:prevalence}};
  for(const [key,ix] of [["distance_only",[0]],["motion_features",[0,1,2,3]]]){const m=fit(ix);models[key]={test:metrics(te,m.predict),weights:m.w,feature_mean:m.mean,feature_sd:m.sd,per_robot:[4,5].map(robot=>({robot,...metrics(te.filter(x=>x.robot===robot),m.predict)}))}}
  return {C26:{scope:"Independent median/MAD aggregation diagnostic using five actual robot one-second displacements. Forecast next-second group mean speed; heterogeneous speeds are not Byzantine labels. Not original BFT deployment or network consensus.",raw_pose_rows:rows.map(r=>r.length),time_range_s:[start,end],train_snapshots:train.length,test_snapshots:test.length,test_removed_votes:test.reduce((s,x)=>s+x.removed,0),metrics:scores},C27:{scope:"Predict an actually observed revisit to the position 10 s earlier within next 10 s and 0.30 m. No revisit is not proof of infeasibility. One MR.CLAM session; disjoint robot identities, not independent site. Not a proof of recoverability or action-triggered closure experiment.",sample_stride_s:20,interpolation_max_gap_s:.25,train_robots:[1,2,3],test_robots:[4,5],train_cases:tr.length,train_positives:tr.reduce((s,x)=>s+x.y,0),test_cases:te.length,test_positives:te.reduce((s,x)=>s+x.y,0),models}};
}
const sources=[
  {
    "group": "r2r",
    "repository": "zzxslp/XL-VLN",
    "revision": "c283ff0d0310caa4cd93a3ea31b8cf52ff1b6740",
    "path": "data/R2R_val_seen_en.json",
    "git_blob": "a13f832bb944603e3235df92992834e1ddcae355",
    "bytes": 292756
  },
  {
    "group": "r2r",
    "repository": "zzxslp/XL-VLN",
    "revision": "c283ff0d0310caa4cd93a3ea31b8cf52ff1b6740",
    "path": "data/R2R_val_unseen_en.json",
    "git_blob": "bd509e93e160481614205910d1c259590ff8fbf4",
    "bytes": 665674
  },
  {
    "group": "mrclam",
    "repository": "1988kramer/UTIAS-practice",
    "revision": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "path": "MRCLAM_Dataset1/Robot1_Groundtruth.dat",
    "git_blob": "637aaf3a208a87d7825ed56aa8ee67bd058e52ab",
    "bytes": 4582218
  },
  {
    "group": "mrclam",
    "repository": "1988kramer/UTIAS-practice",
    "revision": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "path": "MRCLAM_Dataset1/Robot2_Groundtruth.dat",
    "git_blob": "9df50a46074d8dc541148fa4e40c8e4385a56bff",
    "bytes": 4877839
  },
  {
    "group": "mrclam",
    "repository": "1988kramer/UTIAS-practice",
    "revision": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "path": "MRCLAM_Dataset1/Robot3_Groundtruth.dat",
    "git_blob": "f4ac198ed36495f26f5902ced5731d104eba4317",
    "bytes": 5000487
  },
  {
    "group": "mrclam",
    "repository": "1988kramer/UTIAS-practice",
    "revision": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "path": "MRCLAM_Dataset1/Robot4_Groundtruth.dat",
    "git_blob": "20777318eae36b45b5dce5fb9c2bc0c0878b47c8",
    "bytes": 5126974
  },
  {
    "group": "mrclam",
    "repository": "1988kramer/UTIAS-practice",
    "revision": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "path": "MRCLAM_Dataset1/Robot5_Groundtruth.dat",
    "git_blob": "105db567b2a40a6dfaadca537e02cf42915edee0",
    "bytes": 4801688
  }
];
const raws=[];
for(const s of sources){const r=await fetch('https://raw.githubusercontent.com/'+s.repository+'/'+s.revision+'/'+s.path);if(!r.ok)throw Error('download '+s.path+' '+r.status);const b=Buffer.from(await r.arrayBuffer());if(b.length!==s.bytes||createHash('sha1').update('blob '+b.length+'\\0'.replace('\\0','\0')).update(b).digest('hex')!==s.git_blob)throw Error('integrity '+s.path);raws.push(b.toString('utf8'));}
const result={schema:1,source_revision:'cf2692c9c29716fe2b2269c34a413d9b1e8350a7',physical_robot_trials:0,sources,results:{C19:evaluateR2R(raws.slice(0,2)),...evaluateMotion(raws.slice(2))}};
const output=process.argv[2]||'results/dataset_program/recorded_pilots.json';mkdirSync(dirname(output),{recursive:true});writeFileSync(output,JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result.results));
