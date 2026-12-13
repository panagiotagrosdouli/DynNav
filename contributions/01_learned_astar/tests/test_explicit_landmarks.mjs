import {createPlanner} from '../code/optimal_grid_planner.mjs';
function regression(createPlanner){
 let checks=0;
 for(let mask=0;mask<512;mask++){const g=Array.from({length:9},(_,i)=>(mask>>i)&1),full=createPlanner(3,3,g,{landmarkCount:4,landmarkStorage:"adaptive"});for(const ids of [[],full.landmarkIds.slice(0,2),[...full.landmarkIds].reverse()]){const sub=createPlanner(3,3,g,{landmarkCells:ids,landmarkStorage:"adaptive"}),ix=ids.map(v=>full.landmarkIds.indexOf(v));if(JSON.stringify(sub.landmarkIds)!==JSON.stringify(ids)||sub.metadata.landmarkBytes!==9*ids.length)throw Error("subset memory");for(let s=0;s<9;s++)for(let t=0;t<9;t++){if(JSON.stringify(sub.plan(s,t,{mode:"euclidean"}))!==JSON.stringify(full.plan(s,t,{mode:"euclidean",landmarkIndices:ix})))throw Error("subset regression");checks++;}}}
 for(const bad of [[0,0],[1],[99]]){let failed=false;try{createPlanner(2,1,[1,0],{landmarkCells:bad});}catch{failed=true;}if(!failed)throw Error("invalid accepted");}
 return checks;
}
console.log(JSON.stringify({checks:regression(createPlanner)},null,2));
