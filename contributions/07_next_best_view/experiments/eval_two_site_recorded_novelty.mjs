import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function extract(raw){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.length<100||scans.some((s,i)=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))||(i>0&&s.t<=scans[i-1].t)))throw Error("bad scan schema");
 const cell=(x,y)=>[Math.floor(x/.25),Math.floor(y/.25)],key=(x,y)=>`${x},${y}`,grid=new Map();
 function ray(x,y,X,Y){let a=[],dx=Math.abs(X-x),dy=-Math.abs(Y-y),sx=x<X?1:-1,sy=y<Y?1:-1,e=dx+dy;while(true){a.push(key(x,y));if(x===X&&y===Y)return a;let z=2*e;if(z>=dy){e+=dy;x+=sx}if(z<=dx){e+=dx;y+=sy}}}
 const rows=[];
 for(let i=0;i<scans.length;i++){
  const s=scans[i],origin=cell(s.x,s.y),estimated=new Set(),measured=new Map(),sampled=60;
  let beams=0;
  // Same number of regularly spaced angular beams across the two scanner formats.
  for(let k=0;k<sampled;k++){
   let j=Math.round(k*(s.range.length-1)/(sampled-1)),a=s.theta-Math.PI/2+Math.PI*j/(s.range.length-1),c=Math.cos(a),q=Math.sin(a);
   for(const p of ray(...origin,...cell(s.x+8*c,s.y+8*q))){if(grid.get(p)===1)break;if(!grid.has(p))estimated.add(p)}
   const v=s.range[j];if(v<.05)continue;beams++;
   const d=Math.min(v,8),points=ray(...origin,...cell(s.x+d*c,s.y+d*q));for(let l=0;l<points.length;l++){let hit=Number(l===points.length-1&&v<8);if(hit||!measured.has(points[l]))measured.set(points[l],hit)}
  }
  let gain=0;for(const p of measured.keys())gain+=Number(!grid.has(p));
  rows.push({index:i,time:s.t,valid_beams:beams,observed_gain:gain,optimistic_gain:estimated.size,previous_gain:i?rows[i-1].observed_gain:0,observed_cells_before:grid.size});
  for(const [p,v] of measured)grid.set(p,v);
  if(grid.size!==rows[i].observed_cells_before+gain)throw Error("novelty accounting");
 }
 return {rows,final_cells:grid.size,split:Math.floor(scans.length/2)};
}
function evaluate(datasets){
 const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const median=a=>{let b=a.slice().sort((x,y)=>x-y);return (b[(b.length-1)>>1]+b[b.length>>1])/2};
 function fit(rows){let x=rows.map(r=>r.optimistic_gain),y=rows.map(r=>r.observed_gain),mx=mean(x),my=mean(y),v=x.reduce((s,a)=>s+(a-mx)**2,0),cov=x.reduce((s,a,i)=>s+(a-mx)*(y[i]-my),0),slope=v?Math.max(0,cov/v):0;return {slope,intercept:my-slope*mx,mean_gain:my,fit_scans:rows.length}}
 const models=datasets.map(d=>fit(d.rows.slice(0,d.split)));
 return datasets.map((d,i)=>{
  const own=models[i],other=models[1-i],names=["optimistic","previous","prefix_mean","rolling_median_10","within_site_calibrated","cross_site_calibrated"];
  const rows=d.rows.slice(d.split).map(r=>({...r,predictions:{optimistic:r.optimistic_gain,previous:r.previous_gain,prefix_mean:own.mean_gain,rolling_median_10:median(d.rows.slice(Math.max(0,r.index-10),r.index).map(q=>q.observed_gain)),within_site_calibrated:Math.max(0,own.intercept+own.slope*r.optimistic_gain),cross_site_calibrated:Math.max(0,other.intercept+other.slope*r.optimistic_gain)}}));
  const metrics=Object.fromEntries(names.map(k=>{const es=rows.map(r=>r.predictions[k]-r.observed_gain);return [k,{mae_cells:mean(es.map(Math.abs)),rmse_cells:Math.sqrt(mean(es.map(x=>x*x))),mean_bias_cells:mean(es)}]}));
  const evalGain=rows.reduce((s,r)=>s+r.observed_gain,0);if(d.final_cells!==d.rows[d.split].observed_cells_before+evalGain)throw Error("final cell count mismatch");
  return {site:d.site,path:d.path,sha:d.sha,scans:d.rows.length,prefix_scans:d.split,evaluation_scans:rows.length,eval_valid_beams:rows.reduce((s,r)=>s+r.valid_beams,0),eval_new_cells:evalGain,final_observed_cells:d.final_cells,within_site_fit:own,cross_site_fit:{trained_site:datasets[1-i].site,...other},metrics,evaluation_rows:rows};
 });
}
const manifest=[
  {
    "site": "Intel Research Lab",
    "path": "DataSet/intel.json",
    "sha": "3017aff0d227860e611cff1370e3d43d3d2488be"
  },
  {
    "site": "MIT CSAIL",
    "path": "DataSet/csail.json",
    "sha": "70e4652a40b1f28e9f2f221b98655bdeafefc587"
  }
];
const metadata={
  "contribution": "C07",
  "date": "2026-12-10",
  "evidence_class": "recorded_lidar_sequential_novelty_prediction",
  "source": {
    "mirror": "YoloPopo/SLAM-Scan-Matching",
    "ref": "5a09426d33afbf64db3a18c85d98af24d18ae11c",
    "original_catalog": "https://www.ipb.uni-bonn.de/datasets/"
  },
  "parameters": {
    "grid_resolution_m": 0.25,
    "max_range_m": 8,
    "min_range_m": 0.05,
    "beams_per_scan": 60,
    "assumed_fov_deg": 180,
    "prefix_fraction": 0.5,
    "rolling_window_scans": 10
  },
  "limitations": [
    "Processed mirror poses may use future measurements; pose and scan geometry not independently verified. Not an online causal pose estimator.",
    "Score is unknown cell count, not Shannon entropy. No alternative view ground truth, NBV ranking validation, risk or returnability benefit, or physical actuation. Evaluation uses the actual upcoming recorded pose and only past map data for prediction.",
    "Site sequences are shared with earlier contributions. Prefix-calibrated and cross-site linear predictors were chosen exploratorily, not preregistered. Correlated sequential observations; no independent-sample confidence intervals.",
    "Raw data license not established; no source rows redistributed. Original C07 planner not executed; standalone CLI and CI pending."
  ],
  "physical_robot_trials": 0
};
const datasets=manifest.map(f=>{let b=fs.readFileSync(path.join(process.argv[2],path.basename(f.path)));if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,...extract(b.toString('utf8'))};});
fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,sites:evaluate(datasets)},null,2)+'\n');
