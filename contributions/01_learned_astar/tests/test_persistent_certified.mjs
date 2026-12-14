import {createPersistentSession} from '../code/persistent_certified_session.mjs';
function testPersistent(){
 let checks=0,restores=0,rejections=0,activeRestores=0;
 for(let seed=1;seed<=12;seed++){
  const width=9,height=8,cells=Array.from({length:width*height},(_,i)=>+(i<width||i%width===0||((i*71+seed*31+i*i*17)%19)>4)),calibration=[{s:0,t:8},{s:0,t:63},{s:8,t:63}];
  for(const warmMask of [null,7,224]){
   const opts={width,height,cells,calibration,landmarkCount:8,subsetSize:3,warmMask};
   let a=createPersistentSession(opts),b=createPersistentSession(opts);
   for(const cap of [0,1,7,20,50,100,200,500,1000,Infinity]){
    const x=a.advance(cap),y=b.advance(cap);if(JSON.stringify(x)!==JSON.stringify(y))throw Error('restore mismatch');checks++;
    const c=JSON.parse(JSON.stringify(b.exportState()));if(c.state.active?.search)activeRestores++;
    b=createPersistentSession({...opts,checkpoint:c});restores++;if(JSON.stringify(b.snapshot())!==JSON.stringify(y))throw Error('snapshot mismatch');
   }
   const c=b.exportState();try{createPersistentSession({...opts,subsetSize:4,checkpoint:c});throw Error('accepted different problem')}catch(e){if(!String(e).includes('problem mismatch'))throw e;rejections++;}
  }
 }
 return {checks,restores,activeRestores,rejections};
}
console.log(JSON.stringify(testPersistent()));
