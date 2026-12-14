function rng(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}

function mean(a){return a.reduce((x,y)=>x+y,0)/a.length;}

function orderBy(scores){if(scores.some(x=>!Number.isFinite(x)))throw Error('nonfinite priority');return scores.map((_,i)=>i).sort((a,b)=>scores[b]-scores[a]||a-b);}

function landmarkInputs(pl,b,queries,k){
 const n=pl.landmarkIds.length,all=(1<<n)-1,base=b.costs.reduce((x,y)=>x+y+1,0),sumBound=m=>b.costs.reduce((x,_,q)=>x+b.lowerBound(m,q),0),empty=sumBound(0),full=sumBound(all);
 const data=queries.map(q=>pl.landmarkFeatures(q.s,q.t));
 return Array.from({length:n},(_,i)=>{
  const rows=data.map(x=>x[i]);if(rows.some(x=>x===null))throw Error('landmark outside query component');
  const gaps=rows.map(x=>x[0]);
  return [mean(gaps),Math.min(...gaps),Math.max(...gaps),mean(rows.map(x=>x[1])),mean(rows.map(x=>x[2])),mean(rows.map(x=>x[4]+x[5])),(empty-sumBound(1<<i))/base,(sumBound(all^(1<<i))-full)/base,i/Math.max(1,n-1),k/n];
 });
}

function classicalOrders(X,b){
 const n=X.length,order=Array.from({length:n},(_,i)=>i),greedy=[],sum=m=>b.costs.reduce((s,_,q)=>s+b.lowerBound(m,q),0);
 let mask=0;
 while(greedy.length<n){
  let best=-1,value=Infinity;
  for(let i=0;i<n;i++)if(!(mask&(1<<i))){const v=sum(mask|(1<<i));if(v<value||v===value&&(best<0||X[i][0]>X[best][0])){best=i;value=v;}}
  greedy.push(best);mask|=1<<best;
 }
 return {index:order,gap:orderBy(X.map(x=>x[0])),bound_singleton:orderBy(X.map(x=>x[6])),bound_greedy:greedy};
}

function fitRanker(rows,hidden,seed,epochs=180){
 if(!rows.length||!Number.isInteger(hidden)||hidden<0||!Number.isInteger(epochs)||epochs<1)throw Error('invalid training configuration');
 const D=rows[0].x.length;
 if(rows.some(r=>r.x.length!==D||r.x.some(x=>!Number.isFinite(x))||!Number.isFinite(r.y)))throw Error('invalid training rows');
 const mu=Array.from({length:D},(_,j)=>mean(rows.map(r=>r.x[j]))),sigma=mu.map((m,j)=>Math.max(1e-6,Math.sqrt(mean(rows.map(r=>(r.x[j]-m)**2)))));
 const normalize=x=>x.map((v,j)=>Math.max(-8,Math.min(8,(v-mu[j])/sigma[j])));
 const data=rows.map(r=>({x:normalize(r.x),y:r.y})),rand=rng(seed);
 const W=Array.from({length:hidden},()=>Array.from({length:D+1},()=>.15*(2*rand()-1))),V=Array.from({length:(hidden||D)+1},()=>.15*(2*rand()-1));
 const forward=x=>{const z=hidden?W.map(w=>Math.tanh(w[D]+x.reduce((s,v,j)=>s+v*w[j],0))):x;return {z,p:V.at(-1)+z.reduce((s,v,j)=>s+v*V[j],0)};};
 const loss=()=>mean(data.map(r=>(forward(r.x).p-r.y)**2));
 const initialMSE=loss();
 for(let epoch=0;epoch<epochs;epoch++){
  const gV=V.map(()=>0),gW=W.map(w=>w.map(()=>0));
  for(const {x,y} of data){
   const {z,p}=forward(x),e=2*(p-y)/data.length;
   for(let j=0;j<z.length;j++)gV[j]+=e*z[j];gV[z.length]+=e;
   for(let h=0;h<hidden;h++){const a=e*V[h]*(1-z[h]*z[h]);for(let j=0;j<D;j++)gW[h][j]+=a*x[j];gW[h][D]+=a;}
  }
  const rate=.025;
  for(let j=0;j<V.length;j++)V[j]-=rate*(gV[j]+.001*V[j]);
  for(let h=0;h<hidden;h++)for(let j=0;j<=D;j++)W[h][j]-=rate*(gW[h][j]+.001*W[h][j]);
 }
 const finalMSE=loss();if(!Number.isFinite(finalMSE))throw Error('nonfinite loss');
 return {hidden,seed,epochs,mu,sigma,W,V,initialMSE,finalMSE};
}

function rankPredict(model,x){
 if(x.length!==model.mu.length||x.some(v=>!Number.isFinite(v)))throw Error('invalid feature vector');
 const a=x.map((v,j)=>Math.max(-8,Math.min(8,(v-model.mu[j])/model.sigma[j]))),z=model.hidden?model.W.map(w=>Math.tanh(w.at(-1)+a.reduce((s,v,j)=>s+v*w[j],0))):a;
 const pred=model.V.at(-1)+z.reduce((s,v,j)=>s+v*model.V[j],0);if(!Number.isFinite(pred))throw Error('nonfinite prediction');return pred;
}

function learnedOrders(X,models){return {linear:orderBy(X.map(x=>rankPredict(models.linear,x))),mlp:orderBy(X.map(x=>mean(models.mlp.map(m=>rankPredict(m,x)))))};}

export {rng,mean,landmarkInputs,classicalOrders,fitRanker,rankPredict,learnedOrders};
