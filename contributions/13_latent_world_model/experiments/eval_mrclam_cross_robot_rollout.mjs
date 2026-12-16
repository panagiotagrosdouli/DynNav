import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {wrap,twist,compose,prepareMotionOrigins,fitResidual} from './mrclam_motion_core.mjs';
export function evaluate(data){
 const horizons=[1,3,5],history=3;
 const byRobot=prepareMotionOrigins(data,horizons,history);
 const names=["constant_twist","last_motion","instantaneous_residual","recurrent_history_residual"],blank=()=>({n:0,translation_sq:0,heading_sq:0,translation_abs:0,heading_abs:0}),pooled=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,blank()]))]));
 const summary=a=>({n:a.n,translation_rmse_m:Math.sqrt(a.translation_sq/a.n),heading_rmse_rad:Math.sqrt(a.heading_sq/a.n),translation_mean_error_m:a.translation_abs/a.n,heading_mae_rad:a.heading_abs/a.n});
 const folds=[];
 for(const test of byRobot){
  const train=byRobot.filter(s=>s.robot!==test.robot).flatMap(s=>s.rows),instant=fitResidual(train,false),rec=fitResidual(train,true),metrics=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,blank()]))]));
  for(let row of test.rows)for(const m of names){
   let p=[0,0,0],hist=row.hist.map(x=>x.slice());
   for(let h=1;h<=5;h++){
    let step=m==="constant_twist"?twist(...row.control):m==="last_motion"?row.hist.at(-1):m==="instantaneous_residual"?instant.predict(row.control,hist):rec.predict(row.control,hist);
    if(step.some(v=>!Number.isFinite(v)))throw Error("nonfinite prediction");
    p=compose(p,step);hist=[...hist.slice(1),step];let k=horizons.indexOf(h);
    if(k>=0){let a=row.truth[k],e=Math.hypot(p[0]-a[0],p[1]-a[1]),w=Math.abs(wrap(p[2]-a[2]));for(let z of [metrics[h][m],pooled[h][m]]){z.n++;z.translation_sq+=e*e;z.heading_sq+=w*w;z.translation_abs+=e;z.heading_abs+=w}}
   }
  }
  const clean=m=>({mean:m.mean,sd:m.sd,W:m.W});
  folds.push({test_robot:test.robot,train_robots:byRobot.filter(s=>s.robot!==test.robot).map(s=>s.robot),train_origins:train.length,test_origins:test.rows.length,metrics:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,summary(metrics[h][m])]))])),models:{instantaneous:clean(instant),recurrent_history:clean(rec)}});
 }
 return {robots:byRobot.map(({rows,...s})=>({...s,eligible_origins:rows.length})),folds,pooled:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,summary(pooled[h][m])]))]))};
}
const metadata={
  "contribution": "C13",
  "date": "2026-12-10",
  "evidence_class": "trained_cross_robot_recursive_body_frame_motion_prediction",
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
  "protocol": {
    "split": "leave one physical robot out, same recorded session",
    "horizons_s": [
      1,
      3,
      5
    ],
    "history_steps": 3,
    "initial_pose_max_age_s": 0.05,
    "initial_velocity_max_age_s": 0.1,
    "target_alignment_tolerance_s": 0.05,
    "ridge": 0.01,
    "future_control": "hold last observed odometry velocity constant for all methods; no future velocities supplied"
  },
  "limitations": [
    "Five robots from one shared recording session, overlapping forecast origins and correlated folds; no independent sites or uncertainty intervals.",
    "Known groundtruth initial pose and past three motion increments. Odometry is observed velocity, not command or intervention; fixed future velocity is a counterfactual forecasting assumption, not true future control. Groundtruth target nearest nominal time. Body-frame increments ignore small timestamp jitter.",
    "Actual learned linear residual dynamics, recursively fed predicted motion; not original C13 GRU/RSSM, latent posterior, stochastic world model, or deployed planner. No onboard localization, hardware actuation, or safety guarantees.",
    "Pinned third-party source mirror, original archive and dataset terms not independently verified. CLI/CI pending; no raw data redistribution."
  ],
  "physical_robot_trials": 0
};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
const data=metadata.source.manifest.map(f=>{let b=fs.readFileSync(path.join(process.argv[2],path.basename(f.path)));if(b.length!==f.ascii_bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,content:b.toString('utf8')};});
fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,...evaluate(data)},null,2)+'\n');

}
