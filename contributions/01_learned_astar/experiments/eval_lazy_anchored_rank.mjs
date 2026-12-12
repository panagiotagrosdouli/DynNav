import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function evaluate(inputs,hist,prior,models,anchor){
 function grid(raw){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan");
 const res=.25,cap=8,key=(x,y)=>x+","+y,cell=(x,y)=>[Math.floor(x/res),Math.floor(y/res)],m=new Map();let beams=0;
 function trace(x,y,X,Y){let pts=[],dx=Math.abs(X-x),dy=-Math.abs(Y-y),sx=x<X?1:-1,sy=y<Y?1:-1,err=dx+dy;while(true){pts.push(key(x,y));if(x===X&&y===Y)return pts;let e=2*err;if(e>=dy){err+=dy;x+=sx;}if(e<=dx){err+=dx;y+=sy;}}}
 for(let s of scans){let obs=new Map(),[x,y]=cell(s.x,s.y);for(let i=0;i<s.range.length;i+=2){let r=s.range[i];if(r<=.05)continue;let a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,cap),[X,Y]=cell(s.x+d*Math.cos(a),s.y+d*Math.sin(a)),path=trace(x,y,X,Y);beams++;for(let j=0;j<path.length;j++){let hit=+(j===path.length-1&&r<cap);if(hit||!obs.has(path[j]))obs.set(path[j],hit);}}for(let [k,v] of obs){let z=m.get(k)||[0,0];z[v]++;m.set(k,z);}}
 const pts=[...m].filter(([k,z])=>z[0]+z[1]>=3&&(z[1]+1)/(z[0]+z[1]+2)<=.35).map(([k])=>k.split(",").map(Number));
 const xmin=Math.min(...pts.map(x=>x[0]))-1,ymin=Math.min(...pts.map(x=>x[1]))-1,w=Math.max(...pts.map(x=>x[0]))-xmin+2,h=Math.max(...pts.map(x=>x[1]))-ymin+2,n=w*h,g=new Uint8Array(n);for(let [x,y] of pts)g[(y-ymin)*w+x-xmin]=1;
 function nb(u){let x=u%w;return [x?u-1:-1,x<w-1?u+1:-1,u>=w?u-w:-1,u+w<n?u+w:-1].filter(v=>v>=0&&g[v]);}
 function bfs(goal){let d=new Int32Array(n).fill(-1),q=[goal];d[goal]=0;for(let i=0;i<q.length;i++)for(let v of nb(q[i]))if(d[v]<0){d[v]=d[q[i]]+1;q.push(v);}return {d,q};}
 let seen=new Uint8Array(n),largest=[];for(let i=0;i<n;i++)if(g[i]&&!seen[i]){let q=bfs(i).q;for(let j of q)seen[j]=1;if(q.length>largest.length)largest=q;}
 function man(a,b){return Math.abs(a%w-b%w)+Math.abs(Math.floor(a/w)-Math.floor(b/w));}
 function feat(u,v){let x=u%w,y=Math.floor(u/w),dx=v%w-x,dy=Math.floor(v/w)-y,free=nb(u).length,occ=0,count=0;for(let Y=Math.max(0,y-1);Y<=Math.min(h-1,y+1);Y++)for(let X=Math.max(0,x-1);X<=Math.min(w-1,x+1);X++){count++;occ+=1-g[Y*w+X];}return [dx/100,dy/100,Math.hypot(dx,dy)/100,(Math.abs(dx)+Math.abs(dy))/100,Math.max(Math.abs(dx),Math.abs(dy))/100,free/4,(4-free)/4,occ/count,+(occ>0),x/(w-1),y/(h-1)];}
 return {g,w,h,n,xmin,ymin,largest,bfs,nb,man,feat,summary:{scans:scans.length,beams,grid:[w,h],free_cells:pts.length,largest_component:largest.length,origin_cells:[xmin,ymin]}};
 }
 function predict(weights,x){let {A,B,C}=weights,D=11,H=16,a=A.map(r=>Math.max(0,r[D]+x.reduce((s,v,j)=>s+v*r[j],0))),b=B.map(r=>Math.max(0,r[H]+a.reduce((s,v,j)=>s+v*r[j],0)));return Math.max(0,100*(C[H]+b.reduce((s,v,j)=>s+v*C[j],0)));}
 function landmarks(m){let ids=[],ds=[],nearest=new Int32Array(m.n).fill(2147483647),candidate=m.largest.reduce((a,b)=>Math.min(a,b));for(let k=0;k<16;k++){ids.push(candidate);let d=m.bfs(candidate).d;ds.push(d);let next=-1,max=-1;for(let u of m.largest){nearest[u]=Math.min(nearest[u],d[u]);if(nearest[u]>max||(nearest[u]===max&&u<next)){max=nearest[u];next=u;}}candidate=next;}return {ids,ds};}
 function alt(m,u,t,ds,k=8){let h=m.man(u,t);for(let i=0;i<k;i++)h=Math.max(h,Math.abs(ds[i][u]-ds[i][t]));return h;}

 function rankFeatures(m,u,t,c,h){let x=m.feat(u,t);return [...x.slice(0,9),h/100,c/100,(h-m.man(u,t))/100];}
 // Heap of (f,h) buckets. Score only if multiple live nodes compete in the best bucket.
 function searchLazy(m,s,t,k,ds,predict,C){
 const d=new Int32Array(m.n).fill(2147483647),closed=new Uint8Array(m.n),parent=new Int32Array(m.n).fill(-1),groups=new Map(),heap=[];
 let serial=0,expanded=0,calls=0,offers=0,below=0,plateau=0,unscoredSingletons=0;
 function less(a,b){return a.f<b.f||(a.f===b.f&&a.h<b.h);}
 function push(v){let i=heap.length;heap.push(v);while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}
 function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
 function offer(u,c){let h=alt(m,u,t,ds,k),f=c+h,key=f+":"+h,b=groups.get(key);if(!b){b={f,h,key,entries:[]};groups.set(key,b);push(b);}b.entries.push({u,c,id:serial++,score:null});offers++;}
 d[s]=0;offer(s,0);
 while(heap.length){let b=heap[0];b.entries=b.entries.filter(e=>!closed[e.u]&&d[e.u]===e.c);
 if(!b.entries.length){pop();groups.delete(b.key);continue;}
 let best=0;if(b.entries.length===1){if(b.entries[0].score===null)unscoredSingletons++;}
 else {for(let j=0;j<b.entries.length;j++){let e=b.entries[j];if(e.score===null){e.score=b.h+.25*Math.tanh(predict(rankFeatures(m,e.u,t,e.c,b.h)));if(!Number.isFinite(e.score))throw Error("nonfinite rank");calls++;}let z=b.entries[best];if(e.score<z.score||(e.score===z.score&&e.id<z.id))best=j;}}
 let {u,c}=b.entries[best];b.entries.splice(best,1);if(!b.entries.length){pop();groups.delete(b.key);}
 closed[u]=1;expanded++;if(b.f<C)below++;else if(b.f===C)plateau++;else throw Error("expanded above optimum");
 if(u===t){let p=[u];while(p.at(-1)!==s){let q=parent[p.at(-1)];if(q<0||p.length>m.n)throw Error("invalid parent");p.push(q);}p.reverse();if(p.length!==c+1||p.some((v,i)=>!m.g[v]||(i>0&&!m.nb(p[i-1]).includes(v))))throw Error("invalid path");return {cost:c,expanded,below,plateau,calls,offers,unscoredSingletons,path_valid:true};}
 for(let v of m.nb(u))if(!closed[v]&&c+1<d[v]){d[v]=c+1;parent[v]=u;offer(v,c+1);}
 }throw Error("unreachable");}
 const maps=inputs.map(x=>grid(x.raw));for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const allDS=maps.map(m=>landmarks(m).ds);
 const folds=prior.folds.map((f,i)=>{const m=maps[1-i],ds=allDS[1-i],idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 const budgets=[4,8,16].map(k=>{const b=models.folds[i].budgets.find(b=>b.k===k),a=anchor.folds[i].budgets.find(b=>b.k===k),{A,B}=b.model,predict=x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0);
 const trials=f.trials.map((t,j)=>{let s=idx(t.start),g=idx(t.goal),C=m.bfs(g).d[s],ref=a.trials[j].methods["0.25"],q=searchLazy(m,s,g,k,ds,predict,C);if(C!==t.oracle||q.cost!==C||q.expanded!==ref.expanded||q.below!==ref.below||q.plateau!==ref.plateau||q.offers!==ref.neural_calls||q.calls>q.offers||!q.path_valid)throw Error("lazy mismatch");return {start:t.start,goal:t.goal,reference_calls:ref.neural_calls,...q};});
 let sum=fn=>trials.reduce((s,t)=>s+fn(t),0),full=sum(t=>t.reference_calls),lazy=sum(t=>t.calls);
 return {k,summary:{queries:trials.length,mean_expansions:sum(t=>t.expanded)/trials.length,eager_calls:full,lazy_calls:lazy,call_reduction_pct:100*(1-lazy/full),singleton_pops:sum(t=>t.unscoredSingletons)},trials};});
 return {site:f.test,budgets};});
 return {status:"executed_lazy_anchored_tiebreak_equivalence",scope:"Frozen alpha=.25 anchored model; bucket queue compares f then integer h, lazy scoring only when >=2 live candidates in best bucket; stable serial order. Exactly matches retained eager expansion, below/plateau counts and offers across exposed queries. Array filtering and scan per bucket may add overhead, so inference-call savings are not runtime savings. No physical or independent-site evidence.",folds,physical_trials:0};
}

const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[4],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const models=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));
const anchor=JSON.parse(fs.readFileSync(process.argv[6],'utf8'));
const result=evaluate(inputs,historical,prior,models,anchor);
console.log(JSON.stringify(result,null,2));
