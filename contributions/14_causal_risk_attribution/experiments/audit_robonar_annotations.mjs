// RoboNar, Wang et al., CC BY 4.0. Derived numeric transcription, not raw dataset.
import fs from 'node:fs';
const metadata={
  "contribution": "C14",
  "date": "2026-12-10",
  "evidence_class": "exploratory_observational_annotation_audit_not_causal_validation",
  "source": "https://huggingface.co/datasets/robonar/robonar/blob/94a16bbea48bfacf8f0c9d0735a93f9e269db6cf/annotations.json",
  "paper": "https://proceedings.mlr.press/v270/wang25g.html",
  "license": "CC BY 4.0",
  "authors": "Wang et al., I Can Tell What I am Doing: Toward Real-World Natural Language Grounding of Robot Experiences",
  "transcription": "Manually extracted task/day and ordered failure timestamps from complete 669-line web rendering; raw download failed DNS, no source byte hash verified. No narrative text redistributed. Empty array means no annotation, not verified success. Source card reports 70 demos/76 failures; visible JSON covers 65/71, with no laundry episodes.",
  "limitations": [
    "No causal intervention/outcome pairs, no duration or sensor inputs",
    "Same robot; task and collection day confounded; prior predicts annotation presence only",
    "Seven leave-one-day-out folds; Laplace smoothing alpha=1; fallback to global prior for unseen tasks; exploratory, not prospective",
    "Timestamp 0;29 normalized to 29 seconds; verify against primary file",
    "Original C14 SCM not executed; standalone CLI and CI not independently verified"
  ]
};
const groups=[
  [
    "cup",
    "2024-05-15",
    [
      "1:48",
      "1:34",
      "",
      "",
      "",
      "0:42 2:33",
      "1:42",
      "",
      "1:23",
      "1:46"
    ]
  ],
  [
    "cup",
    "2024-05-16",
    [
      "1:13 2:45",
      "1:31",
      "1:43",
      "1:54",
      "1:38",
      "0:43 2:23",
      "",
      "1:09",
      "1:14",
      "0:45 2:40",
      "1:12",
      "",
      "1:12",
      "0:45 1:57",
      "",
      "1:13",
      "0:51"
    ]
  ],
  [
    "cup",
    "2024-05-20",
    [
      "2:58",
      "1:48 4:18",
      "1:00 3:23",
      "1:50",
      "1:43"
    ]
  ],
  [
    "microwave",
    "2024-05-21",
    [
      "2:51",
      "2:30",
      "2:27 3:45"
    ]
  ],
  [
    "microwave",
    "2024-05-22",
    [
      "3:01",
      "3:00",
      "2:57",
      "3:05",
      "0:53 3:23",
      "2:00 3:25 4:59",
      "2:58"
    ]
  ],
  [
    "microwave",
    "2024-05-23",
    [
      "2:20",
      "0:57 3:29 4:44",
      "3:15",
      "4:01",
      "2:47",
      "2:53",
      "0:53 4:10 4:58"
    ]
  ],
  [
    "hat",
    "2024-05-26",
    [
      "1:28",
      "",
      "1:30",
      "",
      "",
      "1:28",
      "",
      "1:25",
      "",
      "",
      "0:31 1:39",
      "0:30",
      "0;29 1:56",
      "0:32 2:01",
      "0:32",
      "0:29 1:57"
    ]
  ]
];
function evaluate(groups){
 const rows=groups.flatMap(([task,day,entries])=>entries.map((s,i)=>({task,day,ordinal:i+1,times:s?s.split(" ").map(t=>{if(!/^\d+[:;][0-5]\d$/.test(t))throw Error("bad timestamp");const [m,sec]=t.split(/[:;]/).map(Number);return m*60+sec}):[],format_anomaly:s.includes(";")})));
 const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
 const med=a=>{a=[...a].sort((a,b)=>a-b);return a.length?(a[Math.floor((a.length-1)/2)]+a[Math.floor(a.length/2)])/2:null};
 function summary(r){const f=r.filter(x=>x.times.length),events=r.flatMap(x=>x.times);return {episodes:r.length,episodes_with_annotated_failure:f.length,episodes_without_annotated_failure:r.length-f.length,events:events.length,multiple_failure_episodes:r.filter(x=>x.times.length>1).length,observed_episode_fraction:f.length/r.length,median_first_failure_seconds:med(f.map(x=>Math.min(...x.times))),median_event_seconds:med(events)}}
 const by_task=Object.fromEntries([...new Set(rows.map(r=>r.task))].map(t=>[t,summary(rows.filter(r=>r.task===t))]));
 const folds=[];let predictions=[];for(const day of new Set(rows.map(r=>r.day))){let train=rows.filter(r=>r.day!==day),test=rows.filter(r=>r.day===day),global=(1+train.filter(r=>r.times.length).length)/(2+train.length);let pr=test.map(r=>{let sub=train.filter(q=>q.task===r.task);return {day,task:r.task,y:+(r.times.length>0),global,task_prior:sub.length?(1+sub.filter(q=>q.times.length).length)/(2+sub.length):global,fallback:!sub.length}});predictions.push(...pr);folds.push({day,train:train.length,test:test.length,unseen_task:pr.filter(p=>p.fallback).length,global_brier:mean(pr.map(p=>(p.global-p.y)**2)),task_brier:mean(pr.map(p=>(p.task_prior-p.y)**2))})}
 return {overall:summary(rows),by_task,format_anomalies:rows.filter(r=>r.format_anomaly).length,day_holdout:{folds,global_brier:mean(predictions.map(p=>(p.global-p.y)**2)),task_brier:mean(predictions.map(p=>(p.task_prior-p.y)**2)),unseen_task_predictions:predictions.filter(p=>p.fallback).length}};
}
// Optional independent check using an author annotations.json download.
if(process.argv[2]){
 const raw=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 const mapped=new Map();
 for(const [id,v] of Object.entries(raw)){
  const task=/cup.*sink/i.test(v.task_instruction)?'cup':/microwave/i.test(v.task_instruction)?'microwave':/hat/i.test(v.task_instruction)?'hat':'other';
  const match=id.match(/^rosbag2_(\d{4})_(\d{2})_(\d{2})-/);if(!match)throw Error('invalid episode id');
  const day=match.slice(1).join('-'), key=task+'|'+day;
  if(!Array.isArray(v.failures))throw Error('invalid failure array');
  if(!mapped.has(key))mapped.set(key,[]);
  mapped.get(key).push(v.failures.map(f=>f.timestamp).join(' '));
 }
 const observed=[...mapped].map(([key,entries])=>[...key.split('|'),entries]);
 if(JSON.stringify(observed)!==JSON.stringify(groups))throw Error('transcription does not match downloaded JSON');
 console.error('Transcription verified against supplied JSON (not a provenance hash).');
}
console.log(JSON.stringify({...metadata,results:evaluate(groups)},null,2));
