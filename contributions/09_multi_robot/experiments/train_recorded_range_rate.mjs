// C09 chronological range forecast, no live control.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
export function evaluateRanges(inputs){
 const rows=s=>s.split(/\r?\n/).map(x=>x.trim()).filter(x=>x&&!x.startsWith("#")).map(x=>x.split(/\s+/).map(Number));
 if(inputs.length!==6)throw Error("six source files required");
 const ids=new Map();for(const [id,b] of rows(inputs[0])){if(!Number.isInteger(id)||!Number.isInteger(b)||ids.has(b))throw Error("invalid barcode");ids.set(b,id);}
 const pairs=new Map();let start=Infinity,end=-Infinity;
 for(let robot=1;robot<=5;robot++){let prev=-Infinity;for(const row of rows(inputs[robot])){if(row.length!==4||!row.every(Number.isFinite)||row[0]<prev||row[2]<0)throw Error("invalid range row");const [t,b,d]=row;prev=t;start=Math.min(start,t);end=Math.max(end,t);const j=ids.get(b);if(j>=1&&j<=5&&j!==robot){const key=`${robot}->${j}`;if(!pairs.has(key))pairs.set(key,[]);pairs.get(key).push([t,d]);}}}
 const cut=[start,start+.6*(end-start),start+.8*(end-start),end+1e-6],groups=[[],[],[]],excluded={duplicate_or_zero_dt:0,overlong_gap:0};
 for(const [pair,rs] of pairs){for(let i=2;i<rs.length;i++){const [a,b,c]=rs.slice(i-2,i+1),dt=b[0]-a[0],h=c[0]-b[0];if(dt<=0||h<=0){excluded.duplicate_or_zero_dt++;continue;}if(dt>5||h>5){excluded.overlong_gap++;continue;}const k=cut.findIndex((v,j)=>j<3&&a[0]>=v&&c[0]<cut[j+1]);if(k<0)continue;const cv=(b[1]-a[1])/dt*h;groups[k].push({pair,last:b[1],y:c[1],delta:c[1]-b[1],cv,h});}}
 const [tr,cal,te]=groups;if(groups.some(g=>g.length<30))throw Error("insufficient data");
 const sums=tr.reduce((s,x)=>[s[0]+x.cv*x.delta,s[1]+x.cv*x.cv],[0,0]);const gain=sums[0]/(sums[1]+.01*tr.length);
 const median=a=>{const b=[...a].sort((a,b)=>a-b);return (b[Math.floor((b.length-1)/2)]+b[Math.ceil((b.length-1)/2)])/2;};
 const medians=Object.fromEntries([...pairs.keys()].flatMap(k=>{const values=tr.filter(x=>x.pair===k).map(x=>x.y);return values.length?[[k,median(values)]]:[];}));
 const fallback=median(tr.map(x=>x.y));const methods={persistence:x=>x.last,training_median:x=>medians[x.pair]??fallback,constant_range_rate:x=>Math.max(0,x.last+x.cv),trained_shrunk_rate:x=>Math.max(0,x.last+gain*x.cv)};
 const avg=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const metrics={};
 for(const [name,fn] of Object.entries(methods)){const calErrors=cal.map(x=>Math.abs(fn(x)-x.y)).sort((a,b)=>a-b),radius=calErrors[Math.ceil((calErrors.length+1)*.9)-1],errs=te.map(x=>Math.abs(fn(x)-x.y)),per_pair={};for(const k of [...pairs.keys()].sort()){const ix=te.map((x,i)=>x.pair===k?i:-1).filter(i=>i>=0);if(ix.length)per_pair[k]={n:ix.length,mae_m:avg(ix.map(i=>errs[i]))};}let tp=0,fp=0,fnc=0,tn=0;for(const x of te){const p=fn(x)<.5,y=x.y<.5;if(p&&y)tp++;else if(p)fp++;else if(y)fnc++;else tn++;}
 metrics[name]={mae_m:avg(errs),rmse_m:Math.sqrt(avg(errs.map(x=>x*x))),macro_pair_mae_m:avg(Object.values(per_pair).map(x=>x.mae_m)),radius90_m:radius,heldout_coverage:avg(errs.map(x=>+(x<=radius))),range_below_half_m:{tp,fp,fn:fnc,tn,precision:tp+fp?tp/(tp+fp):null,recall:tp+fnc?tp/(tp+fnc):null},per_pair};}
 return {source_rows:inputs.slice(1).reduce((s,x)=>s+rows(x).length,0),directed_pairs:pairs.size,cut_s:cut,split_counts:groups.map(g=>g.length),excluded,training_rate_gain:gain,metrics,scope:"One MR.CLAM session; predicts the next recorded range conditional on the specified inter-observation horizon. Future horizon supplied equally to all rate baselines. No collision truth, communications, control or task allocation. Overlapping windows and pairs are correlated."};
}
export const source={
  "official": "https://asrl.utias.utoronto.ca/datasets/mrclam/",
  "paper": "https://doi.org/10.1177/0278364911398404",
  "mirror": "1988kramer/UTIAS-practice",
  "commit": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
  "files": [
    {
      "path": "Barcodes.dat",
      "git_blob": "3b4c2f710b2d7894db83dd95fef2abf9e2440632",
      "ascii_length": 404,
      "sha256": "11049b54d75d8142297fe6473686dc406e0d74312b1dc679c6f3c3d826328a0b"
    },
    {
      "path": "Robot1_Measurement.dat",
      "git_blob": "8d26fbe13e8b17c22a13b95f4e6638a8e4505b95",
      "ascii_length": 229138,
      "sha256": "3257dd730fe65773e0a093c2aa45da998ab8c790f666d0477f6976d03aef1abf"
    },
    {
      "path": "Robot2_Measurement.dat",
      "git_blob": "1fb2b8f2ab405a52c40c632ec2d650b71eda7a09",
      "ascii_length": 268178,
      "sha256": "af9746edb6d6023aebb4a09105988db9b530391de2de4f9041ecea30977472e6"
    },
    {
      "path": "Robot3_Measurement.dat",
      "git_blob": "43a62f12ec2b11cf5711c5e97678bb280c91321d",
      "ascii_length": 349898,
      "sha256": "2ad96e0d6a4fab5ee165ddb946c554ee0d80aeaf4def12621139b48410fb4a84"
    },
    {
      "path": "Robot4_Measurement.dat",
      "git_blob": "3856cc75b1dbb4c73554d695793b35efc84f1581",
      "ascii_length": 159858,
      "sha256": "4a8cb16e910b963e3614b12e08ad87a392078df61b5e81dc22074658f5e59568"
    },
    {
      "path": "Robot5_Measurement.dat",
      "git_blob": "f92591298b1ebe0f4d7677115ed09a312cdb0225",
      "ascii_length": 351898,
      "sha256": "31813e405d86e6a0de5243bea2ce39035f6daef0a54e0fd8949d14333f8a6593"
    }
  ],
  "license_note": "Official MR.CLAM website invites research use with attribution; redistribution license not established. Pinned mirror identity verified by GitHub blob identifiers and byte lengths; raw files not retained."
};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const inputs=source.files.map(f=>{const b=fs.readFileSync(path.join(process.argv[2],f.path));if(b.length!==f.ascii_length||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.git_blob||crypto.createHash('sha256').update(b).digest('hex')!==f.sha256)throw Error('Source blob/SHA-256 mismatch');return b.toString('ascii');});
 const sha256=source.files.map((f,i)=>({path:f.path,sha256:crypto.createHash('sha256').update(inputs[i],'ascii').digest('hex')}));
 fs.writeFileSync(process.argv[3],JSON.stringify({source,sha256,...evaluateRanges(inputs)},null,2)+'\n');
}
