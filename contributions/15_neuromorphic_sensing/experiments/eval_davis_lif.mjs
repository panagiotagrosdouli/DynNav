// node eval_davis_lif.mjs <events_chunk.txt> <prior.json> <output.json>
import fs from 'node:fs';import crypto from 'node:crypto';
function evaluate(raw){
 const rows=raw.trim().split(/\r?\n/).map(s=>s.trim().split(/\s+/).map(Number));
 if(rows.length!==50000||rows.some((r,i)=>r.length!==4||r.some(x=>!Number.isFinite(x))||r[1]<0||r[1]>=240||r[2]<0||r[2]>=180||!Number.isInteger(r[1])||!Number.isInteger(r[2])||![0,1].includes(r[3])||(i&&r[0]<rows[i-1][0])))throw Error("unexpected event stream");
 const start=rows[0][0],duration=rows.at(-1)[0]-start,pol=rows.filter(r=>r[3]===1).length;
 const out=[];
 for(const ms of [1,2,5,10]){
 const dt=ms/1000,n=Math.floor(duration/dt),w=24,h=18,d=w*h,bins=Array.from({length:n},()=>new Uint32Array(d));
 let discarded=0;
 for(const [t,x,y] of rows){let k=Math.floor((t-start)/dt);if(k>=n){discarded++;continue}bins[k][Math.floor(y/10)*w+Math.floor(x/10)]++}
 const split=Math.floor(n/2),base=new Float64Array(d),p01=new Float64Array(d),p11=new Float64Array(d),n0=new Float64Array(d),n1=new Float64Array(d);
 for(let i=0;i<split;i++)for(let j=0;j<d;j++){base[j]+=+(bins[i][j]>0);if(i){let prev=bins[i-1][j]>0;if(prev){n1[j]++;p11[j]+=+(bins[i][j]>0)}else{n0[j]++;p01[j]+=+(bins[i][j]>0)}}}
 for(let j=0;j<d;j++){base[j]=(base[j]+1)/(split+2);p01[j]=(p01[j]+1)/(n0[j]+2);p11[j]=(p11[j]+1)/(n1[j]+2)}
 const counts={spatial_prior:{sq:0,tp:0,fp:0,fn:0},persistence:{sq:0,tp:0,fp:0,fn:0},markov:{sq:0,tp:0,fp:0,fn:0}};let total=0,positive=0;
 for(let i=split;i<n;i++)for(let j=0;j<d;j++){let y=+(bins[i][j]>0),prev=+(bins[i-1][j]>0);total++;positive+=y;let pred={spatial_prior:base[j],persistence:prev,markov:prev?p11[j]:p01[j]};for(const [m,p] of Object.entries(pred)){let z=counts[m],q=p>=.5;z.sq+=(p-y)**2;z.tp+=+(q&&y);z.fp+=+(q&&!y);z.fn+=+(!q&&y)}}
 const metrics=Object.fromEntries(Object.entries(counts).map(([m,z])=>[m,{brier:z.sq/total,precision:z.tp+z.fp?z.tp/(z.tp+z.fp):null,recall:z.tp+z.fn?z.tp/(z.tp+z.fn):null,tp:z.tp,fp:z.fp,fn:z.fn}]));
 out.push({window_ms:ms,complete_windows:n,train_windows:split,test_windows:n-split,discarded_events:discarded,test_cell_windows:total,positive_fraction:positive/total,metrics})
 }
 return {events:rows.length,start_seconds:start,end_seconds:rows.at(-1)[0],duration_seconds:duration,positive_events:pol,negative_events:rows.length-pol,active_pixels:new Set(rows.map(r=>r[1]+240*r[2])).size,results:out};
}
function spiking(raw){
const rows=raw.trim().split(/\r?\n/).map(s=>s.trim().split(/\s+/).map(Number)),start=rows[0][0],duration=rows.at(-1)[0]-start,d=432;
const result=[];for(const ms of [1,2,5,10]){let dt=ms/1000,n=Math.floor(duration/dt),split=Math.floor(n/2),bins=Array.from({length:n},()=>new Uint32Array(d)),spikes=Array.from({length:n},()=>new Uint32Array(d)),mem=new Float64Array(2*d),last=new Float64Array(2*d).fill(start),total=[0,0],trainSpikes=[0,0],testSpikes=[0,0],discarded=0;
for(const [t,x,y,p] of rows){let k=Math.floor((t-start)/dt);if(k>=n){discarded++;continue}let j=Math.floor(y/10)*24+Math.floor(x/10),u=j+p*d;bins[k][j]++;mem[u]=mem[u]*Math.exp(-(t-last[u])/.005)+1;last[u]=t;if(mem[u]>=3){mem[u]-=3;spikes[k][j]++;total[p]++;(k<split?trainSpikes:testSpikes)[p]++}}
let base=new Float64Array(d),mn=Array.from({length:2},()=>new Float64Array(d)),my=Array.from({length:2},()=>new Float64Array(d)),sn=Array.from({length:2},()=>new Float64Array(d)),sy=Array.from({length:2},()=>new Float64Array(d));
for(let i=0;i<split;i++)for(let j=0;j<d;j++){let y=+(bins[i][j]>0);base[j]+=y;if(i){let z=+(bins[i-1][j]>0),s=+(spikes[i-1][j]>0);mn[z][j]++;my[z][j]+=y;sn[s][j]++;sy[s][j]+=y}}
const blank=()=>({sq:0,tp:0,tn:0,fp:0,fn:0}),stats=Object.fromEntries(["spatial_prior","persistence","markov","lif_readout"].map(k=>[k,blank()]));for(let i=split;i<n;i++)for(let j=0;j<d;j++){let y=+(bins[i][j]>0),z=+(bins[i-1][j]>0),s=+(spikes[i-1][j]>0);let pred={spatial_prior:(base[j]+1)/(split+2),persistence:z,markov:(my[z][j]+1)/(mn[z][j]+2),lif_readout:(sy[s][j]+1)/(sn[s][j]+2)};for(const [m,p] of Object.entries(pred)){let q=stats[m];q.sq+=(p-y)**2;q[y?(p>=.5?"tp":"fn"):(p>=.5?"fp":"tn")]++}}
const N=(n-split)*d,metrics=Object.fromEntries(Object.entries(stats).map(([m,q])=>{if(q.tp+q.tn+q.fp+q.fn!==N)throw Error("count");return [m,{brier:q.sq/N,f1:2*q.tp+q.fp+q.fn?2*q.tp/(2*q.tp+q.fp+q.fn):null,precision:q.tp+q.fp?q.tp/(q.tp+q.fp):null,recall:q.tp+q.fn?q.tp/(q.tp+q.fn):null,...q}]}));
result.push({window_ms:ms,complete_windows:n,train_windows:split,test_windows:n-split,test_cell_windows:N,discarded_events:discarded,spike_counts_by_polarity:total,train_spikes:trainSpikes,test_spikes:testSpikes,metrics});}return {events:rows.length,start,duration,results:result};
}
const b=fs.readFileSync(process.argv[2]);if(b.length!==1053808||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!=='432a6d7972f8f6372e9e2ace965173753d804fd5')throw Error('source');const raw=b.toString('utf8');if(JSON.stringify(evaluate(raw))!==JSON.stringify(JSON.parse(fs.readFileSync(process.argv[3],'utf8')).results))throw Error('prior replay mismatch');fs.writeFileSync(process.argv[4],JSON.stringify(spiking(raw),null,2)+'\n');
