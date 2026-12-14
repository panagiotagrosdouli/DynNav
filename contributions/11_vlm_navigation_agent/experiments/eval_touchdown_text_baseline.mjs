import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function parse(raw){
 const rows=raw.trim().split(/\r?\n/).map(x=>JSON.parse(x));
 if(new Set(rows.map(r=>r.route_id)).size!==rows.length||rows.some(r=>!Number.isInteger(r.route_id)||typeof r.navigation_text!=="string"||typeof r.td_location_text!=="string"||!Array.isArray(r.route_panoids)||r.route_panoids.length<2))throw Error("unexpected route schema");
 return rows;
}
function evaluate(dev,test){
 const devIds=new Set(dev.map(r=>r.route_id));if(test.some(r=>devIds.has(r.route_id)))throw Error("route overlap");
 const knownPanos=new Set(dev.flatMap(r=>r.route_panoids)),knownTargets=new Set(dev.map(r=>r.main_pano));
 const tokens=s=>s.toLowerCase().match(/[a-z]+|\d+/g)||[];
 function features(s){const t=tokens(s);const set=["left","right","turn","forward","straight","intersection","street","block","stop","past","next","first","second","third","top","bottom","above","below","under","middle","center","near","far","behind","front","corner","between","door","window","tree"];return [t.length,...set.map(w=>t.filter(v=>v===w).length),t.filter(w=>/^\d+$/.test(w)).length]}
 function target(r){let p;try{p=JSON.parse(r.main_static_center)}catch{return null}return p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1?[p.x,p.y]:null}
 function fit(data,txt,y){
  const X=data.map(r=>features(txt(r))),Y=data.map(y),n=X.length,d=X[0].length,mean=Array.from({length:d},(_,j)=>X.reduce((s,x)=>s+x[j],0)/n),sd=mean.map((m,j)=>Math.max(1e-8,Math.sqrt(X.reduce((s,x)=>s+(x[j]-m)**2,0)/n))),p=Y[0].length,mu=Array.from({length:p},(_,j)=>Y.reduce((s,a)=>s+a[j],0)/n);
  const W=Array.from({length:p},()=>Array(d).fill(0));const Z=X.map(x=>x.map((v,j)=>(v-mean[j])/sd[j]));
  // Full-batch ridge regression, regularizer fixed before evaluation.
  for(let iter=0;iter<250;iter++){let g=W.map(w=>w.map(v=>.05*v));for(let i=0;i<n;i++)for(let k=0;k<p;k++){let e=Z[i].reduce((s,v,j)=>s+v*W[k][j],mu[k])-Y[i][k];for(let j=0;j<d;j++)g[k][j]+=e*Z[i][j]/n}for(let k=0;k<p;k++)for(let j=0;j<d;j++)W[k][j]-=.05*g[k][j]}
  return {mean,sd,mu,W,predict:s=>{let z=features(s).map((v,j)=>(v-mean[j])/sd[j]);return W.map((w,k)=>w.reduce((a,v,j)=>a+v*z[j],mu[k]))}};
 }
 const nav=fit(dev,r=>r.navigation_text,r=>[r.route_panoids.length-1]),devSDR=dev.filter(r=>target(r)),testSDR=test.filter(r=>target(r)),sdr=fit(devSDR,r=>r.td_location_text,target);
 const clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
 const navRows=test.map(r=>({route_id:r.route_id,actual_steps:r.route_panoids.length-1,mean_steps:nav.mu[0],text_steps:Math.max(0,nav.predict(r.navigation_text)[0]),no_dev_pano_overlap:r.route_panoids.every(p=>!knownPanos.has(p))}));
 const sdrRows=testSDR.map(r=>{let y=target(r),d=p=>Math.hypot(p[0]-y[0],p[1]-y[1]);return {route_id:r.route_id,mean_error:d(sdr.mu),center_error:d([.5,.5]),text_error:d(sdr.predict(r.td_location_text).map(v=>clamp(v,0,1))),new_target_pano:!knownTargets.has(r.main_pano)}});
 const metric=es=>({n:es.length,mae:es.length?es.reduce((s,e)=>s+Math.abs(e),0)/es.length:null,rmse:es.length?Math.sqrt(es.reduce((s,e)=>s+e*e,0)/es.length):null});
 const navMetric=rows=>Object.fromEntries(["mean_steps","text_steps"].map(k=>[k,metric(rows.map(r=>r[k]-r.actual_steps))]));
 const sdrMetric=rows=>Object.fromEntries(["mean_error","center_error","text_error"].map(k=>[k,{...metric(rows.map(r=>r[k])),fraction_within_0_1:rows.length?rows.filter(r=>r[k]<=.1).length/rows.length:null}]));
 const params=m=>({mean:m.mean,sd:m.sd,target_mean:m.mu,weights:m.W});
 return {dev_routes:dev.length,test_routes:test.length,dev_valid_target:devSDR.length,test_valid_target:testSDR.length,disjoint_route_ids:true,nav_no_dev_pano_overlap_count:navRows.filter(r=>r.no_dev_pano_overlap).length,sdr_new_target_pano_count:sdrRows.filter(r=>r.new_target_pano).length,navigation:{all:navMetric(navRows),disjoint_pano_subset:navMetric(navRows.filter(r=>r.no_dev_pano_overlap)),model:params(nav)},spatial_description:{all:sdrMetric(sdrRows),new_target_subset:sdrMetric(sdrRows.filter(r=>r.new_target_pano)),model:params(sdr)},navRows,sdrRows};
}
const metadata={
  "contribution": "C11",
  "date": "2026-12-10",
  "evidence_class": "authentic_human_instruction_and_image_target_annotations_text_only_diagnostic",
  "source": {
    "repository": "lil-lab/touchdown",
    "ref": "2ad8ef2664d1aa8ff1a8eebf88b9e88b2cb1d1c6",
    "paper": "https://arxiv.org/abs/1811.12354",
    "license": "CC BY 4.0 (author dataset README)",
    "manifest": [
      {
        "split": "dev",
        "path": "data/dev.json",
        "sha": "59de00b9852a71d5d9ce27b0062e0f9fa09f3041",
        "bytes": 4565483
      },
      {
        "split": "test",
        "path": "data/test.json",
        "sha": "a3262bd6731378b44d5c285591f73a83a7848e54",
        "bytes": 4649448
      }
    ]
  },
  "parameters": {
    "fit_split": "official dev",
    "evaluation_split": "official test",
    "ridge": 0.05,
    "iterations": 250,
    "lr": 0.05,
    "normalized_spatial_radius": 0.1
  },
  "limitations": [
    "Author corpus based on real street imagery; no panorama pixels downloaded or processed. Text-only ridge model predicts annotated route transition count and normalized target click, not a navigation trajectory or grounded target. No C11 VLM or goal validator execution.",
    "Official dev used for fitting instead of the original train split because train file exceeds available retrieval constraints; test labels publicly available, retrospective exploratory assessment. Route ID overlap rejected; scene/panorama overlap explicitly reported.",
    "Normalized Euclidean click distance is a descriptive proxy, not the official pixel-based SDR score. No physical robot, collision labels, calibration or safe metric goal verification. CLI and CI pending. No source text or imagery redistributed."
  ],
  "physical_robot_trials": 0
};
const data=metadata.source.manifest.map(f=>{let b=fs.readFileSync(path.join(process.argv[2],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return parse(b.toString('utf8'));});
fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,...evaluate(...data)},null,2)+'\n');
