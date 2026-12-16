// C13 probabilistic recorded-motion rollout; no actuation.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {wrap,twist,compose,prepareMotionOrigins,fitResidual} from './mrclam_motion_core.mjs';
export function evaluateProbabilistic(data){
 const horizons=[1,3,5,10],draws=32,history=3;
 const require=(v,m)=>{if(!v)throw Error(m)};
 const avg=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const quantile=(a,p,correction=false)=>{const sorted=[...a].sort((a,b)=>a-b),k=Math.ceil((a.length+(correction?1:0))*p);require(k>=1&&k<=a.length&&sorted.every(Number.isFinite),"invalid quantile");return sorted[k-1];};
 const rng=seed=>{let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s+.5)/2**32;}};
 const robots=prepareMotionOrigins(data,horizons,history);
 const sampleOrigins=rows=>rows.filter(x=>x.t%10===0);
 const methods=["constant_twist","history_point","history_bootstrap","history_speed_bootstrap"];
 const translation=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
 const heading=(a,b)=>Math.abs(wrap(a[2]-b[2]));
 function centered(pool){
   require(pool.length>=20,"insufficient training innovations");
   const mean=[avg(pool.map(x=>x[0])),avg(pool.map(x=>x[1])),Math.atan2(avg(pool.map(x=>Math.sin(x[2]))),avg(pool.map(x=>Math.cos(x[2]))))];
   const innovations=pool.map(x=>[x[0]-mean[0],x[1]-mean[1],wrap(x[2]-mean[2])]);
   return {innovations,summary:{count:pool.length,removed_mean:mean,rms:[0,1,2].map(j=>Math.sqrt(avg(innovations.map(x=>x[j]**2))))}};
 }
 function roll(row,model,method,pool,u){
   let p=[0,0,0],hist=row.hist.map(x=>[...x]),out=[];
   for(let h=1;h<=10;h++){
     let step=method==="constant_twist"?twist(...row.control):model.predict(row.control,hist);
     if(pool){const e=pool[Math.floor(u()*pool.length)];step=[step[0]+e[0],step[1]+e[1],wrap(step[2]+e[2])];}
     require(step.every(Number.isFinite),"nonfinite predicted increment");
     p=compose(p,step);require(p.every(Number.isFinite),"nonfinite predicted pose");hist=[...hist.slice(1),step];if(horizons.includes(h))out.push(p);
   }return out;
 }
 function rowsFor(rows,id,model,pools,threshold){
   const out=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(methods.map(m=>[m,[]]))]));
   for(const row of rows){
     const cv=roll(row,model,"constant_twist"),center=roll(row,model,"history_point");
     for(const method of methods){
       const point=method==="constant_twist"?cv:center;let sample=null;
       if(method.includes("bootstrap")){
         const pool=method==="history_bootstrap"?pools.all.innovations:(Math.abs(row.control[0])<=threshold?pools.low.innovations:pools.high.innovations);
         const u=rng((Math.imul(id,1000003)+Math.imul(row.t,97)+130026)>>>0);
         sample=Array.from({length:draws},()=>roll(row,model,"history_point",pool,u));
       }
       for(let k=0;k<horizons.length;k++){
         const truth=row.truth[k],p=point[k],et=translation(p,truth),eh=heading(p,truth);
         let rt=null,rh=null,energy=et;
         if(sample){
           const points=sample.map(s=>s[k]);
           rt=Math.max(.001,quantile(points.map(x=>translation(x,p)),.9));
           rh=Math.max(.001,quantile(points.map(x=>heading(x,p)),.9));
           // Independent sample pairs estimate the second term of energy score.
           energy=avg(points.map(x=>translation(x,truth)))-.5*avg(points.slice(0,draws/2).map((x,i)=>translation(x,points[i+draws/2])));
         }
         require([et,eh,energy].every(Number.isFinite),"nonfinite error");
         out[horizons[k]][method].push({et,eh,rt,rh,energy});
       }
     }
   }return out;
 }
 function score(cal,test,stochastic){
   const scaleT=quantile(cal.map(x=>x.et/(stochastic?x.rt:1)),.9,true);
   const scaleH=quantile(cal.map(x=>x.eh/(stochastic?x.rh:1)),.9,true);
   const radiusT=test.map(x=>scaleT*(stochastic?x.rt:1)),radiusH=test.map(x=>Math.min(Math.PI,scaleH*(stochastic?x.rh:1)));
   const calRadiusT=cal.map(x=>scaleT*(stochastic?x.rt:1)),calRadiusH=cal.map(x=>Math.min(Math.PI,scaleH*(stochastic?x.rh:1)));
   return {n:test.length,calibration_n:cal.length,translation_rmse_m:Math.sqrt(avg(test.map(x=>x.et*x.et))),translation_mae_m:avg(test.map(x=>x.et)),heading_rmse_rad:Math.sqrt(avg(test.map(x=>x.eh*x.eh))),heading_mae_rad:avg(test.map(x=>x.eh)),translation_energy_score_m:avg(test.map(x=>x.energy)),calibration_translation_scale_or_radius:scaleT,calibration_heading_scale_or_radius:scaleH,calibration_translation_coverage:avg(cal.map((x,i)=>+(x.et<=calRadiusT[i]))),calibration_heading_coverage:avg(cal.map((x,i)=>+(x.eh<=calRadiusH[i]))),translation_coverage_90:avg(test.map((x,i)=>+(x.et<=radiusT[i]))),heading_coverage_90:avg(test.map((x,i)=>+(x.eh<=radiusH[i]))),mean_translation_radius_m:avg(radiusT),mean_heading_radius_rad:avg(radiusH),raw_translation_coverage:stochastic?avg(test.map(x=>+(x.et<=x.rt))):null,raw_heading_coverage:stochastic?avg(test.map(x=>+(x.eh<=x.rh))):null};
 }
 const folds=[];
 for(const test of robots){
   const calibration=robots.find(x=>x.robot===test.robot%5+1),trainRobots=robots.filter(x=>x.robot!==test.robot&&x.robot!==calibration.robot);
   const train=trainRobots.flatMap(x=>x.rows),model=fitResidual(train,true),threshold=quantile(train.map(x=>Math.abs(x.control[0])),.5);
   const innovations=train.map(x=>{const p=model.predict(x.control,x.hist);return {speed:Math.abs(x.control[0]),error:[x.y[0]-p[0],x.y[1]-p[1],wrap(x.y[2]-p[2])]};});
   const pools={all:centered(innovations.map(x=>x.error)),low:centered(innovations.filter(x=>x.speed<=threshold).map(x=>x.error)),high:centered(innovations.filter(x=>x.speed>threshold).map(x=>x.error))};
   const cal=sampleOrigins(calibration.rows),te=sampleOrigins(test.rows);require(cal.length>=30&&te.length>=30,"insufficient evaluation origins");
   const a=rowsFor(cal,calibration.robot,model,pools,threshold),b=rowsFor(te,test.robot,model,pools,threshold);
   folds.push({test_robot:test.robot,calibration_robot:calibration.robot,training_robots:trainRobots.map(x=>x.robot),train_origins:train.length,calibration_origins:cal.length,test_origins:te.length,speed_threshold_m_s:threshold,innovation_pools:Object.fromEntries(Object.entries(pools).map(([k,v])=>[k,v.summary])),model:{mean:model.mean,sd:model.sd,W:model.W},metrics:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(methods.map(m=>[m,score(a[h][m],b[h][m],m.includes("bootstrap"))]))]))});
 }
 const pooled=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(methods.map(m=>{
   const a=folds.map(f=>f.metrics[h][m]),n=a.reduce((s,x)=>s+x.n,0),mean=k=>a.reduce((s,x)=>s+x.n*x[k],0)/n,rmse=k=>Math.sqrt(a.reduce((s,x)=>s+x.n*x[k]**2,0)/n);
   return [m,{n,translation_rmse_m:rmse("translation_rmse_m"),heading_rmse_rad:rmse("heading_rmse_rad"),translation_energy_score_m:mean("translation_energy_score_m"),translation_coverage_90:mean("translation_coverage_90"),heading_coverage_90:mean("heading_coverage_90"),mean_translation_radius_m:mean("mean_translation_radius_m"),mean_heading_radius_rad:mean("mean_heading_radius_rad"),raw_translation_coverage:m.includes("bootstrap")?mean("raw_translation_coverage"):null,raw_heading_coverage:m.includes("bootstrap")?mean("raw_heading_coverage"):null}];
 }))]));
 return {horizons_s:horizons,draws,history_steps:history,eval_stride_s:10,folds,pooled,scope:"Recorded physical robot motion; three training robots, distinct calibration and test robots rotated within one shared MR.CLAM session. Known groundtruth initial pose and past three increments; future odometry unavailable, hold last observed velocity constant. Empirical centered one-step residual bootstrap propagated recursively, independent innovations assumed; no latent neural posterior/RSSM, joint coverage, distribution-free guarantee, independent site, future action labels, physical DynNav actuation or safety claim. Per-origin calibration radii use finite-sample quantile heuristic, not proven conformal coverage for correlated data."};
}
export const source={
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
  ],
  "license_note": "Pinned public mirror; source Git blobs and byte lengths verified. Original archive equivalence and redistribution terms not independently established. No raw trajectory rows or innovation pools committed."
};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const inputs=source.manifest.map(m=>{const b=fs.readFileSync(path.join(process.argv[2],path.basename(m.path)));if(b.length!==m.ascii_bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==m.sha)throw Error('Source identity mismatch');return {...m,content:b.toString('utf8')};});
 fs.writeFileSync(process.argv[3],JSON.stringify({source,...evaluateProbabilistic(inputs)},null,2)+'\n');
}
