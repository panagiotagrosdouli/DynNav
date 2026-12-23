
function createPlanner(width,height,cells,{landmarkCount=16,landmarkStorage='int32'}={}){
 if(!['int32','adaptive'].includes(landmarkStorage))throw Error('invalid landmark storage');
 if(!Number.isSafeInteger(width)||!Number.isSafeInteger(height)||width<1||height<1||width*height>2147483646||cells.length!==width*height||!Number.isInteger(landmarkCount)||landmarkCount<0||landmarkCount>16)throw Error('invalid grid or landmark count');
 if(Array.from(cells).some(v=>v!==0&&v!==1))throw Error('grid cells must be 0/1');
 const n=width*height,g=Uint8Array.from(cells),free=[];
 for(let u=0;u<n;u++)if(g[u])free.push(u);
 function nb(u){let x=u%width;return [x?u-1:-1,x<width-1?u+1:-1,u>=width?u-width:-1,u+width<n?u+width:-1].filter(v=>v>=0&&g[v]);}
 function bfs(s){let d=new Int32Array(n).fill(-1),q=[s];d[s]=0;for(let i=0;i<q.length;i++)for(let v of nb(q[i]))if(d[v]<0){d[v]=d[q[i]]+1;q.push(v);}return {d,q};}
 let seen=new Uint8Array(n),largest=[];
 // Discover components with a shared visited array; avoid an n-cell distance allocation per component.
 for(let u of free)if(!seen[u]){
  const q=[u];seen[u]=1;
  for(let i=0;i<q.length;i++)for(let v of nb(q[i]))if(!seen[v]){seen[v]=1;q.push(v);}
  if(q.length>largest.length)largest=q;
 }
 let ds=[],ids=[],nearest=new Int32Array(n).fill(2147483647);
 let candidate=largest.length?largest.reduce((a,b)=>Math.min(a,b)):-1;
 for(let k=0;k<Math.min(landmarkCount,largest.length);k++){
  ids.push(candidate);const d=bfs(candidate).d;
  // Lossless signed storage: -1 is unreachable, so no change to consumers.
  let maxDistance=0;for(const u of largest)maxDistance=Math.max(maxDistance,d[u]);
  ds.push(landmarkStorage==='adaptive'&&maxDistance<=127?Int8Array.from(d):landmarkStorage==='adaptive'&&maxDistance<=32767?Int16Array.from(d):d);let max=-1,next=-1;
  for(let u of largest){nearest[u]=Math.min(nearest[u],d[u]);if(nearest[u]>max||(nearest[u]===max&&u<next)){max=nearest[u];next=u;}}candidate=next;
 }
 const man=(u,t)=>Math.abs(u%width-t%width)+Math.abs(Math.floor(u/width)-Math.floor(t/width));
 function heuristic(u,t,indices=null){let h=man(u,t);for(let i=0;i<(indices===null?ds.length:indices.length);i++){const d=ds[indices===null?i:indices[i]];if(d[u]>=0&&d[t]>=0)h=Math.max(h,Math.abs(d[u]-d[t]));}return h;}
 function landmarkFeatures(s,t){if(!Number.isInteger(s)||!Number.isInteger(t)||s<0||s>=n||t<0||t>=n||!g[s]||!g[t])throw Error('invalid endpoints');const m=man(s,t),scale=Math.max(1,m);return ds.map((d,i)=>{if(d[s]<0||d[t]<0)return null;const a=d[s],b=d[t],gap=Math.abs(a-b),l=ids[i];return [gap/scale,Math.min(a,b)/scale,Math.max(a,b)/scale,(a+b)/scale,man(l,s)/scale,man(l,t)/scale,i/16,m/100];});}
 const staticFeatures=new Map();
 function features(u,t,c,h){let x=u%width,y=Math.floor(u/width),dx=t%width-x,dy=Math.floor(t/width)-y,cached=staticFeatures.get(u);let degree,occ,count;if(cached){[degree,occ,count]=cached;}else{degree=nb(u).length;occ=0;count=0;
 for(let Y=Math.max(0,y-1);Y<=Math.min(height-1,y+1);Y++)for(let X=Math.max(0,x-1);X<=Math.min(width-1,x+1);X++){count++;occ+=1-g[Y*width+X];}staticFeatures.set(u,[degree,occ,count]);}
 return [dx/100,dy/100,Math.hypot(dx,dy)/100,(Math.abs(dx)+Math.abs(dy))/100,Math.max(Math.abs(dx),Math.abs(dy))/100,degree/4,(4-degree)/4,occ/count,+(occ>0),h/100,c/100,(h-man(u,t))/100];}
 function startPlan(s,t,{mode='classic',predict=null,landmarkIndices=null,checkpoint=null}={}){
 if(landmarkIndices!==null&&(!Array.isArray(landmarkIndices)||new Set(landmarkIndices).size!==landmarkIndices.length||landmarkIndices.some(i=>!Number.isInteger(i)||i<0||i>=ds.length)))throw Error('invalid landmark subset');
 const active=landmarkIndices===null?null:[...landmarkIndices];
 if(!['classic','euclidean','lazy','eager'].includes(mode))throw Error('unknown mode');
 if((mode==='lazy'||mode==='eager')&&typeof predict!=='function')throw Error('rank predictor required');
 if(!Number.isInteger(s)||!Number.isInteger(t)||s<0||s>=n||t<0||t>=n||!g[s]||!g[t])return {advance(limit=Infinity){if(limit!==Infinity&&(!Number.isSafeInteger(limit)||limit<0))throw Error('invalid expansion limit');return {status:'invalid_endpoint',cost:null,path:[],expanded:0,calls:0};}};
 const d=new Int32Array(n).fill(2147483647),closed=new Uint8Array(n),parent=new Int32Array(n).fill(-1),heap=[],groups=new Map();
 let serial=0,expanded=0,calls=0;
 const less=(a,b)=>a.f<b.f||(a.f===b.f&&(a.sec<b.sec||(a.sec===b.sec&&a.id<b.id)));
 function push(v){let i=heap.length;heap.push(v);while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}
 function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
 function score(u,c,h){const r=predict(features(u,t,c,h),u,t,c,h);if(!Number.isFinite(r))throw Error('nonfinite neural rank');calls++;return h+.25*Math.tanh(r);}
 function offer(u,c){let h=heuristic(u,t,active),f=c+h,id=serial++;
 if(mode==='lazy'){let key=f+':'+h,b=groups.get(key);if(!b){b={f,sec:h,id,key,entries:[]};groups.set(key,b);push(b);}b.entries.push({u,c,id,score:null});}
 else{let sec=mode==='eager'?score(u,c,h):mode==='euclidean'?h+.25*Math.hypot(u%width-t%width,Math.floor(u/width)-Math.floor(t/width))/Math.hypot(width,height):h;push({f,sec,id,u,c});}}
 function take(){if(mode!=='lazy')return pop();while(heap.length){let b=heap[0];b.entries=b.entries.filter(e=>!closed[e.u]&&d[e.u]===e.c);if(!b.entries.length){pop();groups.delete(b.key);continue;}
 let best=0;if(b.entries.length>1){for(let j=0;j<b.entries.length;j++){let e=b.entries[j];if(e.score===null)e.score=score(e.u,e.c,b.sec);let z=b.entries[best];if(e.score<z.score||(e.score===z.score&&e.id<z.id))best=j;}}
 let e=b.entries.splice(best,1)[0];if(!b.entries.length){pop();groups.delete(b.key);}return e;}return null;}
 d[s]=0;offer(s,0);let pending=null,finished=null,lastLimit=0;
 function exportState(){if(!['classic','euclidean'].includes(mode))throw Error('checkpoint mode unsupported');return JSON.parse(JSON.stringify({version:1,s,t,mode,active,d:Array.from(d),closed:Array.from(closed),parent:Array.from(parent),heap,pending,finished,serial,expanded,calls,lastLimit:lastLimit===Infinity?null:lastLimit}));}
 if(checkpoint!==null){
  const c=checkpoint,integer=(v,min,max)=>Number.isSafeInteger(v)&&v>=min&&v<=max;
  if(!['classic','euclidean'].includes(mode)||c.version!==1||c.s!==s||c.t!==t||c.mode!==mode||JSON.stringify(c.active)!==JSON.stringify(active)||![c.d,c.closed,c.parent].every(v=>Array.isArray(v)&&v.length===n)||!c.d.every(v=>integer(v,0,2147483647))||!c.closed.every(v=>v===0||v===1)||!c.parent.every(v=>integer(v,-1,n-1))||!integer(c.expanded,0,n)||c.closed.reduce((x,y)=>x+y,0)!==c.expanded||!integer(c.serial,1,Number.MAX_SAFE_INTEGER)||c.calls!==0||!(c.lastLimit===null||integer(c.lastLimit,c.expanded,Number.MAX_SAFE_INTEGER))||!Array.isArray(c.heap))throw Error('invalid A-star checkpoint');
  const entry=e=>e&&integer(e.u,0,n-1)&&g[e.u]&&integer(e.c,0,n)&&integer(e.id,0,c.serial-1)&&e.f===e.c+heuristic(e.u,t,active)&&e.sec===(mode==='classic'?heuristic(e.u,t,active):heuristic(e.u,t,active)+.25*Math.hypot(e.u%width-t%width,Math.floor(e.u/width)-Math.floor(t/width))/Math.hypot(width,height));
  if(!c.heap.every(entry)||c.heap.some((e,i)=>i&&less(e,c.heap[(i-1)>>1]))||c.pending!==null&&!entry(c.pending)||c.finished!==null)throw Error('invalid active A-star checkpoint');
  d.set(c.d);closed.set(c.closed);parent.set(c.parent);heap.splice(0,heap.length);for(const e of c.heap)heap.push({...e});pending=c.pending?{...c.pending}:null;serial=c.serial;expanded=c.expanded;calls=c.calls;lastLimit=c.lastLimit===null?Infinity:c.lastLimit;
 }
 function advance(expansionLimit=Infinity){
 if(expansionLimit!==Infinity&&(!Number.isSafeInteger(expansionLimit)||expansionLimit<lastLimit))throw Error('invalid expansion limit');lastLimit=expansionLimit;
 if(finished)return {...finished,path:[...finished.path]};
 while(pending||heap.length){let e=pending??take();pending=null;if(!e)break;const {u,c}=e;if(closed[u]||d[u]!==c)continue;
 if(expanded===expansionLimit){pending=e;return {status:'expansion_limit',cost:null,path:[],expanded,calls};}
 closed[u]=1;expanded++;
 if(u===t){let path=[u];while(path.at(-1)!==s){let q=parent[path.at(-1)];if(q<0||path.length>n)throw Error('parent chain');path.push(q);}path.reverse();finished={status:'found',cost:c,path,expanded,calls};return {...finished,path:[...path]};}
 for(let v of nb(u))if(!closed[v]&&c+1<d[v]){d[v]=c+1;parent[v]=u;offer(v,c+1);}
 }
 finished={status:'unreachable',cost:null,path:[],expanded,calls};return {...finished,path:[]};
 }
 return {advance,exportState};
 }
 function plan(s,t,{expansionLimit=Infinity,...options}={}){if(expansionLimit!==Infinity&&(!Number.isSafeInteger(expansionLimit)||expansionLimit<0))throw Error('invalid expansion limit');return startPlan(s,t,options).advance(expansionLimit);}
 // Exact full-ALT order with delayed landmark evaluation and optional triangle certificate.
 function planProgressive(s,t,{order=ids.map((_,i)=>i),initial=order.length,batch=4,certify=false,trace=false}={}){
  if(!Array.isArray(order)||order.length!==ds.length||new Set(order).size!==ds.length||order.some(i=>!Number.isInteger(i)||i<0||i>=ds.length)||!Number.isInteger(initial)||initial<0||initial>ds.length||!Number.isInteger(batch)||batch<1)throw Error('invalid progressive options');
  order=[...order];
  let terms=0,pushes=0,pops=0,requeues=0,certificates=0,expanded=0,serial=0;
  const expansionOrder=[];
  const result=(status,cost,path)=>({status,cost,path,expanded,terms,pushes,pops,requeues,certificates,...(trace?{expansionOrder}:{})});
  if(!Number.isInteger(s)||!Number.isInteger(t)||s<0||s>=n||t<0||t>=n||!g[s]||!g[t])return result('invalid_endpoint',null,[]);
  const d=new Int32Array(n).fill(2147483647),closed=new Uint8Array(n),parent=new Int32Array(n).fill(-1),heap=[];
  const less=(a,b)=>a.f<b.f||(a.f===b.f&&(a.sec<b.sec||(a.sec===b.sec&&a.id<b.id)));
  function push(v){pushes++;let i=heap.length;heap.push(v);while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}
  function pop(){pops++;let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
  function refine(e,limit){
   if(certify&&e.u===t&&!e.done){e.done=true;certificates++;}
   while(!e.done&&e.next<limit){
    const l=ds[order[e.next++]],a=l[e.u],b=l[t];terms++;
    if(a>=0&&b>=0){e.h=Math.max(e.h,Math.abs(a-b));if(certify)e.upper=Math.min(e.upper,a+b);}
    if(certify&&e.h===e.upper){e.done=true;certificates++;}
   }
   if(e.next===order.length)e.done=true;
   e.f=e.c+e.h;e.sec=e.h+e.tertiary;
  }
  function offer(u,c){const e={u,c,id:serial++,h:man(u,t),upper:Infinity,next:0,done:false,tertiary:.25*Math.hypot(u%width-t%width,Math.floor(u/width)-Math.floor(t/width))/Math.hypot(width,height)};refine(e,initial);push(e);}
  d[s]=0;offer(s,0);
  while(heap.length){
   const e=pop(),{u,c}=e;if(closed[u]||d[u]!==c)continue;
   const before=e.h;
   while(!e.done&&e.h===before)refine(e,Math.min(order.length,e.next+batch));
   if(e.h!==before){push(e);requeues++;continue;}
   if(!e.done)throw Error('incomplete bound');
   closed[u]=1;expanded++;if(trace)expansionOrder.push(u);
   if(u===t){const path=[u];while(path.at(-1)!==s){const q=parent[path.at(-1)];if(q<0||path.length>n)throw Error('parent chain');path.push(q);}path.reverse();return result('found',c,path);}
   for(const v of nb(u))if(!closed[v]&&c+1<d[v]){d[v]=c+1;parent[v]=u;offer(v,c+1);}
  }
  return result('unreachable',null,[]);
 }
 return {plan,startPlan,planProgressive,heuristic,landmarkFeatures,landmarkIds:[...ids],metadata:{width,height,freeCells:free.length,landmarks:ids.length,landmarkBytes:ds.reduce((s,d)=>s+d.byteLength,0),...(landmarkStorage==='adaptive'?{landmarkStorage,landmarkWidths:ds.map(d=>d.BYTES_PER_ELEMENT)}:{})}};
}

export {createPlanner};
