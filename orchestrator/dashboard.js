'use strict';
const el = id => document.getElementById(id);
async function api(path, body) {
  const options = {headers: {'Authorization': 'Bearer ' + el('token').value}};
  if (body) { options.method = 'POST'; options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
  const r = await fetch(path, options);
  if (!r.ok) throw Error('HTTP ' + r.status);
  return r.json();
}
function table(id, cols, rows) {
  const t = el(id); t.replaceChildren();
  const head = t.insertRow(); for (const c of cols) {const h=document.createElement('th');h.textContent=c;head.appendChild(h);}
  for(const row of rows){const tr=t.insertRow();for(const val of row){tr.insertCell().textContent=String(val ?? '—');}}
}
async function refresh(){
  try {
    const s=await api('/status'); const c=s.control[0];
    el('resources').textContent=JSON.stringify(c,null,2);
    table('agents',['ID','Role','State','Active task'],s.agents.map(a=>{const t=s.tasks.find(t=>t.agent===a.id&&['running','orphaned'].includes(t.state));return [a.id,a.role,a.paused?'paused':t?t.state:'idle',t?.id];}));
    table('tasks',['ID','Owner','State','Priority','Attempts','Heartbeat UTC','Result'],s.tasks.map(t=>[t.id,t.agent,t.state,t.priority,t.attempt,t.heartbeat?new Date(t.heartbeat*1000).toISOString():null,t.result]));
    el('events').textContent=s.events.map(e=>new Date(e.at*1000).toISOString()+' '+(e.task??'system')+' '+e.event).join('\n');
    el('message').textContent='Updated '+new Date().toISOString();
  }catch(e){el('message').textContent=e.message;}
}
async function control(action,id,value){try{await api('/control',{action,id,value});await refresh();}catch(e){el('message').textContent=e.message;}}
el('refresh').onclick=refresh;el('stop').onclick=()=>control('stop');el('start').onclick=()=>control('start');el('apply').onclick=()=>control(el('action').value,el('id').value,el('value').value);
