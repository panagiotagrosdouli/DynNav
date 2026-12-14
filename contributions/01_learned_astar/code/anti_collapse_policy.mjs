import {rng,mean} from './learned_global_order.mjs';
import {costOf} from './rl_branch_policy.mjs';
import {graphContext,initGraphModel,graphDecision} from './graph_actor_critic.mjs';

function entropy(p){const q=Math.max(1e-12,Math.min(1-1e-12,p));return -q*Math.log(q)-(1-q)*Math.log(1-q);}

function antiEpisode(models,ctx,random=null,train=false){
 const trace=[];let decisions=0,include=0,H=0;
 function chooseChild(children,best,telemetry){
  const outputs=models.map(m=>graphDecision(m,ctx,children,best)),p=mean(outputs.map(f=>f.probability));
  const action=random?+(random()<p):+(p>=.5);decisions++;include+=action;H+=entropy(p);
  if(train){if(models.length!==1||!telemetry)throw Error('training telemetry');trace.push({...outputs[0],action,cost:costOf(telemetry)});}
  return action;
 }
 return {chooseChild,trace,stats:()=>({decisions,include,meanEntropy:decisions?H/decisions:null,encoderCalls:2*decisions*models.length,...ctx.stats()})};
}

function antiUpdate(model,trace,terminal,reference,{beta=0,stepReward=false,rate=.035}={}){
 if(!trace.length)return;
 if(!(reference>0)||terminal<trace.at(-1).cost||trace.some((t,i)=>i&&t.cost<trace[i-1].cost))throw Error('invalid work trace');
 const H=model.hidden,gW=model.W.map(w=>w.map(()=>0)),ga=model.actor.map(()=>0),gc=model.critic.map(()=>0);let gb=0,gv=0;
 function back(enc,dh){
  for(let i=0;i<enc.s.z.length;i++)for(let j=0;j<H;j++){
   let d=0;for(let g=0;g<3;g++)d+=enc.coeff[i][g]*dh[g*H+j];
   d*=1-enc.activations[i][j]**2;
   for(let l=0;l<13;l++)gW[j][l]+=d*enc.s.z[i][l];
  }
 }
 for(const t of trace){
  const target=-(terminal-(stepReward?t.cost:trace[0].cost))/reference;
  const adv=target-t.value,p=Math.max(1e-12,Math.min(1-1e-12,t.probability));
  // dH/dlogit; direct local entropy bonus, not future entropy return.
  const da=adv*(t.action-t.probability)+beta*p*(1-p)*Math.log((1-p)/p),dv=.5*adv;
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

function trainAnti(fixtures,selectGlobal,seed,epochs,config){
 const model=initGraphModel(seed);model.bias=0;
 const random=rng(seed+20000),history=[];let episodes=0,decisions=0;
 const contexts=fixtures.map(({f})=>graphContext(f.X,f.b,f.k,true));
 for(let epoch=0;epoch<epochs;epoch++){
  const work=[],ratios=[];let inc=0,choices=0,ent=0;
  for(let i=0;i<fixtures.length;i++){
   const {f,reference}=fixtures[i],ep=antiEpisode([model],contexts[i],random,true);
   const r=selectGlobal({n:f.n,k:f.k,costs:f.b.costs,lowerBound:f.b.lowerBound,evaluate:f.evaluate,tiePruning:true,branchChoice:ep.chooseChild});
   if(!r.certified||r.best.mask!==reference.best.mask||r.best.objective!==reference.best.objective||r.choiceCalls!==ep.trace.length)throw Error('training certificate');
   antiUpdate(model,ep.trace,costOf(r),costOf(reference),config);
   const s=ep.stats();inc+=s.include;choices+=s.decisions;ent+=(s.meanEntropy??0)*s.decisions;
   work.push(r.work);ratios.push(costOf(r)/costOf(reference));episodes++;decisions+=s.decisions;
  }
  history.push({epoch:epoch+1,meanWork:mean(work),meanCostRatio:mean(ratios),includeRate:choices?inc/choices:null,meanEntropy:choices?ent/choices:null});
 }
 return {seed,epochs,config,episodes,decisions,model,history};
}

export {entropy,antiEpisode,antiUpdate,trainAnti};
