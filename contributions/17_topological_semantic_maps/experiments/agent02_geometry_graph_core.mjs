// C17 geometry-only edge prediction; never grants navigation authorization.
export function graph(input) {
  const rows=input.rows;
  if(!Array.isArray(rows)||rows.length<4||rows.length>1000)throw Error('invalid graph size');
  for(const row of rows) {
    if(!row||typeof row.included!=='boolean'||!Array.isArray(row.pose)||row.pose.length!==16||!row.pose.every(Number.isFinite)||
        !Array.isArray(row.unobstructed)||row.unobstructed.length!==rows.length||!row.unobstructed.every(x=>typeof x==='boolean'))
      throw Error('invalid graph row');
  }
  const active=rows.map((r,i)=>r.included?i:-1).filter(i=>i>=0);
  if(active.length<4)throw Error('too few included viewpoints');
  const points=active.map(i=>[rows[i].pose[3],rows[i].pose[7],rows[i].pose[11]]);
  const n=points.length;
  const dist=points.map(a=>points.map(b=>Math.hypot(...a.map((x,k)=>x-b[k]))));
  if(dist.some((row,i)=>row.some((v,j)=>!Number.isFinite(v)||(i!==j&&v<=1e-8))))throw Error('invalid/coincident viewpoint coordinates');
  const order=dist.map((row,i)=>row.map((v,j)=>({v,j})).filter(x=>x.j!==i).sort((a,b)=>a.v-b.v||a.j-b.j));
  const scale=order.map(row=>row[1].v);
  const ranks=order.map(row=>{const out=Array(n).fill(0);row.forEach((v,i)=>out[v.j]=i+1);return out;});
  const pairs=[];
  for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
    const a=active[i],b=active[j],d=dist[i][j],dz=Math.abs(points[i][2]-points[j][2]);
    if(rows[a].unobstructed[b]!==rows[b].unobstructed[a])throw Error('asymmetric included adjacency');
    const ratioA=d/scale[i],ratioB=d/scale[j],ra=ranks[i][j],rb=ranks[j][i];
    pairs.push({i,j,d,y:+rows[a].unobstructed[b],
      distance:[Math.log1p(d)],
      geometry:[Math.log1p(d),Math.log1p(dz),Math.log1p(Math.min(ratioA,ratioB)),Math.log1p(Math.max(ratioA,ratioB)),Math.log1p(Math.min(ra,rb)),Math.log1p(Math.max(ra,rb))]});
  }
  const positive=pairs.reduce((s,p)=>s+p.y,0);
  if(!positive||positive===pairs.length)throw Error('both reference edge classes required');
  return {path:input.path,n,pairs,positive};
}

const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
const sigmoid=z=>1/(1+Math.exp(-Math.max(-40,Math.min(40,z))));
export function fit(graphs,key) {
  if(!Array.isArray(graphs)||!graphs.length||!['distance','geometry'].includes(key))throw Error('invalid training inputs');
  const dim=graphs[0].pairs[0][key].length,ng=graphs.length;
  // Each building contributes the same total weight, irrespective of size.
  const rows=graphs.flatMap(g=>g.pairs.map(p=>({x:p[key],y:p.y,w:1/(ng*g.pairs.length)})));
  const mu=Array.from({length:dim},(_,j)=>rows.reduce((s,r)=>s+r.w*r.x[j],0));
  const sd=mu.map((m,j)=>Math.max(1e-8,Math.sqrt(rows.reduce((s,r)=>s+r.w*(r.x[j]-m)**2,0))));
  const x=rows.map(r=>[1,...r.x.map((v,j)=>(v-mu[j])/sd[j])]),weights=Array(dim+1).fill(0);
  const z=(v)=>v.reduce((s,a,j)=>s+a*weights[j],0);
  const loss=()=>rows.reduce((s,r,i)=>{const a=z(x[i]);return s+r.w*(Math.max(0,a)-r.y*a+Math.log1p(Math.exp(-Math.abs(a))));},0)+.005*weights.slice(1).reduce((s,w)=>s+w*w,0);
  const initial_loss=loss();
  for(let epoch=0;epoch<160;epoch++){
    const grad=Array(dim+1).fill(0);
    for(let i=0;i<rows.length;i++){const e=rows[i].w*(sigmoid(z(x[i]))-rows[i].y);for(let j=0;j<=dim;j++)grad[j]+=e*x[i][j];}
    for(let j=0;j<=dim;j++)weights[j]-=.3*(grad[j]+(j?.01*weights[j]:0));
  }
  const final_loss=loss();
  if(!weights.every(Number.isFinite)||!Number.isFinite(final_loss)||final_loss>=initial_loss)throw Error('training did not improve');
  return {key,mu,sd,weights,initial_loss,final_loss,epochs:160,learning_rate:.3,l2:.01,training_buildings:graphs.map(g=>g.path)};
}

export function probability(model,pair){
  return sigmoid(model.weights[0]+pair[model.key].reduce((s,v,j)=>s+(v-model.mu[j])/model.sd[j]*model.weights[j+1],0));
}

function confusion(g,pred){
  let tp=0,fp=0,fn=0,tn=0;
  g.pairs.forEach((p,i)=>{if(pred[i]){if(p.y)tp++;else fp++;}else if(p.y)fn++;else tn++;});
  return {tp,fp,fn,tn,precision:tp+fp?tp/(tp+fp):0,recall:tp+fn?tp/(tp+fn):0,f1:2*tp/(2*tp+fp+fn)};
}

export function calibrate(graphs,models){
  if(graphs.length<1)throw Error('empty calibration set');
  const scan=(values,predict)=>values.map(value=>({value,macro_f1:mean(graphs.map(g=>confusion(g,predict(g,value)).f1))}));
  const select=rows=>rows.reduce((a,b)=>b.macro_f1>a.macro_f1?b:a);
  const radii=scan([.5,1,1.5,2,2.5,3,3.5,4,4.5,5,6,8],(g,t)=>g.pairs.map(p=>p.d<=t));
  const thresholds=Object.fromEntries(Object.entries(models).map(([name,model])=>[name,scan(Array.from({length:19},(_,i)=>(i+1)/20),(g,t)=>g.pairs.map(p=>probability(model,p)>=t))]));
  return {buildings:graphs.map(g=>g.path),radii,thresholds,selected_radius_m:select(radii).value,selected_thresholds:Object.fromEntries(Object.entries(thresholds).map(([k,v])=>[k,select(v).value]))};
}

function bfs(adj,start){
  const dist=Array(adj.length).fill(-1),q=[start];dist[start]=0;
  for(let k=0;k<q.length;k++){const a=q[k];for(const b of adj[a])if(dist[b]===-1){dist[b]=dist[a]+1;q.push(b);}}
  return dist;
}
function adjacency(g,pred){
  const a=Array.from({length:g.n},()=>[]);
  g.pairs.forEach((p,i)=>{if(pred[i]){a[p.i].push(p.j);a[p.j].push(p.i);}});
  return a;
}
function pathMetrics(g,reference,predicted){
  let trueReachable=0,predReachable=0,missing=0,spurious=0,shorter=0,longer=0,equal=0;
  for(let i=0;i<g.n;i++){
    const a=bfs(reference,i),b=bfs(predicted,i);
    for(let j=i+1;j<g.n;j++){
      if(a[j]>=0)trueReachable++;
      if(b[j]>=0)predReachable++;
      if(a[j]>=0&&b[j]<0)missing++;
      else if(a[j]<0&&b[j]>=0)spurious++;
      else if(a[j]>=0&&b[j]>=0){if(b[j]<a[j])shorter++;else if(b[j]>a[j])longer++;else equal++;}
    }
  }
  if(missing+shorter+longer+equal!==trueReachable||spurious+shorter+longer+equal!==predReachable)throw Error('path accounting');
  return {reference_reachable_pairs:trueReachable,predicted_reachable_pairs:predReachable,missing_reachable_pairs:missing,spurious_reachable_pairs:spurious,shorter_hop_pairs:shorter,longer_hop_pairs:longer,equal_hop_pairs:equal};
}
function averagePrecision(g,scores){
  const order=g.pairs.map((p,i)=>({s:scores[i],y:p.y})).sort((a,b)=>b.s-a.s);
  let tp=0,n=0,ap=0;
  for(let i=0;i<order.length;){
    let j=i,positive=0;while(j<order.length&&order[j].s===order[i].s){positive+=order[j].y;j++;}
    tp+=positive;n+=j-i;ap+=positive/g.positive*tp/n;i=j;
  }
  return ap;
}
export function score(g,models,calibration){
  const methods={
    fixed_2m:{pred:g.pairs.map(p=>p.d<=2),ranking:g.pairs.map(p=>-p.d)},
    historical_2_5m:{pred:g.pairs.map(p=>p.d<=2.5),ranking:g.pairs.map(p=>-p.d)},
    calibrated_radius:{pred:g.pairs.map(p=>p.d<=calibration.selected_radius_m),ranking:g.pairs.map(p=>-p.d)}
  };
  for(const [name,model] of Object.entries(models)){
    const probabilities=g.pairs.map(p=>probability(model,p));
    if(probabilities.some(p=>!Number.isFinite(p)||p<0||p>1))throw Error('invalid probability');
    methods[name]={pred:probabilities.map(p=>p>=calibration.selected_thresholds[name]),ranking:probabilities,probabilities};
  }
  const reference=adjacency(g,g.pairs.map(p=>p.y));
  const metrics={};
  for(const [name,m] of Object.entries(methods)){
    const paths=pathMetrics(g,reference,adjacency(g,m.pred));
    metrics[name]={...confusion(g,m.pred),average_precision:averagePrecision(g,m.ranking),
      brier:m.probabilities?mean(g.pairs.map((p,i)=>(p.y-m.probabilities[i])**2)):null,
      ...paths};
  }
  return {path:g.path,viewpoints:g.n,reference_edges:g.positive,unordered_pairs:g.pairs.length,metrics};
}
export function summarize(rows){
  if(!rows.length)throw Error('empty test set');
  return Object.fromEntries(Object.keys(rows[0].metrics).map(name=>{
    const a=rows.map(r=>r.metrics[name]),sum=k=>a.reduce((s,v)=>s+v[k],0);
    return [name,{macro_f1:mean(a.map(v=>v.f1)),macro_precision:mean(a.map(v=>v.precision)),macro_recall:mean(a.map(v=>v.recall)),
      macro_average_precision:mean(a.map(v=>v.average_precision)),macro_brier:a[0].brier===null?null:mean(a.map(v=>v.brier)),
      tp:sum('tp'),fp:sum('fp'),fn:sum('fn'),tn:sum('tn'),
      reference_reachable_pairs:sum('reference_reachable_pairs'),predicted_reachable_pairs:sum('predicted_reachable_pairs'),
      missing_reachable_pairs:sum('missing_reachable_pairs'),spurious_reachable_pairs:sum('spurious_reachable_pairs'),
      shorter_hop_pairs:sum('shorter_hop_pairs'),longer_hop_pairs:sum('longer_hop_pairs'),equal_hop_pairs:sum('equal_hop_pairs')}];
  }));
}
