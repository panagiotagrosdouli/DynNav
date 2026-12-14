import fs from 'node:fs';
import crypto from 'node:crypto';
import {grid} from './plateau_search_core.mjs';
import {createPersistentSession} from '../code/persistent_certified_session.mjs';
function reconstruct(raw,kind){
  if(kind==='json')return grid(raw);
  const scans={};let count=0,used=0;
  for(const line of raw.split(/\r?\n/)){
   if(kind==='mit'&&!line.startsWith('ROBOTLASER1 ')||kind==='orebro'&&!line.startsWith('FLASER '))continue;
   const a=line.trim().split(/\s+/),n=Number(a[kind==='mit'?8:1]),offset=kind==='mit'?9:2;
   if(n!==(kind==='mit'?361:181))throw Error('scan size');
   if(kind==='mit'&&(Math.abs(Number(a[2])+Math.PI/2)>1e-5||Math.abs(Number(a[3])-Math.PI)>1e-5||Math.abs(Number(a[4])-Math.PI/360)>1e-5))throw Error('scan geometry');
   const range=a.slice(offset,offset+n).map(Number),rem=kind==='mit'?Number(a[offset+n]):0,pos=offset+n+(kind==='mit'?1+rem:0);
   if(!Number.isInteger(rem)||rem<0||a.length<pos+6)throw Error('pose fields');
   const [x,y,theta]=a.slice(pos,pos+3).map(Number);
   if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite');
   if(count++%(kind==='mit'?3:1)===0)scans[used++]={x,y,theta,range};
  }
  if(count!==(kind==='mit'?1988:237))throw Error('scan count');
  return grid(JSON.stringify({map:scans}));
 }


function studyPersistent(data){
 const prior=JSON.parse(data[2]),sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(data[i],i?'orebro':'mit'),ref=prior.sites[i],groups=[];
  if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity');
  for(const g of ref.groups){
   const warmMask=g.pool[g.runs.full.index].reduce((s,i)=>s|(1<<i),0),opts={width:m.w,height:m.h,cells:m.g,calibration:ref.calibration,subsetSize:g.k,warmMask};
   let s=createPersistentSession(opts);const curve=[];
   for(const budget of [150000,300000,600000,1200000]){
    const v=s.advance(budget),raw=JSON.stringify(s.exportState());s=createPersistentSession({...opts,checkpoint:JSON.parse(raw)});
    if(JSON.stringify(v)!==JSON.stringify(s.snapshot()))throw Error('restore discrepancy');
    curve.push({budget,...v,checkpointCharacters:raw.length,activeSearch:JSON.parse(raw).state.active?.search!==null&&!!JSON.parse(raw).state.active?.search});
   }
   const one=createPersistentSession(opts).advance(1200000),last=curve.at(-1);
   for(const key of ['best','globalLowerBound','work','calls','unresolvedCandidates','certified'])if(JSON.stringify(one[key])!==JSON.stringify(last[key]))throw Error('one shot mismatch '+key);
   groups.push({k:g.k,curve});
  }
  sites.push({site:ref.site,map:m.summary,groups});
 }
 return {status:'recorded_checkpoint_roundtrip_isolated_js',sites};
}
const args=process.argv.slice(2);if(args.length!==3)throw Error('usage: MIT.log orebro.log ngco.json');const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","bd13035653bf0644ed1802c18a4d4eb234a184df"];
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});console.log(JSON.stringify(studyPersistent(data),null,2));
