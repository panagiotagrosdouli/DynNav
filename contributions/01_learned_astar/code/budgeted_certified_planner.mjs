import {createPlanner} from './optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices} from './global_certified_landmarks.mjs';

function createBudgetedCertifiedPlanner(width,height,cells,calibration,{landmarkCount=16,subsetSize=4,sharedMaxBytes,cacheEntries=64,expansionBudget=Infinity}={}){
 const planner=createPlanner(width,height,cells,{landmarkCount,landmarkStorage:'adaptive'});
 const ids=planner.landmarkIds,n=ids.length;
 const bounds=makeGridBranchBounds(width,height,cells,ids,calibration,{storage:'budgeted',sharedMaxBytes,cacheEntries});
 const selection=selectGlobal({n,k:subsetSize,costs:bounds.costs,lowerBound:bounds.lowerBound,tiePruning:true,expansionBudget,evaluate:(mask,q,limit)=>planner.plan(calibration[q].s,calibration[q].t,{mode:'euclidean',landmarkIndices:indices(mask),expansionLimit:limit})});
 const chosen=selection.certified?[...selection.best.indices]:ids.map((_,i)=>i);
 return {selection,landmarkIds:[...ids],selectedIndices:[...chosen],fallback:!selection.certified,landmarkBytes:planner.metadata.landmarkBytes,storageStats:bounds.storageStats,plan:(s,t)=>planner.plan(s,t,{mode:'euclidean',landmarkIndices:chosen})};
}

export {createBudgetedCertifiedPlanner};
