// Node.js offline replay. Run: node eval_mrclam_ranges.cjs /path/to/MRCLAM_Dataset1
const fs=require("node:fs"); const path=require("node:path"); const crypto=require("node:crypto");
function analyze(inputs) {
  const rows=s=>s.split(/\r?\n/).map(x=>x.trim()).filter(x=>x&&!x.startsWith("#")).map(x=>x.split(/\s+/).map(Number));
  if (!Array.isArray(inputs) || inputs.length !== 6) throw Error("Expected barcode map and five robot logs");
  const map=new Map(), ids=new Set();
  for (const row of rows(inputs[0])) {
    const [id, barcode] = row;
    if (row.length !== 2 || !row.every(Number.isSafeInteger) || id <= 0 || barcode <= 0 || map.has(barcode) || ids.has(id)) throw Error("Invalid or duplicate barcode mapping");
    map.set(barcode,id); ids.add(id);
  }
  if (![1,2,3,4,5].every(id => ids.has(id))) throw Error("Missing robot barcode mapping");
  const validRow = row => row.length === 4 && row.every(Number.isFinite) && Number.isSafeInteger(row[1]) && row[2] >= 0;
  const logs=inputs.slice(1).map(rows);
  const validLogs=logs.map(log=>log.filter(validRow));
  if (validLogs.some(log=>!log.length)) throw Error("No valid measurements for robot");
  const start=Math.min(...validLogs.map(l=>l[0][0])), end=Math.max(...validLogs.map(l=>l.at(-1)[0])), split=(start+end)/2;
  const pairs={};const audit=[];let total=0,inter=0;
  for(let i=0;i<logs.length;i++){let invalid=0,landmark=0,self=0,robot=0,unknown=0;let previous=-Infinity;for(const row of logs[i]){total++;if(!validRow(row)) {invalid++;continue;}const [t,barcode,range]=row;if(t<previous)throw Error("Non-monotone input");previous=t;const id=map.get(barcode);if(id===undefined){unknown++;continue;}if(id>5){landmark++;continue;}if(id===i+1){self++;continue;}robot++;inter++;const key=`${i+1}->${id}`;(pairs[key]??=[]).push([t,range]);}audit.push({observer:i+1,rows:logs[i].length,invalid,unknown,landmark,self,inter_robot:robot});}
  const median=a=>{const b=[...a].sort((x,y)=>x-y);return b.length%2?b[(b.length-1)/2]:(b[b.length/2-1]+b[b.length/2])/2};
  let n=0,ePrev=0,eMedian=0,near05=0,near10=0,min=Infinity;const pair_results={};
  for(const key of Object.keys(pairs).sort()){const v=pairs[key];const train=v.filter(x=>x[0]<split),test=v.filter(x=>x[0]>=split);const ranges=v.map(x=>x[1]);const mn=Math.min(...ranges), close05=ranges.filter(x=>x<0.5).length,close10=ranges.filter(x=>x<1).length;near05+=close05;near10+=close10;min=Math.min(min,mn);
  let p=0,q=0,k=0;const baseline=train.length?median(train.map(x=>x[1])):null;let prev=train.at(-1)??null;for(const x of test){if(baseline!==null&&prev&&prev[0]<x[0]){p+=Math.abs(x[1]-prev[1]);q+=Math.abs(x[1]-baseline);k++;}prev=x;}
  n+=k;ePrev+=p;eMedian+=q;pair_results[key]={observations:v.length,train:train.length,test:test.length,scored:k,min_range_m:mn,below_0_5m:close05,below_1m:close10,previous_mae_m:k?p/k:null,training_median_mae_m:k?q/k:null};}
  if (!inter) throw Error("No inter-robot measurements");
  return {start_s:start,end_s:end,split_s:split,total_rows:total,inter_robot_rows:inter,directed_pairs:Object.keys(pairs).length,min_observed_range_m:min,below_0_5m:near05,below_1m:near10,scored_rows:n,previous_mae_m:n?ePrev/n:null,training_median_mae_m:n?eMedian/n:null,per_robot:audit,per_pair:pair_results};
}
const files=[{"path":"Barcodes.dat","git_blob":"3b4c2f710b2d7894db83dd95fef2abf9e2440632","ascii_length":404},{"path":"Robot1_Measurement.dat","git_blob":"8d26fbe13e8b17c22a13b95f4e6638a8e4505b95","ascii_length":229138},{"path":"Robot2_Measurement.dat","git_blob":"1fb2b8f2ab405a52c40c632ec2d650b71eda7a09","ascii_length":268178},{"path":"Robot3_Measurement.dat","git_blob":"43a62f12ec2b11cf5711c5e97678bb280c91321d","ascii_length":349898},{"path":"Robot4_Measurement.dat","git_blob":"3856cc75b1dbb4c73554d695793b35efc84f1581","ascii_length":159858},{"path":"Robot5_Measurement.dat","git_blob":"f92591298b1ebe0f4d7677115ed09a312cdb0225","ascii_length":351898}];
module.exports = {analyze};
if (require.main === module) {
const dir=process.argv[2];if(!dir)throw Error("Provide original source directory");
const inputs=files.map(f=>{const b=fs.readFileSync(path.join(dir,f.path));const sha=crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");if(sha!==f.git_blob)throw Error("Source blob mismatch: "+f.path);return b.toString("utf8");});
console.log(JSON.stringify(analyze(inputs),null,2));
}
