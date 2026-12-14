import {rng,mean} from './learned_global_order.mjs';
import {costOf} from './rl_branch_policy.mjs';

function graphContext(X,b,k,useEdges){
 const n=X.length,base=b.costs.reduce((s,v)=>s+v+1,0),all=(1<<n)-1;
 const sum=m=>b.costs.reduce((s,_,q)=>s+b.lowerBound(m,q),0),zero=sum(0),single=X.map((_,i)=>zero-sum(1<<i));
 const edges=X.map((_,i)=>X.map((_,j)=>i===j||!useEdges?0:1+Math.max(0,single[i]+single[j]-(zero-sum((1<<i)|(1<<j))))/base));
 const cache=new Map();let pairTerms=0,featureCalls=0;
 function describe(a){
  const key=a.mask+':'+a.remaining+':'+a.need;
  if(cache.has(key))return cache.get(key);
  const x=X.map((v,i)=>[Math.max(-2,Math.min(2,v[0])),Math.max(-2,Math.min(2,v[6])),i/Math.max(1,n-1),+(!!(a.mask&(1<<i))),+(!!(a.remaining&(1<<i))),+(!(a.mask&(1<<i))&&!(a.remaining&(1<<i)))]);
  const z=x.map((v,i)=>{
   const agg=Array(6).fill(0);let total=0;
   for(let j=0;j<n;j++)if(edges[i][j]){const e=edges[i][j];total+=e;pairTerms++;for(let t=0;t<6;t++)agg[t]+=e*x[j][t];}
   return [...v,...agg.map(u=>total?u/total:0),1];
  });
  const result={z,selected:x.map(v=>v[3]),remaining:x.map(v=>v[4]),extra:[Math.min(4,a.lb/base),a.minMask/all,a.need/k]};
  cache.set(key,result);featureCalls++;return result;
 }
 return {describe,stats:()=>({cachedBranches:cache.size,featureCalls,pairTerms})};
}

function initGraphModel(seed,hidden=6){
 const r=rng(seed),rand=()=>.12*(2*r()-1),d=3*hidden+3;
 return {hidden,W:Array.from({length:hidden},()=>Array.from({length:13},rand)),actor:Array.from({length:d},rand),critic:Array.from({length:d},rand),bias:1.2,valueBias:0};
}

function graphEncode(model,s){
 const H=model.hidden,n=s.z.length,denS=Math.max(1,s.selected.reduce((a,b)=>a+b,0)),denR=Math.max(1,s.remaining.reduce((a,b)=>a+b,0));
 const coeff=s.z.map((_,i)=>[1/n,s.selected[i]/denS,s.remaining[i]/denR]);
 const activations=s.z.map(v=>model.W.map(w=>Math.tanh(w.reduce((a,b,j)=>a+b*v[j],0))));
 const h=Array(3*H).fill(0);
 for(let i=0;i<n;i++)for(let g=0;g<3;g++)for(let j=0;j<H;j++)h[g*H+j]+=coeff[i][g]*activations[i][j];
 return {h:[...h,...s.extra],s,coeff,activations};
}

function graphDecision(model,context,children,best){
 if(children.length!==2)throw Error('expected two children');
 const a=graphEncode(model,context.describe(children[0])),b=graphEncode(model,context.describe(children[1]));
 const diff=b.h.map((v,i)=>v-a.h[i]),avg=b.h.map((v,i)=>(v+a.h[i])/2);
 const logit=model.bias+diff.reduce((s,v,i)=>s+v*model.actor[i],0),value=model.valueBias+avg.reduce((s,v,i)=>s+v*model.critic[i],0);
 const probability=1/(1+Math.exp(-logit));
 if(!Number.isFinite(value)||!Number.isFinite(probability))throw Error('nonfinite graph policy');
 return {a,b,diff,avg,probability,value};
}

function graphEpisode(model,context,random=null){
 const trace=[];let decisions=0,include=0;
 function chooseChild(children,best){
  const f=graphDecision(model,context,children,best),action=random?+(random()<f.probability):+(f.probability>=.5);
  decisions++;include+=action;if(random)trace.push({...f,action});return action;
 }
 return {chooseChild,trace,stats:()=>({decisions,include,encoderCalls:2*decisions})};
}

function updateGraph(model,trace,reward,rate=.035){
 if(!trace.length)return;
 const H=model.hidden,gW=model.W.map(w=>w.map(()=>0)),ga=model.actor.map(()=>0),gc=model.critic.map(()=>0);let gb=0,gv=0;
 function back(enc,dh){
  for(let i=0;i<enc.s.z.length;i++)for(let j=0;j<H;j++){
   let d=0;for(let g=0;g<3;g++)d+=enc.coeff[i][g]*dh[g*H+j];
   d*=1-enc.activations[i][j]**2;
   for(let l=0;l<13;l++)gW[j][l]+=d*enc.s.z[i][l];
  }
 }
 for(const t of trace){
  const adv=reward-t.value,da=adv*(t.action-t.probability),dv=.5*adv;
  gb+=da;gv+=dv;
  for(let j=0;j<ga.length;j++){ga[j]+=da*t.diff[j];gc[j]+=dv*t.avg[j];}
  back(t.a,model.actor.map((w,j)=>-da*w+.5*dv*model.critic[j]));
  back(t.b,model.actor.map((w,j)=>da*w+.5*dv*model.critic[j]));
 }
 const norm=Math.hypot(gb,gv,...ga,...gc,...gW.flat()),scale=Math.min(1,3/Math.max(1e-12,norm));
 const step=(w,g)=>Math.max(-6,Math.min(6,w+rate*scale*g));
 model.bias=step(model.bias,gb);model.valueBias=step(model.valueBias,gv);
 model.actor=model.actor.map((w,j)=>step(w,ga[j]));model.critic=model.critic.map((w,j)=>step(w,gc[j]));model.W=model.W.map((w,j)=>w.map((v,l)=>step(v,gW[j][l])));
}

function trainGraph(fixtures,selectGlobal,seed,epochs,useEdges){
 const model=initGraphModel(seed),random=rng(seed+10000),history=[];let episodes=0,decisions=0;
 const contexts=fixtures.map(({f})=>graphContext(f.X,f.b,f.k,useEdges));
 for(let epoch=0;epoch<epochs;epoch++){
  const rewards=[],works=[];
  for(let i=0;i<fixtures.length;i++){
   const {f,reference}=fixtures[i],ep=graphEpisode(model,contexts[i],random);
   const r=selectGlobal({n:f.n,k:f.k,costs:f.b.costs,lowerBound:f.b.lowerBound,evaluate:f.evaluate,tiePruning:true,branchChoice:ep.chooseChild});
   if(!r.certified||r.best.mask!==reference.best.mask||r.best.objective!==reference.best.objective||r.choiceCalls!==ep.trace.length)throw Error('training invariant');
   const reward=-Math.log(costOf(r)/costOf(reference));
   updateGraph(model,ep.trace,reward);episodes++;decisions+=r.choiceCalls;rewards.push(reward);works.push(r.work);
  }
  history.push({epoch:epoch+1,meanReward:mean(rewards),meanWork:mean(works)});
 }
 return {seed,epochs,useEdges,episodes,decisions,model,history};
}

function graphEnsemble(models,context){
 let decisions=0,include=0;
 return {chooseChild(children,best){const p=mean(models.map(m=>graphDecision(m,context,children,best).probability));const action=+(p>=.5);decisions++;include+=action;return action;},stats:()=>({decisions,include,encoderCalls:2*decisions*models.length,...context.stats()})};
}

export {graphContext,initGraphModel,graphEncode,graphDecision,graphEpisode,updateGraph,trainGraph,graphEnsemble};
