"use strict";
const $ = q => document.querySelector(q);
const publicView = new URLSearchParams(location.search).get("publico")==="1";
const base = "/api/local/memory";
const names = {biblioteca:"Biblioteca",registro:"Registro del original",memoria:"Recuperación de memoria",jev:"Jev · seis preguntas",
  razonador:"Razonador",derivacion:"Otros destinos",comercial:"Comercial",fuentes:"Fuentes autorizadas",
  redactor:"Redactor Comercial",generada:"Respuesta almacenada",mostrada:"Confirmación del widget",
  historiador:"Historiador",guardar:"Informe, etiquetas y ficha",relectura:"Relectura de PostgreSQL",
  aclaracion_mostrada:"Aclaración mostrada"};
const prompts = ["jev","razonador","comercial","redactor","historiador"];
const labels = {running:["…","En curso"],succeeded:["✓","Completado"],skipped:["–","Omitido"],failed:["!","Error"]};
const tables = {contact:"Identidad ficticia de empresa",contact_identity:"Referencia local protegida",
  conversation:"Conversación de este producto",conversation_turn:"Orden, turno anterior, reintento y ejecución",
  conversation_message:"Ambos textos originales y sus autores",message_display:"Confirmación de lo mostrado",
  conversation_context:"Informe por versión y pregunta literal",extracted_fact:"Etiquetas, cita y mensaje de origen",
  product_dossier:"Versiones de los datos declarados",correction_witness:"Valor anterior, nuevo y motivo",
  input_event:"Metadatos de recepción",execution_trace:"Estado y duración por etapa",
  turn_evidence:"Solicitudes, salidas y evidencia de cada intento"};
let cid, data, selected, stage, view="detail", busy=false, cursor=0, seq=0, pending, lastArticle="",follow=true;
const time = s => new Date(s).toLocaleTimeString("es-CO",{timeZone:"America/Bogota",hour12:false});
function el(parent,tag,text,cls) {
  const n=document.createElement(tag);
  if(text!=null)n.textContent=text;
  if(cls)n.className=cls;
  parent.append(n); return n;
}
function option(parent,text,value) { const o=el(parent,"option",text);o.value=value; }
function link(parent,text,url) {const a=el(parent,"a",text);a.href=url;a.target="_blank";a.rel="noopener";}
function box(parent,title,obj,open=false) {
  const d=el(parent,"details");d.open=open;
  el(d,"summary",title);
  if(!obj || !Object.keys(obj).length) el(d,"small","Sin registro para esta operación.");
  else if(typeof obj==="string") el(d,"p",obj);
  else for(const [key,val] of Object.entries(obj)){
    el(d,"label",key.replaceAll("_"," "));
    el(d,typeof val==="object"&&val!==null?"pre":"p",typeof val==="object"&&val!==null?JSON.stringify(val,null,2):String(val??"Sin dato"));
  }
}
async function api(path,body) {
  if(publicView && body!==undefined)throw Error("El Inspector solo permite observar.");
  const url=publicView && path.startsWith("/actual?") ? "/api/chat/inspector"+path.slice(7) : base+path;
  const r=await fetch(url,{cache:"no-store",...(body===undefined?{}:{method:"POST",
    headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})});
  const result=await r.json().catch(()=>({}));
  if(!r.ok)throw Error(typeof result.detail==="string"?result.detail:"No se pudo verificar el registro. Revisa el último paso.");
  return result;
}
function notice(text,err=false){$("#notice").textContent=text;$("#notice").className=err?"error":"";}
function controls(){
  if(publicView){
    for(const q of ["#payments","#order-review","#resume","#fresh","#conversations","#libraries","form"]){
      $(q).style.display="none";
    }
    $("#send").disabled=true;
    return;
  }
  const unfinished=data?.turns.at(-1)?.state!=="closed" && data?.turns.length;
  $("#payments").disabled=busy||!data;
  $("#order-review").hidden=!!(busy||unfinished||pending||!data?.fields?.correo||!data?.fields?.telefono);
  $("#resume").hidden=busy||!(unfinished||pending);
  $("#send").disabled=busy||!data||!!unfinished||!!pending;
  $("textarea").disabled=$("#send").disabled;
  $("#fresh").disabled=$("#conversations").disabled=busy;
}
function explain(panel,e) {
  const d=e.detail,r=d.producido,out=r.salida,read=d.recuperado;
  const card=(title,text,quote)=>{
    const row=el(panel,"div",null,"box");
    el(row,"strong",title);
    if(text)el(row,"p",text);
    if(quote)el(row,"p","«"+quote+"»","quote");
  };
  if(e.status==="running"){el(panel,"p","En curso · todavía no hay resultado confirmado.");return;}
  if(e.status==="failed"){card("Este paso quedó pendiente",r.error);return;}
  if(r.revalidado)card("Resultado recuperado","Se validó de nuevo el evento "+r.revalidado+" sin otra llamada al modelo.");
  for(const inc of r.incidentes||[])card("Incidencia técnica · "+inc.codigo,inc.motivo,inc.cita);
  for(const item of r.omitidos||[])card("Sin repetir · "+item.tipo,item.motivo,item.cita);
  if(e.stage==="registro")card("Original conservado","Releído desde conversation_message · "+read.PostgreSQL.id.slice(0,8)+" · El envío solo admite texto e identificador de reintento.",r.texto);
  if(e.stage==="biblioteca"){
    const f=read.guia_comercial??read.ficha_sectorial;
    card("Biblioteca "+r.version,(r.sector??"Contacto Digital")+" · Orientación para el Redactor Comercial");
    const sent=data.events.find(x=>x.turn_id===selected&&x.stage==="redactor"&&x.status==="succeeded");
    const input=sent?.detail.recibido.datos;
    const same=input&&JSON.stringify(input.biblioteca_comercial??input.biblioteca_sectorial)===JSON.stringify(f);
    for(const text of f.orientacion??[])card("Criterio general",text);
    for(const text of f.experiencias??[])card("Aprendizaje validado",text);
    el(panel,"small",same?"El Redactor recibió esta ficha y devolvió su respuesta.":"Pendiente de comprobar la entrada del Redactor.");
    if(f.temas)for(const t of f.temas)card(t.tema,t.cuando);
    if(f.oportunidades)for(const t of f.oportunidades)card(t.tema,t.pregunta);
    if(f.criterios)for(const [title,text] of f.criterios)card(title,text);
  }
  if(e.stage==="memoria"){
    if(read.report){
      card("Informe "+read.report.version+" · PostgreSQL",read.report.asunto);
      card("Cliente · turno anterior",null,read.report.ultimo_cliente.raw_text);
      card("Alejandra · respuesta mostrada",null,read.report.ultima_respuesta.raw_text);
      for(const p of read.report.pendientes)card("Quedó pendiente",p);
      for(const c of read.report.citas)card("Cita · "+c.mensaje.slice(0,8),null,c.texto);
    }else card("Inicio de conversación","No hay informe previo. La ficha se consulta por separado.");
    card("Información recuperada",Object.keys(read.ficha).length+" campos de ficha · "+read.etiquetas.length+" etiquetas");
  }
  const modules={flujo:"Comercial",encaje:"Oportunidad",rol:"Soporte de servicios",vendedores:"Soporte de ventas",retomar:"Seguimiento",tramite:"Administración"};
  if(r.alternativas)for(const [id,a] of Object.entries(r.alternativas)){
    const q=d.recibido.questions[id];
    card(modules[id]||id,a.choice.replaceAll("_"," ")+" · "+Math.round(a.confidence*100)+" %",q.criteria[a.choice]);
  }
  if(out?.senales){
    const keys={uso:"Uso concreto",precio:"Interés por el precio",preparacion:"Preparación de compra",decision:"Decisión expresa"};
    card("Señales de este mensaje · "+out.senales.length+" de 4","Se observan uso, precio, preparación y decisión. El porcentaje mide señales presentes, no la probabilidad de venta.");
    for(const s of out.senales)card(keys[s.tipo],"Evidencia del cliente",s.cita);
    card("Cierre sugerido",({avanzar:"Invitar a dar un paso concreto",esperar:"Respetar la pausa",ninguna:"Sin invitación comercial"})[out.accion]);
  }
  for(const [i,n] of (out?.necesidades||[]).entries()){
    card("Intención "+(i+1)+" · "+n.destino,n.tarea,n.cita);
    if(n.antecedente)card("Referencia anterior",null,n.antecedente);
    el(panel,"small","Próximo paso · "+n.paso);
  }
  if(out?.faq)card("Fuentes seleccionadas",out.faq.map(id=>"FAQ "+id).join(" · ")||"Sin coincidencia");
  for(const v of out?.vacios||[])card("Falta confirmar",v);
  for(const f of r.fuentes||[])card("FAQ "+f.faq_id+" · "+f.version,f.pregunta,f.fragmento||"Requiere revisión");
  for(const n of r.borradores||[])card("Borrador local · "+n.destino,n.paso,n.cita);
  if(out?.asunto){
    card("Asunto vigente",out.asunto);
    for(const p of out.pendientes)card("Pendiente",p);
    for(const t of out.etiquetas)card(t.nombre,"Etiqueta propuesta",t.cita);
    for(const f of out.datos)card(f.campo,f.valor,f.cita);
  }
  if(e.stage==="guardar"){
    card("Informe guardado · versión "+r.version,"La ficha y las etiquetas se escribieron por separado.");
    for(const t of d.guardado.extracted_fact)card("Etiqueta · "+t.nombre,null,t.cita);
    for(const f of d.guardado.product_dossier)card("Ficha · "+f.campo,f.valor+(f.origen_resolucion&&f.origen_resolucion!=="literal"?" ("+f.origen_resolucion+")":""),f.cita);
    for(const w of d.guardado.correction_witness)for(const c of w.field_changes)
      card("Corrección · "+c.field_name,c.previous.value+" → "+c.next.value);
    for(const du of d.guardado.dudas||[]){
      if(du.estado==="resuelta"&&du.resolucion){
        card("Duda resuelta · "+du.campo,"Elegido: "+du.resolucion.valor+" ("+du.resolucion.origen+")",du.resolucion.seleccion_cita);
      }else{
        card("Duda pendiente · "+du.campo,du.motivo+" · "+(du.candidatos||[]).map(c=>c.valor).join(" / "),
             du.pregunta?.opciones?.length?"Orden mostrado: "+du.pregunta.opciones.join(" → "):null);
      }
    }
    for(const v of d.guardado.omitidos)card("Sin modificar",typeof v==="string"?v:(v.campo?v.campo+" · "+v.motivo:v.motivo));
  }
  if(e.stage==="relectura"){
    card("Versión "+read.conversation_context.version+" cotejada","El intercambio se volvió a leer desde PostgreSQL.",read.conversation_context.ultima_respuesta.raw_text);
    const next=data.events.find(x=>x.stage==="memoria"&&x.status==="succeeded"&&x.detail.recuperado.report?.version===read.conversation_context.version);
    card("Uso posterior",next?"Recuperada en el turno "+(read.conversation_context.version+1)+". Abre Jev y Razonador para comparar la entrada.":"Aún sin recuperación en otro turno.");
  }
}
function tracking(panel,turn,events){
  for(const e of events){
    const result=e.detail.producido;
    if(result.incidente)el(panel,"p",names[e.stage]+" · "+result.incidente.codigo+" · "+result.incidente.resultado);
    for(const r of result.reparaciones??[])el(panel,"p",names[e.stage]+" · "+r.codigo+" · "+r.accion+" · "+r.resultado);
  }
  const plan=events.findLast(e=>e.stage==="razonador"&&e.status==="succeeded")?.detail.producido.salida;
  if(plan?.seguimientos){
    el(panel,"h3","Intención de seguimiento · S1");
    if(!plan.seguimientos.length)el(panel,"p","Sin propuesta de seguimiento en este turno.");
    for(const item of plan.seguimientos){
      el(panel,"strong",item.intencion.toUpperCase()+" · "+item.modalidad);
      el(panel,"p","Cliente · «"+item.cita+"»");
      if(item.antecedente)el(panel,"p","Antecedente · "+item.antecedente);
      if(item.oferta_id)el(panel,"small","Oferta mostrada y vinculada · "+item.oferta_id);
      el(panel,"p","Plazo literal · "+(item.plazo||"Sin indicar"));
      el(panel,"p","Falta · "+(item.faltantes.join(", ")||"Nada para interpretar este turno"));
    }
    el(panel,"small","Solo interpretación. Sin tarea, envío ni fecha calculada.");
  }
  const check=events.findLast(e=>e.stage==="relectura");
  const report=check?.status==="succeeded"&&check.detail.recuperado.conversation_context;
  if(!report){
    el(panel,"p",!turn?"Elige una conversación con mensajes.":check?.status==="failed"?
      "Falló la relectura del informe. Revisa la evidencia del turno.":"Este turno aún no tiene un informe verificado.");
    return;
  }
  el(panel,"h3","Informe del Historiador · T"+turn.ordinal);
  el(panel,"p",report.asunto);
  el(panel,"strong","Pendientes del turno");
  if(report.pendientes.length){
    const list=el(panel,"ul");
    for(const item of report.pendientes)el(list,"li",item);
    el(panel,"small","Requieren revisión. No se ha autorizado ninguna acción desde esta vista.");
  }else el(panel,"p","El informe no registra pendientes.");
  if(report.correcciones.length){
    el(panel,"h3","Correcciones registradas");
    for(const item of report.correcciones)el(panel,"p",item);
  }
  const next=data.turns.find(t=>t.ordinal===turn.ordinal+1);
  const memory=next&&data.events.findLast(e=>e.turn_id===next.id&&e.stage==="memoria");
  const recovered=memory?.status==="succeeded"&&memory.detail.recuperado.report;
  el(panel,"h3","Continuidad");
  if(recovered&&recovered.version===report.version&&recovered.ultima_respuesta.id===report.ultima_respuesta.id){
    el(panel,"button","Ver informe recuperado en T"+next.ordinal).onclick=()=>choose(next.id,"memoria");
  }else el(panel,"p",!next?"Aún no hay un turno posterior.":memory?.status==="failed"?
    "Falló la recuperación en el siguiente turno.":memory?.status==="succeeded"?
    "El turno siguiente no recuperó esta versión.":"Recuperación pendiente de comprobar.");
  el(panel,"h3","Mensajes originales");
  for(const m of [report.ultimo_cliente,report.ultima_respuesta]){
    const row=el(panel,"div",null,"box");
    el(row,"strong",m.role==="user"?"Cliente":"Alejandra");
    el(row,"p",m.raw_text);
  }
}
function inspect(turn,events){
  const panel=$("article"),current=events.filter(e=>e.stage===stage),e=current.at(-1);
  const doubtsSig=(data.dudas||[]).map(d=>d.id+":"+d.estado+":"+(d.pregunta?.shown_at||"")).join(",");
  const key=[cid,selected,view,stage,e?.seq,data.tags.length,doubtsSig,data.turns.at(-1)?.state,stage==="biblioteca"&&events.some(x=>x.stage==="redactor"&&x.status==="succeeded")].join("/");
  const articleKey=view==="tracking"?[cid,selected,view,data.events.at(-1)?.seq,data.turns.length].join("/"):key;
  if(articleKey===lastArticle)return;
  lastArticle=articleKey;panel.replaceChildren();panel.scrollTop=0;
  document.querySelectorAll("[data-view]").forEach(b=>b.classList.toggle("active",b.dataset.view===view));
  $("#selected").textContent=turn?"Turno "+turn.ordinal:"";
  if(view==="tracking"){
    tracking(panel,turn,events);
  }else if(view==="prompts"){
    el(panel,"h3","Instrucciones vigentes");
    el(panel,"p","Abre la versión actual. La pestaña Evidencia conserva lo que se usó en cada turno.");
    for(const p of prompts)link(panel,names[p]+" ↗",base+"/prompts/"+p);
  }else if(view==="tables"){
    el(panel,"h3","DBeaver · all_local → public");
    el(panel,"p","Actualiza Tablas con F5 y abre Datos. Usa estos identificadores para ubicar las filas.");
    box(panel,"Identificadores",{contact_id:data.contact,conversation_id:data.conversation||cid,turn_id:turn?.id,trace_id:turn?.trace_id,
      mensajes:data.messages.filter(m=>m.turn_id===selected).map(m=>[m.role,m.id])},true);
    for(const [k,v] of Object.entries(tables)){el(panel,"strong",k);el(panel,"p",v);}
  }else if(view==="tags"){
    el(panel,"h3","Etiquetas de la conversación");
    el(panel,"small","Interpretaciones con evidencia. Selecciona el turno de origen.");
    if(!data.tags.length)el(panel,"p","Todavía no hay etiquetas registradas.");
    for(const f of data.tags){
      const div=el(panel,"div",null,"box");el(div,"span",f.label,"tag");el(div,"p","«"+f.quote+"»");
      el(div,"button","Turno "+f.ordinal+" · "+f.message_id.slice(0,8)).onclick=()=>choose(f.turn_id,"guardar");
    }
  }else if(view==="fields"){
    el(panel,"h3","Ficha actual del contacto");
    el(panel,"p","Se conserva entre conversaciones del mismo contacto. Cada cambio queda en el turno que lo originó.");
    if(!Object.keys(data.fields).length)el(panel,"small","Sin datos declarados.");
    for(const [field,f] of Object.entries(data.fields))box(panel,field+" · "+f.field_value,f,true);
    if((data.dudas||[]).length){
      el(panel,"h3","Dudas y resoluciones de ficha");
      for(const du of data.dudas){
        const title=du.campo+" · "+(du.estado==="resuelta"?"Resuelta":"Pendiente")+" · "+du.motivo;
        box(panel,title,{
          estado:du.estado,
          valor_previo:du.valor_previo,
          candidatos:du.candidatos,
          pregunta_mostrada:du.pregunta?{origen:du.pregunta.origen,opciones_en_orden:du.pregunta.opciones,
            shown_at:du.pregunta.shown_at,texto:du.pregunta.texto,reformulaciones:du.pregunta.reformulaciones}:null,
          resolucion:du.resolucion||null,
        },true);
      }
    }
  }else if(e){
    el(panel,"h3",names[stage]);
    el(panel,"small",time(e.created_at)+" Bogotá · "+labels[e.status][1]+" · evento "+e.seq);
    if(prompts.includes(stage))link(panel,"Leer prompt vigente ↗",base+"/prompts/"+stage);
    const d=e.detail;
    const summary=d.producido.motivo||d.producido.confirmacion||d.producido.orientacion?.join(" · ")||
      (["redactor","generada"].includes(stage)?d.producido.texto:"");
    if(summary)el(panel,"p",summary);
    explain(panel,e);
    el(panel,"h3","Detalle del paso");
    const rows={disponible:"1 · Disponible",recibido:"2 · Entrada efectiva",producido:"3 · Resultado",
      guardado:"4 · Guardado",recuperado:"5 · Recuperado"};
    for(const [k,v] of Object.entries(rows))box(panel,v,d[k],k==="recibido"&&e.status==="running");
    const noteKey="observacion:"+e.event_id;
    const note=el(panel,"textarea");note.rows=2;note.placeholder="Anota lo que esperabas. Solo en este navegador, fuera de los modelos.";
    note.value=localStorage.getItem(noteKey)||"";
    note.oninput=()=>localStorage.setItem(noteKey,note.value);
    box(panel,"Registro técnico",{turn_id:selected,trace_id:turn.trace_id,event_id:e.event_id,tabla:"turn_evidence"});
    for(const a of current.slice(0,-1).reverse())box(panel,"Evento anterior · "+labels[a.status][1]+" · "+time(a.created_at),a.detail);
  }else el(panel,"p","Al seleccionar un paso verás las entradas, los resultados y lo registrado en PostgreSQL.","empty");
}
function choose(id,s){
  follow=false;selected=id;stage=s;view="detail";render();
}
const reveals=new Map();
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function revealBubbles(msgs,group,buttons){
  const typing=$("#typing");
  for(const b of buttons)b.hidden=true;
  for(const [i,b] of buttons.entries()){
    if(i)await pause(220);
    if(!group.isConnected)return;
    typing.hidden=false;
    const length=b.querySelector("span").textContent.trim().length;
    await pause(Math.min(1800,450+length*10));
    if(!group.isConnected)return;
    typing.hidden=true;
    b.hidden=false;
    msgs.scrollTop=msgs.scrollHeight;
  }
}
function replyBubbles(msgs,m){
  const group=el(msgs,"div",null,"reply");
  group.dataset.mid=m.id;
  const chunks=m.raw_text.split(/((?:\r?\n)[ \t]*(?:\r?\n)+)/);
  const buttons=[];
  for(const [i,chunk] of chunks.entries()){
    if(i%2||!chunk.trim()){group.append(document.createTextNode(chunk));continue;}
    const b=el(group,"button",null,"bubble assistant");
    b.dataset.tid=m.turn_id;
    if(!buttons.length)el(b,"small","Alejandra · T"+m.ordinal+" · "+time(m.created_at)+(m.shown_at?" · Mostrada":" · Sin confirmar"));
    el(b,"span",chunk);
    b.onclick=()=>choose(m.turn_id,"generada");
    buttons.push(b);
  }
  if(busy&&!m.shown_at&&buttons.length&&!matchMedia("(prefers-reduced-motion: reduce)").matches){
    const pendingReveal=revealBubbles(msgs,group,buttons);
    reveals.set(m.id,pendingReveal);
    pendingReveal.then(()=>reveals.delete(m.id));
  }
}
function visibleReply(group){
  return Array.from(group.childNodes,n=>n.nodeType===3?n.textContent:n.querySelector("span").textContent).join("");
}
function render(){
  $("#mode").textContent="Comercial";
  $("#fresh").textContent="＋ Nueva conversación";
  const last=data.turns.at(-1);
  if(publicView && follow)selected=last?.id;
  selected??=last?.id;
  const turn=data.turns.find(t=>t.id===selected);
  const turns=$("#turns");turns.replaceChildren();
  for(const t of data.turns)option(turns,"Turno "+t.ordinal,t.id);
  if(turn)turns.value=selected;
  const msgs=$("#messages");
  const atBottom=msgs.scrollHeight-msgs.scrollTop-msgs.clientHeight<60;
  const signature=[cid,...data.messages.map(m=>m.id+":"+(m.shown_at||"")),...(data.aclaraciones||[]).map(a=>a.aclaracion_id+":"+(a.shown_at||""))].join("|");
  if(msgs.dataset.signature!==signature){
    msgs.dataset.signature=signature;msgs.replaceChildren();
    if(!data.messages.length)el(msgs,"p","Inicia una conversación. Aquí verás los mensajes originales y la hora de cada intervención.","empty");
    const clarifsByTurn=new Map();
    for(const a of data.aclaraciones||[]){
      const list=clarifsByTurn.get(a.turn_id)||[];
      list.push(a);
      clarifsByTurn.set(a.turn_id,list);
    }
    const renderedClarifTurns=new Set();
    for(const [idx,m] of data.messages.entries()){
      if(m.role==="assistant")replyBubbles(msgs,m);
      else{
        const b=el(msgs,"button",null,"bubble "+m.role);b.dataset.mid=m.id;b.dataset.tid=m.turn_id;
        el(b,"small",(m.role==="user"?"Tú":"Alejandra")+" · T"+m.ordinal+" · "+time(m.created_at));
        el(b,"span",m.raw_text);b.onclick=()=>choose(m.turn_id,"registro");
      }
      const next=data.messages[idx+1];
      if((!next||next.turn_id!==m.turn_id)&&clarifsByTurn.has(m.turn_id)){
        for(const a of clarifsByTurn.get(m.turn_id)){
          const b=el(msgs,"button",null,"bubble assistant clarification");
          b.dataset.clarifId=a.aclaracion_id;b.dataset.tid=a.turn_id;
          el(b,"small","Alejandra · Aclaración T"+(a.turn_ordinal||m.ordinal)+(a.shown_at?" · Mostrada":" · Sin confirmar"));
          el(b,"span",a.texto);
          b.onclick=()=>choose(a.turn_id,a.shown_at?"aclaracion_mostrada":"guardar");
        }
        renderedClarifTurns.add(m.turn_id);
      }
    }
    for(const [tid,list] of clarifsByTurn.entries()){
      if(renderedClarifTurns.has(tid))continue;
      for(const a of list){
        const b=el(msgs,"button",null,"bubble assistant clarification");
        b.dataset.clarifId=a.aclaracion_id;b.dataset.tid=a.turn_id;
        el(b,"small","Alejandra · Aclaración"+(a.shown_at?" · Mostrada":" · Sin confirmar"));
        el(b,"span",a.texto);
        b.onclick=()=>choose(a.turn_id,a.shown_at?"aclaracion_mostrada":"guardar");
      }
    }
    if(atBottom||busy)msgs.scrollTop=msgs.scrollHeight;
  }
  msgs.querySelectorAll("button").forEach(b=>b.classList.toggle("active",b.dataset.tid===selected));
  const events=data.events.filter(e=>e.turn_id===selected);
  const currentEvent=data.events.findLast(e=>e.turn_id===last?.id);
  if(!reveals.has(data.messages.at(-1)?.id)){
    $("#typing").hidden=!(last?.state==="processing"&&currentEvent?.stage==="redactor"&&currentEvent.status==="running");
  }
  const plan=events.findLast(e=>e.stage==="razonador"&&e.status==="succeeded")?.detail.producido.salida;
  const signals=$("#signals");
  signals.hidden=!plan?.senales;
  if(plan?.senales){
    signals.textContent=plan.necesidades.length+" intenciones · "+(plan.senales.length*25)+" % de señales presentes ("+plan.senales.length+"/4) · Ver";
    signals.onclick=()=>choose(selected,"razonador");
  }
  if(follow||!stage)stage=events.at(-1)?.stage;
  const steps=$("#steps");steps.replaceChildren();
  if(!events.length)el(steps,"p","En espera de eventos del servidor.","empty");
  for(const e of new Map(events.map(e=>[e.stage,e])).values()){
    const b=el(steps,"button",null,"step "+e.status+(stage===e.stage?" active":""));
    el(b,"i",labels[e.status][0]);
    const row=el(b,"div",names[e.stage]+(e.stage==="biblioteca"?" "+(e.detail.producido.version??""):""));el(row,"small",labels[e.status][1]+(e.duration_ms?" · "+(e.duration_ms/1000).toFixed(2)+" s":""));
    b.onclick=()=>choose(selected,e.stage);
  }
  if(follow)steps.scrollTop=steps.scrollHeight;
  document.querySelector('[data-view="tags"]').textContent="Etiquetas · "+data.tags.length;
  inspect(turn,events);controls();
}
let queue=Promise.resolve();
function refresh(){
  queue=queue.catch(()=>{}).then(readSnapshot);
  return queue;
}
const clarifState=new Map();
async function confirmClarifications(){
  if(publicView||!cid||!data?.aclaraciones?.length)return;
  const nowMs=Date.now();
  for(const a of data.aclaraciones){
    if(a.shown_at||a.estado!=="pendiente")continue;
    const st=clarifState.get(a.aclaracion_id)||{attempts:0,nextAt:0,done:false};
    if(st.done||st.attempts>=3||nowMs<st.nextAt)continue;
    const node=$('[data-clarif-id="'+a.aclaracion_id+'"]');
    if(document.hidden||!node||!node.isConnected||!node.getClientRects().length)continue;
    const spanText=node.querySelector("span")?.textContent;
    if(spanText!==a.texto)continue;
    clarifState.set(a.aclaracion_id,{...st,attempts:st.attempts+1,nextAt:nowMs+10000});
    try{
      await api("/"+cid+"/"+a.turn_id+"/clarification-shown",{aclaracion_id:a.aclaracion_id,text:spanText});
      clarifState.set(a.aclaracion_id,{attempts:st.attempts+1,nextAt:0,done:true});
    }catch(err){
      const nextAttempts=st.attempts+1;
      const delay=Math.min(30000,3000*(2**nextAttempts));
      clarifState.set(a.aclaracion_id,{attempts:nextAttempts,nextAt:Date.now()+delay,done:false});
      if(nextAttempts>=3)notice("No se pudo confirmar la aclaración mostrada: "+err.message,true);
    }
  }
}
async function readSnapshot(){
  if(!cid)return;
  const target=cid,version=++seq,after=cursor;
  const snap=await api("/"+target+"?after="+after);
  if(target!==cid||version!==seq)return;
  if(publicView && data && snap.conversation!==data.conversation){
    location.reload();
    return;
  }
  snap.events=[...(data?.events||[]),...snap.events];
  cursor=snap.events.at(-1)?.seq||0;data=snap;
  render();
  if(!publicView)setTimeout(()=>{confirmClarifications();},0);
}
async function openConversation(id){
  data=null;cursor=0;selected=stage=null;cid=id;lastArticle="";follow=true;
  localStorage.setItem("all-conversation",id);
  pending=JSON.parse(sessionStorage.getItem("all-pending-"+id)||"null");
  $("#conversations").value=id;
  await refresh();
  if(data?.turns.length&&data.turns.at(-1).state!=="closed")notice("Turno pendiente. Revisa el mapa y retoma el registro.");
  else notice("Memoria local · PostgreSQL · "+id.slice(0,8));
}
async function init(fresh=false){
  if(publicView){
    cid="actual";
    await refresh();
    notice("Widget público · "+data.conversation.slice(0,8)+" · Solo lectura");
    return;
  }
  let list=await api("/list");
  let target;
  if(fresh||!list.length){
    target=await api("/new",{share_with_deepseek:"UNICA"});
    if(target.library_version!=="UNICA")throw Error("La API no confirmó la biblioteca comercial.");
    list.unshift({...target,created_at:Date.now(),total:0});
  }
  const select=$("#conversations");select.replaceChildren();
  for(const c of list)option(select,(c.library_version==="UNICA"?"Comercial":"Inicio "+(c.library_version||"Original"))+" · "+c.id.slice(0,8)+" · "+new Date(c.created_at).toLocaleString("es-CO"),c.id);
  const prior=localStorage.getItem("all-conversation");
  await openConversation(target?.id||(list.some(c=>c.id===prior)?prior:list[0].id));
}
async function advance(animateSend=false){
  if(busy)return;
  busy=true;controls();
  try{
    if(pending){
      notice("Registrando el original…");
      const send=()=>api("/"+cid+"/send",pending);
      const r=animateSend&&typeof foldAction==="function" ? await foldAction($("#send"),send) : await send();
      selected=r.id;stage=null;view="detail";pending=null;follow=true;
      sessionStorage.removeItem("all-pending-"+cid);$("textarea").value="";
    }
    await refresh();
    const t=data.turns.at(-1);
    if(!t)return;
    if(selected!==t.id){selected=t.id;stage=null;view="detail";follow=true;render();}
    const url="/"+cid+"/"+t.id+"/run";
    if(t.state==="processing"){
      notice("Alejandra está procesando tu mensaje…");
      await api(url,null);
      await refresh();
    }
    const state=data.turns.at(-1).state;
    if(state==="generated"){
      const reply=data.messages.at(-1);
      await reveals.get(reply.id);
      const node=$('[data-mid="'+reply.id+'"]');
      if(document.hidden||!node||reply.role!=="assistant")throw Error("Vuelve a la conversación para confirmar la visualización.");
      node.scrollIntoView({block:"nearest"});
      await new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)));
      if(document.hidden||!node.isConnected||!node.getClientRects().length)throw Error("Falta confirmar la visualización.");
      notice("Cotejando el texto mostrado y preparando el informe…");
      const visible=visibleReply(node);
      if(visible!==reply.raw_text||node.querySelector("[hidden]"))throw Error("Falta comprobar la respuesta completa.");
      await api(url,{message_id:reply.id,text:visible});
    }else if(["shown","saved"].includes(state)){
      notice("Retomando la memoria del turno…");await api(url,null);
    }
    await refresh();
    if(data.turns.at(-1).state==="closed")notice("Turno "+t.ordinal+" guardado y releído en PostgreSQL.");
  }catch(e){
    await refresh().catch(()=>{});
    notice(e.message,true);
    const failed=data?.events.findLast(e=>e.status==="failed"&&e.turn_id===data.turns.at(-1)?.id);
    if(failed)choose(failed.turn_id,failed.stage);
  }finally{
    busy=false;controls();if(!$("#send").disabled)$("textarea").focus();
  }
}
$("form").onsubmit=e=>{
  e.preventDefault();const text=$("textarea").value;
  if(!text.trim()||$("#send").disabled)return;
  pending={request_id:crypto.randomUUID(),text};
  sessionStorage.setItem("all-pending-"+cid,JSON.stringify(pending));
  advance(e.submitter?.id==="send");
};
$("textarea").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();$("form").requestSubmit();}};
$("#turns").onchange=e=>{
  if(view!=="tracking")return choose(e.target.value,null);
  follow=false;selected=e.target.value;stage=null;render();
};
$("#resume").onclick=()=>advance();
$("#order-review").onclick=()=>$("#payments").click();
document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>{view=b.dataset.view;render();});
async function load(fn){
  busy=true;controls();
  try{await fn();}catch(e){notice(e.message,true);}finally{busy=false;controls();}
}
$("#fresh").onclick=()=>load(()=>init(true));
$("#conversations").onchange=e=>load(()=>openConversation(e.target.value));
let timer;
function sync(){
  clearTimeout(timer);
  timer=setTimeout(()=>{if(data)refresh().catch(()=>notice("No se pudo actualizar el mapa.",true));},75);
}
const stream=new EventSource("/api/v1/local/events/stream");
stream.addEventListener("memory",sync);
stream.onopen=()=>{$("#live").textContent="● En vivo";$("#live").className="on";sync();};
stream.onerror=()=>{$("#live").textContent="Reconectando…";$("#live").className="";};
setInterval(()=>{if(data&&stream.readyState!==1)sync();},2500);
load(()=>init());
