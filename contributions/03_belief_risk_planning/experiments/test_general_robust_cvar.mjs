import {writeFileSync} from "node:fs";
import {spatialCVaR,makeGrid,planCVaR} from "../code/general_robust_cvar.mjs";
function oracle(cells,start,goal,lambda,alpha){
 const {ids,nb,upper}=makeGrid(cells),s=ids.get(start),g=ids.get(goal);
 if(s===g)return 0;
 let best=Infinity;const visited=new Set([s]),p=[];
 // Independent discrete tail minimization via threshold formula.
 function score(){const a=p.map(v=>upper[v]);let min=Infinity;for(const eta of a){const v=eta+a.reduce((sum,z)=>sum+Math.max(0,z-eta),0)/((1-alpha)*a.length);min=Math.min(min,v)}return p.length+lambda*min}
 function dfs(v){if(v===g){best=Math.min(best,score());return}for(const u of nb[v])if(!visited.has(u)){visited.add(u);p.push(u);dfs(u);p.pop();visited.delete(u)}}
 dfs(s);return best;
}
function runControls(){
 const tol=1e-8,params=[[0,.9],[1,0],[4,.5],[10,.9],[40,.95],[20,0]],summaries=params.map(([lambda,alpha])=>({lambda,alpha,reachable:0,unreachable:0,certified:0,gaps:0,nonSimpleRelaxations:0,maxGap:0,maxOracleError:0}));
 let examples=[],controls=0;
 function check(cells,start,goal,i){
  const [lambda,alpha]=params[i],s=summaries[i],o=oracle(cells,start,goal,lambda,alpha),r=planCVaR(cells,start,goal,{lambda,alpha});controls++;
  if(!Number.isFinite(o)){if(r.status!=="unreachable")throw Error("Reachability mismatch");s.unreachable++;return}
  if(!(r.lower<=o+tol&&o<=r.upper+tol))throw Error("Oracle outside certificate "+JSON.stringify({o,r,cells,lambda,alpha}));
  if(r.path[0]!==start||r.path.at(-1)!==goal||new Set(r.path).size!==r.path.length)throw Error("Invalid incumbent");
  const lookup=new Map(cells.map(c=>[`${c.x},${c.y}`,c]));
  for(let j=1;j<r.path.length;j++){const a=lookup.get(r.path[j-1]),b=lookup.get(r.path[j]);if(!a||!b||Math.abs(a.x-b.x)+Math.abs(a.y-b.y)!==1)throw Error("Invalid incumbent adjacency")}
  const checkValue=r.path.length-1+lambda*spatialCVaR(r.path.slice(1).map(k=>lookup.get(k).hi),alpha);
  if(Math.abs(checkValue-r.upper)>tol)throw Error("Incumbent cost mismatch");
  s.reachable++;s.nonSimpleRelaxations+=r.relaxedNonSimple;
  if(r.status==="certified_within_1e-8"){s.certified++;s.maxOracleError=Math.max(s.maxOracleError,Math.abs(r.upper-o))}
  else{s.gaps++;s.maxGap=Math.max(s.maxGap,r.upper-r.lower);if(examples.length<3)examples.push({cells,lambda,alpha,oracle:o,result:r})}
 }
 const full=Array.from({length:9},(_,i)=>({x:i%3,y:Math.floor(i/3)}));
 // Every binary risk assignment with all 3x3 cells traversable.
 for(let mask=0;mask<512;mask++){const cells=full.map((c,i)=>({...c,lo:0,hi:mask&(1<<i)?.8:.1}));for(let i=0;i<params.length;i++)check(cells,"0,0","2,2",i)}
 // Every obstacle subset of the seven non-endpoint cells, fixed heterogeneous upper scores.
 for(let mask=0;mask<128;mask++){const cells=full.filter((_,i)=>i===0||i===8||!(mask&(1<<(i-1)))).map(c=>({...c,lo:0,hi:(1+((c.x+3*c.y)*7)%9)/10}));for(let i=0;i<params.length;i++)check(cells,"0,0","2,2",i)}
 if(Math.abs(spatialCVaR([1,.5,0],.5)-5/6)>tol)throw Error("Fractional-tail test failed");
 const sample=full.map((c,i)=>({...c,lo:0,hi:i%2?.1:.9}));
 const limited=planCVaR(sample,"0,0","2,2",{lambda:40,alpha:.5,maxLayerStates:1});
 const opt=oracle(sample,"0,0","2,2",40,.5);
 if(limited.status!=="budget_gap"||limited.lower>opt+tol||limited.upper<opt-tol)throw Error("Budget bound failure");
 const trivial=planCVaR(sample,"0,0","0,0");if(trivial.upper!==0||trivial.path.length!==1)throw Error("Trivial path failure");
 let invalid=0;for(const args of [{alpha:1},{lambda:-1},{maxLayerStates:0}]){try{planCVaR(sample,"0,0","2,2",args)}catch{invalid++}}if(invalid!==3)throw Error("Invalid config accepted");
 return {controls,summaries,gapExamples:examples,extraChecks:6,budgetExample:{oracle:opt,result:limited}};
}
const result=runControls();
if(process.argv[2])writeFileSync(process.argv[2],JSON.stringify(result,null,2)+"\n");else console.log(JSON.stringify(result,null,2));
