// Optional C04-C05 offline distance/coverage policy; not actuator commands.
function policy(nominal,optimistic,strict,budget=1.25){
 if(!Number.isFinite(budget)||budget<1||!Number.isSafeInteger(nominal)||nominal<=0)throw Error("invalid policy configuration");
 for(const d of [optimistic,strict])if(d!==null&&(!Number.isSafeInteger(d)||d<nominal))throw Error("invalid distance");
 if(strict!==null&&(optimistic===null||strict<optimistic))throw Error("non-nested graphs");
 if(optimistic===null||optimistic>budget*nominal)return "HOLD";
 if(strict===null||strict>budget*nominal)return "CAUTION";
 return "NORMAL";
}
function transition(previous,desired,recoverySamples=2){
 if(!Number.isSafeInteger(recoverySamples)||recoverySamples<1||!["NORMAL","CAUTION","HOLD"].includes(desired)||!["NORMAL","CAUTION","HOLD"].includes(previous.state)||!Number.isSafeInteger(previous.streak)||previous.streak<0)throw Error("invalid state");
 const rank={NORMAL:0,CAUTION:1,HOLD:2};
 if(rank[desired]>=rank[previous.state])return {state:desired,streak:0,target:null};
 const streak=previous.target===desired?previous.streak+1:1;
 return streak>=recoverySamples?{state:desired,streak:0,target:null}:{state:previous.state,streak,target:desired};
}
export {policy,transition};
