function popcount(m){let n=0;while(m){m&=m-1;n++;}return n;}

function choose(n,k){let v=1;for(let i=1;i<=k;i++)v=v*(n-i+1)/i;return Math.round(v);}

function indices(mask){const a=[];for(let i=0;mask;mask>>>=1,i++)if(mask&1)a.push(i);return a;}

function makeRescueTable(k,hist,pathFloor,{storage='adaptive',cacheEntries=64}={}){
 if(!Number.isInteger(k)||k<1||k>16||!(hist instanceof Map)||!Number.isSafeInteger(pathFloor)||pathFloor<1||!['adaptive','sparse','auto'].includes(storage)||!Number.isInteger(cacheEntries)||cacheEntries<0||cacheEntries>65536)throw Error('invalid rescue table');
 const size=1<<k,all=size-1;
 let total=0;
 for(const [m,v] of hist){if(!Number.isInteger(m)||m<0||m>all||!Number.isSafeInteger(v)||v<1||v>2147483646||total+v>2147483646)throw Error('invalid rescue histogram');total+=v;}
 const stats={mode:'constant',payloadBytes:0,cacheBytes:0,zetaAdds:0,lookups:0,scannedPairs:0,cacheHits:0,cacheMisses:0,nonzeroMasks:hist.size,rawCount:total};
 const checked=m=>{if(!Number.isInteger(m)||m<0||m>all)throw Error('invalid mask');stats.lookups++;};
 if(total<=pathFloor)return {stats,get(m){checked(m);return pathFloor;}};
 const Type=total<=255?Uint8Array:total<=65535?Uint16Array:Uint32Array;
 const denseBytes=size*Type.BYTES_PER_ELEMENT,sparseBytes=hist.size*(2+Type.BYTES_PER_ELEMENT)+cacheEntries*8;
 const sparse=storage==='sparse'||storage==='auto'&&hist.size<=8&&sparseBytes<denseBytes;
 if(!sparse){
  const table=new Type(size);
  for(const [m,v] of hist)table[m]=v;
  for(let bit=1;bit<=all;bit<<=1)for(let m=0;m<=all;m++)if(m&bit){table[m]+=table[m^bit];stats.zetaAdds++;}
  stats.mode='dense'+(Type.BYTES_PER_ELEMENT*8);stats.payloadBytes=table.byteLength;
  return {stats,get(m){checked(m);return Math.max(pathFloor,table[all^m]);}};
 }
 const masks=new Uint16Array(hist.size),counts=new Type(hist.size);
 let i=0;for(const [m,v] of hist){masks[i]=m;counts[i]=v;i++;}
 const tags=new Uint32Array(cacheEntries),values=new Uint32Array(cacheEntries);
 stats.mode='sparse';stats.payloadBytes=masks.byteLength+counts.byteLength;stats.cacheBytes=tags.byteLength+values.byteLength;
 return {stats,get(m){
  checked(m);const slot=cacheEntries?m%cacheEntries:0;
  if(cacheEntries&&tags[slot]===m+1){stats.cacheHits++;return values[slot];}
  stats.cacheMisses++;let sum=0;
  for(let i=0;i<masks.length;i++){stats.scannedPairs++;if(!(m&masks[i]))sum+=counts[i];}
  const value=Math.max(pathFloor,sum);
  if(cacheEntries){tags[slot]=m+1;values[slot]=value;}return value;
 }};
}

function makeOnlineRescueTable(k,hist,pathFloor,{cacheEntries=64,maxBytes=Infinity,allowPromotion=null}={}){
 if(!Number.isInteger(k)||k<1||k>16||!(hist instanceof Map)||!Number.isSafeInteger(pathFloor)||pathFloor<1||!Number.isInteger(cacheEntries)||cacheEntries<0||cacheEntries>65536||!(maxBytes===Infinity||Number.isSafeInteger(maxBytes)&&maxBytes>=0))throw Error('invalid online storage');
 if(allowPromotion!==null&&typeof allowPromotion!=='function')throw Error('invalid promotion guard');
 const size=1<<k,all=size-1;
 let total=0;
 for(const [m,v] of hist){if(!Number.isInteger(m)||m<0||m>all||!Number.isSafeInteger(v)||v<1||v>2147483646||total+v>2147483646)throw Error('invalid rescue histogram');total+=v;}
 const stats={mode:'constant',payloadBytes:0,cacheBytes:0,peakTypedBytes:0,zetaAdds:0,denseWrites:0,lookups:0,scannedPairs:0,cacheHits:0,cacheMisses:0,nonzeroMasks:hist.size,rawCount:total,promotions:0,promotedAt:null,cacheEntries:0,maxBytes:maxBytes===Infinity?null:maxBytes};
 const checked=m=>{if(!Number.isInteger(m)||m<0||m>all)throw Error('invalid mask');stats.lookups++;};
 if(total<=pathFloor)return {stats,get(m){checked(m);return pathFloor;}};
 const Type=total<=255?Uint8Array:total<=65535?Uint16Array:Uint32Array,bytes=Type.BYTES_PER_ELEMENT;
 const denseBytes=size*bytes,sparseBytes=hist.size*(2+bytes),buy=k*size/2+hist.size;
 let dense=null,masks=null,counts=null,tags=null,values=null,slots=0;
 function buildDense(entries,priorBytes){
  if(priorBytes+denseBytes>maxBytes)throw Error('typed storage budget exceeded');
  const t=new Type(size);
  stats.peakTypedBytes=Math.max(stats.peakTypedBytes,priorBytes+denseBytes);
  for(const [m,v] of entries){t[m]=v;stats.denseWrites++;}
  for(let bit=1;bit<=all;bit<<=1)for(let m=0;m<=all;m++)if(m&bit){t[m]+=t[m^bit];stats.zetaAdds++;}
  dense=t;stats.mode='dense'+bytes*8;stats.payloadBytes=denseBytes;stats.cacheBytes=0;stats.cacheEntries=0;
 }
 if(denseBytes<=maxBytes&&(denseBytes<=sparseBytes||sparseBytes>maxBytes)){buildDense(hist,0);}
 else{
  if(sparseBytes>maxBytes)throw Error('typed storage budget exceeded');
  // Leave room for promotion if both representations can fit; trim cache rather than block it.
  const room=sparseBytes+denseBytes<=maxBytes?maxBytes-sparseBytes-denseBytes:maxBytes-sparseBytes;
  slots=Math.min(cacheEntries,Math.floor(room/8));
  masks=new Uint16Array(hist.size);counts=new Type(hist.size);
  let i=0;for(const [m,v] of hist){masks[i]=m;counts[i]=v;i++;}
  tags=new Uint32Array(slots);values=new Uint32Array(slots);
  stats.mode='sparse';stats.payloadBytes=sparseBytes;stats.cacheBytes=slots*8;stats.cacheEntries=slots;stats.peakTypedBytes=sparseBytes+slots*8;
 }
 return {stats,get(m){
  checked(m);
  if(dense)return Math.max(pathFloor,dense[all^m]);
  const slot=slots?m%slots:0;
  if(slots&&tags[slot]===m+1){stats.cacheHits++;return values[slot];}
  stats.cacheMisses++;
  // Rent on actual cache misses, buy before the next scan would reach the operation threshold.
  if(stats.scannedPairs+masks.length>=buy&&stats.payloadBytes+stats.cacheBytes+denseBytes<=maxBytes&&(!allowPromotion||allowPromotion(denseBytes))){
   const entries=(function*(){for(let i=0;i<masks.length;i++)yield [masks[i],counts[i]];})();
   buildDense(entries,stats.payloadBytes+stats.cacheBytes);
   masks=counts=tags=values=null;slots=0;stats.promotions++;stats.promotedAt=stats.lookups;
   return Math.max(pathFloor,dense[all^m]);
  }
  let sum=0;for(let i=0;i<masks.length;i++){stats.scannedPairs++;if(!(m&masks[i]))sum+=counts[i];}
  const value=Math.max(pathFloor,sum);
  if(slots){tags[slot]=m+1;values[slot]=value;}return value;
 }};
}

function makeBudgetedRescueTables(k,records,maxBytes,cacheEntries=64){
 if(!Number.isInteger(k)||k<1||k>16||!Array.isArray(records)||!records.length||!Number.isSafeInteger(maxBytes)||maxBytes<0||!Number.isInteger(cacheEntries)||cacheEntries<0||cacheEntries>65536)throw Error('invalid shared storage budget');
 const shapes=records.map(({hist,pathFloor})=>{
  if(!(hist instanceof Map)||!Number.isSafeInteger(pathFloor)||pathFloor<1)throw Error('invalid rescue record');
  let total=0;for(const [m,v] of hist){if(!Number.isInteger(m)||m<0||m>=2**k||!Number.isSafeInteger(v)||v<1||total+v>2147483646)throw Error('invalid rescue histogram');total+=v;}
  const width=total<=255?1:total<=65535?2:4,dense=2**k*width,sparse=hist.size*(2+width);
  return total<=pathFloor?{min:0,sparse:false}:{min:Math.min(dense,sparse),sparse:sparse<dense};
 });
 const minimum=shapes.reduce((s,x)=>s+x.min,0);
 if(!Number.isSafeInteger(minimum)||minimum>maxBytes)throw Error('shared typed storage budget infeasible');
 const eligible=shapes.filter(x=>x.sparse).length;
 // Allocate equal cache slots only after reserving every query's minimum representation.
 const slots=eligible?Math.min(cacheEntries,Math.floor((maxBytes-minimum)/(8*eligible))):0;
 const tables=[];let current=0,peak=0,denied=0;
 const live=()=>tables.reduce((s,t)=>s+t.stats.payloadBytes+t.stats.cacheBytes,0);
 for(let i=0;i<records.length;i++){
  const {hist,pathFloor}=records[i];
  const t=makeOnlineRescueTable(k,hist,pathFloor,{cacheEntries:shapes[i].sparse?slots:0,maxBytes,allowPromotion:extra=>{
   const before=live();if(before+extra>maxBytes){denied++;return false;}
   peak=Math.max(peak,before+extra);return true;
  }});
  tables.push(t);current=live();peak=Math.max(peak,current);
  if(current>maxBytes)throw Error('shared budget invariant');
 }
 function snapshot(){return {maxBytes,minimumBytes:minimum,initialCacheSlots:slots,currentBytes:live(),peakTypedBytes:peak,deniedPromotions:denied};}
 return {tables,snapshot};
}

function makeGridBranchBounds(width,height,cells,landmarkIds,queries,{storage='dense32',cacheEntries=64,onlineMaxBytesPerQuery=Infinity,sharedMaxBytes=null,offPathBound=false}={}){
 const n=width*height,k=landmarkIds.length;
 if(!Number.isSafeInteger(width)||!Number.isSafeInteger(height)||width<1||height<1||!Number.isSafeInteger(n)||n>2147483646||cells.length!==n||Array.from(cells).some(v=>v!==0&&v!==1)||k<1||k>16||new Set(landmarkIds).size!==k||!queries.length)throw Error('invalid grid or landmarks');
 if(!['dense32','adaptive','sparse','auto','online','budgeted'].includes(storage)||!Number.isInteger(cacheEntries)||cacheEntries<0||cacheEntries>65536||!(onlineMaxBytesPerQuery===Infinity||Number.isSafeInteger(onlineMaxBytesPerQuery)&&onlineMaxBytesPerQuery>=0))throw Error('invalid bound storage');
 if(storage==='budgeted'&&(!Number.isSafeInteger(sharedMaxBytes)||sharedMaxBytes<0))throw Error('invalid shared storage budget');
 if(typeof offPathBound!=='boolean')throw Error('invalid off-path option');
 const valid=u=>Number.isInteger(u)&&u>=0&&u<n&&cells[u]===1;
 let bfsRuns=0,bfsVisits=0,landmarkTerms=0,zetaAdds=0;
 function bfs(s){
  if(!valid(s))throw Error('invalid endpoint');
  const d=new Int32Array(n).fill(-1),q=[s];d[s]=0;bfsRuns++;
  for(let i=0;i<q.length;i++){
   const u=q[i],x=u%width;
   for(const v of [x?u-1:-1,x<width-1?u+1:-1,u>=width?u-width:-1,u+width<n?u+width:-1])if(v>=0&&cells[v]&&d[v]<0){d[v]=d[u]+1;q.push(v);}
  }
  bfsVisits+=q.length;return {d,q};
 }
 const ds=landmarkIds.map(l=>bfs(l).d),all=(1<<k)-1;
 const costs=[],tables=[],records=[];let shared=null;
 for(const {s,t} of queries){
  if(!valid(t))throw Error('invalid target');
  const {d,q}=bfs(s),C=d[t];if(C<0)throw Error('unreachable calibration query');
  costs.push(C);const hist=storage==='dense32'?new Uint32Array(1<<k):new Map();
  const goal=offPathBound?bfs(t).d:null;
  if(offPathBound){if(storage==='dense32')hist[0]=C+1;else hist.set(0,C+1);}
  for(const u of q){
   if(offPathBound&&d[u]+goal[u]===C)continue;
   const man=Math.abs(u%width-t%width)+Math.abs(Math.floor(u/width)-Math.floor(t/width));
   if(d[u]+man>=C)continue;
   let rescued=0;
   for(let l=0;l<k;l++){
    const a=ds[l][u],b=ds[l][t];landmarkTerms++;
    if(a>=0&&b>=0&&d[u]+Math.abs(a-b)>=C)rescued|=1<<l;
   }
   if(storage==='dense32')hist[rescued]++;else hist.set(rescued,(hist.get(rescued)??0)+1);
  }
  if(storage==='budgeted'){records.push({hist,pathFloor:C+1});continue;}
  if(storage!=='dense32'){const t=storage==='online'?makeOnlineRescueTable(k,hist,C+1,{cacheEntries,maxBytes:onlineMaxBytesPerQuery}):makeRescueTable(k,hist,C+1,{storage,cacheEntries});zetaAdds+=t.stats.zetaAdds;tables.push(t);continue;}
  // Subset zeta transform: hist[M] becomes sum over R subset M of the original histogram.
  for(let bit=1;bit<=all;bit<<=1)for(let mask=0;mask<=all;mask++)if(mask&bit){hist[mask]+=hist[mask^bit];zetaAdds++;}
  tables.push(hist);
 }
 if(storage==='budgeted'){shared=makeBudgetedRescueTables(k,records,sharedMaxBytes,cacheEntries);tables.push(...shared.tables);records.length=0;zetaAdds=tables.reduce((s,t)=>s+t.stats.zetaAdds,0);}
 function lowerBound(mask,q){
  if(!Number.isInteger(mask)||mask<0||mask>all||!Number.isInteger(q)||q<0||q>=costs.length)throw Error('invalid bound index');
  return storage==='dense32'?Math.max(costs[q]+1,tables[q][all^mask]):tables[q].get(mask);
 }
 const boundTableBytes=tables.reduce((a,t)=>a+(storage==='dense32'?t.byteLength:t.stats.payloadBytes+t.stats.cacheBytes),0);
 const stats={bfsRuns,bfsVisits,landmarkTerms,zetaAdds,boundTableBytes,temporaryLandmarkBytes:ds.reduce((a,t)=>a+t.byteLength,0)};
 if(storage!=='dense32')stats.storage=storage;
 function storageStats(){const current=tables.reduce((a,t)=>a+(storage==='dense32'?t.byteLength:t.stats.payloadBytes+t.stats.cacheBytes),0);return {storage,boundTableBytes:current,...(shared?{shared:shared.snapshot()}:{}),queries:tables.map(t=>storage==='dense32'?{mode:'dense32',payloadBytes:t.byteLength,cacheBytes:0}:{...t.stats})};}
 return {costs,lowerBound,stats,storageStats};
}

function cardinalityLowerBound(mask,remaining,need,qn,floor,unionFloors){
 if(!Number.isInteger(need)||need<0||need>popcount(remaining)||(mask&remaining)||!Number.isInteger(qn)||qn<1||unionFloors.length!==qn)throw Error('invalid cardinality branch');
 const sum=a=>a.reduce((s,v)=>{if(!Number.isSafeInteger(v)||v<0||!Number.isSafeInteger(s+v))throw Error('invalid bound arithmetic');return s+v;},0);
 if(!need||need===popcount(remaining))return sum(unionFloors);
 const top=a=>sum(a.slice().sort((x,y)=>y-x).slice(0,need));
 const base=Array.from({length:qn},(_,q)=>floor(mask,q)),bits=indices(remaining).map(i=>1<<i);
 const gains=bits.map(bit=>base.map((v,q)=>{const d=v-floor(mask|bit,q);if(!Number.isSafeInteger(d)||d<0)throw Error('nonmonotone bound');return d;}));
 const perQuery=sum(base.map((v,q)=>Math.max(unionFloors[q],v-top(gains.map(g=>g[q])))));
 const joint=sum(base)-top(gains.map(sum));
 return Math.max(sum(unionFloors),perQuery,joint);
}

function selectGlobal({n,k,costs,lowerBound,evaluate,order=Array.from({length:n},(_,i)=>i),expansionBudget=Infinity,branchPriority=null,tiePruning=false,branchChoice=null,cardinalityBound=false,splitStrategy='fixed'}){
 if(!Number.isInteger(n)||n<1||n>16||!Number.isInteger(k)||k<1||k>n||!Array.isArray(costs)||!costs.length||costs.some(c=>!Number.isSafeInteger(c)||c<0)||typeof lowerBound!=='function'||typeof evaluate!=='function'||!Array.isArray(order)||order.length!==n||new Set(order).size!==n||order.some(i=>!Number.isInteger(i)||i<0||i>=n)||!(expansionBudget===Infinity||Number.isSafeInteger(expansionBudget)&&expansionBudget>=0))throw Error('invalid selection input');
 if(branchPriority!==null&&typeof branchPriority!=='function'||typeof tiePruning!=='boolean'||branchChoice!==null&&typeof branchChoice!=='function'||branchChoice!==null&&branchPriority!==null)throw Error('invalid branch policy');
 if(typeof cardinalityBound!=='boolean'||!['fixed','strong'].includes(splitStrategy))throw Error('invalid bound strategy');
 const safe=v=>{if(!Number.isSafeInteger(v))throw Error('integer overflow');return v;};
 const qn=costs.length,total=choose(n,k);let best=null,work=0,calls=0,completed=0,pruned=0,branchPruned=0,leafPruned=0,visited=0,boundLookups=0,priorityCalls=0,tiePruned=0,choiceCalls=0,cardinalityCalls=0,cardinalityRaised=0,splitTrials=0,generatedNodes=0;
 function floor(mask,q){const x=lowerBound(mask,q);boundLookups++;if(!Number.isSafeInteger(x)||x<costs[q]+1)throw Error('invalid lower bound');return x;}
 function node(mask,remaining,need){
  generatedNodes++;
  if(need===0)remaining=0;
  else if(need===popcount(remaining)){mask|=remaining;remaining=0;need=0;}
  const floors=costs.map((_,q)=>floor(mask|remaining,q));
  const minMask=mask|indices(remaining).slice(0,need).reduce((m,i)=>m|(1<<i),0);
  const union=safe(floors.reduce((a,b)=>a+b,0));let lb=union;
  if(cardinalityBound&&remaining){cardinalityCalls++;lb=cardinalityLowerBound(mask,remaining,need,qn,floor,floors);if(lb>union)cardinalityRaised++;}
  return {mask,remaining,need,floors,lb,count:choose(popcount(remaining),need),minMask};
 }
 const stack=[node(0,(1<<n)-1,k)];let interrupted=null;
 while(stack.length){
  const a=stack.pop();visited++;
  if(best&&(a.lb>best.objective||tiePruning&&a.lb===best.objective&&a.minMask>best.mask)){if(a.lb===best.objective)tiePruned+=a.count;pruned+=a.count;branchPruned+=a.count;continue;}
  if(a.remaining){
   function split(i){const bit=1<<i,rest=a.remaining^bit,children=[];splitTrials++;
    if(a.need<=popcount(rest))children.push(node(a.mask,rest,a.need));
    if(a.need>0)children.push(node(a.mask|bit,rest,a.need-1));return children;}
   let children=split(order.find(i=>a.remaining&(1<<i)));
   if(splitStrategy==='strong'){
    const candidates=order.filter(i=>a.remaining&(1<<i));
    const quality=c=>[Math.min(...c.map(x=>x.lb)),Math.max(...c.map(x=>x.lb))];
    let q=quality(children);
    for(const i of candidates.slice(1)){const c=split(i),z=quality(c);if(z[0]>q[0]||z[0]===q[0]&&z[1]>q[1]){children=c;q=z;}}
   }
   if(branchChoice&&children.length>1){
    const snapshots=children.map(c=>Object.freeze({mask:c.mask,remaining:c.remaining,need:c.need,lb:c.lb,count:c.count,minMask:c.minMask}));
    choiceCalls++;const pick=branchChoice(Object.freeze(snapshots),best?Object.freeze({...best,indices:Object.freeze([...best.indices])}):null,Object.freeze({work,visitedBranchNodes:visited,choiceCalls}));
    if(pick!==0&&pick!==1)throw Error('invalid branch choice');
    stack.push(children[1-pick],children[pick]);
   }else if(branchPriority&&children.length>1){
    const scored=children.map(c=>{priorityCalls++;const score=branchPriority(Object.freeze({mask:c.mask,remaining:c.remaining,need:c.need,lb:c.lb,count:c.count,minMask:c.minMask}),best?Object.freeze({...best,indices:Object.freeze([...best.indices])}):null);if(!Number.isFinite(score))throw Error('nonfinite branch priority');return {c,score};});
    scored.sort((x,y)=>y.score-x.score||y.c.minMask-x.c.minMask);stack.push(...scored.map(x=>x.c));
   }else stack.push(...children);
   continue;
  }
  const qs=Array.from({length:qn},(_,i)=>i).sort((i,j)=>a.floors[j]-a.floors[i]||i-j);
  const suffix=Array(qn+1).fill(0);for(let z=qn-1;z>=0;z--)suffix[z]=safe(suffix[z+1]+a.floors[qs[z]]);
  const threshold=best?best.objective-(a.mask>best.mask?1:0):Infinity;
  let partial=0,discard=false;
  for(let z=0;z<qn;z++){
   const q=qs[z],lb=safe(partial+suffix[z]);
   if(lb>threshold){discard=true;break;}
   if(work===expansionBudget){interrupted={...a,lb:Math.max(a.lb,lb)};break;}
   const proofLimit=threshold-partial-suffix[z+1],budgetLimit=expansionBudget-work,limit=Math.min(proofLimit,budgetLimit);
   const r=evaluate(a.mask,q,limit);calls++;
   if(!r||!Number.isSafeInteger(r.expanded)||r.expanded<0||r.expanded>limit)throw Error('invalid expansion result');
   work=safe(work+r.expanded);
   if(r.status==='expansion_limit'){
    if(limit===Infinity||r.expanded!==limit||r.cost!==null||!Array.isArray(r.path)||r.path.length)throw Error('invalid capped search');
    const proved=safe(partial+Math.max(a.floors[q],r.expanded+1)+suffix[z+1]);
    if(proved>threshold){discard=true;break;}
    interrupted={...a,lb:Math.max(a.lb,proved)};break;
   }
   if(r.status!=='found'||r.cost!==costs[q]||r.expanded<a.floors[q])throw Error('incompatible planner or bound');
   partial=safe(partial+r.expanded);
  }
  if(interrupted)break;
  if(discard){pruned++;leafPruned++;continue;}
  completed++;
  if(!best||partial<best.objective||partial===best.objective&&a.mask<best.mask)best={mask:a.mask,indices:indices(a.mask),objective:partial};
 }
 const pending=interrupted?[...stack,interrupted]:stack;
 const unresolved=pending.reduce((s,a)=>s+a.count,0);
 if(completed+pruned+unresolved!==total)throw Error('candidate accounting mismatch');
 const certified=unresolved===0;
 if(certified&&!best)throw Error('missing incumbent');
 const globalLowerBound=Math.min(best?.objective??Infinity,...pending.map(a=>a.lb));
 return {certified,best,globalLowerBound,absoluteGap:best?best.objective-globalLowerBound:null,totalCandidates:total,completedCandidates:completed,prunedCandidates:pruned,branchPrunedCandidates:branchPruned,leafPrunedCandidates:leafPruned,unresolvedCandidates:unresolved,work,calls,visitedBranchNodes:visited,boundLookups,priorityCalls,choiceCalls,cardinalityCalls,cardinalityRaised,splitTrials,generatedNodes,tiePrunedCandidates:tiePruned};
}

export {makeGridBranchBounds,selectGlobal,indices,choose,popcount,cardinalityLowerBound,makeRescueTable,makeOnlineRescueTable,makeBudgetedRescueTables};
