import {makeGridBranchBounds} from './global_certified_landmarks.mjs';
function makeCombinedBounds(w,h,g,ids,queries,{cap=32768}={}){
 const a=makeGridBranchBounds(w,h,g,ids,queries,{storage:'budgeted',sharedMaxBytes:cap});
 const b=makeGridBranchBounds(w,h,g,ids,queries,{storage:'budgeted',sharedMaxBytes:cap,offPathBound:true});
 return {costs:a.costs,lowerBound:(m,q)=>Math.max(a.lowerBound(m,q),b.lowerBound(m,q)),original:a,off:b};
}
export {makeCombinedBounds};
