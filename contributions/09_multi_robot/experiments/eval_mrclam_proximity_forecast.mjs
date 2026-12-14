import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function evaluate(data){
 function parse(f){const rows=f.content.split(/\r?\n/).filter(s=>s.trim()&&!s.startsWith("#")).map(s=>s.trim().split(/\s+/).map(Number));const n=f.type==="Groundtruth"?4:3;if(rows.length<10000||rows.some((r,i)=>r.length!==n||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<rows[i-1][0])))throw Error("invalid "+f.path);return rows}
 const streams=Array.from({length:5},(_,i)=>({id:i+1,gt:parse(data.find(f=>f.robot===i+1&&f.type==="Groundtruth")),od:parse(data.find(f=>f.robot===i+1&&f.type==="Odometry"))}));
 function prior(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<=t)l=m+1;else h=m}return l?a[l-1]:null}
 function nearest(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m}return l===0?a[0]:l===a.length?a.at(-1):Math.abs(a[l][0]-t)<Math.abs(a[l-1][0]-t)?a[l]:a[l-1]}
 const start=Math.ceil(Math.max(...streams.map(s=>Math.max(s.gt[0][0],s.od[0][0]))))+1,end=Math.floor(Math.min(...streams.map(s=>s.gt.at(-1)[0])))-3;
 const methods=["persistence","constant_twist","recent_pose_velocity"],thresholds=[.5,.75,1],horizons=[1,2,3],rows=[];
 const blank=()=>({n:0,abs:0,sq:0,thresholds:Object.fromEntries(thresholds.map(q=>[q,{tp:0,fp:0,tn:0,fn:0}]))});
 const agg=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(methods.map(m=>[m,blank()]))]));
 const pairs=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(Array.from({length:5},(_,i)=>Array.from({length:5-i-1},(_,j)=>[`${i+1}-${i+j+2}`,Object.fromEntries(methods.map(m=>[m,blank()]))])).flat())]));
 let eligible=0,skips=0;
 for(let t=start;t<=end;t++){
  const initial=streams.map(s=>({a:prior(s.gt,t),b:prior(s.gt,t-1),o:prior(s.od,t)}));
  if(initial.some(z=>!z.a||!z.b||!z.o||t-z.a[0]>.05||t-1-z.b[0]>.05||t-z.o[0]>.1||z.a[0]<=z.b[0])){skips++;continue}
  const futures=horizons.map(h=>streams.map(s=>nearest(s.gt,t+h)));
  if(futures.some((p,i)=>p.some(a=>Math.abs(a[0]-t-horizons[i])>.05))){skips++;continue}
  eligible++;
  for(let k=0;k<horizons.length;k++){
   let h=horizons[k],future=futures[k];
   const p=initial.map(({a,b,o})=>{let dt=t+h-a[0],v=o[1],w=o[2],th=a[3],dx,dy;if(Math.abs(w)<1e-8){dx=v*dt*Math.cos(th);dy=v*dt*Math.sin(th)}else{dx=v/w*(Math.sin(th+w*dt)-Math.sin(th));dy=v/w*(Math.cos(th)-Math.cos(th+w*dt))}return {persistence:[a[1],a[2]],constant_twist:[a[1]+dx,a[2]+dy],recent_pose_velocity:[a[1]+(a[1]-b[1])*dt/(a[0]-b[0]),a[2]+(a[2]-b[2])*dt/(a[0]-b[0])]};});
   for(let i=0;i<5;i++)for(let j=i+1;j<5;j++){
    const pair=`${i+1}-${j+1}`,actual=Math.hypot(future[i][1]-future[j][1],future[i][2]-future[j][2]),predictions={};
    for(const m of methods){let d=Math.hypot(p[i][m][0]-p[j][m][0],p[i][m][1]-p[j][m][1]);predictions[m]=d;for(const z of [agg[h][m],pairs[h][pair][m]]){let e=d-actual;z.n++;z.abs+=Math.abs(e);z.sq+=e*e;for(const q of thresholds){let y=actual<q,pred=d<q;z.thresholds[q][y?(pred?"tp":"fn"):(pred?"fp":"tn")]++}}}
    rows.push({t,horizon_s:h,pair,actual_center_distance_m:actual,predictions_m:predictions});
   }
  }
 }
 function summary(z){if(!z.n)throw Error("empty metrics");return {n:z.n,mae_m:z.abs/z.n,rmse_m:Math.sqrt(z.sq/z.n),thresholds:Object.fromEntries(Object.entries(z.thresholds).map(([k,a])=>{if(a.tp+a.fp+a.tn+a.fn!==z.n)throw Error("confusion accounting");return [k,{...a,recall:a.tp+a.fn?a.tp/(a.tp+a.fn):null,precision:a.tp+a.fp?a.tp/(a.tp+a.fp):null,false_positive_rate:a.fp+a.tn?a.fp/(a.fp+a.tn):null}]}))}}
 if(rows.length!==eligible*30||eligible+skips!==end-start+1)throw Error("row accounting");
 return {source_rows:streams.map(s=>({robot:s.id,groundtruth:s.gt.length,odometry:s.od.length})),eligible_times:eligible,skipped_times:skips,pair_horizon_rows:rows.length,horizons_s:horizons,thresholds_m:thresholds,aggregate:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(methods.map(m=>[m,summary(agg[h][m])]))])),per_pair:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(Object.entries(pairs[h]).map(([p,ms])=>[p,Object.fromEntries(methods.map(m=>[m,summary(ms[m])]))]))])),rows}
}
const metadata={
  "contribution": "C09",
  "date": "2026-12-10",
  "evidence_class": "authentic_multi_robot_offline_center_distance_forecast",
  "source": {
    "repository": "1988kramer/UTIAS-practice",
    "ref": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "original": "https://asrl.utias.utoronto.ca/datasets/mrclam/",
    "manifest": [
      {
        "robot": 1,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot1_Groundtruth.dat",
        "sha": "637aaf3a208a87d7825ed56aa8ee67bd058e52ab",
        "ascii_bytes": 4582218
      },
      {
        "robot": 1,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot1_Odometry.dat",
        "sha": "b81761b0665cd7ffc19e8fb2b925d8a3ff7711bd",
        "ascii_bytes": 3328485
      },
      {
        "robot": 2,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot2_Groundtruth.dat",
        "sha": "9df50a46074d8dc541148fa4e40c8e4385a56bff",
        "ascii_bytes": 4877839
      },
      {
        "robot": 2,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot2_Odometry.dat",
        "sha": "825c939aed1c6bc7a7860ea0775e4f2f5d4301db",
        "ascii_bytes": 3224309
      },
      {
        "robot": 3,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot3_Groundtruth.dat",
        "sha": "f4ac198ed36495f26f5902ced5731d104eba4317",
        "ascii_bytes": 5000487
      },
      {
        "robot": 3,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot3_Odometry.dat",
        "sha": "3bcd4bffdba80f19ba60188bfe069af70fef58ce",
        "ascii_bytes": 3310159
      },
      {
        "robot": 4,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot4_Groundtruth.dat",
        "sha": "20777318eae36b45b5dce5fb9c2bc0c0878b47c8",
        "ascii_bytes": 5126974
      },
      {
        "robot": 4,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot4_Odometry.dat",
        "sha": "f4453a1b6ff821856461b6d0ad49862792dcc7c5",
        "ascii_bytes": 3400633
      },
      {
        "robot": 5,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot5_Groundtruth.dat",
        "sha": "105db567b2a40a6dfaadca537e02cf42915edee0",
        "ascii_bytes": 4801688
      },
      {
        "robot": 5,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot5_Odometry.dat",
        "sha": "b9e1822a8632dab15c8b1a004a1fa9e01b39e305",
        "ascii_bytes": 3424909
      }
    ]
  },
  "parameters": {
    "initial_pose_max_age_s": 0.05,
    "odometry_max_age_s": 0.1,
    "target_alignment_max_error_s": 0.05,
    "grid_step_s": 1,
    "prior_pose_window_s": 1
  },
  "limitations": [
    "One recorded session of five physical robots; no independent sites. All horizons and pairs are correlated. No confidence intervals treating these rows as independent.",
    "Ground truth positions and heading supplied at prediction start; oracle-assisted forecasting, not onboard localization. Ground truth future pose nearest target time within 50 ms; no continuous-time minimum, body footprint, collision labels or coordination policy intervention.",
    "Illustrative center-distance thresholds, not certified safety margins. No real-time communication, deployed original C09 planner, or physical collision prevention. Dataset mirror terms and original archive identity not independently established; raw source data not redistributed. CLI and CI pending."
  ],
  "physical_robot_trials": 0
};
const data=metadata.source.manifest.map(f=>{let b=fs.readFileSync(path.join(process.argv[2],path.basename(f.path)));if(b.length!==f.ascii_bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,content:b.toString('utf8')};});
const {rows,...metrics}=evaluate(data);fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,...metrics},null,2)+'\n');if(process.argv[4])fs.writeFileSync(process.argv[4],rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
