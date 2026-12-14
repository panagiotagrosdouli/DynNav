// node eval_chronological_rssi.mjs <input-dir> <prior-archive.json> <out.json>
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function parse(raw,f){
 const lines=raw.replace(/^\uFEFF/,"").split(/\r?\n/).filter(s=>s.trim());const header=lines.shift().split(";");const idx=Object.fromEntries(header.map((h,i)=>[h,i]));const keys=["TIMESTAMP","MAC_ADDRESS","RSSI","POSITION_X","POSITION_Y","TRAJ"];if(keys.some(k=>idx[k]===undefined))throw Error("unexpected header: "+f.path);
 const rows=[], rejected={malformed:0,rssi:0,position:0};for(const l of lines){const a=l.split(";");if(a.length!==header.length||!a[idx.MAC_ADDRESS]||!a[idx.TIMESTAMP]?.startsWith(f.day)){rejected.malformed++;continue;}const val=k=>a[idx[k]].trim()===""?NaN:Number(a[idx[k]]);let y=val("RSSI"),x=val("POSITION_X"),z=val("POSITION_Y");if(!Number.isFinite(y)||y>0||y< -150){rejected.rssi++;continue;}if(!Number.isFinite(x)||!Number.isFinite(z)){rejected.position++;continue;}rows.push({anchor:a[idx.MAC_ADDRESS].trim().toLowerCase(),rssi:y,x,z,trajectory:a[idx.TRAJ]});}
 if(rows.length+Object.values(rejected).reduce((a,b)=>a+b,0)!==lines.length)throw Error("row accounting");
 return {rows,accounting:{...f,raw_rows:lines.length,valid_rows:rows.length,rejected}};
}
function run(files){
 const groups=new Map();for(const f of files){const k=f.accounting.day+"|"+f.accounting.radio;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(...f.rows);}
 const days=[...new Set(files.map(f=>f.accounting.day))].sort(),radios=["BLE","WiFi"],folds=[];
 const median=a=>{a.sort((x,y)=>x-y);let n=a.length;return (a[(n-1)>>1]+a[n>>1])/2};
 const cell=r=>`${r.anchor}|${Math.floor(r.x)}|${Math.floor(r.z)}`;
 const append=(m,k,v)=>{if(!m.has(k))m.set(k,[]);m.get(k).push(v)};
 for(const radio of radios)for(const testDay of days){
  const fit=days.filter(d=>d!==testDay).flatMap(d=>groups.get(d+"|"+radio)),test=groups.get(testDay+"|"+radio);if(!fit.length||!test.length)throw Error("empty fold");
  const aa=new Map(),cc=new Map();for(const r of fit){append(aa,r.anchor,r.rssi);append(cc,cell(r),r.rssi)}
  const global=median(fit.map(r=>r.rssi)),anchors=new Map([...aa].map(([k,a])=>[k,median(a)])),cells=new Map([...cc].filter(([k,a])=>a.length>=5).map(([k,a])=>[k,median(a)]));
  const models=["anchor","spatial"],blank=()=>({abs:0,sq:0,tp:0,tn:0,fp:0,fn:0}),stats=Object.fromEntries(models.map(m=>[m,blank()]));let supported=0,newAnchor=0;const byTraj=new Map();
  for(const r of test){const base=anchors.get(r.anchor)??global,k=cell(r),spatial=cells.get(k)??base; supported+=Number(cells.has(k));newAnchor+=Number(!anchors.has(r.anchor)); if(!byTraj.has(r.trajectory))byTraj.set(r.trajectory,{n:0,anchor:blank(),spatial:blank()});let t=byTraj.get(r.trajectory);t.n++;for(const [m,p] of [["anchor",base],["spatial",spatial]])for(const a of [stats[m],t[m]]){let e=p-r.rssi;a.abs+=Math.abs(e);a.sq+=e*e;let label=r.rssi< -75, pred=p< -75;a[label?(pred?"tp":"fn"):(pred?"fp":"tn")]++}}
  const summarize=(a,n)=>({mae_db:a.abs/n,rmse_db:Math.sqrt(a.sq/n),weak_signal_confusion:{tp:a.tp,tn:a.tn,fp:a.fp,fn:a.fn},weak_signal_recall:a.tp+a.fn?a.tp/(a.tp+a.fn):null});
  folds.push({radio,test_day:testDay,train_days:days.filter(d=>d!==testDay),fit_packets:fit.length,test_packets:test.length,cell_supported_packets:supported,unseen_anchor_packets:newAnchor,models:Object.fromEntries(models.map(m=>[m,summarize(stats[m],test.length)])),trajectories:[...byTraj].map(([name,t])=>({name,n:t.n,models:Object.fromEntries(models.map(m=>[m,summarize(t[m],t.n)]))}))});
 }
 return folds;
}
function chronological(files){
const trainDay="2024-06-26",calDay="2024-06-28",testDays=["2024-07-03","2024-07-05"],out=[];
const rows=(radio,day)=>files.filter(f=>f.accounting.day===day&&f.accounting.radio===radio).flatMap(f=>f.rows);
const median=a=>{a.sort((x,y)=>x-y);return (a[(a.length-1)>>1]+a[a.length>>1])/2},cell=r=>r.anchor+"|"+Math.floor(r.x)+"|"+Math.floor(r.z);
for(const radio of ["BLE","WiFi"]){
 const train=rows(radio,trainDay),cal=rows(radio,calDay),am=new Map(),cm=new Map();const append=(m,k,v)=>{if(!m.has(k))m.set(k,[]);m.get(k).push(v)};for(const x of train){append(am,x.anchor,x.rssi);append(cm,cell(x),x.rssi)}
 const g=median(train.map(r=>r.rssi)),anchors=new Map([...am].map(([k,a])=>[k,median(a)])),cells=new Map([...cm].filter(([k,a])=>a.length>=5).map(([k,a])=>[k,median(a)]));
 const predict=(m,r)=>m==="spatial"?(cells.get(cell(r))??anchors.get(r.anchor)??g):(anchors.get(r.anchor)??g);
 const methods=["anchor","spatial"],levels=[.90,.95],correction={};for(const m of methods){const res=cal.map(r=>predict(m,r)-r.rssi).sort((a,b)=>a-b);correction[m]=Object.fromEntries(levels.map(l=>{let k=Math.ceil((res.length+1)*l);if(k>res.length)throw Error("insufficient calibration");return [l,Math.max(0,res[k-1])]}))}
 function evaluate(test,m,level){const c=level===null?0:correction[m][level];let tp=0,tn=0,fp=0,fn=0,covered=0,ae=0,unknown=0,supported=0;
 for(const r of test){const p=predict(m,r),b=p-c,y=r.rssi< -75,alert=b< -75;ae+=Math.abs(p-r.rssi);covered+=+(r.rssi>=b);unknown+=+!anchors.has(r.anchor);supported+=+cells.has(cell(r));if(y){if(alert)tp++;else fn++}else{if(alert)fp++;else tn++}}
 const n=test.length;return {n,correction_db:c,mae_db:ae/n,lower_bound_coverage:covered/n,weak_count:tp+fn,alert_count:tp+fp,recall:tp+fn?tp/(tp+fn):null,precision:tp+fp?tp/(tp+fp):null,false_alert_fraction_nonweak:fp+tn?fp/(fp+tn):null,confusion:{tp,tn,fp,fn},unknown_anchor:unknown,cell_supported:supported};}
 for(const testDay of testDays){const test=rows(radio,testDay);const groups=[...new Set(test.map(r=>r.trajectory))];let variants={};for(const m of methods)for(const level of [null,...levels]){let key=m+"_"+(level===null?"point":level);variants[key]={overall:evaluate(test,m,level),trajectories:groups.map(t=>({name:t,...evaluate(test.filter(r=>r.trajectory===t),m,level)}))}}
 out.push({radio,train_day:trainDay,calibration_day:calDay,test_day:testDay,train_packets:train.length,calibration_packets:cal.length,test_packets:test.length,correction,variants});}
}
return out;
}
const manifest=[{"day":"2024-06-26","radio":"BLE","path":"RSSI Dataset/June 26, 2024/26_06_BLE.csv","sha":"90b775200f2bcb1e2aaabd6f1d7431d023ed093b"},{"day":"2024-06-26","radio":"WiFi","path":"RSSI Dataset/June 26, 2024/26_06_WiFi.csv","sha":"dfc793faf37a23dc3a3024e4c8b36dedd1363af7"},{"day":"2024-06-28","radio":"BLE","path":"RSSI Dataset/June 28, 2024/28_06_BLE_1.csv","sha":"5968dc182dbb9b41dde38821027d33ad1b546af5"},{"day":"2024-06-28","radio":"BLE","path":"RSSI Dataset/June 28, 2024/28_06_BLE_2.csv","sha":"b7c3310a394b0630b622e40533404496b9dd3438"},{"day":"2024-06-28","radio":"WiFi","path":"RSSI Dataset/June 28, 2024/28_06_WiFi_1.csv","sha":"35f86d5a86672d0eb653307a17d878a173efc464"},{"day":"2024-06-28","radio":"WiFi","path":"RSSI Dataset/June 28, 2024/28_06_WiFi_2.csv","sha":"f429ebfa38ec2caad72147f18ddca3cee40175ae"},{"day":"2024-07-03","radio":"BLE","path":"RSSI Dataset/July 03, 2024/03_07_BLE.csv","sha":"dafe5800f94834423eb7d3775c0d4243c00912f7"},{"day":"2024-07-03","radio":"WiFi","path":"RSSI Dataset/July 03, 2024/03_07_WiFi.csv","sha":"5b0b42f7ff3d29eb3c25349414a6498923596521"},{"day":"2024-07-05","radio":"BLE","path":"RSSI Dataset/July 05, 2024/05_07_BLE.csv","sha":"02b463a14e2f003829365a3d14abd536be18de91"},{"day":"2024-07-05","radio":"WiFi","path":"RSSI Dataset/July 05, 2024/05_07_WiFi.csv","sha":"9a9c60dfb52bbedf897ec2e9e878a9c51d211174"}];
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const files=manifest.map(f=>{let b=fs.readFileSync(path.join(process.argv[2],f.path));if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return parse(b.toString('utf8'),f);});if(JSON.stringify(files.map(f=>f.accounting))!==JSON.stringify(prior.files)||JSON.stringify(run(files))!==JSON.stringify(prior.folds))throw Error('archive mismatch');fs.writeFileSync(process.argv[4],JSON.stringify(chronological(files),null,2)+'\n');
