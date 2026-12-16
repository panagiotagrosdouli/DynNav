// C15 leaky polarity-trace prediction; independent chronological blocks.
import fs from 'node:fs';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
export function evaluate(raw){
 const require=(v,m)=>{if(!v)throw Error(m)};
 const lines=raw.trim().split(/\r?\n/);const rows=lines.map(l=>l.trim().split(/\s+/).map(Number));
 require(rows.length>100&&rows.every((r,i)=>r.length===4&&r.every(Number.isFinite)&&r[0]>=0&&Number.isInteger(r[1])&&r[1]>=0&&r[1]<240&&Number.isInteger(r[2])&&r[2]>=0&&r[2]<180&&[0,1].includes(r[3])&&(!i||r[0]>=rows[i-1][0])),"invalid event stream");
 const start=rows[0][0],duration=rows.at(-1)[0]-start,dt=.001,n=Math.floor(duration/dt),w=24,h=18,d=w*h;
 require(n>=100&&n<=1000,"unsupported excerpt duration");
 const bins=Array.from({length:n},()=>[new Uint32Array(d),new Uint32Array(d)]);
 let dropped=0;for(const [t,x,y,p] of rows){const k=Math.floor((t-start)/dt);if(k>=n){dropped++;continue;}bins[k][p][Math.floor(y/10)*w+Math.floor(x/10)]++;}
 const active=(i,j)=>+(bins[i][0][j]+bins[i][1][j]>0);
 const cuts=[0,Math.floor(n*.6),Math.floor(n*.8),n],history=6,prior=Array.from({length:d},(_,j)=>(1+Array.from({length:cuts[1]},(_,i)=>active(i,j)).reduce((s,v)=>s+v,0))/(cuts[1]+2));
 const sig=x=>1/(1+Math.exp(-Math.max(-40,Math.min(40,x))));
 const avg=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const features=(i,j)=>{
   const x=j%w,y=Math.floor(j/w),nb=[];if(x>0)nb.push(j-1);if(x<w-1)nb.push(j+1);if(y>0)nb.push(j-w);if(y<h-1)nb.push(j+w);
   let pos=0,neg=0,slow=0;for(let k=0;k<history;k++){const a=Math.exp(-k/2);pos+=a*bins[i-k][1][j];neg+=a*bins[i-k][0][j];slow+=Math.exp(-k/5)*active(i-k,j);}
   const p=prior[j],local=[active(i,j),Math.log1p(bins[i][0][j]),Math.log1p(bins[i][1][j]),Math.log(p/(1-p))];
   return {local,trace:[...local,Math.log1p(neg),Math.log1p(pos),slow,avg(nb.map(k=>active(i,k)))]};
 };
 function fit(rows,key){
   const f=rows[0][key].length,mu=Array.from({length:f},(_,j)=>avg(rows.map(r=>r[key][j]))),sd=mu.map((m,j)=>Math.max(1e-8,Math.sqrt(avg(rows.map(r=>(r[key][j]-m)**2)))));
   const x=rows.map(r=>[1,...r[key].map((v,j)=>(v-mu[j])/sd[j])]),weights=new Array(f+1).fill(0);
   const loss=()=>avg(x.map((a,i)=>{const z=a.reduce((s,v,j)=>s+v*weights[j],0);return Math.max(0,z)-rows[i].target*z+Math.log1p(Math.exp(-Math.abs(z)));}))+0.005*weights.slice(1).reduce((s,v)=>s+v*v,0);
   const initial=loss();
   for(let ep=0;ep<80;ep++){const g=new Array(weights.length).fill(0);for(let i=0;i<x.length;i++){const a=x[i],z=a.reduce((s,v,j)=>s+v*weights[j],0),err=sig(z)-rows[i].target;for(let j=0;j<a.length;j++)g[j]+=err*a[j];}for(let j=0;j<weights.length;j++)weights[j]-=.3*(g[j]/x.length+(j?.01*weights[j]:0));}
   const final=loss();require(Number.isFinite(final)&&final<initial,"training loss did not decrease");return {mu,sd,weights,initial_loss:initial,final_loss:final};
 }
 function predict(model,a){return sig(model.weights[0]+a.reduce((s,v,j)=>s+(v-model.mu[j])/model.sd[j]*model.weights[j+1],0));}
 function metrics(rows,fn){let sq=0,ll=0,tp=0,fp=0,tn=0,fnc=0;for(const r of rows){const p=fn(r),y=r.target;require(Number.isFinite(p)&&p>=0&&p<=1,"nonfinite probability");sq+=(p-y)**2;const q=Math.min(1-1e-6,Math.max(1e-6,p));ll-=y*Math.log(q)+(1-y)*Math.log1p(-q);if(p>=.5){if(y)tp++;else fp++;}else if(y)fnc++;else tn++;}
 return {n:rows.length,brier:sq/rows.length,nll:ll/rows.length,positive_fraction:(tp+fnc)/rows.length,precision:tp+fp?tp/(tp+fp):null,recall:tp+fnc?tp/(tp+fnc):null,tp,fp,tn,fn:fnc};}
 const reports=[];
 for(const H of [1,3,5]){
   const groups=[];const ranges=[];
   for(let b=0;b<3;b++){const group=[],first=cuts[b]+history-1,last=cuts[b+1]-H-1;require(last>=first,"empty split");for(let i=first;i<=last;i++)for(let j=0;j<d;j++)group.push({j,current:active(i,j),target:active(i+H,j),...features(i,j)});groups.push(group);ranges.push({first_history_bin:first-history+1,last_target_bin:last+H,origins:last-first+1,cell_examples:group.length});}
   const [tr,ca,te]=groups;
   const cnt=Array.from({length:d},()=>[[1,2],[1,2]]);
   for(const a of tr){cnt[a.j][a.current][0]+=a.target;cnt[a.j][a.current][1]++;}
   const local=fit(tr,"local"),trace=fit(tr,"trace");
   const methods={spatial_prior:a=>prior[a.j],persistence:a=>a.current,direct_markov:a=>cnt[a.j][a.current][0]/cnt[a.j][a.current][1],local_logistic:a=>predict(local,a.local),leaky_trace_logistic:a=>predict(trace,a.trace)};
   const scores=Object.fromEntries(Object.entries(methods).map(([k,f])=>[k,{calibration:metrics(ca,f),test:metrics(te,f)}]));
   reports.push({horizon_ms:H,splits:ranges,models:{local,trace},metrics:scores});
 }
 return {events:rows.length,duration_s:duration,complete_bins:n,discarded_events:dropped,cuts,history_bins:history,cell_size_pixels:10,reports,scope:"One real DAVIS excerpt; pooled logistic activity prediction from causal polarity traces, not a spiking neural network, motion forecast, obstacle classifier, independent sequence or hardware validation. No intervening observations at multi-step horizons. All train/calibration/test history and targets stay inside their blocks; correlated cells and origins are not independent replicates."};
}
export const source={
  "repository": "tub-rip/events_viz",
  "revision": "dfc6fd27688c70f11e98b349111e35a5aad9a718",
  "path": "slider_depth/events_chunk.txt",
  "git_blob": "432a6d7972f8f6372e9e2ace965173753d804fd5",
  "bytes": 1053808,
  "original": "https://rpg.ifi.uzh.ch/davis_data.html",
  "license_note": "Pinned public mirror of first 50000 slider_depth events; original archive identity and redistribution terms not independently established. Raw events not committed."
};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const bytes=fs.readFileSync(process.argv[2]);
 if(bytes.length!==source.bytes||crypto.createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex')!==source.git_blob)throw Error('Source identity mismatch');
 fs.writeFileSync(process.argv[3],JSON.stringify({source,...evaluate(bytes.toString('ascii'))},null,2)+'\n');
}
