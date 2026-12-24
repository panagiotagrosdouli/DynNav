import fs from 'node:fs';
import crypto from 'node:crypto';
import {grid} from './plateau_search_core.mjs';
const b=fs.readFileSync(process.argv[2]);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!=='e6dc6aaceb44eaca7b628e59cfff9646ef15205b')throw Error('blob mismatch');
 const scans={};let count=0,used=0;
 for(const line of b.toString().split(/\r?\n/)){
 if(!line.startsWith('ROBOTLASER1 '))continue;
 const a=line.trim().split(/\s+/),n=Number(a[8]),start=Number(a[2]),fov=Number(a[3]),inc=Number(a[4]);
 if(n!==361||Math.abs(start+Math.PI/2)>1e-5||Math.abs(fov-Math.PI)>1e-5||Math.abs(inc-Math.PI/360)>1e-5)throw Error('scan geometry');
 const range=a.slice(9,9+n).map(Number),rem=Number(a[9+n]),off=10+n+rem;
 if(!Number.isInteger(rem)||rem<0||a.length<off+6)throw Error('remission or pose');
 const [x,y,theta]=a.slice(off,off+3).map(Number);
 if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite scan');
 if(count++%3===0)scans[used++]={x,y,theta,range};
 }
 if(count!==1988)throw Error('scan count');
const m=grid(JSON.stringify({map:scans}));process.stdout.write(m.w+' '+m.h+'\n');process.stdout.write(Buffer.from(Array.from(m.g,x=>x?0:255)));