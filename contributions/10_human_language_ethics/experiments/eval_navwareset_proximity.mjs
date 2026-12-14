import fs from 'node:fs';
import crypto from 'node:crypto';
function evaluate(raw){
 const lines=raw.trim().split(/\r?\n/);const head=lines.shift();if(head!=="timestamp,robot_x,robot_y,robot_yaw_rad,x1,y1,x2,y2,x3,y3,x4,y4,x5,y5")throw Error("unexpected schema");
 const rows=lines.map((l,i)=>{const a=l.split(",");if(a.length!==14||!/^\d+$/.test(a[0]))throw Error("bad row "+i);const n=a.slice(1).map(v=>v.trim()===""?NaN:Number(v));return {ns:BigInt(a[0]),robot:n.slice(0,2),yaw:n[2],people:Array.from({length:5},(_,i)=>n.slice(3+2*i,5+2*i)),valid:n.every(Number.isFinite)}});
 if(rows.some((r,i)=>i&&r.ns<=rows[i-1].ns))throw Error("nonmonotone timestamp");
 const dt=(a,b)=>Number(a.ns-b.ns)/1e9,dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]),rel=(r,j)=>r.people[j].map((x,k)=>x-r.robot[k]),thresholds=[.5,.75,1],horizons=[1,2],methods=["current_distance","linear_relative_motion"];
 const blank=()=>({n:0,abs:0,sq:0,thresholds:Object.fromEntries(thresholds.map(q=>[q,{tp:0,fp:0,tn:0,fn:0}]))});
 const agg=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(methods.map(m=>[m,blank()]))]));
 let min=Infinity,valid=0,frameCounts=Object.fromEntries(thresholds.map(q=>[q,0])),allDistances=[],accepted=0,skipped=0,records=[];
 for(const r of rows){if(!r.valid)continue;valid++;let d=Math.min(...r.people.map(p=>dist(p,r.robot)));min=Math.min(min,d);allDistances.push(d);for(let q of thresholds)frameCounts[q]+=Number(d<q)}
 // 0.5 s backward velocity estimate; 1-second-spaced prediction origins.
 for(let i=5;i<rows.length;i+=10){
  const cur=rows[i],prev=rows[i-5];let k=i;while(k+1<rows.length&&dt(rows[k],cur)<2)k++;
  if(dt(rows[k],cur)<2)break;
  const window=rows.slice(i,k+1);
  if(!cur.valid||!prev.valid||dt(cur,prev)<.4||dt(cur,prev)>.6||window.some((r,j)=>!r.valid||(j&&dt(r,window[j-1])>.2))){skipped++;continue}
  accepted++;
  for(const h of horizons){
   const future=window.filter(r=>dt(r,cur)<=h);if(dt(future.at(-1),cur)<h-.2)throw Error("target window incomplete");
   // Predict the minimum distance to any of five people over the sampled target window.
   let observed=Infinity,current=Infinity,linear=Infinity;
   for(let j=0;j<5;j++){
    const a=rel(cur,j),b=rel(prev,j),v=a.map((x,k)=>(x-b[k])/dt(cur,prev)),vv=v[0]**2+v[1]**2;
    const tc=vv?Math.max(0,Math.min(h,-(a[0]*v[0]+a[1]*v[1])/vv)):0;
    current=Math.min(current,Math.hypot(...a));linear=Math.min(linear,Math.hypot(a[0]+tc*v[0],a[1]+tc*v[1]));
    for(const f of future)observed=Math.min(observed,dist(f.people[j],f.robot));
   }
   for(const [m,p] of [["current_distance",current],["linear_relative_motion",linear]]){let z=agg[h][m],e=p-observed;z.n++;z.abs+=Math.abs(e);z.sq+=e*e;for(const q of thresholds){let y=observed<q,pred=p<q;z.thresholds[q][y?(pred?"tp":"fn"):(pred?"fp":"tn")]++}}
   records.push({origin_index:i,time_s:dt(cur,rows[0]),horizon_s:h,observed_min_m:observed,current_distance_m:current,linear_relative_motion_m:linear});
  }
 }
 const summary=z=>({n:z.n,mae_m:z.abs/z.n,rmse_m:Math.sqrt(z.sq/z.n),thresholds:Object.fromEntries(Object.entries(z.thresholds).map(([k,a])=>{if(a.tp+a.fp+a.tn+a.fn!==z.n)throw Error("accounting");return [k,{...a,recall:a.tp+a.fn?a.tp/(a.tp+a.fn):null,precision:a.tp+a.fp?a.tp/(a.tp+a.fp):null}]}))});
 const sorted=allDistances.sort((a,b)=>a-b);return {total_frames:rows.length,valid_frames:valid,duration_s:dt(rows.at(-1),rows[0]),people_tracks:5,minimum_observed_center_distance_m:min,median_nearest_person_distance_m:sorted[Math.floor(sorted.length/2)],frames_below_threshold:frameCounts,accepted_origins:accepted,skipped_origins:skipped,aggregate:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(methods.map(m=>[m,summary(agg[h][m])]))])),records};
}
const metadata={
  "contribution": "C10",
  "date": "2026-12-10",
  "evidence_class": "authentic_recorded_human_robot_proximity_diagnostic",
  "source": {
    "repository": "anr-navware/NavWareSet-Tutorials",
    "ref": "9d00becfdd5cdc3c7eb2ad0f2ddf94d102b33ea6",
    "path": "13_poses/13_robot_and_participants.csv",
    "sha": "e8d926084402a79d64569c998d4cc579c5706e4c",
    "bytes": 325721,
    "doi": "10.1177/02783649261447305",
    "scene": 13,
    "platform": "Toyota HSR",
    "scenario": "Circular Crossing",
    "robot_behavior": "Non-social (author experiment condition)"
  },
  "parameters": {
    "velocity_lookback_frames": 5,
    "origin_stride_frames": 10,
    "horizons_s": [
      1,
      2
    ],
    "thresholds_m": [
      0.5,
      0.75,
      1
    ]
  },
  "limitations": [
    "Only author tutorial scene 13, non-social circular crossing, no matched social comparison or separate site. Human labels manually annotated and robot poses SLAM-derived per source; calibration and license not independently verified.",
    "Prediction uses observed human and robot positions, not an actual perception pipeline. Current-distance baseline and constant relative velocity forecast predict minimum center separation, not footprint clearance; future truth sampled, not continuous.",
    "Thresholds are exploratory geometric proxies, not ethical judgments, consent, comfort, collision labels, or social acceptability. No language interpretation or original C10 planner execution. Observations correlated; no independent-sample confidence intervals. No source raw data redistributed; report contains only relative distance metrics and time offsets. CLI and CI pending."
  ],
  "physical_robot_trials": 0
};
const b=fs.readFileSync(process.argv[2]);if(b.length!==metadata.source.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==metadata.source.sha)throw Error('source identity mismatch');
fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,...evaluate(b.toString('utf8'))},null,2)+'\n');
