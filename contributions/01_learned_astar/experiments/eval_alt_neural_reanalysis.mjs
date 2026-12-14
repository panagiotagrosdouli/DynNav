import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function evaluate(inputs,hist){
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
 function landmarks(m){let ids=[],ds=[],nearest=new Int32Array(m.n).fill(2147483647),candidate=m.largest.reduce((a,b)=>Math.min(a,b));for(let k=0;k<8;k++){ids.push(candidate);let d=m.bfs(candidate).d;ds.push(d);let next=-1,max=-1;for(let u of m.largest){nearest[u]=Math.min(nearest[u],d[u]);if(nearest[u]>max||(nearest[u]===max&&u<next)){max=nearest[u];next=u;}}candidate=next;}return {ids,ds};}
 function search(m,s,t,k,learn,weights,ds){let d=new Int32Array(m.n).fill(2147483647),closed=new Uint8Array(m.n),heap=[],serial=0,expanded=0,calls=0;const less=(a,b)=>a[0]<b[0]||(a[0]===b[0]&&(a[1]<b[1]||(a[1]===b[1]&&a[2]<b[2])));
 function push(v){let i=heap.length;heap.push(v);while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}
 function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
 function offer(u,c){let mh=m.man(u,t),h=mh;for(let i=0;i<k;i++){if(ds[i][u]<0||ds[i][t]<0)throw Error("landmark component");h=Math.max(h,Math.abs(ds[i][u]-ds[i][t]));}let sec=learn?(calls++,predict(weights,m.feat(u,t))):h;push([c+h,sec,serial++,u,c]);}
 d[s]=0;offer(s,0);while(heap.length){let [,,,u,c]=pop();if(c!==d[u]||closed[u])continue;closed[u]=1;expanded++;if(u===t)return {cost:c,expanded,neural_calls:calls};for(let v of m.nb(u))if(!closed[v]&&c+1<d[v]){d[v]=c+1;offer(v,c+1);}}throw Error("unreachable");}
 const modes=[["manhattan",0,false],["neural_tie",0,true],["alt1",1,false],["alt4",4,false],["alt8",8,false],["alt8_neural_tie",8,true]];
 const maps=inputs.map(x=>grid(x.raw));for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const folds=hist.folds.map((f,i)=>{const m=maps[1-i],{ids,ds}=landmarks(m),trials=f.trials.map(t=>{const idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin,s=idx(t.start),g=idx(t.goal),oracle=m.bfs(g).d[s];if(oracle!==t.oracle||oracle<=0)throw Error("oracle mismatch");let row={start:t.start,goal:t.goal,oracle};for(let [name,k,learn] of modes){row[name]=search(m,s,g,k,learn,f.weights,ds);if(row[name].cost!==oracle)throw Error("optimality violation");}for(let name of ["manhattan","neural_tie"])if(row[name].expanded!==t[name].expanded)throw Error("historical baseline mismatch "+name);return row;});
 const summary=Object.fromEntries(modes.map(([name,k])=>{let total=trials.reduce((a,t)=>a+t[name].expanded,0),base=trials.reduce((a,t)=>a+t.manhattan.expanded,0);return [name,{mean_expansions:total/trials.length,reduction_vs_manhattan_pct:100*(1-total/base),optimal:trials.length,neural_calls:trials.reduce((a,t)=>a+t[name].neural_calls,0),preprocess_expansions:k*m.largest.length,distance_table_bytes:k*m.n*4,better_than_manhattan:trials.filter(t=>t[name].expanded<t.manhattan.expanded).length,worse_than_manhattan:trials.filter(t=>t[name].expanded>t.manhattan.expanded).length}];}));return {train:f.train,test:f.test,landmarks:ids,queries:trials.length,summary,trials};});
 return {status:"executed_exploratory_reanalysis",scope:"Previously exposed 96 generated queries on two real LiDAR-derived grids. Retained independent 11-16-16-1 JS network, not the native PyTorch model. All unknown/occupied cells blocked, four-connected unit cost. ALT landmarks use test map geometry but no test queries or labels for selection; map-specific preprocessing counted separately. No fresh holdout, timing or physical claims.",maps:maps.map(x=>x.summary),folds,physical_trials:0};
}
const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[3],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const result=evaluate(inputs,historical);
const expected=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
for(const [k,v] of Object.entries(result))if(JSON.stringify(v)!==JSON.stringify(expected[k]))throw Error('replay mismatch '+k);
console.log('Verified',result.folds.reduce((s,f)=>s+f.queries,0),'queries');
