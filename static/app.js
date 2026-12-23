(() => {
  const $ = s => document.querySelector(s);
  const toast = $('#toast'); let toastTimer; const chatHistory = [];
  const notify = message => { toast.textContent=message; toast.classList.add('show'); clearTimeout(toastTimer); toastTimer=setTimeout(()=>toast.classList.remove('show'),3200); };
  const esc = v => String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  async function jsonFetch(url, options={}) { const r=await fetch(url,options); const d=await r.json(); if(!r.ok) throw new Error(d.error||`Request failed (${r.status})`); return d; }


  // Spatial workspace navigation: one workspace visible at a time, no long page scrolling.
  const workspaceNames={overview:'OVERVIEW / CORE SYSTEM',brain:'CENTRAL INTELLIGENCE / CHAT',agents:'AGENT NETWORK / SPECIALISTS',connections:'INTEGRATION HUB / CONNECTIVITY',tasks:'MISSION CONTROL / WORKFLOWS',computer:'DESKTOP ASSISTANT / PERMISSION GATE',team:'AI TEAM / TOOL ECOSYSTEM'};
  function activateWorkspace(id){const target=document.getElementById(id);if(!target)return;document.querySelectorAll('.workspace-panel').forEach(p=>p.classList.toggle('active',p.id===id));document.querySelectorAll('[data-workspace]').forEach(a=>a.classList.toggle('active',a.dataset.workspace===id));const label=document.getElementById('workspace-label');if(label)label.textContent=workspaceNames[id]||id.toUpperCase();window.history.replaceState(null,'','#'+id);}
  document.querySelectorAll('[data-workspace]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();activateWorkspace(a.dataset.workspace);}));
  document.querySelectorAll('.brand-mark').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();activateWorkspace('overview');}));
  const initial=location.hash.replace('#','');activateWorkspace(workspaceNames[initial]?initial:'overview');

  // AI Team catalogue: entries are informational until a real provider integration is configured.
  document.querySelectorAll('.team-tool').forEach(button=>button.addEventListener('click',()=>{
    const name=button.dataset.tool||'Tool',description=button.dataset.desc||'AI workflow tool';
    notify(`${name}: ${description}. Catalogue entry only — connect the service before using it.`);
  }));
  document.querySelector('[data-open-connections]')?.addEventListener('click',()=>activateWorkspace('connections'));

  async function loadIntegrations(){
    try { const data=await jsonFetch('/api/integrations'); $('#integration-total').textContent=data.total; $('#model-state').textContent=data.provider==='No model configured'?'NOT SET':(data.provider_id==='ollama'?'OLLAMA · LOCAL':'OPENAI · CLOUD');
      if($('#provider-kind')){ $('#provider-kind').value=data.provider_id||'openai'; $('#provider-url').value=data.provider_id==='ollama'?'http://127.0.0.1:11434':'https://api.openai.com/v1'; $('#provider-model').value=data.model||(data.provider_id==='ollama'?'qwen2.5:3b':'gpt-4.1-mini'); } $('#connection-summary').textContent=`${data.configured_count} / ${data.total} DETECTED OR CONFIGURED`;
      const host=$('#integration-groups'); host.innerHTML='';
      Object.entries(data.groups).forEach(([group,items])=>{ const section=document.createElement('section'); section.className='integration-group'; section.innerHTML=`<div class="integration-group-title">${esc(group)} <span>${items.filter(x=>x.ready).length}/${items.length} READY</span></div><div class="integration-grid">${items.map(x=>`<article class="integration-card"><div class="integration-name">${esc(x.name)}</div><span class="integration-status ${x.ready?'is-ready':'is-pending'}">${esc(x.status)}</span><small>${esc(x.detail)}</small></article>`).join('')}</div>`; host.append(section); });
    } catch(e){ $('#connection-summary').textContent='STATUS CHECK FAILED'; notify(e.message); }
  }

  $('#provider-kind')?.addEventListener('change',()=>{const local=$('#provider-kind').value==='ollama';$('#provider-url').value=local?'http://127.0.0.1:11434':'https://api.openai.com/v1';$('#provider-model').value=local?'qwen2.5:3b':'gpt-4.1-mini';$('#provider-key').placeholder=local?'Not required for Ollama':'Paste OpenAI API key';});
  $('#provider-form')?.addEventListener('submit',async e=>{e.preventDefault();const b=e.currentTarget.querySelector('button');b.disabled=true;try{const result=await jsonFetch('/api/settings/provider',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({provider:$('#provider-kind').value,base_url:$('#provider-url').value,model:$('#provider-model').value,api_key:$('#provider-key').value})});$('#provider-key').value='';notify(result.message);await loadIntegrations();}catch(err){notify(err.message);}finally{b.disabled=false;}});

  function addMessage(role,content){const box=document.createElement('div');box.className=`message ${role}`;box.innerHTML=`<span class="message-label">${role==='user'?'YOU':'MJ CORE'}</span><p>${esc(content).replace(/\n/g,'<br>')}</p>`;$('#chat-messages').append(box);$('#chat-messages').scrollTop=$('#chat-messages').scrollHeight;return box;}
  $('#chat-form')?.addEventListener('submit',async e=>{e.preventDefault();const input=$('#chat-input'),button=e.currentTarget.querySelector('button'),message=input.value.trim();if(!message)return;addMessage('user',message);chatHistory.push({role:'user',content:message});input.value='';button.disabled=true;const waiting=addMessage('assistant','Thinking…');try{const data=await jsonFetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,history:chatHistory.slice(-12)})});waiting.querySelector('p').textContent=data.answer;chatHistory.push({role:'assistant',content:data.answer});}catch(err){waiting.querySelector('p').textContent=err.message;notify(err.message);}finally{button.disabled=false;input.focus();$('#chat-messages').scrollTop=$('#chat-messages').scrollHeight;}});
  $('#chat-input')?.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#chat-form').requestSubmit();}});

  const list=$('#task-list'),statuses=['Idea','Research','Scripting','Production','Needs approval','Published'];
  const updateMetrics=()=>{const rows=[...list.querySelectorAll('.task-row')];$('#metric-total').textContent=rows.length;$('#task-count').textContent=`${rows.length} ITEMS`;const empty=$('#empty-state');if(!rows.length&&!empty)list.innerHTML='<div class="empty-state" id="empty-state"><span>◇</span><strong>Your mission space is clear.</strong><small>Create your first mission to get started.</small></div>';else if(rows.length&&empty)empty.remove();};
  const makeRow=t=>{const r=document.createElement('article');r.className='task-row';r.dataset.id=t.id;r.innerHTML=`<div class="task-indicator"></div><div class="task-info"><strong>${esc(t.title)}</strong><small>${esc(t.details||'No additional notes')}</small></div><select class="task-status" aria-label="Task status">${statuses.map(s=>`<option ${t.status===s?'selected':''}>${s}</option>`).join('')}</select><button class="delete-task" type="button" aria-label="Delete task">×</button>`;return r;};
  $('#task-form')?.addEventListener('submit',async e=>{e.preventDefault();const f=e.currentTarget,b=f.querySelector('button'),title=f.elements.title.value.trim(),details=f.elements.details.value.trim();if(!title)return;b.disabled=true;try{const t=await jsonFetch('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title,details})});$('#empty-state')?.remove();list.prepend(makeRow(t));f.reset();updateMetrics();notify('Mission added.');}catch(err){notify(err.message);}finally{b.disabled=false;}});
  list?.addEventListener('change',async e=>{if(!e.target.matches('.task-status'))return;const row=e.target.closest('.task-row');try{await jsonFetch(`/api/tasks/${encodeURIComponent(row.dataset.id)}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:e.target.value})});notify('Mission updated.');}catch(err){notify(err.message);}});
  list?.addEventListener('click',async e=>{const b=e.target.closest('.delete-task');if(!b)return;const row=b.closest('.task-row');if(!confirm('Delete this mission?'))return;try{await jsonFetch(`/api/tasks/${encodeURIComponent(row.dataset.id)}`,{method:'DELETE'});row.remove();updateMetrics();notify('Mission deleted.');}catch(err){notify(err.message);}});
  const date=$('#current-date');if(date)date.textContent=new Intl.DateTimeFormat(undefined,{weekday:'short',month:'short',day:'numeric',year:'numeric'}).format(new Date()).toUpperCase();
  loadIntegrations();updateMetrics();

  async function refreshComputer(){
    try { const d=await jsonFetch('/api/computer/status'); $('#computer-state').textContent=d.armed?'CONTROL ARMED':'CONTROL DISABLED'; $('#computer-arm').textContent=d.armed?'Disable computer control':'Enable computer control'; $('#computer-last').textContent=(d.available?'PyAutoGUI available. ':'PyAutoGUI not installed. ')+d.last_action; }
    catch(e){ $('#computer-last').textContent=e.message; }
  }
  $('#computer-arm')?.addEventListener('click',async()=>{try{const status=await jsonFetch('/api/computer/status');if(!status.armed&&!confirm('Enable local mouse and keyboard control? Keep the computer visible and use STOP to end control.'))return;const d=await jsonFetch('/api/computer/arm',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({armed:!status.armed})});notify(d.message);refreshComputer();}catch(e){notify(e.message);}});
  async function computerAction(action,payload={}){try{const d=await jsonFetch('/api/computer/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...payload})});notify(d.last_action);refreshComputer();}catch(e){notify(e.message);}}
  $('#mouse-move')?.addEventListener('click',()=>computerAction('move',{x:Number($('#mouse-x').value),y:Number($('#mouse-y').value)}));
  $('#mouse-click')?.addEventListener('click',()=>{if(confirm('Click at the current mouse pointer position?'))computerAction('click');});
  $('#mouse-type')?.addEventListener('click',()=>{const text=$('#mouse-text').value;if(text&&confirm(`Type this text into the currently focused application?\n\n${text}`))computerAction('type',{text});});
  $('#mouse-press')?.addEventListener('click',()=>{const key=$('#mouse-key').value;if(confirm(`Press ${key}?`))computerAction('key',{key});});
  $('#computer-stop')?.addEventListener('click',async()=>{try{const d=await jsonFetch('/api/computer/stop',{method:'POST'});notify(d.message);refreshComputer();}catch(e){notify(e.message);}});
  refreshComputer();

})();
