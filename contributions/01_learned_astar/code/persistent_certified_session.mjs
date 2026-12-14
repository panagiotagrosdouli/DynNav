import {createPlanner} from './optimal_grid_planner.mjs';
import {makeGridBranchBounds,indices} from './global_certified_landmarks.mjs';
import {createAnytimeSelector} from './anytime_certified_selector.mjs';
function createPersistentSession({width,height,cells,calibration,landmarkCount=16,subsetSize=4,warmMask=null,sharedMaxBytes=32768,checkpoint=null}){
 const problem={version:1,width,height,cells:Array.from(cells),calibration:calibration.map(q=>({s:q.s,t:q.t})),landmarkCount,subsetSize,warmMask,sharedMaxBytes};
 const p=createPlanner(width,height,problem.cells,{landmarkCount,landmarkStorage:'adaptive'}),b=makeGridBranchBounds(width,height,problem.cells,p.landmarkIds,problem.calibration,{storage:'budgeted',sharedMaxBytes});
 if(checkpoint!==null&&JSON.stringify(checkpoint.problem)!==JSON.stringify(problem))throw Error('checkpoint problem mismatch');
 const session=createAnytimeSelector({n:p.landmarkIds.length,k:subsetSize,costs:b.costs,lowerBound:b.lowerBound,warmMask,checkpoint:checkpoint?.state??null,startSearch:(mask,q,state=null)=>p.startPlan(problem.calibration[q].s,problem.calibration[q].t,{mode:'euclidean',landmarkIndices:indices(mask),checkpoint:state})});
 return {advance:session.advance,snapshot:session.snapshot,exportState:()=>({problem:JSON.parse(JSON.stringify(problem)),state:session.exportState()}),storageStats:b.storageStats};
}
export {createPersistentSession};
