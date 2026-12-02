const paths={user:'M20 21v-2a7 7 0 0 0-14 0v2 M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8',users:'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M22 21v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75',calendar:'M8 2v4 M16 2v4 M3 10h18 M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2',chart:'M5 20v-7 M12 20V4 M19 20v-12',settings:'M9 3h6l1 3 3 1 2 5-2 5-3 1-1 3H9l-1-3-3-1-2-5 2-5 3-1z M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8',search:'M21 21l-5-5 M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13',filter:'M3 4h18l-7 8v7l-4 2V12z',phone:'M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.12.96.36 1.9.7 2.8a2 2 0 0 1-.45 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.45c.9.34 1.84.58 2.8.7a2 2 0 0 1 1.7 2.05z',mail:'M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2 M2 6l10 7L22 6',message:'M21 3H3v18l5-5h13z',more:'M12 5h.01 M12 12h.01 M12 19h.01',plus:'M12 5v14 M5 12h14',close:'M6 6l12 12 M18 6L6 18',arrow:'M5 12h14 M14 7l5 5-5 5',eye:'M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7 M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6',download:'M12 3v12 M7 10l5 5 5-5 M4 17v4h16v-4',logout:'M9 3H3v18h6 M9 12h12 M16 7l5 5-5 5',list:'M8 6h13 M8 12h13 M8 18h13 M3 6h.01 M3 12h.01 M3 18h.01',lock:'M5 11h14v10H5z M8 11V7a4 4 0 0 1 8 0v4',shield:'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z M9 12l2 2 4-4',sms:'M21 11.5a8.4 8.4 0 0 1-9 8.4 9 9 0 0 1-4-.9L3 20l1.1-4.3A8.4 8.4 0 1 1 21 11.5z',check:'M20 6L9 17l-5-5',clock:'M12 7v5l3 2 M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20',copy:'M9 9h11v11H9z M5 15H4V4h11v1',refresh:'M20 7v5h-5 M4 17v-5h5 M6 6a8 8 0 0 1 13 2 M18 18a8 8 0 0 1-13-2'};
const icon=name=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]||paths.user}"/></svg>`;
function icons(root=document){root.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));}
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const fmtPhone=v=>{const d=String(v||'').replace(/\D/g,'').replace(/^1(?=\d{10}$)/,'');return d.length===10?`(${d.slice(0,3)}) ${d.slice(3,6)}-${d.slice(6)}`:String(v||'');};
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const state={leads:[],tab:'leads',filter:'all',editing:null,fresh:new Set(),known:null,loadedAt:0,sort:'new'};
const names={new:'New',called:'Called',scheduled:'Scheduled',done:'Done',spam:'Spam'};
let toastTimer;
function toast(message){$('#toast').textContent=message;$('#toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').hidden=true,4000);}
async function api(url,options={}){
 const res=await fetch(url,{...options,headers:{'Content-Type':'application/json',...options.headers}});
 const data=await res.json();
 if(!res.ok){if(res.status===401&&url!='/api/login')showLogin();throw new Error(data.error||'Something went wrong. Try again.');}
 return data;
}
function showLogin(){state.leads=[];$('#app').hidden=true;$('#login').hidden=false;}
async function load(){const d=await api('/api/leads');state.leads=d.leads;$('#login').hidden=true;$('#app').hidden=false;render();}
function date(value){const d=new Date(value);return isNaN(d)?value:d.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'});}
function monthLead(l){const d=new Date(l.created_at),n=new Date();return d.getMonth()===n.getMonth()&&d.getFullYear()===n.getFullYear();}
function ago(value){const d=new Date(value),m=Math.round((Date.now()-d)/60000);if(isNaN(d))return '';if(m<1)return 'just now';if(m<60)return `${m} min ago`;const h=Math.round(m/60);if(h<24)return `${h} hr${h>1?'s':''} ago`;const days=Math.round(h/24);return days<7?`${days} day${days>1?'s':''} ago`:date(value);}
function statusSelect(l){return `<label class="status-select ${l.status}"><span class="sr-only">Status for ${esc(l.name)}</span><select data-status="${l.id}">${Object.keys(names).map(k=>`<option value="${k}"${k===l.status?' selected':''}>${names[k]}</option>`).join('')}</select></label>`;}
function card(l){const tel=esc(l.phone.replace(/[^+\d]/g,''));return `<article class="lead-card st-${l.status}${state.fresh.has(l.id)?' is-fresh':''}" data-id="${l.id}"><div class="lead-head"><div class="avatar">${esc(l.name.charAt(0).toUpperCase())}</div><div class="lead-title"><h3>${esc(l.name)}</h3><p>${esc(l.service)}</p><small title="${esc(date(l.created_at))}">#${l.id} · ${esc(ago(l.created_at))}</small></div>${statusSelect(l)}</div>${l.message?`<div class="message-box">${icon('message')}<p>${esc(l.message)}</p></div>`:''}${l.note?`<div class="note"><b>Note</b>${esc(l.note)}</div>`:''}<div class="card-actions"><a class="act call" href="tel:${tel}" data-called="${l.id}">${icon('phone')}<span>${esc(fmtPhone(l.phone))}</span></a><a class="act" href="sms:${tel}" title="Text ${esc(l.name)}">${icon('sms')}<span class="hide-sm">Text</span></a>${l.email?`<a class="act" href="mailto:${esc(l.email)}" title="${esc(l.email)}">${icon('mail')}<span class="hide-sm">Email</span></a>`:''}<button class="act" data-edit="${l.id}" title="Details">${icon('more')}<span class="hide-sm">Details</span></button></div>${l.status==='new'?`<button class="mark-called" data-mark="${l.id}">${icon('check')}Mark as called</button>`:''}</article>`;}
function empty(title,message){return `<div class="empty"><span class="stat-icon">${icon('users')}</span><h2>${esc(title)}</h2><p>${esc(message)}</p>${state.leads.length?'':'<button class="primary" data-new>Add your first lead</button>'}</div>`;}
function render(){
 const active=state.leads.filter(l=>l.status!=='spam'), scheduled=active.filter(l=>l.status==='scheduled');
 const newCount=active.filter(l=>l.status==='new').length;$('#new-count').textContent=newCount;$('#called-count').textContent=active.filter(l=>l.status==='called').length;$('#nav-new').textContent=newCount;$('#nav-new').hidden=!newCount;$('#scheduled-count').textContent=scheduled.length;$('#total-count').textContent=active.length;
 $('#all-count').textContent=active.length;$('#month-count').textContent=active.filter(monthLead).length;$('#month-name').textContent=new Date().toLocaleDateString('en-US',{month:'long'});$('#filter-scheduled-count').textContent=scheduled.length;$('#spam-count').textContent=state.leads.length-active.length;
 const current=$('#service-filter').value;const services=[...new Set(state.leads.map(l=>l.service))].sort();$('#service-filter').innerHTML='<option value="">All services</option>'+services.map(s=>`<option value="${esc(s)}">${esc(s)}</option>`).join('');$('#service-filter').value=services.includes(current)?current:'';
 const q=$('#search').value.trim().toLowerCase();$('#clear-search').hidden=!q;
 const status=$('#status-filter').value,service=$('#service-filter').value;
 const filtered=state.leads.filter(l=>{if(state.filter==='spam'?l.status!=='spam':l.status==='spam')return false;if(state.filter==='scheduled'&&l.status!=='scheduled')return false;if(state.filter==='month'&&!monthLead(l))return false;return(!status||status===l.status)&&(!service||service===l.service)&&(!q||[l.name,l.phone,l.email,l.service,l.message,l.note].join(' ').toLowerCase().includes(q));});
 const order={new:0,called:1,scheduled:2,done:3,spam:4};filtered.sort({new:(a,b)=>b.created_at.localeCompare(a.created_at)||b.id-a.id,old:(a,b)=>a.created_at.localeCompare(b.created_at)||a.id-b.id,name:(a,b)=>a.name.localeCompare(b.name),status:(a,b)=>order[a.status]-order[b.status]||b.id-a.id}[state.sort]);
 $('#lead-list').innerHTML=filtered.length?filtered.map(card).join(''):empty(state.leads.length?'No matching leads':'Your inbox is ready',state.leads.length?'Try a different search or clear the filters.':'New quote requests from your website will appear here.');
 $('#result-info').textContent=`${filtered.length} leads shown`;
 $('#pipeline').innerHTML=['new','called','scheduled','done'].map(s=>`<button data-pipeline="${s}"><strong>${active.filter(l=>l.status===s).length}</strong><span>${names[s]}</span></button>`).join('');
 $('#recent').innerHTML=active.length?active.slice(0,5).map(l=>`<button class="recent-row" data-edit="${l.id}"><span class="avatar">${esc(l.name.charAt(0))}</span><div><b>${esc(l.name)}</b><p>${esc(l.service)} · ${esc(date(l.created_at))}</p></div><span class="badge ${l.status}">${names[l.status]}</span></button>`).join(''):'<p class="muted" style="margin-top:16px">Your recent requests will appear here.</p>';
 const aq=($('#all-search')?.value||'').trim().toLowerCase();const allRows=state.leads.filter(l=>!aq||[l.name,l.phone,fmtPhone(l.phone),l.email,l.service,l.message,l.note,names[l.status]].join(' ').toLowerCase().includes(aq));
 $('#all-list').innerHTML=allRows.length?allRows.map(l=>`<tr data-row="${l.id}" tabindex="0"><td class="num">${l.id}</td><td class="name">${esc(l.name)}${l.email?`<small>${esc(l.email)}</small>`:''}</td><td><a href="tel:${esc(l.phone.replace(/[^+\d]/g,''))}">${esc(fmtPhone(l.phone))}</a></td><td>${esc(l.service)}</td><td><span class="badge ${l.status}">${names[l.status]}</span></td><td class="when">${esc(date(l.created_at))}</td></tr>`).join(''):`<tr><td colspan="6" class="muted center">${state.leads.length?'No leads match your search.':'No leads yet.'}</td></tr>`;
 $('#all-total').innerHTML=aq?`<b>${allRows.length}</b> of ${state.leads.length}`:`<b>${state.leads.length}</b> total`;
 $$('[data-filter]').forEach(el=>el.classList.toggle('active',el.dataset.filter===state.filter));
 renderSummary(active);
 document.title=(newCount?`(${newCount}) `:'')+'Leads | Elite Septic Service';
}
function renderMonths(){
 const now=new Date(),months=[];
 for(let i=11;i>=0;i--){const d=new Date(now.getFullYear(),now.getMonth()-i,1);months.push({y:d.getFullYear(),m:d.getMonth(),label:d.toLocaleDateString('en-US',{month:'short'}),full:d.toLocaleDateString('en-US',{month:'long',year:'numeric'}),total:0,done:0,spam:0});}
 state.leads.forEach(l=>{const d=new Date(l.created_at);const b=months.find(x=>x.y===d.getFullYear()&&x.m===d.getMonth());if(!b)return;if(l.status==='spam'){b.spam++;return;}b.total++;if(l.status==='done')b.done++;});
 const max=Math.max(1,...months.map(x=>x.total));const sum=months.reduce((a,x)=>a+x.total,0);
 $('#months-total').textContent=`${sum} in the last 12 months`;
 $('#months').innerHTML=months.map((x,i)=>`<div class="mcol${i===11?' is-now':''}" title="${x.full}: ${x.total} lead${x.total===1?'':'s'}"><span class="mval">${x.total||''}</span><span class="mbar"><span style="height:${x.total?Math.max(6,x.total/max*100):0}%"></span></span><span class="mlab">${x.label}</span></div>`).join('');
 const rows=months.slice().reverse().filter((x,i)=>i<6||x.total);
 $('#months-table').innerHTML=`<div class="mt-row mt-head"><span>Month</span><span>Leads</span><span>Done</span></div>`+rows.map(x=>`<div class="mt-row"><span>${x.full}</span><b>${x.total}</b><span>${x.done}</span></div>`).join('');
}
function renderSummary(active){
 renderMonths();
 const now=Date.now(),day=864e5,start=new Date();start.setHours(0,0,0,0);
 const since=t=>active.filter(l=>new Date(l.created_at).getTime()>=t).length;
 const wk=new Date(start);wk.setDate(wk.getDate()-((wk.getDay()+6)%7));
 const mo=new Date(start.getFullYear(),start.getMonth(),1);
 $('#periods').innerHTML=[['Today',since(start.getTime())],['This week',since(wk.getTime())],['This month',since(mo.getTime())],['Done jobs',active.filter(l=>l.status==='done').length]].map(([t,n])=>`<div class="period"><strong>${n}</strong><span>${t}</span></div>`).join('');
 const waiting=active.filter(l=>l.status==='new').sort((a,b)=>a.created_at.localeCompare(b.created_at));
 $('#waiting').innerHTML=waiting.length?waiting.slice(0,6).map(l=>{const late=now-new Date(l.created_at)>day;return `<div class="wait-row${late?' is-late':''}"><div><b>${esc(l.name)}</b><p>${esc(l.service)} · ${esc(ago(l.created_at))}${late?' · over a day':''}</p></div><a class="act call small" href="tel:${esc(l.phone.replace(/[^+\d]/g,''))}" data-called="${l.id}">${icon('phone')}<span>Call</span></a></div>`;}).join(''):`<p class="all-clear">${icon('check')}Everyone has been called. Nice work.</p>`;
 const counts={};active.forEach(l=>counts[l.service]=(counts[l.service]||0)+1);
 const rows=Object.entries(counts).sort((a,b)=>b[1]-a[1]);const max=rows.length?rows[0][1]:1;
 $('#by-service').innerHTML=rows.length?rows.map(([sv,n])=>`<div class="bar"><span class="bar-label">${esc(sv)}</span><span class="bar-track"><span style="width:${Math.max(6,n/max*100)}%"></span></span><b>${n}</b></div>`).join(''):'<p class="muted">No leads yet.</p>';
}
function tab(name){state.tab=name;document.body.dataset.tab=name;window.scrollTo({top:0});$('#subtitle').textContent={summary:'Summary',leads:'Leads',all:'All leads',settings:'Settings'}[name];['summary','leads','all','settings'].forEach(s=>$(`#${s}-panel`).hidden=s!==name);$$('[data-tab]').forEach(el=>el.classList.toggle('active',el.dataset.tab===name));}
function openLead(id){
 state.editing=id?state.leads.find(l=>l.id===Number(id)):null;
 const form=$('#lead-form');form.reset();const l=state.editing;
 $('#dialog-title').textContent=l?l.name:'Add a lead';$('#dialog-subtitle').textContent=l?`${l.service} · #${l.id}`:'Keep every customer request in one place.';
 $('#new-fields').hidden=!!l;$('#edit-fields').hidden=!l;$('#form-error').textContent='';
 $('#new-fields').querySelectorAll('[required]').forEach(el=>el.disabled=!!l);
 if(l){form.elements.status.value=l.status;form.elements.note.value=l.note;const tel=esc(l.phone.replace(/[^+\d]/g,''));$('#lead-detail').innerHTML=`<div class="detail-actions"><a class="act call" href="tel:${tel}" data-called="${l.id}">${icon('phone')}<span>Call ${esc(fmtPhone(l.phone))}</span></a><a class="act" href="sms:${tel}">${icon('sms')}<span>Text</span></a>${l.email?`<a class="act" href="mailto:${esc(l.email)}">${icon('mail')}<span>Email</span></a>`:''}<button type="button" class="act" data-copy="${esc(fmtPhone(l.phone))}">${icon('copy')}<span>Copy</span></button></div><dl class="detail-list"><div><dt>Received</dt><dd>${esc(date(l.created_at))} · ${esc(ago(l.created_at))}</dd></div>${l.email?`<div><dt>Email</dt><dd>${esc(l.email)}</dd></div>`:''}<div><dt>Service</dt><dd>${esc(l.service)}</dd></div></dl>${l.message?`<div class="message-box">${icon('message')}<p>${esc(l.message)}</p></div>`:'<p class="muted small">No message was left.</p>'}`;}

 $('#lead-dialog').showModal();
}
icons();
document.addEventListener('click',e=>{
 const button=e.target.closest('button');if(!button)return;
 if(button.dataset.tab)tab(button.dataset.tab);
 if(button.dataset.filter){state.filter=button.dataset.filter;render();}
 if(button.dataset.stat){tab('leads');$('#status-filter').value=['new','called'].includes(button.dataset.stat)?button.dataset.stat:'';state.filter=button.dataset.stat==='scheduled'?'scheduled':'all';render();}
 if(button.dataset.edit)openLead(button.dataset.edit);
 if(button.hasAttribute('data-new')||button.id==='add-lead')openLead();
 if(button.dataset.pipeline){tab('leads');state.filter='all';$('#status-filter').value=button.dataset.pipeline;render();}
});
$('#login-form').addEventListener('submit',async e=>{e.preventDefault();const b=e.submitter;b.disabled=true;$('#login-error').textContent='';try{const f=new FormData(e.target);await api('/api/login',{method:'POST',body:JSON.stringify({password:f.get('password'),remember:f.has('remember')})});e.target.elements.password.value='';await load();}catch(err){$('#login-error').textContent=err.message;}finally{b.disabled=false;}});
$('#show-password').onclick=()=>{const p=$('#login-form').elements.password;p.type=p.type==='password'?'text':'password';$('#show-password').setAttribute('aria-label',p.type==='password'?'Show password':'Hide password');};
$('#search').oninput=render;$('#clear-search').onclick=()=>{$('#search').value='';render();};
$('#filter-toggle').onclick=()=>{const panel=$('#more-filters');panel.hidden=!panel.hidden;$('#filter-toggle').setAttribute('aria-expanded',String(!panel.hidden));};
$('#status-filter').onchange=render;$('#service-filter').onchange=render;$('#reset-filters').onclick=()=>{$('#status-filter').value='';$('#service-filter').value='';$('#search').value='';state.filter='all';render();};
$('#close-dialog').onclick=()=>$('#lead-dialog').close();
$('#lead-form').addEventListener('submit',async e=>{e.preventDefault();const b=e.submitter;b.disabled=true;$('#form-error').textContent='';try{const d=Object.fromEntries(new FormData(e.target));const l=state.editing;await api(l?`/api/leads/${l.id}`:'/api/leads',{method:l?'PATCH':'POST',body:JSON.stringify(d)});await load();$('#lead-dialog').close();toast(l?'Lead updated':'Lead added');}catch(err){$('#form-error').textContent=err.message;}finally{b.disabled=false;}});
$$('[data-signout]').forEach(b=>b.onclick=async()=>{try{await api('/api/logout',{method:'POST',body:'{}'});showLogin();}catch(e){toast(e.message);}});
document.addEventListener('change',async e=>{const sel=e.target.closest('select[data-status]');if(!sel)return;const l=state.leads.find(x=>x.id===Number(sel.dataset.status));if(!l)return;const prev=l.status;sel.disabled=true;try{const d=await api(`/api/leads/${l.id}`,{method:'PATCH',body:JSON.stringify({status:sel.value,note:l.note})});Object.assign(l,d.lead);render();toast(`${l.name} marked ${names[l.status]}`);}catch(err){sel.value=prev;toast(err.message);}finally{sel.disabled=false;}});
$('#refresh').onclick=async()=>{try{await load();toast('Leads refreshed');}catch(e){toast(e.message);}};
$('#all-search').oninput=render;
document.addEventListener('click',e=>{const row=e.target.closest('tr[data-row]');if(row&&!e.target.closest('a'))openLead(row.dataset.row);});
document.addEventListener('keydown',e=>{const row=e.target.closest?.('tr[data-row]');if(row&&e.key==='Enter')openLead(row.dataset.row);});
$('#export').onclick=()=>{const fields=['id','name','phone','email','service','status','message','note','created_at'];const csv=rows=>rows.map(v=>'"'+String(v??'').replace(/^[=+\-@\t\r]/,"'$&").replaceAll('"','""')+'"').join(',');const blob=new Blob(['\uFEFF'+[csv(fields),...state.leads.map(l=>csv(fields.map(k=>l[k])))].join('\r\n')],{type:'text/csv;charset=utf-8'});const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='elite-septic-leads.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);};
(async()=>{try{const session=await api('/api/session');if(session.authenticated)await load();else showLogin();}catch(e){showLogin();$('#login-error').textContent=e.message;}})();

/* ---------- functionality upgrades ---------- */
async function setStatus(id,status){const l=state.leads.find(x=>x.id===Number(id));if(!l||l.status===status)return;const prev=l.status;l.status=status;render();try{const d=await api(`/api/leads/${l.id}`,{method:'PATCH',body:JSON.stringify({status,note:l.note})});Object.assign(l,d.lead);render();toast(`${l.name} marked ${names[status]}`);}catch(err){l.status=prev;render();toast(err.message);}}
document.addEventListener('click',e=>{
 const mark=e.target.closest('[data-mark]');if(mark){setStatus(mark.dataset.mark,'called');return;}
 const copy=e.target.closest('[data-copy]');if(copy){navigator.clipboard?.writeText(copy.dataset.copy).then(()=>toast('Phone number copied'),()=>toast(copy.dataset.copy));return;}
 const call=e.target.closest('a[data-called]');
 if(call){const l=state.leads.find(x=>x.id===Number(call.dataset.called));if(l&&l.status==='new')setTimeout(()=>{if(confirm(`Mark ${l.name} as called?`))setStatus(l.id,'called');},1200);}
});
$('#sort').onchange=e=>{state.sort=e.target.value;try{localStorage.setItem('es-sort',state.sort);}catch(_){}render();};
try{const s=localStorage.getItem('es-sort');if(s){state.sort=s;$('#sort').value=s;}}catch(_){}
document.addEventListener('keydown',e=>{if(e.key==='/'&&!/input|textarea|select/i.test(document.activeElement.tagName)&&!$('#app').hidden){e.preventDefault();tab('leads');$('#search').focus();}});
// Background refresh: every 60s while the tab is visible, and when it regains focus.
const _load=load;
load=async function(){const before=state.known;await _load();const ids=new Set(state.leads.map(l=>l.id));if(before){const added=state.leads.filter(l=>!before.has(l.id));added.forEach(l=>state.fresh.add(l.id));if(added.length){toast(added.length===1?`New lead: ${added[0].name} — ${added[0].service}`:`${added.length} new leads`);render();setTimeout(()=>{added.forEach(l=>state.fresh.delete(l.id));render();},12000);}}state.known=ids;state.loadedAt=Date.now();stamp();};
function stamp(){const t=$('#updated-text');if(!t||!state.loadedAt)return;const s=Math.round((Date.now()-state.loadedAt)/1000);t.textContent=s<10?'Updated just now':s<60?`Updated ${s}s ago`:`Updated ${Math.round(s/60)} min ago`;}
setInterval(stamp,15000);
setInterval(()=>{if(!document.hidden&&!$('#app').hidden&&!$('#lead-dialog').open)load().catch(()=>{});},60000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!$('#app').hidden&&Date.now()-state.loadedAt>20000)load().catch(()=>{});});
icons();

document.body.dataset.tab=state.tab;
