// Run with five local pinned MR.CLAM groundtruth files.
const fs=require('node:fs');const path=require('node:path');
function evaluate(texts) {
 const tracks=texts.map(s=>s.trim().split(/\r?\n/).map(x=>x.trim().split(/\s+/).map(Number)));
 for(const a of tracks)if(a.length!==5000||a.some((r,i)=>r.length!==4||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<=a[i-1][0])))throw Error("bad data");
 function nearest(a,t){let l=0,h=a.length;while(l<h){const m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m;}const r=[a[l-1],a[l]].filter(Boolean).sort((x,y)=>Math.abs(x[0]-t)-Math.abs(y[0]-t))[0];return Math.abs(r[0]-t)<=.05?r:null;}
 const lo=Math.ceil(Math.max(...tracks.map(a=>a[0][0]))),hi=Math.min(...tracks.map(a=>a.at(-1)[0]));const snapshots=[];
 for(let t=lo;t<=hi;t++){let rows=tracks.map(a=>nearest(a,t));if(rows.every(Boolean))snapshots.push(rows.map(r=>r.slice(1,3)));}
 const radii=[.5,1,2,3,5],rounds=[1,5,20,100];
 const results=radii.map(radius=>{let connected=0,isolated=0,totalEdges=0,rows=[];
 for(const points of snapshots){const neighbors=points.map((p,i)=>points.map((q,j)=>i!==j&&Math.hypot(p[0]-q[0],p[1]-q[1])<=radius?j:-1).filter(j=>j>=0));totalEdges+=neighbors.reduce((s,n)=>s+n.length,0)/2;isolated+=neighbors.filter(n=>!n.length).length;let seen=new Set([0]),queue=[0];for(let i=0;i<queue.length;i++)for(const j of neighbors[queue[i]])if(!seen.has(j)){seen.add(j);queue.push(j);}connected+=+(seen.size===points.length);
 const target=[0,1].map(k=>points.reduce((s,p)=>s+p[k],0)/points.length);let x=points.map(p=>p.slice());for(let n=1;n<=100;n++){x=x.map((p,i)=>{const out=p.slice();for(const j of neighbors[i]){const w=1/(1+Math.max(neighbors[i].length,neighbors[j].length));for(let k=0;k<2;k++)out[k]+=w*(x[j][k]-p[k]);}return out;});for(let k=0;k<2;k++)if(Math.abs(x.reduce((s,p)=>s+p[k],0)/x.length-target[k])>1e-10)throw Error("mean not conserved");if(rounds.includes(n)){const maxError=Math.max(...x.map(p=>Math.hypot(p[0]-target[0],p[1]-target[1])));rows.push({round:n,connected:seen.size===points.length,max_error_m:maxError});}}}
 return {radius_m:radius,snapshots:snapshots.length,connected_snapshots:connected,mean_edges:totalEdges/snapshots.length,isolated_robot_snapshots:isolated,round_metrics:rounds.map(n=>{const a=rows.filter(r=>r.round===n),b=a.filter(r=>r.connected);return {round:n,mean_max_error_m:a.reduce((s,r)=>s+r.max_error_m,0)/a.length,within_1cm:a.filter(r=>r.max_error_m<=.01).length,connected_mean_max_error_m:b.length?b.reduce((s,r)=>s+r.max_error_m,0)/b.length:null}})};});
 return {recorded_rows:tracks.reduce((s,a)=>s+a.length,0),snapshots:snapshots.length,results};
}
if(!process.argv[2])throw Error('dataset directory required');const texts=Array.from({length:5},(_,i)=>fs.readFileSync(path.join(process.argv[2],`Robot${i+1}_Groundtruth.dat`),'utf8').split(/\r?\n/).slice(20004,25004).join('\n'));
console.log(JSON.stringify(evaluate(texts),null,2));
