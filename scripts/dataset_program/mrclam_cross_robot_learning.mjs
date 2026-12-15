// Real-recorded MR.CLAM motion history regression and offline federated learning.
// Reproduce: node scripts/dataset_program/mrclam_cross_robot_learning.mjs [output.json]
// No source observations or test labels are used for tuning. Do not redistribute raw data.
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync,mkdirSync} from "node:fs";
import {dirname} from "node:path";
function parsePose(raw){
  const rows=raw.split("\n").filter(x=>x.trim()&&!x.startsWith("#")).map(x=>x.trim().split(/\s+/).map(Number));
  if(rows.length<1000||rows.some((p,i)=>p.length!==4||!p.every(Number.isFinite)||(i&&p[0]<=rows[i-1][0])))throw Error("invalid recorded poses");
  const map=new Map();let i=0;
  for(let t=Math.ceil(rows[0][0]);t<=Math.floor(rows.at(-1)[0]);t++){
    while(i+1<rows.length&&rows[i+1][0]<t)i++;
    const a=rows[i],b=rows[i+1];
    if(!b||a[0]>t||b[0]<t||b[0]-a[0]>.25)continue;
    const w=(t-a[0])/(b[0]-a[0]);
    map.set(t,[a[1]+w*(b[1]-a[1]),a[2]+w*(b[2]-a[2])]);
  }
  return {map,rows:rows.length,start:Math.ceil(rows[0][0]),end:Math.floor(rows.at(-1)[0])};
}
function experiment(tables){
  if(tables.length!==5)throw Error("five distinct robot streams required");
  const start=Math.max(...tables.map(t=>t.start)),end=Math.min(...tables.map(t=>t.end));
  // Nonoverlapping windows: two preceding one-second velocities, one future velocity.
  // World axes; observations are measured pose finite differences, not command inputs.
  // Fixed units, no pooled normalization, no test-set fit.
  const datasets=tables.map(t=>{
    let rows=[];
    for(let k=start+2;k+1<=end;k+=4){
      const ps=[k-2,k-1,k,k+1].map(s=>t.map.get(s));
      if(ps.some(p=>!p))continue;
      const v=ps.slice(1).map((p,i)=>[p[0]-ps[i][0],p[1]-ps[i][1]]);
      rows.push({time:k,x:[1,v[0][0],v[0][1],v[1][0],v[1][1]],y:v[2]});
    }
    if(rows.length<100)throw Error("insufficient independent windows");
    return rows;
  });
  const train=datasets.slice(0,3),validation=datasets[3],test=datasets[4];
  const pooled=train.flat(),zeros=()=>Array.from({length:2},()=>Array(5).fill(0));
  const clone=w=>w.map(v=>v.slice());
  const prediction=(w,x)=>w.map(v=>v.reduce((s,p,j)=>s+p*x[j],0));
  const fit=(data,w,steps,lr)=>{
    w=clone(w);
    for(let i=0;i<steps;i++){
      const g=zeros();
      for(const row of data){const p=prediction(w,row.x);for(let o=0;o<2;o++)for(let j=0;j<5;j++)g[o][j]+=(p[o]-row.y[o])*row.x[j];}
      for(let o=0;o<2;o++)for(let j=0;j<5;j++)w[o][j]-=lr*(g[o][j]/data.length+(j?1e-4*w[o][j]:0));
    }
    return w;
  };
  const rounds=100,localSteps=5,lr=.5;
  let weighted=zeros(),uniform=zeros(),central=zeros();
  for(let r=0;r<rounds;r++){
    const reduce=(w,uniformWeights)=>{
      const locals=train.map(d=>fit(d,w,localSteps,lr));
      return zeros().map((row,o)=>row.map((_,j)=>locals.reduce((s,p,i)=>s+p[o][j]*(uniformWeights?1/3:train[i].length/pooled.length),0)));
    };
    weighted=reduce(weighted,false);
    uniform=reduce(uniform,true);
    central=fit(pooled,central,localSteps,lr);
  }
  const metrics=(rows,predict)=>{
    let ae=0,se=0;
    for(const row of rows){const p=predict(row),e=Math.hypot(p[0]-row.y[0],p[1]-row.y[1]);if(!Number.isFinite(e))throw Error("nonfinite model");ae+=e;se+=e*e;}
    return {n:rows.length,vector_mae_m_s:ae/rows.length,vector_rmse_m_s:Math.sqrt(se/rows.length)};
  };
  const preds={stationary:()=>[0,0],persistence:r=>r.x.slice(3,5),centralized:r=>prediction(central,r.x),weighted_fedavg:r=>prediction(weighted,r.x),uniform_fedavg:r=>prediction(uniform,r.x)};
  const score=rows=>Object.fromEntries(Object.entries(preds).map(([k,p])=>[k,metrics(rows,p)]));
  return {raw_rows:tables.map(t=>t.rows),common_time_range_s:[start,end],window_samples:datasets.map(x=>x.length),train_robots:[1,2,3],validation_robot:4,test_robot:5,training:{rounds,local_gradient_steps:localSteps,learning_rate:lr,l2_nonintercept:1e-4,weights_initialized_to_zero:true,pooled_normalization:false,validation_used_for_selection:false,features:["intercept","previous_vx_m_s","previous_vy_m_s","last_vx_m_s","last_vy_m_s"],target:"next one-second displacement divided by one second"},validation:score(validation),test:score(test),models:{centralized:central,weighted_fedavg:weighted,uniform_fedavg:uniform},estimated_fedavg_parameter_payload_bytes_per_model:rounds*3*2*10*8,actual_network_bytes_measured:false,physical_dynnav_trials:0};
}
const manifest=JSON.parse(readFileSync("evidence/dataset_program_c19_c26_c27_2026-12-14.json","utf8"));
const sources=manifest.sources.filter(s=>s.group==="mrclam");
const tables=[];
const sourceHashes=[];
for(const s of sources){
  const res=await fetch("https://raw.githubusercontent.com/"+s.repository+"/"+s.revision+"/"+s.path);
  if(!res.ok)throw Error("download "+s.path+" "+res.status);
  const bytes=Buffer.from(await res.arrayBuffer());
  const blob=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
  if(bytes.length!==s.bytes||blob!==s.git_blob)throw Error("source identity mismatch");
  sourceHashes.push({path:s.path,sha256:createHash("sha256").update(bytes).digest("hex")});
  tables.push(parsePose(bytes.toString("utf8")));
}
const result=experiment(tables);
const out=process.argv[2]||"results/mrclam_cross_robot_learning/report.json";
mkdirSync(dirname(out),{recursive:true});
writeFileSync(out,JSON.stringify({schema:1,scope:"Real recorded motion-history linear regression and offline FedAvg; same MR.CLAM session, disjoint robot identities, no physical DynNav trial or action-conditioned RSSM.",sources,sourceHashes,...result},null,2)+"\n");
console.log(JSON.stringify(result));
