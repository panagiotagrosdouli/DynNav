import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function audit(text){
 const rows=text.trim().split(/\r?\n/).filter(x=>x.trim()&&!x.startsWith('#')).map((line,i)=>{
  const t=line.trim().split(/\s+/);
  if(t.length!==8||!/^\d+\.\d{1,9}$/.test(t[0]))throw Error('invalid row '+(i+1));
  const [s,ns]=t[0].split('.'),v=t.slice(1).map(Number);
  if(v.some(x=>!Number.isFinite(x)))throw Error('nonfinite row');
  return {t:BigInt(s)*1000000000n+BigInt(ns.padEnd(9,'0')),v};
 });
 if(rows.length<2)throw Error('too few poses');
 let dt=[],step=[],qerr=[],total=0;
 for(let i=0;i<rows.length;i++){
  const a=rows[i];qerr.push(Math.abs(Math.hypot(...a.v.slice(3))-1));
  if(i){const b=rows[i-1],d=Number(a.t-b.t)/1e9;if(d<=0)throw Error('nonmonotonic timestamps');
   dt.push(d);const dist=Math.hypot(...a.v.slice(0,3).map((v,j)=>v-b.v[j]));step.push(dist);total+=dist;}
 }
 const q=(a,p)=>[...a].sort((a,b)=>a-b)[Math.floor((a.length-1)*p)];
 const duration=Number(rows.at(-1).t-rows[0].t)/1e9;
 return {poses:rows.length,duration_s:duration,mean_rate_hz:(rows.length-1)/duration,median_dt_s:q(dt,.5),p95_dt_s:q(dt,.95),max_dt_s:Math.max(...dt),path_length_3d_m:total,endpoint_displacement_3d_m:Math.hypot(...rows.at(-1).v.slice(0,3).map((v,j)=>v-rows[0].v[j])),p95_step_m:q(step,.95),max_quaternion_norm_error:Math.max(...qerr),timestamp_order:'strictly_increasing'};
}
const dir=process.argv[2];if(!dir)throw Error('provide pinned source checkout');
const reports=[["gt/anomaly.txt",30715,"50694c4e6932e9af2ffd610178313665c0b313ac"],["gt/building1.txt",1216096,"fdee9bed82d07bc6e0dd0caeb0bbf7e05c1c8c95"],["gt/street1.txt",582818,"ba4271fc2df372dad6722e8b60cbc7946fc82881"]].map(([path,bytes,blob])=>{const b=readFileSync(dir+'/'+path);if(b.length!==bytes||createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==blob)throw Error('source identity mismatch');return {path,bytes,git_blob:blob,...audit(b.toString('utf8'))};});
console.log(JSON.stringify({source:'SJTU-ViSYS/M2DGR-plus',revision:'14ca4511dcad0c31971b716a429c19c38a8fdf21',reports},null,2));
