import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {parse,extract,quantile,sha1ascii} from './c02_full_delayed_replay.mjs';
const [root,sessionArg,output]=process.argv.slice(2),session=Number(sessionArg);
const R=new URL('../results/',import.meta.url);
const protocol=JSON.parse(readFileSync(new URL('c02_external_session_protocol_2026-12-13.json',R)));
const reference=JSON.parse(readFileSync(new URL('c02_full_delayed_replay_2026-12-13.json',R)));
function evaluate(rows,frozen,delay,method){
  let history=[],recentMisses=[],next=0,alpha=.05,decisions=[];
  for(let i=0;i<rows.length;i++){
    const row=rows[i];
    while(next<i&&rows[next].end+delay<=row.start){
      const e=rows[next].error;
      recentMisses.push(Number(e>decisions[next]));if(recentMisses.length>40)recentMisses.shift();
      if(method.startsWith('adaptive'))alpha=Math.max(.005,Math.min(.2,alpha+(method==='adaptive:delay_scaled'?.005/(1+delay/5):((method.startsWith('adaptive:guard')||method.startsWith('adaptive:floor'))?.005:Number(method.split(':')[1])))*(.05-Number(e>decisions[next]))));
      history.push(e);if(history.length>128)history.shift();next++;
    }
    let r=frozen;
    if(history.length>=32&&method!=='fixed'){
      if(method==='weighted'){
        const a=history.map((e,j)=>({e,w:Math.pow(.98,history.length-1-j)})).sort((a,b)=>a.e-b.e);
        const target=.95*a.reduce((s,x)=>s+x.w,0);let sum=0;
        for(const x of a){sum+=x.w;if(sum>=target){r=x.e;break;}}
      }else{
        const q=quantile(history,method.startsWith('adaptive')?1-alpha:.95);
        if(Number.isFinite(q))r=q;else r=Math.max(frozen,...history);
      }
    }
    if(method.startsWith('adaptive:guard')&&recentMisses.length>=Number(method.split(':')[2])&&recentMisses.slice(-Number(method.split(':')[2])).reduce((s,x)=>s+x,0)>=Number(method.split(':')[3]))r=Math.max(r,frozen,quantile(history,.95)===Infinity?frozen:quantile(history,.95));
    if(method.startsWith('adaptive:floor'))r=Math.max(r,frozen*Number(method.split(':')[2]));
    if(!Number.isFinite(r)||r<0)throw Error('invalid radius');
    decisions.push(r);
  }
  return {decisions,coverage:rows.filter((x,i)=>x.error<=decisions[i]).length/rows.length,mean_radius_m:decisions.reduce((a,b)=>a+b,0)/rows.length};
}
const results=[];
let seed=20261224;function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
function paired(rows,a,b,L){const n=rows.length,dc=rows.map((x,i)=>Number(x.error<=a[i])-Number(x.error<=b[i])),dr=a.map((x,i)=>x-b[i]);const samples=[];for(let k=0;k<2000;k++){let c=0,r=0;for(let i=0;i<n;){const start=Math.floor(rng()*n);for(let j=0;j<L&&i<n;j++,i++){c+=dc[(start+j)%n];r+=dr[(start+j)%n];}}samples.push([c/n,r/n]);}const ci=j=>{const x=samples.map(v=>v[j]).sort((a,b)=>a-b);return [x[50],x[1949]];};return {coverage_delta:dc.reduce((s,x)=>s+x,0)/n,radius_delta:dr.reduce((s,x)=>s+x,0)/n,coverage_ci:ci(0),radius_ci:ci(1)};}
for(let robot=1;robot<=5;robot++){
  const parsed=[];
  for(const src of protocol.sources.filter(x=>x.session===session&&x.robot===robot)){
    const b=readFileSync(resolve(root,src.paths[0])),s=b.toString('latin1');
    if(b.length!==src.ascii_bytes||sha1ascii('blob '+s.length+'\0'+s)!==src.git_blob)throw Error('identity');
    parsed.push(parse(s,src.type==='Groundtruth'?4:3).rows);
  }
  for(const h of [1,3]){
    const rows=extract(...parsed,h);
    if(!rows.length)throw Error('empty');
    for(const delay of [0,5,30])for(const method of ['fixed','rolling','adaptive:0.005','adaptive:floor:0.6','adaptive:floor:0.8']){
      const frozen=reference.results.find(x=>x.horizon_s===h&&x.robot===robot&&x.level===.95&&x.delay_s===delay).frozen_radius_m;
      const a=evaluate(rows,frozen,delay,method),mid=Math.floor(rows.length/2);
      const b=evaluate(rows.map((x,i)=>i>=mid?{...x,error:x.error+100}:x),frozen,delay,method);
      if(JSON.stringify(a.decisions.slice(0,mid))!==JSON.stringify(b.decisions.slice(0,mid)))throw Error('leakage');
      if(method.startsWith('adaptive:floor')){const base=evaluate(rows,frozen,delay,'adaptive:0.005');for(const seconds of [60,120])console.log(JSON.stringify({kind:'paired_bootstrap',session,robot,h,delay,method,block_seconds:seconds,...paired(rows,a.decisions,base.decisions,Math.ceil(seconds/h))}));}
      const misses=rows.map((x,i)=>Number(x.error>a.decisions[i]));
      let streak=0,max_streak=0,local=[];
      for(let i=0;i<misses.length;i++){
        streak=misses[i]?streak+1:0;max_streak=Math.max(max_streak,streak);
        if(i>=59)local.push(1-misses.slice(i-59,i+1).reduce((s,x)=>s+x,0)/60);
      }
      const sorted=[...local].sort((a,b)=>a-b);
      results.push({session,robot,h,delay,method,n:rows.length,coverage:a.coverage,mean_radius_m:a.mean_radius_m,max_miss_streak:max_streak,min_local_coverage:sorted[0]??null,p05_local_coverage:sorted[Math.floor(.05*sorted.length)]??null,local_below_90:local.length?local.filter(x=>x<.9).length/local.length:null});
    }
  }
}
writeFileSync(output,JSON.stringify(results,null,2));
for(const delay of [0,5,30])for(const h of [1,3])for(const method of ['fixed','rolling','adaptive:0.005','adaptive:floor:0.6','adaptive:floor:0.8']){
 const a=results.filter(x=>x.h===h&&x.method===method&&x.delay===delay),n=a.reduce((s,x)=>s+x.n,0);
 console.log(JSON.stringify({session,h,delay,method,n,coverage:a.reduce((s,x)=>s+x.n*x.coverage,0)/n,radius:a.reduce((s,x)=>s+x.n*x.mean_radius_m,0)/n,worst_robot:Math.min(...a.map(x=>x.coverage)),max_miss_streak:Math.max(...a.map(x=>x.max_miss_streak)),worst_local:Math.min(...a.map(x=>x.min_local_coverage)),worst_p05:Math.min(...a.map(x=>x.p05_local_coverage)),local_below_90_mean:a.reduce((s,x)=>s+x.local_below_90,0)/a.length}));
}
