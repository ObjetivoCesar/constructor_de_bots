"use strict";
const $ = id => document.getElementById(id), escapeHTML = s => String(s??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const fmt = v=>escapeHTML(v).replaceAll("_"," "), pct=v=>Number.isFinite(v)?(v*100).toFixed(1)+" %":"—";
const answerLabel = value=>({
  precios_y_cotizaciones:"Precios y cotizaciones",intervencion_cesar:"Intervención de César",
  informacion_comercial:"Información comercial",intencion_de_compra:"Intención de compra",
  renovacion_o_ampliacion:"Renovación o ampliación",distribucion:"Distribución",
  estrategica:"Estratégica",sin_oportunidad:"Sin oportunidad",informacion_insuficiente:"Información insuficiente",
  asistencia_operativa:"Asistencia operativa",comisiones_y_atribucion:"Comisiones y atribución",
  distribucion_y_activaciones:"Distribución y activaciones",documentacion:"Documentación",facturacion:"Facturación",
  persona_especifica:"Persona específica"
})[value]||String(value).replaceAll("_"," ").replace(/^./,c=>c.toUpperCase());
const answerText = value=>escapeHTML(answerLabel(value));
const money = v=>v==null?"—":"$"+v.toFixed(8);
const tile=(k,v)=>'<div class="tile"><small>'+k+'</small><strong>'+v+'</strong></div>';
let lab, turns, sessions, judgments, outcomes, active, selected, busy=false, stop=false;
const endpoint="/api/local/jev";
async function api(path="",body){
  const res=await fetch(endpoint+path,body?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}:{cache:"no-store"});
  if(!res.ok){const detail=(await res.json().catch(()=>({}))).detail;
    throw Error(typeof detail==="string"?detail:"Solicitud rechazada · HTTP "+res.status)}
  return res.json();
}
function notice(text=""){$("notice").textContent=text;$("notice").hidden=!text}
function status(){
  const count=Object.values(lab.flags).filter(Boolean).length;
  $("status").textContent=(lab.configured?"Jev configurado":"Falta JEV")+" · "+count+" preguntas activas"+(lab.adn?" · ADN comercial activo":"");
}
async function task(fn){
  if(busy)return;
  busy=true;notice();$("status").textContent="Procesando…";
  $("lab").setAttribute("aria-busy","true");
  try{await fn()}catch(e){notice(e.message)}finally{busy=false;if(lab)status();$("lab").removeAttribute("aria-busy")}
}
const drafts=new Map();
const finalReview=t=>judgments[t.id+".decision_final"];
// Los eventos conservan [área, tarea]. Tanto el título como los indicadores
// usan el mismo destino que el selector, sin convertir la tarea en otro destino.
function destination([area,task]){
  if(task==="Revisión de César")return "Intervención de César";
  if(area==="Atención directa")return task==="aclarar"?"Solicitar aclaración":"Respuesta directa";
  return area;
}
function routeOptions(values,selected,placeholder,omit){
  return '<option value="">'+placeholder+'</option>'+values.filter(x=>x!==omit).map(x=>
    '<option'+(x===selected?' selected':'')+'>'+escapeHTML(x)+'</option>').join("");
}
function routeEditor(t,order){
  const d=t.data, j=finalReview(t), pending=drafts.get(t.id);
  const state=pending||j||{}, first=state.value||"",second=state.alternative||"";
  const direct=[first,second].includes("Respuesta directa");
  const wrong=state.errors||{};
  const rows=order.map(k=>{
    const checked=Object.hasOwn(wrong,k),why=pending?wrong[k]:wrong[k]?.reason;
    return '<div class="mark"><label><input type="checkbox" data-flag="'+k+'" '+(checked?'checked':'')+'> '+
      escapeHTML(d.labels[k])+' · '+answerText(d.answers[k].choice)+' ('+pct(d.answers[k].confidence)+')</label>'+
      '<textarea aria-label="Motivo de error en '+escapeHTML(d.labels[k])+'" rows="2" maxlength="500" name="why-'+k+'" placeholder="¿Por qué es incorrecta esta respuesta?" '+(checked?'required':'hidden disabled')+'>'+escapeHTML(why)+'</textarea></div>'
  }).join("");
  const summary=j?'<div class="review-result"><b>Revisión guardada</b><p>Principal · '+escapeHTML(j.value)+
    (j.alternative?'<br>Secundaria · '+escapeHTML(j.alternative):"")+(j.direct?'<br>Respuesta directa · '+escapeHTML(j.direct):"")+
    '</p><p>'+escapeHTML(j.reason)+'</p><small>'+Object.keys(j.errors).length+' respuestas marcadas como incorrectas</small>'+
    '<button data-edit-route="yes">Editar revisión</button></div>':"";
  return summary+'<form id="routeReview" class="review" '+(j&&!pending?'hidden':'')+'>'+
    '<h3>¿Quién debería atender este mensaje?</h3><div class="choices">'+
    '<label>Principal<select name="value" required>'+routeOptions(lab.routes,first,"Elige un destino")+'</select></label>'+
    '<label>Secundaria · opcional<select name="alternative">'+routeOptions(lab.routes,second,"Solo la principal",first)+'</select></label></div>'+
    '<div id="directBox" '+(direct?"":"hidden")+'><label>Tipo de respuesta directa<select name="direct">'+routeOptions(lab.direct,state.direct,"Sin especificar")+'</select></label></div>'+
    '<label>Motivo general · opcional<textarea name="reason" rows="2" maxlength="800" placeholder="¿Cómo debería atenderse este mensaje?">'+escapeHTML(state.reason)+'</textarea></label>'+
    '<fieldset><legend>¿Qué respuestas de Jev son incorrectas?</legend><small>Marca solo los errores y explica cada uno. Las demás quedan sin calificar.</small>'+rows+'</fieldset>'+
    (d.group==="manual"?'<label class="check"><input type="checkbox" name="share" '+(state.share_reason?"checked":"")+'> Compartir también los motivos con Jev en ejemplos futuros. Solo texto ficticio.</label><small>Los destinos y las opciones que se deben evitar se reutilizan en esta ronda. Los motivos son privados salvo que marques la casilla.</small>':'')+
    '<p role="alert" class="bad"></p><div class="tools"><button type="submit" class="primary">Guardar revisión</button>'+(j?'<button type="button" data-cancel-route="yes">Cancelar</button>':'')+'</div></form>'
}
const outcome=s=>outcomes[s]??"pendiente";
function page(id){
  document.querySelectorAll("#lab section").forEach(el=>el.hidden=el.id!==id);
  document.querySelectorAll("[data-page]").forEach(el=>el.classList.toggle("on",el.dataset.page===id));
  if(id==="kpi")metrics();
  if(id==="matrix")matrix();
}
async function load(){
  lab=await api();turns=[];sessions=new Map();judgments={};outcomes={};
  for(const e of lab.events){
    const d=e.data;
    if(e.kind==="review"&&d.question==="decision_final")judgments[d.target+"."+d.question]=d;
    if(e.kind==="outcome")outcomes[e.session]=d.value;
    if(["turn","failure"].includes(e.kind)){
      if(!sessions.has(e.session))sessions.set(e.session,[]);
      sessions.get(e.session).push(e);
      if(e.kind==="turn")turns.push(e)
    }
  }
  draw();settings();matrix();metrics()
}
function choose(s,id){
  if(active!==s){$("previous").value="";$("message").value="";$("report").value=""}
  active=s;selected=id;draw();page("test");
}
function draw(){
  const all=sessions.get(active)||[],t=all.find(v=>v.id===selected)||all.at(-1);
  selected=t?.id;
  $("sessions").innerHTML='<option value="">Nueva conversación</option>'+[...sessions].reverse().map(([s,items])=>{
    const d=items[0].data;
    return '<option value="'+s+'">'+(d.case?"#"+d.case+" · ":"")+escapeHTML(d.text.slice(0,52))+" · "+outcome(s)+'</option>'
  }).join("");
  $("sessions").value=active||"";
  $("turns").innerHTML=all.map((v,i)=>'<button data-turn="'+v.id+'" class="'+(v===t?"active":"")+'">T'+(i+1)+'</button>').join("");
  $("send").hidden=!!t?.data.case;
  $("outcome").innerHTML="";
  if(!t){
    $("answers").innerHTML='<h2>Revisión del mensaje</h2><p>Clasifica un ejemplo o abre un caso de la matriz. Selecciona un destino principal y, si corresponde, uno secundario. Puedes señalar los errores en una sola revisión.</p><div class="tiles">'+tile("Conversaciones",sessions.size)+tile("Mensajes clasificados",turns.length)+tile("Revisiones manuales",Object.keys(judgments).length)+'</div><button data-open="matrix">Ver casos de referencia →</button> <button id="reserved">Ver indicadores de reserva</button>';
    return
  }
  const d=t.data;
  if(t.kind==="failure"){$("answers").innerHTML='<h2>Sin clasificación</h2><p>'+escapeHTML(d.error)+'</p><blockquote>'+escapeHTML(d.text)+'</blockquote>';return}
  $("outcome").innerHTML='<label>Resultado de la conversación<select id="result">'+["pendiente","venta","sin venta","derivada"].map(x=>'<option '+(x===outcome(active)?"selected":"")+'>'+x+'</option>').join("")+'</select></label><small>Prueba sintética. No demuestra relación con ventas.</small>';
  $("result").onchange=()=>change("outcome","",$("result").value,outcomes[active]);
  const keys=Object.keys(d.questions), order=lab.questions.map(q=>q.id).filter(k=>keys.includes(k));
  const examples=(d.referencias||[]).map(r=>{
    const source=lab.events.find(e=>e.id===r.turn)?.data;
    return '<li>'+escapeHTML(r.question==="decision_final"?"Destino":d.labels?.[r.question]||r.question)+' → '+fmt(r.value)+(r.alternative?" / "+fmt(r.alternative):"")+(r.errors?.length?" · Evitar en este caso: "+r.errors.map(k=>escapeHTML(d.labels[k])).join(", "):"")+' · '+escapeHTML(source?.text||"Ejemplo archivado")+'</li>';
  });
  const show=k=>{
    const a=d.answers[k],q=d.questions[k],err=finalReview(t)?.errors[k];
    return '<div class="item"><div class="row"><strong>'+escapeHTML(d.labels[k])+'</strong><span class="chip">'+answerText(a.choice)+' · '+pct(a.confidence)+'</span></div>'+
      (err?'<p class="bad">Incorrecta · '+escapeHTML(err.reason)+'</p>':'')+
      '<details><summary>Ver pregunta e instrucciones</summary><small>'+escapeHTML(q.instructions)+'</small></details>'+
      '<details><summary>Probabilidades</summary><p>Sin esta respuesta → '+escapeHTML(destination(d.without[k]))+'</p>'+
      Object.entries(a.probabilities).sort((a,b)=>b[1]-a[1]).map(([x,v])=>'<div class="prob"><span title="'+escapeHTML(q.criteria[x])+'">'+answerText(x)+'</span><progress value="'+v+'" max="1"></progress>'+pct(v)+'</div>').join("")+'</details></div>'
  };
  const title=destination(d.decision);
  $("answers").innerHTML='<small>Destino</small><div class="row"><h2>'+escapeHTML(title)+'</h2><span class="chip">'+fmt(d.group)+(d.case?' · #'+d.case:'')+'</span></div><small>'+(d.adn?.includes("adn-oportunidades.md")?"ADN comercial y capacidades empresariales":d.adn?"Con ADN comercial":"Sin ADN comercial")+" · "+keys.length+(keys.length===1?" pregunta":" preguntas")+' · sin acciones externas</small><blockquote>'+escapeHTML(d.text)+'</blockquote>'+
    (d.fecha_actual?'<small>Mensaje · '+escapeHTML(d.fecha_actual)+' · Anterior · '+escapeHTML(d.ultima_interaccion||"sin fecha")+'</small>':"")+
    (d.report?'<p>Informe · '+escapeHTML(d.report)+'</p>':"")+
    '<div class="tiles">'+tile("Entrada / salida",d.tokens+" / "+(d.output??"—"))+tile("Costo USD",money(d.cost))+tile("Tiempo",d.ms+" ms")+'</div><small>'+escapeHTML(d.model)+' · '+d.version+' · '+d.policy+' · '+new Date(t.at).toLocaleString()+'</small>'+
    (examples.length?'<details><summary>Revisiones usadas · '+examples.length+'</summary><ul>'+examples.join("")+'</ul></details>':d.referencias?'<p>Sin ejemplos de revisiones anteriores en esta prueba.</p>':'')+
    routeEditor(t,order)+'<h3>Detalle de las respuestas de Jev</h3>'+order.map(show).join("");
}
function change(kind,question,value,previous){
  const target=selected;
  const y=window.scrollY;
  let reason="";
  if(previous&&previous!==value){reason=prompt("Motivo de corrección, mínimo 10 caracteres sin espacios. No incluyas datos personales.");if(!reason){draw();return}}
  task(async()=>{
    const expanded=$("others")?.open;
    try{await api("/change",{kind,target,question,value,reason});await load();
      if(kind==="review")notice("Revisión guardada. Solo las pruebas manuales con la misma instrucción, alternativas y ADN sirven de ejemplo.")}
    finally{draw();if(expanded&&$("others"))$("others").open=true;window.scrollTo(0,y)}
  })
}
function settings(){
  const active=lab.questions.filter(q=>lab.flags[q.id]), inactive=lab.questions.filter(q=>!lab.flags[q.id]);
  const item=q=>'<div class="item"><div class="row"><strong>'+escapeHTML(q.label)+'</strong><button data-toggle="'+q.id+'">'+(lab.flags[q.id]?'Desactivar':'Activar')+'</button></div>'+
    '<details><summary>Instrucciones y alternativas</summary><small>'+escapeHTML(q.instructions)+'</small>'+Object.entries(q.criteria).map(([k,v])=>'<p>'+answerText(k)+' · '+escapeHTML(v)+'</p>').join("")+'</details></div>';
  $("config").innerHTML='<h3>Activas ('+active.length+')</h3>'+active.map(item).join("")+
    '<details><summary>Inactivas ('+inactive.length+')</summary>'+inactive.map(item).join("")+'</details>';
}
function metrics(){
  const group=$("sample").value, result=$("filter").value,n=Number($("window").value);
  const eligible=turns.filter(t=>t.data.policy===lab.policy&&(group==="todos"||t.data.group===group)&&(!result||outcome(t.session)===result));
  const ids=[...new Set(eligible.map(t=>t.session).reverse())].slice(0,n||Infinity);
  const list=eligible.filter(t=>ids.includes(t.session));
  const sum=k=>list.reduce((s,t)=>s+t.data[k],0);
  const graded=list.filter(finalReview);
  const matched=graded.filter(t=>finalReview(t).value===destination(t.data.decision)).length;
  const secondary=graded.filter(t=>finalReview(t).alternative===destination(t.data.decision)).length;
  const mistakes=graded.flatMap(t=>Object.entries(finalReview(t).errors).map(([k,e])=>
    '<p><button data-view="'+t.id+'">'+escapeHTML(t.data.labels[k])+' · '+answerText(e.choice)+'</button> '+escapeHTML(e.reason)+'</p>'));
  $("metrics").innerHTML='<div class="tiles">'+tile("Conversaciones",ids.length)+tile("Pruebas",list.length)+tile("Revisadas",graded.length)+
    tile("Coincide principal",matched)+tile("Coincide secundaria",secondary)+tile("Errores señalados",mistakes.length)+
    tile("Costo USD",money(sum("cost")))+tile("Media",list.length?Math.round(sum("ms")/list.length)+" ms":"—")+tile("Tokens",sum("tokens"))+'</div>'+
    '<small>Se compara el destino del sistema con tus dos opciones. Solo cuentan como errores de módulo los señalados expresamente. Las pruebas archivadas quedan fuera.</small>'+
    '<h3>Pruebas de esta ronda</h3>'+list.slice().reverse().map(t=>{
      const j=finalReview(t);
      return '<div class="item"><button data-view="'+t.id+'">Abrir prueba</button> '+escapeHTML(t.data.text)+'<small>Destino · '+escapeHTML(destination(t.data.decision))+'</small>'+
        (j?'<p>Principal · '+escapeHTML(j.value)+(j.alternative?' · Secundaria · '+escapeHTML(j.alternative):"")+(j.direct?' · '+escapeHTML(j.direct):"")+'</p>':'<small>Sin revisar</small>')+
        Object.entries(j?.errors||{}).map(([k,e])=>'<p class="bad">Incorrecta · '+escapeHTML(t.data.labels[k])+' · '+answerText(e.choice)+' — '+escapeHTML(e.reason)+'</p>').join("")+'</div>'
    }).join("")+'<h3>Contraejemplos</h3>'+(mistakes.join("")||'<small>Ninguno registrado.</small>')

}
function matrix(){
  const list=lab.cases.filter(c=>c.group===$("group").value);
  const seen=new Map(turns.map(t=>[t.data.case,t]));
  $("progress").textContent=list.filter(c=>seen.has(c.id)).length+" / "+list.length+" clasificados";
  $("cases").innerHTML=list.map(c=>{
    const t=seen.get(c.id);
    return '<div class="item"><div class="row"><strong>#'+c.id+' · '+escapeHTML(c.text)+'</strong>'+(t?'<button data-view="'+t.id+'">Revisar · '+escapeHTML(destination(t.data.decision))+'</button>':'<button data-case="'+c.id+'">Clasificar</button>')+'</div><small>'+escapeHTML(c.report)+'</small><details><summary>Referencia histórica · '+fmt(c.expected.flujo)+' / '+fmt(c.expected.producto)+'</summary>'+Object.entries(c.expected).map(([k,v])=>fmt(k)+' → '+fmt(v)).join(" · ")+'</details></div>'
  }).join("")
}
async function send(c){
  const session=c?crypto.randomUUID():active||crypto.randomUUID();
  const r=await api("/turn",{session,case:c||null,text:c?"":$("message").value,report:c?"":$("report").value,previous_at:c?null:($("previous").value||null),synthetic:c?true:$("consent").checked,request_id:crypto.randomUUID()});
  if(!r.ok)throw Error(r.error||"Clasificación fallida");
  return {session,id:r.id}
}
$("send").onsubmit=e=>{e.preventDefault();task(async()=>{
  $("run").disabled=true;
  try{
    const r=await send();await load();choose(r.session,r.id);$("previous").value="";$("message").value="";$("report").value="";
    $("answers").scrollIntoView({block:"nearest"})
  }catch(err){await load();$("answers").textContent=err.message;throw err}
  finally{$("run").disabled=false}
})};
$("fresh").onclick=()=>{if(!busy){$("previous").value="";$("message").value="";$("report").value="";choose(null)}};
$("sessions").onchange=e=>choose(e.target.value);
for(const id of ["window","filter","sample"])$(id).onchange=metrics;
$("group").onchange=matrix;
$("stop").onclick=()=>{stop=true};
$("batch").onclick=()=>task(async()=>{
  const list=lab.cases.filter(c=>c.group===$("group").value&&!turns.some(t=>t.data.case===c.id));
  if(!list.length)return notice("No hay casos pendientes.");
  if(!confirm("¿Enviar "+list.length+" ejemplos sintéticos a Jev con costo por tokens?"))return;
  stop=false;$("stop").hidden=false;$("batch").disabled=true;$("group").disabled=true;
  try{for(const [i,c] of list.entries()){
    if(stop)break;
    $("progress").textContent="Procesando "+(i+1)+" / "+list.length;await send(c.id)
  }}finally{$("stop").hidden=true;$("batch").disabled=false;$("group").disabled=false;await load()}
});
$("lab").onclick=e=>{
  const d=e.target.dataset;
  if(e.target.id==="reserved"){$("sample").value="reserva";$("window").value="0";return page("kpi")}
  if(d.page==="settings"&&!busy)return task(async()=>{
    page("settings");
    $("config").textContent="Consultando configuración…";
    try{const fresh=await api();lab.questions=fresh.questions;lab.flags=fresh.flags;lab.adn=fresh.adn;settings()}
    catch(err){$("config").textContent="No se pudo actualizar la configuración.";throw err}
  });
  if(d.page||d.open)return page(d.page||d.open);
  if(busy)return;
  if(d.view){const t=turns.find(t=>t.id===d.view);choose(t.session,t.id);window.scrollTo(0,0)}
  if(d.turn)choose(active,d.turn);
  if(d.case)task(async()=>{try{const r=await send(+d.case);await load();choose(r.session,r.id)}finally{await load()}});
  if(d.toggle){
    const v=lab.flags[d.toggle]?"off":"on";
    if(confirm("¿Confirmas "+(v==="off"?"desactivar ":"activar ")+d.toggle+" para próximos mensajes? Se conserva el historial."))change("toggle",d.toggle,v)
  }
  if(d.editRoute){$("routeReview").hidden=false;$("routeReview").elements.namedItem("value").focus()}
  if(d.cancelRoute){drafts.delete(selected);draw()}
};
function readRoute(f){
  const v=new FormData(f), errors={};
  for(const box of f.querySelectorAll("[data-flag]:checked"))errors[box.dataset.flag]=v.get("why-"+box.dataset.flag);
  return {value:v.get("value"),alternative:v.get("alternative"),direct:v.get("direct")||"",reason:v.get("reason"),errors,share_reason:v.has("share")};
}
$("answers").oninput=e=>{
  const f=e.target.closest("#routeReview");
  if(!f)return;
  const main=f.elements.namedItem("value"),secondary=f.elements.namedItem("alternative");
  if(e.target===main)secondary.innerHTML=routeOptions(lab.routes,secondary.value,"Solo la principal",main.value);
  $("directBox").hidden=![main.value,secondary.value].includes("Respuesta directa");
  if($("directBox").hidden)f.elements.namedItem("direct").value="";
  if(e.target.dataset.flag){
    const why=f.elements.namedItem("why-"+e.target.dataset.flag);
    why.disabled=why.hidden=!e.target.checked;why.required=e.target.checked;
    if(e.target.checked)why.focus()
  }
  drafts.set(selected,readRoute(f))
};
$("answers").onsubmit=e=>{
  e.preventDefault();
  const f=e.target,target=selected,data=readRoute(f);
  if(busy)return;
  task(async()=>{
    try{
      await api("/change",{kind:"review",target,question:"decision_final",...data});
      drafts.delete(target);await load();
      notice("Revisión guardada. "+(data.share_reason?"Motivos incluidos en ejemplos compatibles.":"Los motivos quedan en el laboratorio local."))
    }catch(err){f.querySelector('[role="alert"]').textContent=err.message}
  })
};
task(async()=>{
  await load();
  const target=location.hash.slice(1);
  if(["reserva","desarrollo","todos","manual"].includes(target)){
    $("sample").value=target;$("window").value="0";page("kpi")
  }else if(target.startsWith("turno-")){
    const t=turns.find(t=>t.id===target.slice(6));
    if(t)choose(t.session,t.id)
  }else if(target.startsWith("caso-")){
    const t=turns.find(t=>t.data.case===Number(target.slice(5)));
    if(t)choose(t.session,t.id)
  }
});
