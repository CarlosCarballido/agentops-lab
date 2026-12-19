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
 minor:t('Menor','Minor'),retrieval:t('Políticas consultadas','Policies retrieved'),triage:t('Triaje','Triage'),retry:t('Reintento','Retry'),ack:t('Respuesta recibida','Acknowledged'),
 pending:t('Sin respuesta del flujo','Workflow unavailable'),inference:t('No se pudo validar la respuesta. Comprueba Ollama y el índice.','Response unavailable. Check Ollama and the index.'),
 secret:t('Retira las credenciales del mensaje.','Remove credentials from your message.'),stale:t('La versión ha cambiado. Recarga para revisarla.','Version changed. Reload to review.'),
 unacknowledged:t('Registrada sin acuse válido del flujo','Registered without a valid workflow acknowledgement'),
 unknown:t('No se encuentra la incidencia.','Ticket not found.')
}[k]||t('Revisa los datos o la conexión.','Check your input or connection.'))
const example=()=>info.recordings?.find(x=>x.lang===lang)?.q||t('Me han robado el portátil de trabajo. ¿Qué tengo que hacer?','My work laptop was stolen. What should I do?')
const btn=(id,text,cl='')=>'<button id="'+id+'" class="'+cl+'">'+text+'</button>'
const paths={
 plus:'M5 12h14M12 5v14',
 right:'M4 12h16m-7-7 7 7-7 7',
 up:'M12 20V4m-7 7 7-7 7 7',
 down:'m6 9 6 6 6-6',
 close:'m6 6 12 12M6 18 18 6',
 file:'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 12h8m-8 4h6',
 history:'M3 11a9 9 0 1 1 2 7M3 4v7h7m2-4v5l3 2',
 laptop:'M4 16V5h16v11M4 16h16l2 4H2z',
 check:'m4 12 5 5L20 6',
 book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14'
}
const icon=name=>`<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`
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
  if($('scenario'))$('scenario').value=''
 }catch(e){error=label(e.message)}
 busy=false;render()
 const next=error?document.querySelector('[role=alert]'):document.querySelector('#chat article, .question')
 if(next){
  next.tabIndex=-1
  next.focus({preventScroll:true})
  if(next.getBoundingClientRect().top<0||next.getBoundingClientRect().top>innerHeight-80)next.scrollIntoView({block:'start'})
 }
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
 if(s==='answer')return run.abstain?'':btn('open',t('Abrir incidencia','Open ticket')+icon('right'),'primary')
 const keys=f.theft?['summary','asset','place']:['summary','category','scope','effect']
 const choices={scope:['','individual','group','organization'],effect:['','blocked','degraded','minor'],category:['security','network','identity','hardware','software','email','other']}
 let out='<article class="'+s+'"><div class="row"><h3>'+(s==='registered'?icon('check'):'')+label(s)+'</h3><code>v'+run.version+'</code></div>'
 if(s==='cancelled')return out+'<p>'+t('No se creó ninguna incidencia.','No ticket was created.')+'</p></article>'
 if(s==='missing'||editing){
  out+='<p class="form-help">'+(s==='missing'?t('Completa los datos para calcular la prioridad y asignar el equipo','Complete the details to determine priority and routing'):t('Revisa los datos antes de confirmar','Check the details before confirming'))+'</p><form id="details">'
  for(const k of keys){
   const attrs=' name="'+k+'" id="'+k+'" required '
   const missing=d.missing.includes(k)?'<small>'+t('Pendiente','Missing')+'</small>':''
   out+='<label>'+label(k)+missing+(choices[k]?'<select '+attrs+'>'+choices[k].map(a=>'<option value="'+a+'" '+(f[k]===a?'selected':'')+'>'+(a?label(a):'—')+'</option>').join('')+'</select>':'<input '+attrs+' maxlength="130" '+(k==='asset'?'pattern="[A-Za-z]{2,6}-[0-9]{2,8}" placeholder="LM-204"':k==='place'?'placeholder="Santiago"':'')+' value="'+h(f[k])+'">')+'</label>'
  }
  out+='</form><div class="actions"><button id="review" form="details" class="primary">'+t('Revisar propuesta','Review proposal')+'</button>'
 }else{
  if(run.ticket)out+='<h2 class="ticket">'+h(run.ticket)+'</h2>'
  out+='<p>'+h(f.summary)+'</p><dl>'+keys.slice(1).map(k=>'<dt>'+label(k)+'</dt><dd>'+h(choices[k]?label(f[k]):f[k])+'</dd>').join('')+'</dl>'
  out+='<div class="decision"><span>'+t('Prioridad','Priority')+'</span><strong class="priority '+h(d.priority)+'">'+h(d.priority)+'</strong><span>'+t('Equipo','Team')+'</span><strong>'+label(d.team)+'</strong></div>'
  out+='<p class="reason">'+h(d.rule)+' · '+(d.rule==='SEC-02'?t('Seguridad debe intervenir de inmediato si un equipo se pierde o es robado','Security must act immediately if a device is lost or stolen'):d.rule==='SEC-01'?t('Seguridad exige como mínimo P2','Security requires at least P2'):label(f.scope)+' × '+label(f.effect))+'</p>'
  out+='<div class="actions">'
  if(s==='draft')out+=btn('confirm',t('Confirmar','Confirm')+' v'+run.version,'primary')+btn('edit',t('Editar','Edit'))
  if(s==='confirmed')out+=btn('confirm',t('Reintentar registro','Retry registration'),'primary')
 }
 if(['draft','missing'].includes(s))out+=btn('cancel',t('Cancelar','Cancel'),'quiet')
 return out+'</div></article>'
}
const meta=p=>h(p.doc)+' · v'+h(p.version)+' · p. '+h(p.page)
const titleOf=p=>h(p.title[lang==='es'?0:1])
const reference=i=>'<span class="reference">'+(i+1)+'</span>'
function sources(){
 if(!run?.sources.length){
  const policies=info.policies||[]
  const title=run?t('Sin fuentes citadas','No sources cited'):t('Políticas disponibles','Available policies')
  const description=run?t('Esta respuesta no incluye referencias a las políticas de Lume','This answer has no references to Lume policies'):
   t('Aquí verás los fragmentos que cita el asistente','The passages cited in your answer will appear here')
  return `<div class="empty"><h3>${title}</h3><p>${description}</p>
   ${run?'':'<ul>'+policies.map(p=>`<li>${icon('file')}<span>${titleOf(p)}<code>${h(p.doc)} · v${h(p.version)}</code></span></li>`).join('')+'</ul>'}</div>`
 }
 return run.sources.map((p,i)=>`<div class="source">
   <div class="marker">${reference(i)}<code>${meta(p)}</code></div>
   <h3>${titleOf(p)}</h3>
   <blockquote>${h(p[lang])}</blockquote>
   <small>${h(p.id)} · ${t('Vigente desde el ','Effective ')}${h(p.from)}</small>
   <button data-source="${i}">${icon('book')}${t('Ver documento','View document')}</button>
  </div>`).join('')
}
function activity(){
 const idLabel=t('ID de incidencia','Ticket ID')
 const lookup=`<form id="lookup"><label for="ticket-id">${idLabel}</label>
  <input id="ticket-id" name="ticket" placeholder="AL-…" required>
  <button>${t('Consultar','Look up')}</button></form>`
 if(!run)return lookup+'<p class="note">'+t('Introduce el ID de una incidencia registrada para consultar su historial','Enter a registered ticket ID to view its history')+'</p>'
 const events=run.events.map(e=>{
  const stage=e.event==='triage' && Array.isArray(e.missing) ? (e.missing.length?'missing':'draft') : e.event
  const details=[e.missing?.map(label).join(', '),e.rule,e.priority,e.team&&label(e.team),e.ticket,e.execution,e.retrieved?.join(', ')].filter(Boolean).join(' · ')
  return `<li class="event"><div class="row"><strong>${label(stage)}</strong><code>v${e.version}</code></div>
   <small>${h(e.time.slice(11,19))} UTC</small>${details?'<code>'+h(details)+'</code>':''}</li>`
 }).join('')
 return lookup+`<div class="run-id">${t('Ejecución','Run')}<code>${h(run.id)}</code></div><ol>${events}</ol>`
}
function panel(){
 for(const id of ['src','track'])$(id).setAttribute('aria-pressed',String(tab===id))
 $('panel').setAttribute('aria-labelledby',tab)
 $('panel').innerHTML=tab==='track'?activity():sources()
 if($('lookup'))$('lookup').onsubmit=e=>{
  e.preventDefault()
  load('/api/tickets/'+encodeURIComponent(e.target.elements.ticket.value.trim().toUpperCase()))
 }
}
async function showDoc(i){
 const current=run,p=current.sources[i]
 let pages
 try{
  pages=await api('/api/docs/'+encodeURIComponent(p.doc))
 }catch{
  if(current===run){
   error=t('No se pudo abrir el documento. Vuelve a intentarlo.','Could not open the document. Please try again.')
   render()
  }
  return
 }
 if(current!==run||$('doc').open)return
 $('doc').innerHTML=`<div class="row doc-heading">
  <h2 id="doc-title">${titleOf(p)}</h2>
  <button id="close" aria-label="${t('Cerrar','Close')}">${icon('close')}</button>
 </div><div class="pages">${pages.map(a=>`<article id="${h(a.id)}" class="${a.id===p.id?'focus':''}">
   <div class="marker">${a.id===p.id?reference(Number(i)):''}<code>${meta(a)} · ${h(a.id)}</code></div>
   <p>${h(a[lang])}</p></article>`).join('')}</div>`
 $('close').onclick=()=>$('doc').close()
 $('doc').showModal()
 $(p.id)?.scrollIntoView({block:'center'})
}
function welcome(){
 const suggestions=[t('¿Cómo conecto la VPN?','How do I connect to the VPN?'),t('¿Cuánto dura el préstamo de un portátil?','How long is a replacement laptop loan?'),t('¿Qué cubre el seguro dental?','What does dental insurance cover?')]
 return `<div class="welcome">
   <h2>${t('Consulta las políticas de Lume','Explore Lume policies')}</h2>
   <p>${t('Comprueba la respuesta en la política citada y revisa la incidencia antes de registrarla','Check the answer against the cited policy and review your ticket before submitting it')}</p>
   <button id="demo" class="example">
    <span><small>${icon('laptop')}${t('Ejemplo guiado','Guided example')}</small>${h(example())}</span>
    ${icon('right')}
   </button>
   ${info.recordings?'':'<div class="more">'+suggestions.map(q=>'<button data-ask>'+q+'</button>').join('')+'</div>'}
  </div>`
}
function conversation(){
 const citations=run.sources.map((p,i)=>`<button data-source="${i}" class="cite">${reference(i)}${meta(p)}</button>`).join('')
 return `<div class="question" lang="${h(run.lang)}">${h(run.q)}</div>
  <strong class="agent">Lume</strong><p lang="${h(run.lang)}">${h(run.answer)}</p>
  ${citations?'<div class="citations">'+citations+'</div>':''}${draft()}`
}
function render(){
 const previous=$('details')
 const draftKey=run&&run.id+'-'+run.version
 const unsaved=previous&&previous.dataset.version===draftKey
  ? Array.from(previous.elements).filter(el=>el.name).map(el=>[el.name,el.value]) : []
 document.documentElement.lang=lang
 $('lang').textContent=t('EN','ES')
 $('lang').setAttribute('aria-label',t('Cambiar a inglés','Switch to Spanish'))
 $('heading').textContent=t('Asistente de TI','IT assistant')
 $('reset').innerHTML=icon('plus')+t('Nueva consulta','New chat')
 $('src').innerHTML=icon('book')+t('Fuentes','Sources')+(run?'<span class="count">'+run.sources.length+'</span>':'')
 $('track').innerHTML=icon('history')+t('Seguimiento','Activity')
 $('q').placeholder=t('Escribe tu consulta','Ask a question')
 $('q').setAttribute('aria-label',$('q').placeholder)
 $('send').innerHTML=icon('up')
 $('send').setAttribute('aria-label',t('Enviar consulta','Send question'))
 $('hint').textContent=t('Usa solo datos ficticios','Use fictional data only')
 document.querySelector('.online').textContent=info.recordings?t('Demo grabada','Recorded demo'):'Local'
 $('info').textContent=info.recordings?'':
  [info.model,info.index,info.workflow==='local'?t('Registro local · sin n8n','Local registration · no n8n'):'n8n'].join('  /  ')
 const body=run?conversation():busy?'':welcome()
 const status=run||info.recordings?t('Procesando…','Processing…'):t('Buscando fuentes con Qwen… La primera consulta puede tardar un minuto.','Searching sources with Qwen… The first question may take a minute.')
 $('chat').innerHTML=body+(busy?'<p class="status">'+status+'</p>':'')+(error?'<p role="alert">'+h(error)+'</p>':'')
 if(info.recordings)renderReplay()
 panel()
 document.querySelectorAll('button,input,select').forEach(el=>el.disabled=busy)
 if(info.recordings)$('send').disabled=busy||!$('scenario').value
 if($('demo'))$('demo').onclick=()=>ask(example())
 for(const k of ['open','cancel','confirm'])if($(k))$(k).onclick=()=>act(k)
 if($('edit'))$('edit').onclick=()=>{editing=true;render();$('summary').focus()}
 if($('details')){
  $('details').dataset.version=draftKey
  for(const [key,value] of unsaved)$('details').elements.namedItem(key).value=value
  $('details').onsubmit=e=>{e.preventDefault();act('edit',Object.fromEntries(new FormData(e.target)))}
 }
}
$('composer').onsubmit=e=>{e.preventDefault();ask(info.recordings?$('scenario').value:$('q').value)}
$('reset').onclick=()=>{run=null;pending=null;error='';editing=false;tab='src';delete localStorage[runKey()];$('q').value='';if($('scenario'))$('scenario').value='';render();($('scenario')||$('q')).focus()}
$('lang').onclick=()=>{lang=localStorage.labLang=t('en','es');render()}
for(const id of ['src','track'])$(id).onclick=()=>{tab=id;panel()}
document.onclick=e=>{const el=e.target.closest('[data-source]');if(el)showDoc(el.dataset.source);if(e.target.matches('[data-ask]'))ask(e.target.textContent)}
function renderReplay(){
 const questions=info.recordings.filter(x=>x.lang===lang).map(x=>x.q)
 if(!$('scenario')){
  $('q').hidden=true
  $('q').required=false
  $('composer').classList.add('replay')
  $('composer').insertAdjacentHTML('afterbegin',`
   <div class="row"><label for="scenario"></label><small id="total"></small></div>
   <div class="picker">
    <select required id="scenario"></select>
    <span id="full-question" aria-hidden="true"></span>${icon('down')}
   </div>`)
  $('composer').insertAdjacentHTML('beforeend','<small id="recording-note"></small>')
 }
 const select=$('scenario')
 const existing=select.value
 const placeholder=new Option(t('Elige una consulta','Choose a question'),'')
 placeholder.disabled=true
 select.replaceChildren(placeholder,...questions.map(q=>new Option(q,q)))
 select.value=questions.includes(existing)?existing:''
 const displayQuestion=()=>$('full-question').textContent=select.value||placeholder.text
 select.onchange=()=>{displayQuestion();$('send').disabled=!select.value||busy}
 displayQuestion()
 document.querySelector('.replay label').textContent=t('Consultas grabadas','Recorded questions')
 $('total').textContent=questions.length+t(' en español',' in English')
 $('recording-note').textContent=t('Demo sin conexión con respuestas grabadas de Qwen. El registro se simula en SQLite local.','Offline demo with recorded Qwen answers. Registration is simulated in a local SQLite database.')
}
api('/api/info').then(x=>{
 info=x
 const id=localStorage[runKey()]
 if(id)load('/api/runs/'+id)
 else render()
}).catch(()=>{error=t('No se pudo conectar con el laboratorio. Recarga la página.','Cannot reach the lab. Reload the page.');render()})
