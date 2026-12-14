import fs from 'node:fs';
import { createHash } from 'node:crypto';
import { grid } from './plateau_search_core.mjs';
const pins=['377161a5cec7cdb59786646d859eb4b49c02c2fa','6f051306ca4e94a9c46a889685f1e8d48b96fa52','a9a1afba6142cc13318b95f770ac31ddde5309d4'];
const files=process.argv.slice(2);
if(files.length!==3)throw Error('usage: node prepare_native_orebro.mjs <raw.log> <models.json> <reference.json>');
const [raw,model,reference]=files.map((f,i)=>{const b=fs.readFileSync(f);if(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('source identity mismatch');return b.toString('utf8');});
const scans={};let count=0;
for(const line of raw.split(/\r?\n/)){if(!line.startsWith('FLASER '))continue;const a=line.trim().split(/\s+/),n=Number(a[1]);if(n!==181)throw Error('scan shape');const range=a.slice(2,2+n).map(Number),[x,y,theta]=a.slice(2+n,5+n).map(Number);scans[count++]={x,y,theta,range};}
const m=grid(JSON.stringify({map:scans})),r=JSON.parse(reference),models=JSON.parse(model);
if(JSON.stringify(m.summary)!==JSON.stringify(r.map))throw Error('map drift');
let runs=[],v=0,num=0;
for(let x of m.g){if(x===v)num++;else{runs.push(num);num=1;v=x;}}runs.push(num);
const buf=[];for(let x of runs){while(x>=128){buf.push((x&127)|128);x>>=7;}buf.push(x);}
let weights=models.folds.flatMap(f=>{let {A,B}=f.budgets.find(b=>b.k===16).model;return [...A.flat(),...B]});
const wb=Buffer.alloc(weights.length*8);weights.forEach((v,i)=>wb.writeDoubleLE(v,i*8));const tb=Buffer.alloc(r.trials.length*6);r.trials.forEach((row,i)=>{tb.writeUInt16LE(row.s,i*6);tb.writeUInt16LE(row.t,i*6+2);tb.writeUInt16LE(row.cost,i*6+4);});
const actual=[m.g,wb,tb].map(b=>createHash('sha256').update(b).digest('hex'));
const expected=['411cc2a8f1efbb8f15122f50773e7e8b33bd44bbc5e4d978ac1684c18ca58f3d','2bf535bfbf2c1ece837a54f5223002bc63b4c00f80f9f83073a8f49da4a783f2','b1730dc9647be869fa763471e91f8ee8870b9ce169f8c1191e0def567f0e2875'];
if(actual.some((v,i)=>v!==expected[i]))throw Error('derived fixture SHA-256 mismatch');
function fnv(bytes){let h=2166136261;for(let x of bytes)h=Math.imul(h^x,16777619)>>>0;return h.toString(16).padStart(8,'0');}
console.log(JSON.stringify({w:m.w,h:m.h,mapfnv:fnv(m.g),weightsfnv:fnv(wb),tasksfnv:fnv(tb),rankers:models.folds.map(f=>f.train_site),runs:Buffer.from(buf).toString('base64'),weights:wb.toString('base64'),tasks:tb.toString('base64')}));
