const $=id=>document.getElementById(id)
const initialLanguage=location.hash.slice(1)
if(['es','en'].includes(initialLanguage)){
 localStorage.labLang=initialLanguage
 history.replaceState(null,'',location.pathname)
}
let lang=localStorage.labLang||'es',run=null,tab='src',busy=false,info={},error='',editing=false,pending=null
const t=(a,b)=>lang==='es'?a:b
const runKey=()=>info.recordings?'labReplayRun':(info.workflow==='n8n'?'labStackRun':'labRun')
const h=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const label=k=>({
 answer:t('Consulta','Question'),missing:t('Faltan datos','Missing information'),draft:t('Propuesta','Proposal'),
 confirmed:t('Confirmada · pendiente de registro','Confirmed · awaiting registration'),registered:t('Incidencia registrada','Ticket registered'),
 cancelled:t('Borrador cancelado','Draft cancelled'),security:t('Seguridad','Security'),network:t('Redes','Networks'),identity:t('Identidad','Identity'),
 software:t('Aplicaciones','Applications'),hardware:t('Soporte de equipos','Device support'),other:t('Soporte TI','IT support'),email:t('Mensajería','Messaging'),
 summary:t('Resumen','Summary'),scope:t('Alcance','Scope'),effect:t('Impacto','Impact'),category:t('Categoría','Category'),
 asset:t('Etiqueta de inventario','Asset tag'),place:t('Lugar del incidente','Incident location'),individual:t('Una persona','One person'),
 group:t('Grupo','Group'),organization:t('Toda la empresa','Company-wide'),blocked:t('Bloqueo','Blocked'),degraded:t('Servicio parcial','Degraded'),
 minor:t('Menor','Minor'),retrieval:t('Recuperación','Retrieval'),triage:t('Triaje','Triage'),retry:t('Reintento','Retry'),ack:t('Respuesta recibida','Acknowledged'),
 pending:t('Sin respuesta del flujo','Workflow unavailable'),inference:t('No se pudo validar la respuesta. Comprueba Ollama y el índice.','Response unavailable. Check Ollama and the index.'),
 secret:t('Retira las credenciales del mensaje.','Remove credentials from your message.'),stale:t('La versión ha cambiado. Recarga para revisarla.','Version changed. Reload to review.'),
 unacknowledged:t('Registrada sin acuse válido del flujo','Registered without a valid workflow acknowledgement'),
 unknown:t('No se encuentra la incidencia.','Ticket not found.')
}[k]||t('Revisa los datos o la conexión.','Check your input or connection.'))
const example=()=>info.recordings?.find(x=>x.lang===lang)?.q||t('Me han robado el portátil de trabajo. ¿Qué tengo que hacer?','My work laptop was stolen. What should I do?')
const btn=(id,text,cl='')=>'<button id="'+id+'" class="'+cl+'">'+text+'</button>'
async function api(url,data){
 const res=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 const out=await res.json()
 if(!res.ok)throw Error(out.error)
 return out
}
async function load(url,data){
 if(busy)return
 busy=true;error='';render()
 try{
  run=await api(url,data);localStorage[runKey()]=run.id
  editing=false
  if(['registered','confirmed','cancelled'].includes(run.state))tab='track'
  $('q').value=''
 }catch(e){error=label(e.message)}
 busy=false;render()
}
function ask(q){
 if(!q.trim())return
 if(run&&q.trim()===run.q)return load('/api/runs/'+run.id)
 if(run&&/^(abr(ir|e)|crear?|open|create).*(incidencia|ticket|incident)/i.test(q))return act('open')
 if(run&&/^(cancelar|cancel)$/i.test(q))return act('cancel')
 if(run&&['draft','missing','confirmed'].includes(run.state)){error=t('Usa el formulario o inicia otra consulta.','Use the form or start a new chat.');render();return}
 run=null;tab='src';$('q').value=q
 const id=pending?.q===q&&pending.lang===lang?pending.id:crypto.randomUUID().replaceAll('-','')
 pending={id,q,lang}
 load('/api/ask',{q,lang,mode:'hybrid',id}).then(()=>{if(run)pending=null})
}
function act(op,fields){load('/api/runs/'+run.id,{op,version:run.version,fields})}
function draft(){
 const {state:s,decision:d,fields:f}=run
 if(s==='answer')return run.abstain?'':btn('open',t('Abrir incidencia','Open ticket')+'  →','primary')
 const keys=f.theft?['summary','asset','place']:['summary','category','scope','effect']
 const choices={scope:['','individual','group','organization'],effect:['','blocked','degraded','minor'],category:['security','network','identity','hardware','software','email','other']}
 let out='<article class="'+s+'"><div class="row"><strong>'+label(s)+'</strong><code>v'+run.version+'</code></div>'
 if(s==='cancelled')return out+'<p>'+t('No se creó ninguna incidencia.','No ticket was created.')+'</p></article>'
 if(s==='missing'||editing){
  out+='<p>'+(s==='missing'?t('¿Puedes indicar lo que falta? ','Can you provide the missing details? ')+d.missing.map(label).join(' · '):t('Corrige los datos antes de confirmar.','Correct the details before confirming.'))+'</p><form id="details">'
  for(const k of keys){
   const attrs=' name="'+k+'" id="'+k+'" required '
   out+='<label>'+label(k)+(choices[k]?'<select '+attrs+'>'+choices[k].map(a=>'<option value="'+a+'" '+(f[k]===a?'selected':'')+'>'+(a?label(a):'—')+'</option>').join('')+'</select>':'<input '+attrs+' maxlength="130" '+(k==='asset'?'pattern="[A-Za-z]{2,6}-[0-9]{2,8}" placeholder="LM-204"':k==='place'?'placeholder="Santiago"':'')+' value="'+h(f[k])+'">')+'</label>'
  }
  out+=btn('review',t('Revisar propuesta','Review proposal'),'primary')+'</form>'
 }else{
  if(run.ticket)out+='<h2>'+run.ticket+'</h2>'
  out+='<p>'+h(f.summary)+'</p><dl>'+keys.slice(1).map(k=>'<dt>'+label(k)+'</dt><dd>'+h(choices[k]?label(f[k]):f[k])+'</dd>').join('')+'</dl><strong class="badge">'+d.priority+' · '+label(d.team)+'</strong>'
  out+='<p class="reason">'+d.rule+' · '+(d.rule==='SEC-02'?t('Un equipo fuera de control requiere intervención urgente de Seguridad.','Loss of device custody requires urgent Security intervention.'):d.rule==='SEC-01'?t('Seguridad exige como mínimo P2.','Security requires at least P2.'):label(f.scope)+' × '+label(f.effect))+'</p>'
  if(s==='draft')out+=btn('confirm',t('Confirmar','Confirm')+' v'+run.version,'primary')+btn('edit',t('Editar','Edit'))
  if(s==='confirmed')out+=btn('confirm',t('Reintentar registro','Retry registration'),'primary')
 }
 if(['draft','missing'].includes(s))out+=btn('cancel',t('Cancelar','Cancel'),'quiet')
 return out+'</article>'
}
const meta=p=>h(p.doc)+' · v'+h(p.version)+' · p. '+p.page
function panel(){
 $('src').className=tab==='src'?'active':''
 $('track').className=tab==='track'?'active':''
 const lookup='<form id="lookup"><input aria-label="ID" placeholder="AL-…" required><button>'+t('Consultar','Look up')+'</button></form>'
 let body=''
 if(tab==='track'){
  body=lookup
  if(run)body+='<small>RUN · '+run.id+'</small>'+run.events.map(e=>'<div class="event"><b>'+label(e.event)+'</b> · v'+e.version+'<br><small>'+e.time.slice(11,19)+' UTC · '+h([e.rule,e.priority,e.ticket,e.execution,e.retrieved?.join(', ')].filter(Boolean).join(' '))+'</small></div>').join('')
 }else if(!run?.sources.length){
  body='<div class="empty"><svg width="48" height="48" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 4h16l9 9v29H12zM28 4v10h9M18 22h13m-13 6h13m-13 6h7"/></svg><h3>'+t('Fuentes verificables','Verifiable sources')+'</h3>'+t('Aquí podrás consultar los fragmentos que respaldan cada respuesta.','Review the excerpts supporting each answer here.')+'</div>'
 }else body=run.sources.map((p,i)=>'<div class="source"><small>['+(i+1)+'] '+meta(p)+'</small><h3>'+h(p.title[lang==='es'?0:1])+'</h3><blockquote>'+h(p[lang])+'</blockquote><small>'+p.id+' · '+t('Desde ','From ')+p.from+'</small><button data-source="'+i+'">'+t('Ver documento','View document')+' ↗</button></div>').join('')
 $('panel').innerHTML=body
 if($('lookup'))$('lookup').onsubmit=e=>{e.preventDefault();load('/api/tickets/'+encodeURIComponent(e.target.firstChild.value.trim().toUpperCase()))}
}
async function showDoc(i){
 const p=run.sources[i],pages=await api('/api/docs/'+p.doc)
 $('doc').innerHTML=btn('close','×')+'<h2>'+h(p.title[lang==='es'?0:1])+'</h2>'+pages.map(a=>'<article id="'+a.id+'" class="'+(a.id===p.id?'focus':'')+'"><small>'+meta(a)+' · '+a.id+'</small><p>'+h(a[lang])+'</p></article>').join('')
 $('close').onclick=()=>$('doc').close()
 $('doc').showModal();$(p.id).scrollIntoView({block:'nearest'})
}
function render(){
 const previous=$('details')
 const draftKey=run&&run.id+'-'+run.version
 const unsaved=previous&&previous.dataset.version===draftKey
  ? Array.from(previous.elements).filter(el=>el.name).map(el=>[el.name,el.value]) : []
 document.documentElement.lang=lang
 $('lang').textContent=t('EN','ES')
 $('heading').textContent=t('Asistente de TI','IT assistant')
 $('reset').textContent=t('＋ Nueva consulta','＋ New chat')
 $('src').textContent=t('Fuentes','Sources')+' ('+(run?.sources.length||0)+')'
 $('track').textContent=t('Seguimiento','Activity')
 $('q').placeholder=t('Escribe tu consulta…','Ask a question…')
 $('hint').textContent=t('Entorno de prueba · Usa solo datos ficticios','Test environment · Use fictional data only')
 $('info').textContent=[info.model,info.index,info.workflow==='local'?t('Registro local · sin n8n','Local registration · no n8n'):'n8n'].join('   /   ')
 let body=''
 if(run){
  body='<div class="question">'+h(run.q)+'</div><div class="agent">✳ &nbsp; Lume</div><p>'+h(run.answer)+'</p>'+run.sources.map((p,i)=>'<button data-source="'+i+'" class="cite">['+(i+1)+'] '+meta(p)+'</button>').join('')+'<div>'+draft()+'</div>'
 }else if(!busy){
  body='<div class="welcome"><div class="star">✳</div><h2>'+t('¿En qué puedo ayudarte?','How can I help?')+'</h2><p>'+t('Consulta las políticas de Lume o prepara una incidencia para el equipo de TI.','Explore Lume policies or prepare a ticket for IT.')+'</p>'+btn('demo','<small>'+t('EJEMPLO GUIADO','GUIDED EXAMPLE')+' ↗</small>'+example(),'example')+'</div>'
 }
 if(!busy&&!run)body+='<div class="more">'+[t('¿Cómo conecto la VPN?','How do I connect to the VPN?'),t('¿Cuánto dura el préstamo de un portátil?','How long is a replacement laptop loan?'),t('¿Qué cubre el seguro dental?','What does dental insurance cover?')].map(q=>'<button data-ask>'+q+'</button>').join('')+'</div>'
 $('chat').innerHTML=body+(busy?'<p class="pulse">'+(run?t('Procesando…','Processing…'):t('Buscando fuentes con Qwen… La primera consulta puede tardar un minuto.','Searching sources with Qwen… The first question may take a minute.'))+'</p>':'')+(error?'<p role="alert">'+h(error)+'</p>':'')
 if(info.recordings)renderReplay()
 panel()
 document.querySelectorAll('button,input,select').forEach(el=>el.disabled=busy)
 if($('demo'))$('demo').onclick=()=>ask(example())
 for(const k of ['open','cancel','confirm'])if($(k))$(k).onclick=()=>act(k)
 if($('edit'))$('edit').onclick=()=>{editing=true;render()}
 if($('details')){
  $('details').dataset.version=draftKey
  for(const [key,value] of unsaved)$('details').elements.namedItem(key).value=value
  $('details').onsubmit=e=>{e.preventDefault();act('edit',Object.fromEntries(new FormData(e.target)))}
 }
}
$('composer').onsubmit=e=>{e.preventDefault();ask(info.recordings?$('scenario').value:$('q').value)}
$('reset').onclick=()=>{run=null;pending=null;error='';editing=false;tab='src';delete localStorage[runKey()];$('q').value='';render()}
$('lang').onclick=()=>{lang=localStorage.labLang=t('en','es');render()}
for(const id of ['src','track'])$(id).onclick=()=>{tab=id;panel()}
document.onclick=e=>{const el=e.target.closest('[data-source]');if(el)showDoc(el.dataset.source);if(e.target.matches('[data-ask]'))ask(e.target.textContent)}
function renderReplay(){
 const questions=info.recordings.filter(x=>x.lang===lang).map(x=>x.q)
 const existing=$('scenario')?.value
 if(!$('scenario')){
  $('q').hidden=true
  $('q').required=false
  $('composer').insertAdjacentHTML('afterbegin','<div class="replay"><label for="scenario"></label><select id="scenario"></select><div id="full-question"></div><p></p></div>')
 }
 $('scenario').replaceChildren(...questions.map(q=>new Option(q,q)))
 if(questions.includes(existing))$('scenario').value=existing
 $('scenario').onchange=()=>{$('full-question').textContent=$('scenario').value}
 $('scenario').onchange()
 document.querySelector('.replay label').textContent=t('Consulta grabada','Recorded question')
 document.querySelector('.replay p').textContent=t('Respuestas grabadas de Qwen. La aprobación y la automatización se simulan con un registro local.','Recorded Qwen answers. Approval and automation are simulated using a local record.')
 document.querySelector('.online').textContent=t('Demo grabada','Recorded demo')
 $('info').textContent=t('Sin conexión · SQLite de demostración','Offline · Demo SQLite database')
 $('chat').querySelector('.pulse')?.replaceChildren(t('Procesando…','Processing…'))
 $('chat').querySelector('.more')?.remove()
}
api('/api/info').then(x=>{
 info=x
 const id=localStorage[runKey()]
 if(id)load('/api/runs/'+id)
 else render()
}).catch(()=>{error=t('No se pudo conectar con el laboratorio. Recarga la página.','Cannot reach the lab. Reload the page.');render()})
