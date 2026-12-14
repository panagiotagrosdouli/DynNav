// Real data chronological calibration: no synthetic observations.
import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function calibration(raw){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan");
 function map(rows){const m=new Map();for(const s of rows){const obs=new Map();let x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);for(let i=0;i<s.range.length;i+=2){const r=s.range[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}for(const [k,h] of obs){const z=m.get(k)||[0,0];z[h]++;m.set(k,z)}}return m}
 const cut1=Math.floor(scans.length/2),cut2=Math.floor(scans.length*3/4),prior=map(scans.slice(0,cut1)),cal=map(scans.slice(cut1,cut2)),test=map(scans.slice(cut2));
 const prob=z=>(z[1]+1)/(z[0]+z[1]+2),n=z=>z[0]+z[1];
 function pairs(later){const out=[];for(const [k,z] of later){const p=prior.get(k);if(!p||n(p)<3||n(z)<3)continue;const q=prob(z);if(q>.35&&q<.65)continue;out.push([prob(p),+(q>=.65)])}return out}
 const c=pairs(cal),t=pairs(test);
 const base={scan_counts:[cut1,cut2-cut1,scans.length-cut2],map_cells:[prior.size,cal.size,test.size],calibration_pairs:c.length,test_pairs:t.length};
 if(!c.length||!t.length)return {...base,status:"blocked_empty_split"};
 const prevalence=(c.reduce((s,r)=>s+r[1],0)+1)/(c.length+2),bins=Array.from({length:5},()=>[0,0]);
 const index=p=>Math.min(4,Math.floor(p*5));for(const [p,y] of c){const b=bins[index(p)];b[0]++;b[1]+=y}
 const fitted=bins.map(([n,k])=>(k+10*prevalence)/(n+10));
 function metrics(rows){const mean=f=>rows.reduce((s,r)=>s+f(r),0)/rows.length;return {n:rows.length,occupied:rows.reduce((s,r)=>s+r[1],0),raw_brier:mean(([p,y])=>(p-y)**2),constant_brier:mean(([,y])=>(prevalence-y)**2),calibrated_brier:mean(([p,y])=>(fitted[index(p)]-y)**2)}}
 return {...base,status:"evaluated",calibration_prevalence:prevalence,bins:bins.map(([n,occupied],i)=>({lower:i/5,upper:(i+1)/5,n,occupied,fitted:fitted[i]})),calibration:metrics(c),test:metrics(t)};
}
const manifest=JSON.parse(fs.readFileSync(process.argv[2]||'evidence/c03_two_site_lidar_risk_2026-12-10.json','utf8'));
const root=process.argv[3];
if(!root)throw Error('Provide directory with pinned mirror JSON files');
const sites=manifest.sites.map(s=>{
 const raw=fs.readFileSync(path.join(root,path.basename(s.path)));
 const sha=crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');
 if(sha!==s.sha||raw.length!==s.bytes)throw Error('source identity mismatch');
 return {site:s.site,path:s.path,sha:s.sha,bytes:s.bytes,...calibration(raw.toString('utf8'))};
});
console.log(JSON.stringify(sites,null,2));
