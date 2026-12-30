"use strict";

// Adaptación del FoldSend de React Bits aportado por César para el widget sin React.
const folds=[
  ["M4 12 Q2 11 4 10.4 L26 3.8 Q29 3 28 6 L21 28 Q20.4 30 19.3 28 L14 18 Q13.8 17.5 13.2 17.2 Z",
   "M4 11 Q2 10 4 10 L28 9 Q30 9 28 11 L9 23 Q7 24 8 22 L12 16 Q12.5 15 11 14.5 Z",
   "M4 9 Q2 7 5 7.4 L29 11 Q31 11.4 29 13 L9 27 Q7 28 8 26 L11 16 Q11.2 15.4 10.5 15 Z"],
  ["M14 18 L27.5 4.5","M12 15 L28 10","M11 15.5 L29 12"],
  ["M14 18 L14 18 L14 18","M12 15 L9 22 L15 18","M11 15.5 L16 22 L17 14.5"]
];
const planes=new WeakMap();
function paperPlane(button){
  const label=button.textContent.trim(),logo=button.querySelector("svg");
  button.replaceChildren();
  button.classList.add("fold-send");
  const surface=el(button,"span",null,"fold-surface");
  surface.setAttribute("aria-hidden","true");
  const row=el(button,"span",null,"fold-row");
  row.setAttribute("aria-hidden","true");
  if(logo)row.append(logo);
  const text=el(row,"span",label,"fold-label");
  const tile=el(row,"span",null,"fold-tile");
  tile.innerHTML='<svg class="fold-trail" viewBox="0 0 32 32"><path d="M2 23 Q45 22 103 -42"/><path d="M-6 17 Q55 14 148 -114"/></svg>'+
    '<svg class="fold-plane" viewBox="0 0 32 32">'+folds.map(f=>'<path d="'+f[0]+'"/>').join("")+'</svg>'+
    '<svg class="fold-mark" viewBox="0 0 32 32"><path/></svg>';
  const state={label,text,tile,mark:tile.querySelector(".fold-mark path"),svg:tile.querySelector(".fold-plane")};
  planes.set(button,state);setFold(button,"ready");
}
function setFold(button,stage){
  const f=planes.get(button),sending=button.id==="send";
  const pending=["fold","wait","fly"].includes(stage);
  const message=stage==="error"?"Reintentar":stage==="done"?(sending?"Enviado":"Seleccionado"):
    pending?(sending?"Enviando":"Seleccionando"):f.label;
  button.dataset.stage=stage;button.setAttribute("aria-busy",String(pending));
  button.setAttribute("aria-label",sending?message:f.label+(message===f.label?"":" · "+message));
  f.text.textContent=pending?f.label:message;
  f.mark.setAttribute("d",stage==="error"?"M5 11 A12 12 0 1 1 5 21 M5 4 V12 H13":"M5.5 16 L12.5 23 L26.5 9");
  if(!pending)for(const a of f.svg.getAnimations({subtree:true}))a.cancel();
}
async function foldAction(button,action,mouse=true){
  const f=planes.get(button),key=Symbol();
  f.key=key;clearTimeout(f.timer);
  const animate=mouse&&!matchMedia("(prefers-reduced-motion: reduce)").matches;
  const payment=button.id!=="send",fold=animate?480:0,flight=animate?570:0;
  setFold(button,"ready");
  button.style.setProperty("--launch-x",Math.min(button.clientWidth*.78,button.clientHeight*2.35)+"px");
  setFold(button,"fold");
  if(animate){
    f.svg.querySelectorAll("path").forEach((p,i)=>p.animate(
      folds[i].map(d=>({d:'path("'+d+'")'})),{duration:fold,easing:"ease-in-out",fill:"forwards"}));
  }
  const folded=async()=>{
    if(fold)await pause(fold);
    if(f.key===key)setFold(button,"wait");
  };
  const wait=folded();
  try{
    const result=await action();
    const finish=async()=>{
      await wait;
      if(f.key!==key)return;
      setFold(button,"fly");
      if(flight)await pause(flight);
      if(f.key!==key)return;
      setFold(button,"done");
      f.timer=setTimeout(()=>{if(f.key===key)setFold(button,"ready");},1700);
    };
    if(payment)await finish();else void finish();
    return result;
  }catch(error){
    f.key=null;setFold(button,"error");throw error;
  }
}

(()=>{
  const dialog=$("#checkout"), fields=$("#bank-fields"), status=$("#pay-state");
  const box=$("#order-body"), actions=$("#pay-actions"), title=$("#pay-title");
  const methods=[...dialog.querySelectorAll("[data-method]")];
  const names={payphone:"PayPhone",transfer:"Transferencia",paypal:"PayPal"};
  const labels={nombre_negocio:"Nombre del negocio",nombres:"Nombres",apellidos:"Apellidos",
    whatsapp:"WhatsApp público",email:"Correo de entrega",profesion:"Profesión",direccion:"Dirección",web:"Sitio web"};
  const bankLabels={banco:"Banco",tipo_cuenta:"Tipo de cuenta",titular:"Titular",
    cuenta:"Número de cuenta",identificacion:"Cédula",correo:"Correo"};
  let version=0, snapshot, timer, target, locked=false;
  paperPlane($("#send"));
  function clear(){
    dialog.classList.remove("with-payphone");
    dialog.scrollTop=0;
    clearTimeout(timer);
    fields.hidden=true;fields.replaceChildren();actions.replaceChildren();box.replaceChildren();
    status.textContent="";$("#copy-state").textContent="";$(".methods").hidden=true;
    for(const b of methods)b.setAttribute("aria-pressed","false");
  }
  async function perform(fn){
    if(locked)return;
    const n=version;
    locked=true;
    dialog.setAttribute("aria-busy","true");
    try{await fn();}
    catch(e){
      if(n===version){
        const inProgress=snapshot?.order?.started_at&&snapshot.order.provider==="payphone"&&!snapshot.order.verified_at;
        if(inProgress){
          clearTimeout(timer);
          if(!actions.querySelector("iframe")){
            clear();title.textContent="Retomar PayPhone";
            button(actions,"Revisar mi pago",loadOrder,"primary");
          }
          status.textContent="Tu pedido está guardado. "+e.message+" Si ya pagaste, no repitas el pago.";
          return;
        }
        status.textContent=e.message;
        if(!box.childElementCount&&!actions.childElementCount)button(actions,"Volver a consultar",loadOrder);
      }
    }finally{if(n===version){locked=false;dialog.removeAttribute("aria-busy");}}
  }
  function button(parent,text,fn,cls=""){
    const b=el(parent,"button",text,cls);b.type="button";
    b.onclick=()=>perform(fn);
    return b;
  }
  function linkTo(parent,label,href){
    const a=el(parent,"a",label);a.href=href;a.target="_blank";a.rel="noopener noreferrer";
  }
  async function command(action,values={}){
    const n=version;
    const response=await api("/"+target+"/pedido",action?
      {action,version_id:snapshot?.order?.id||null,...values}:undefined);
    if(n!==version||target!==cid||!dialog.open)throw Error("Vista cerrada.");
    snapshot=response;
    return response.order;
  }
  async function loadOrder(){
    const o=await command();
    if(snapshot.payphone_test&&o?.provider==="payphone"&&o.started_at&&!o.verified_at){
      clear();title.textContent="Retomando PayPhone";
      status.textContent="Comprobando el estado de tu pedido…";
      await command("check");
    }
    renderOrder();
  }
  $("#payments").onclick=()=>{
    if(!data||!cid)return;
    version++;target=cid;snapshot=null;locked=false;
    clear();title.textContent="Tu pedido";status.textContent="Consultando ficha…";
    dialog.showModal();perform(loadOrder);
  };
  $("#pay-close").onclick=()=>dialog.close();
  dialog.onclose=()=>{
    version++;clear();snapshot=null;locked=false;dialog.removeAttribute("aria-busy");
    for(const b of methods){
      const f=planes.get(b);f.key=null;clearTimeout(f.timer);setFold(b,"ready");
    }
  };
  function embedPayPhone(url){
    dialog.classList.add("with-payphone");
    title.textContent="Finalizar pago · PayPhone";
    box.replaceChildren();
    $(".methods").hidden=true;
    status.textContent="Contacto Digital · USD "+(snapshot.order.amount_cents/100).toFixed(2).replace(".",",")+" con IVA";
    const options=el(actions,"div",null,"payphone-options");
    linkTo(options,"Abrir en otra pestaña ↗",url);
    button(options,"Ya pagué",()=>poll("check",true));
    const frame=el(actions,"iframe",null,"payphone-form");
    frame.title="Formulario de PayPhone alojado por ActivaQR";
    frame.referrerPolicy="strict-origin-when-cross-origin";
    frame.setAttribute("allow","payment");
    frame.setAttribute("sandbox","allow-scripts allow-forms allow-same-origin allow-popups allow-popups-to-escape-sandbox");
    frame.src=url;
    dialog.scrollTop=0;
  }
  function editor(){
    clear();title.textContent="Prepara tu Contacto Digital";
    const p={...(snapshot.order?.profile||{})};
    const map={empresa:"nombre_negocio",telefono:"whatsapp",correo:"email",profesion:"profesion",direccion:"direccion",web:"web"};
    for(const [key,field] of Object.entries(map)){
      const fact=data.fields[key];
      if(fact&&snapshot.source_fields[key]===fact.id&&snapshot.order?.source_fields[key]!==fact.id)p[field]=fact.field_value;
    }
    if(snapshot.stale)el(box,"p","La ficha cambió. Revisa los datos antes de volver a confirmar.");
    if(data.fields.nombre&&!p.nombres)el(box,"small","Nombre anotado en la conversación: "+data.fields.nombre.field_value+". Si es para ti, confirma nombres y apellidos por separado.");
    const form=el(box,"form",null,"order-form");
    const select=el(el(form,"label","Titular"),"select");select.name="tipo_perfil";
    option(select,"Elige el perfil","");option(select,"Para mí","persona");option(select,"Para mi negocio","negocio");
    select.value=p.tipo_perfil||"";select.required=true;
    const inputs={};
    for(const [key,label] of Object.entries(labels)){
      const optional=["profesion","direccion","web"].includes(key);
      const input=el(el(form,"label",label+(optional?" · opcional":"")),"input");
      input.name=key;input.value=p[key]||"";input.required=!optional;
      input.maxLength=200;input.autocomplete="off";
      input.type=({email:"email",whatsapp:"tel",web:"url"})[key]||"text";
      inputs[key]=input;
    }
    select.onchange=()=>{
      for(const k of ["nombres","apellidos","nombre_negocio"]){
        const hide=select.value!==(k==="nombre_negocio"?"negocio":"persona");
        inputs[k].parentElement.hidden=inputs[k].disabled=hide;
      }
    };
    select.onchange();
    el(form,"button","Revisar resumen","primary").type="submit";
    form.onsubmit=e=>{
      e.preventDefault();
      perform(async()=>{
        await command("save",{profile:Object.fromEntries(new FormData(form)),source_fields:snapshot.source_fields});
        renderOrder();
      });
    };
  }
  function renderOrder(){
    const o=snapshot.order;
    clear();
    $(".preview-note").hidden=snapshot.available;
    if(!o||snapshot.stale)return editor();
    title.textContent=o.delivered_at?"Tu Contacto Digital":o.verified_at?"Pago verificado":
      o.started_at?"Continuar con "+names[o.provider]:o.confirmed_at?"¿Cómo prefieres pagar?":"Revisa tu resumen";
    const review=o.confirmed_at?el(box,"details"):box;
    if(o.confirmed_at)el(review,"summary","Ver datos del pedido");
    const dl=el(review,"dl",null,"summary");
    for(const [key,label] of Object.entries(labels)){
      if(o.profile[key]){el(dl,"dt",label);el(dl,"dd",o.profile[key]);}
    }
    if(!o.started_at)button(review,"Editar datos",editor);
    if(!o.confirmed_at){
      el(box,"small","Si necesitas una factura, solicita la gestión al equipo. Este chat aún no tramita datos fiscales.");
      button(actions,"Confirmar resumen",async()=>{await command("confirm");renderOrder();},"primary");
      return;
    }
    if(snapshot.payphone_test&&!o.started_at){
      $(".preview-note").textContent="Prueba de PayPhone · Al abrir el formulario, ActivaQR recibirá los datos del pedido. Usa solo datos de prueba.";
    }
    $(".methods").hidden=!!o.started_at;
    if(!o.provider)return;
    const b=methods.find(b=>b.dataset.method===o.provider);
    b.setAttribute("aria-pressed","true");
    status.textContent=names[o.provider]+" · USD "+(o.amount_cents/100).toFixed(2).replace(".",",")+" con IVA";
    const test=o.provider==="payphone"&&snapshot.payphone_test;
    if(test){
      $(".preview-note").textContent=snapshot.payphone_shared
        ?"Prueba en activaqr.com · Usa únicamente los datos de prueba de PayPhone."
        :"PayPhone · Solo pruebas. No uses una tarjeta real.";
      if(o.verified_at){
        title.textContent="Prueba completada";
        status.textContent="ActivaQR confirmó el pago de prueba. No se ha emitido un contacto real.";
        button(actions,"Volver al chat",()=>dialog.close(),"primary");
        return;
      }
    }else if(!snapshot.payphone_test) $(".preview-note").textContent="Laboratorio · Usa datos ficticios. No realices transferencias.";
    if(!snapshot.available&&!test){
      if(o.provider==="payphone"){
        const note=el(actions,"div",null,"payphone-note");
        el(note,"strong","PayPhone en pausa");
        el(note,"p",o.started_at?"No hay conexión para revisar el intento anterior. No vuelvas a pagar.":
          snapshot.payphone_notice||"El servidor de ALL aún no tiene habilitado el acceso de prueba a ActivaQR.");
        button(note,"Revisar conexión",loadOrder);
        return;
      }
      el(actions,"small",o.provider==="paypal"?"PayPal sigue desactivado. Solo PayPhone admite pruebas.":"Solo consulta. No realices transferencias.");
      if(o.provider==="transfer"){
        const n=version,view=snapshot;
        api("/"+target+"/transferencia").then(bank=>{
          if(n===version&&snapshot===view&&!$(".methods").hidden)showBank(bank);
        }).catch(()=>{if(n===version&&snapshot===view)status.textContent="No pudimos consultar la cuenta.";});
      }
      return;
    }
    if(snapshot.delivery){
      const d=snapshot.delivery;
      for(const [key,label] of Object.entries({card_url:"Ver mi Contacto Digital",vcf_url:"Guardar contacto",
        qr_url:"QR de descarga",qr_whatsapp_url:"QR de WhatsApp",edit_url:"Editar mi ficha"}))linkTo(actions,label,d[key]);
      const secret=el(actions,"code",d.edit_code);secret.hidden=true;
      const reveal=button(actions,"Mostrar clave privada",()=>{
        secret.hidden=!secret.hidden;
        reveal.textContent=secret.hidden?"Mostrar clave privada":"Ocultar clave privada";
      });
      el(actions,"small",o.email_sent===true?"Correo enviado.":o.email_sent===false?"Falló el correo. Solicita revisión sin repetir el pago.":"Envío por correo sin confirmar.");
      return;
    }
    if(o.verified_at){
      button(actions,o.delivered_at?"Recuperar entrega":"Preparar mi Contacto Digital",deliver,"primary");
      return;
    }
    if(snapshot.url&&o.provider==="payphone"){
      embedPayPhone(snapshot.url);
    }
    else if(snapshot.url)linkTo(actions,"Abrir "+names[o.provider],snapshot.url);
    else if(snapshot.bank){
      showBank(snapshot.bank);
      el(actions,"small","César debe verificar el ingreso. No envíes comprobantes al chat.");
    }else if(test&&o.started_at){
      title.textContent="Esperando a PayPhone";
      status.textContent="Tu pedido está guardado. El formulario se abrirá aquí cuando esté disponible. Si ya pagaste, espera la confirmación.";
    }else button(actions,o.started_at?"Volver a abrir "+names[o.provider]:test?"Abrir formulario de prueba":"Continuar con "+names[o.provider],start,"primary");
    if(o.started_at){
      if(!actions.querySelector("iframe"))button(actions,"Consultar estado",()=>poll("check"));
      if(o.provider==="paypal")button(actions,"Ya aprobé en PayPal",()=>poll("capture"));
      schedule();
    }
  }
  function schedule(){
    clearTimeout(timer);
    timer=setTimeout(()=>{if(dialog.open&&!document.hidden&&!locked)perform(()=>poll("check"));else if(dialog.open)schedule();},12000);
  }
  async function start(){
    const provider=snapshot.order.provider;
    clearTimeout(timer);
    if(!snapshot.order.started_at){
      await command("start",{provider});
      clear();title.textContent="Abriendo "+names[provider];
    }
    status.textContent="Solicitando el formulario a ActivaQR…";
    await command("start",{provider});
    if(provider==="payphone"&&!snapshot.url)await command("check");
    renderOrder();
  }
  async function deliver(){await command("deliver");renderOrder();}
  async function poll(action,manual=false){
    clearTimeout(timer);
    const order=await command(action);
    if(!order.verified_at){
      if(snapshot.url&&!actions.querySelector("iframe"))return renderOrder();
      if(manual)status.textContent="Aún no recibimos la confirmación. Si ya pagaste, espera aquí.";
      else if(!actions.querySelector("iframe")&&!snapshot.payphone_test)status.textContent="Esperando confirmación del pago…";
      schedule();return;
    }
    renderOrder();
    if(!order.delivered_at&&!(snapshot.payphone_test&&order.provider==="payphone"))await deliver();
  }
  window.addEventListener("focus",()=>{
    if(dialog.open&&!locked&&actions.querySelector("iframe"))perform(()=>poll("check"));
  });
  function showBank(bank){
    fields.replaceChildren();
    for(const [key,label] of Object.entries(bankLabels)){
      const row=el(fields,"div");el(row,"dt",label);
      const value=el(row,"dd",bank[key]);
      const copy=el(row,"button","Copiar");
      copy.setAttribute("aria-label","Copiar "+label.toLowerCase());
      copy.onclick=async()=>{
        try{
          await navigator.clipboard.writeText(value.textContent);
          if(dialog.open)$("#copy-state").textContent="Se copió el campo «"+label+"».";
        }catch{
          const range=document.createRange();range.selectNodeContents(value);
          const selection=getSelection();selection.removeAllRanges();selection.addRange(range);
          $("#copy-state").textContent="Texto seleccionado. Usa la opción Copiar.";
        }
      };
    }
    fields.hidden=false;
  }
  for(const b of methods){
    paperPlane(b);
    b.onclick=e=>perform(async()=>{
      const n=version;
      await foldAction(b,()=>command("select",{provider:b.dataset.method}),e.detail>0);
      if(n!==version||!dialog.open)return;
      renderOrder();
      if(b.dataset.method==="payphone"){
        if(snapshot.payphone_test)await start();
        else status.scrollIntoView({block:"center"});
      }
    });
  }
})();
