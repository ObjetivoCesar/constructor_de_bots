'use strict';
// Superficie común de la demostración y el editor. La plantilla estática no contiene datos del cliente.
function montarContacto(initial, options = {}) {
const live = typeof options.save === 'function';
document.body.innerHTML = `<style>
*{box-sizing:border-box}
:root{--ease:cubic-bezier(.23,1,.32,1);--cyan:#64dbff;--ink:#071c38;--paper:#faf7f0}
body{margin:0;background:radial-gradient(ellipse at 30% 20%,#174562,#081b30 58%,#041223);font:16px/1.4 'Segoe UI',Arial,sans-serif;color:var(--ink);min-height:100svh;display:grid;place-content:center;padding:24px}
main{width:min(920px,94vw)}
header,footer,.row,nav{display:flex;align-items:center;justify-content:space-between;gap:10px}
header,footer{color:#bed3e5;padding:18px 0;font-size:13px}
header strong{font-size:20px;color:white;letter-spacing:-.8px}strong span{color:var(--cyan)}
article{display:grid;grid-template-columns:1fr 1fr;border-radius:32px;overflow:hidden;background:var(--paper);box-shadow:0 28px 80px #0004}
#card{position:relative;isolation:isolate;text-align:center;display:flex;align-items:center;justify-content:center;flex-direction:column;background:radial-gradient(ellipse at 50% 40%,#28566c,transparent 58%),linear-gradient(148deg,#10344b,#071c38 78%);color:white;padding:36px 20px;overflow:hidden;min-width:0}
#card:before,#card:after{content:"";position:absolute;inset:14px;border:1px solid #97d1dc35;border-radius:22px;z-index:-1}
#card:after{inset:6% -20% 32%;border-radius:50%;transform:rotate(-26deg)}
small{font-size:11px;letter-spacing:2.3px;text-transform:uppercase;font-weight:650}
#card small{color:#9de4f6}
#frame{width:212px;height:276px;margin:32px auto 18px;position:relative;background:#f3ede2;border-radius:110px 110px 14px 14px;outline:1px solid #eccc90;outline-offset:6px;box-shadow:0 20px 56px #030d2466;transition:transform .25s var(--ease)}
#frame img{width:100%;height:100%;object-fit:cover;object-position:center top;border-radius:inherit}
#frame.fit{width:min(88%,316px);border-radius:12px;height:210px}
#frame.fit img{object-fit:contain;object-position:center}
#frame.empty{display:grid;place-items:center;background:#183d55;color:#f8dfaf;font:64px Georgia}
#frame.empty:before{content:attr(data-initials)}
h1,h2{font:normal 42px/1.06 Georgia,serif;letter-spacing:-1.25px;margin:12px 0;text-wrap:balance;overflow-wrap:anywhere}
#card>*{max-width:100%}
p{margin:0;overflow-wrap:anywhere}
#role{color:#f6d69d;font-size:18px}
#contact{border-top:1px solid #9de4f64a;margin-top:22px;padding-top:16px;font-size:15px;line-height:1.7;white-space:pre-line}
aside{display:flex;justify-content:center;flex-direction:column;padding:clamp(22px,4vw,48px);min-width:0}
aside small{color:#126482}
nav{margin:12px 0 36px;gap:6px}
nav i{height:4px;background:#deded5;flex:1;border-radius:4px}
nav .done{background:#146e86}
h2{font-size:34px;margin:0 0 18px}
button,input{font:inherit;color:inherit}
button{cursor:pointer;border:0;border-radius:14px;background:transparent;padding:12px 14px;min-height:44px;font-weight:600;transition:transform .12s var(--ease),background .15s var(--ease)}
button:active{transform:scale(.98)}
button:focus-visible,input:focus-visible{outline:3px solid #168da9;outline-offset:3px}
#next{background:var(--ink);color:white;margin-top:24px;display:flex;justify-content:space-between;padding:16px 20px;width:100%}
#next:after{content:"→";color:var(--cyan)}
#open,#back{padding-inline:0;color:#185e74;text-decoration:underline;text-underline-offset:4px}
#upload{border:1px dashed #6b8b98;width:100%;margin:10px 0}
#clear{font-size:14px}
#details{display:grid;gap:12px}
label{display:grid;gap:6px;font-size:14px}
input{border:1px solid #b7c6cb;border-radius:12px;padding:12px;width:100%;min-width:0;font-size:16px;background:white}
#hint,#error{font-size:14px;color:#465668;margin-top:8px}
#error{color:#9a3514}
[hidden]{display:none!important}
@media(hover:hover){button:hover{background:#dce9eb}#next:hover{background:#124367}}
@media(max-width:700px){
 body{display:block;padding:0 12px 10px}main{width:100%}header,footer{padding:10px 4px;font-size:12px}article{display:block;border-radius:24px}
 #card{padding:19px 16px}#card:before{inset:7px}#frame{width:125px;height:158px;margin:16px auto 8px}#frame.fit{height:150px}#frame.empty{font-size:44px}
 h1{font-size:31px;margin:8px 0 4px}#role{font-size:16px}#contact{font-size:14px;padding-top:6px;margin-top:10px;line-height:1.45}
 aside{padding:18px 20px 10px}nav{margin:8px 0 16px}h2{font-size:26px;margin-bottom:8px}#next{margin-top:12px;padding:13px 16px}#hint{margin:4px 0}#upload{margin:4px 0}
 #clear{padding:6px;min-height:40px}#details{gap:6px}
}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
#details,aside,#panel,label{min-width:0}
textarea{resize:vertical;font:inherit;font-size:16px;border:1px solid #b7c6cb;border-radius:12px;padding:10px;width:100%;color:inherit}
#networks,#edits{display:flex;gap:6px;flex-wrap:wrap}
#networks button,#edits button{border:1px solid #bccdd2;padding:9px 12px;font-size:14px}
#networks [aria-pressed=true]{background:#10344b;color:white}
#extra{width:100%;overflow-wrap:anywhere}
#extra div{margin-top:14px;white-space:pre-line;line-height:1.4;font-size:15px}
#extra b{display:block;font-size:12px;letter-spacing:1px;color:#9de4f6;margin-bottom:3px}
#extra span{display:inline-block;padding:5px 12px;border:1px solid #85bcca;border-radius:20px;margin:4px;font-size:14px}
#extra div:empty,#extra:empty,#role:empty{display:none}
#edits{margin-bottom:14px}
#details label:has([aria-invalid=true]){color:#983a20}
@media(max-width:700px){
 .compact #frame{width:78px;height:96px;margin:12px 0 6px}
 .compact #frame.fit{width:158px;height:92px}
 .compact h1{font-size:24px}
 .compact #extra div{margin-top:7px;font-size:14px}
 .compact #card{padding:16px}
 .compact #extra{max-height:112px;overflow:auto}
 #details{gap:10px}
}
#contact,#extra{width:100%;text-align:left;white-space:normal}
#contact{padding:0;border:0;margin-top:14px}
#card:after{display:none}
#card{padding-inline:clamp(26px,6vw,42px)}
#card .info{display:grid;grid-template-columns:28px minmax(0,1fr);gap:10px;align-items:start;border-top:1px solid #ffffff24;padding:11px 0;margin:0;font-size:15px;line-height:1.45;white-space:pre-line}
.info svg{margin-top:3px;color:var(--cyan)}
.info b{display:block;letter-spacing:.4px;font-size:12px;color:#9de4f6;margin:0 0 3px}
#extra .info span,.info span{display:block;min-width:0;text-align:left;overflow-wrap:anywhere;padding:0;margin:0;border:0;font-size:inherit}
#networks button{display:inline-flex;align-items:center;gap:6px}
#notice{color:#175570;font-size:14px;margin:8px 0}
#save{background:#071c38;color:white;width:100%;margin-top:16px}
#save:disabled{opacity:.58}
#save:not([hidden])+#next{background:transparent;color:#185e74;margin:0;justify-content:center}
#save:not([hidden])+#next:after{content:none}
#card button.info{width:100%;border-radius:0;color:white;font-weight:400;text-align:left;grid-template-columns:28px minmax(0,1fr) 12px}
#card button.info:after{content:"›";font-size:22px;color:#9de4f6;align-self:center}
#card button.info:focus-visible{outline-color:#9de4f6}
@media(hover:hover){#card button.info:hover{background:#ffffff10}}
#jump{color:#9de4f6;font-size:14px;padding:6px 14px;margin-top:8px;border:1px solid #9de4f655;border-radius:22px}
#jump:hover{background:#ffffff10}
@media(min-width:701px){aside{position:sticky;top:0;align-self:start;min-height:min(650px,90vh)}article{overflow:clip}}
@media(max-width:700px){#card .info{padding:9px 0}.compact #contact{margin-top:6px}.compact #extra{max-height:150px}}
</style>
<main>
<header><strong>Activa<span>QR</span></strong><span><span id="badge">Borrador</span></span></header>
<article>
<section id="card" aria-label="Vista previa de la ficha">
<small>Contacto Digital</small>
<div id="frame"><img alt="Foto de contacto" id="picture"></div>
<h1 id="name"></h1><p id="role"></p><button id="jump" hidden>Editar por sección ↓</button><p id="contact" hidden></p>
<div id="extra"></div>
</section>
<aside>
<small id="step"></small><nav aria-hidden="true"></nav>
<div id="panel">
<h2 id="title" tabindex="-1"></h2>
<div id="photos">
<button id="upload">Elegir foto o logo</button>
<input type="file" accept="image/jpeg,image/png,image/webp" id="file" hidden>
<div class="row"><button id="mode">Ver completa</button><button id="clear">Quitar foto</button></div>
</div>
<div id="networks" hidden></div>
<div id="details"></div>
<div id="edits" hidden></div>
<p id="hint"></p><p id="notice"></p><p id="error" role="alert"></p>
</div>
<button id="save" hidden>Enviar cambios al chat</button><button id="next"></button>
<div class="row"><button id="back">Atrás</button><button id="open">Visualizar ahora</button></div>
</aside>
</article>
<footer>La agenda de cada teléfono define el diseño del contacto.</footer>
</main>
`;

const $=id=>document.getElementById(id);
const picture=$('picture'), frame=$('frame'), sample=initial.foto_url||"";
let index=0, previous=0, photo=sample, fit=false, revision=0;
const steps=[
 ['¿Qué imagen te representa?', 'Puedes probar con una foto o un logo. Solo se verá en esta pestaña.', 'Usar esta imagen'],
 ['¿Cómo te reconocerán?', 'Escribe tu nombre o el de tu empresa. Si incluyes ambos, destacamos la empresa.', 'Añadir contacto'],
 ['¿Cómo te contactan?', 'Usa datos de ejemplo. Deja en blanco lo que no quieras mostrar.', 'Añadir redes'],
 ['¿En qué redes estás?', 'Elige las que uses y pega los enlaces a tus perfiles. Puedes continuar sin redes.', 'Añadir ubicación'],
 ['¿Dónde te encuentran?', 'En Google Maps, elige Compartir y copia el enlace del lugar. Si atiendes en línea, puedes omitirlo.', 'Describir mi actividad'],
 ['¿Qué haces por tus clientes?', 'Describe en una frase a quién ayudas y cómo. Estos datos son opcionales.', 'Revisar mi tarjeta'],
 ['Revisa tu contacto', 'Elige una sección para corregirla. Esta prueba no guarda ni publica datos. La descarga solo incluirá los campos compatibles.', 'Editar desde el inicio']
];
const last=steps.length-1;
let replacement=null;
if(live){
 steps[0][1]=options.upload?'La foto se enviará al confirmar los cambios.':'Para cambiar la foto, usa el adjunto del chat.';
 steps[2][1]='El correo nuevo requiere que confirmes en el chat si quieres mostrarlo.';
 steps[last][1]='Elige una sección para editarla. Al enviar, el chat recibirá solo los cambios.';
 $('upload').hidden=!options.upload;
}
// Iconos vectoriales locales. Las etiquetas siguen siendo el nombre accesible.
function icon(key){
 const paths={
  facebook:'M13 22V9q0-6 6-5M8 11h10',
  instagram:'M8 3h8q5 0 5 5v8q0 5-5 5H8q-5 0-5-5V8q0-5 5-5ZM16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0M17.5 6.5v.5',
  tiktok:'M14 3v13a5 5 0 1 1-5-5M14 3q1 6 7 6',
  youtube:'M7 5h10q5 0 5 5v4q0 5-5 5H7q-5 0-5-5v-4q0-5 5-5ZM10 9l5 3-5 3Z',
  linkedin:'M5 9v11M5 4v.4M10 9v11m0-7c0-5 9-6 9 0v7',
  x:'M4 3h5l11 18h-5ZM20 3l-7 8M4 21l7-8',
  google_business:'M12 22S4 14 4 9a8 8 0 1 1 16 0c0 5-8 13-8 13ZM15 9a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  direccion:'M2 10l10-8 10 8M5 9v12h14V9M10 21v-7h4v7',
  ciudad:'M3 21V8h7v13m0-18h10v18H2m12-14h2m-2 4h2m-2 4h2M6 12h1m-1 4h1',
  correo:'M3 5h18v14H3ZM3 6l9 7 9-7',
  telefono:'M5 3h4l2 5-3 2q2 4 6 6l2-3 5 2v4q0 3-4 2Q5 18 3 7q-1-4 2-4Z',
  web:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2q-8 10 0 20 8-10 0-20',
  etiquetas:'M8 3 5 21m14-18-3 18M3 9h18M2 15h18',
  productos_servicios:'M3 7l9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5m-9 5v10',
  menu_digital:'M4 4h16v16H4ZM8 9h8m-8 5h8',
  bio:'M3 4h18v13H9l-6 4ZM7 9h10M7 13h6'
 };
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 for(const [k,v] of Object.entries({width:21,height:21,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':2,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':true}))svg.setAttribute(k,v);
 const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',paths[key]);svg.append(path);
 if(key==='facebook')path.setAttribute('stroke-width','3.6');
 return svg;
}
const networks={facebook:'Facebook',instagram:'Instagram',tiktok:'TikTok',linkedin:'LinkedIn',youtube:'YouTube',x:'X'};
const groups=['Imagen','Identidad','Contacto','Redes','Ubicación','Actividad'];
const config=[
 [1,'nombre','Nombre','text',''],[1,'empresa','Empresa o marca','text','','Opcional'],
 [1,'profesion','Profesión o actividad','text',''],[1,'cargo','Cargo','text','','Ej. Fundador'],
 [2,'telefono','Teléfono / WhatsApp','tel',''],[2,'correo','Correo','email',''],
 [2,'web','Sitio web','url','','https://ejemplo.com'],
 ...Object.entries(networks).map(([k,n])=>[3,k,n,'url','','Pega el enlace de '+n]),
 [4,'ciudad','Ciudad','text','','Ej. Loja'],[4,'direccion','Dirección','text','','Calle y referencia'],
 [4,'google_business','Google Maps','url','','https://maps.app.goo.gl/…'],
 [5,'bio','Acerca de ti o tu empresa','textarea','','Ej. Ayudamos a familias de Loja a cuidar su imagen.'],
 [5,'productos_servicios','Productos y servicios','textarea','','Ej. Cortes, afeitado y cuidado de barba'],
 [5,'menu_digital','Enlace a tu menú o catálogo','url','','Si ya tienes uno'],
 [5,'etiquetas','Palabras para encontrarte','text','','Ej. barbería, cortes, Loja']
];
const fields={}, selected=new Set();
let editing=false;
function button(parent,label,action){
 const b=document.createElement('button');b.textContent=label;b.onclick=action;$(parent).append(b);return b;
}
steps.forEach(()=>document.querySelector('nav').append(document.createElement('i')));
groups.forEach((label,i)=>button('edits',label,()=>{editing=true;go(i)}));
$('jump').onclick=()=>{$('title').focus({preventScroll:true});$('title').scrollIntoView({block:'start'})};
for(const [step,key,label,type,value='',placeholder=''] of config){
 const wrap=document.createElement('label'), f=document.createElement(type==='textarea'?'textarea':'input');
 fields[key]=f;f.name=key;f.autocomplete='off';f.value=initial[key]||value;f.placeholder=placeholder;
 if(type!=='textarea')f.type=type;
 f.maxLength=type==='url'?2048:type==='textarea'?360:type==='email'?254:100;
 wrap.append(label,f);$('details').append(wrap);
 f.oninput=()=>{f.setCustomValidity('');f.removeAttribute('aria-invalid');render();$('error').textContent=''};
 if(step===3){
  const b=button('networks',label,()=>{
   if(selected.has(key))selected.delete(key);else selected.add(key);
   b.setAttribute('aria-pressed',String(selected.has(key)));
   wrap.hidden=!selected.has(key);$('error').textContent='';render();
   if(!wrap.hidden)f.focus();
  });
  b.prepend(icon(key));
  if(initial[key])selected.add(key);
  b.setAttribute('aria-pressed',String(selected.has(key)));
 }
}
function visible(step,key){return step!==3||selected.has(key)}
function read(key){return fields[key].value.trim()}
function reveal(el){
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 el.getAnimations().forEach(a=>a.cancel());
 el.animate([{opacity:.35,transform:'translateY(8px)'},{opacity:1,transform:'translateY(0)'}],{duration:240,easing:'cubic-bezier(.23,1,.32,1)'});
}
function render(){
 const name=read('empresa')||read('nombre');
 const role=[read('empresa')?read('nombre'):'',read('profesion'),read('cargo')].filter(Boolean).join(' · ');
 $('name').textContent=name||'Tu contacto';
 $('role').textContent=role;
 $('contact').replaceChildren();
 $('contact').hidden=![2,last].includes(index);
 const extra=$('extra');extra.replaceChildren();
 for(const [step,key,label] of config){
  if(step<2||!visible(step,key)||!read(key)||(index!==last&&index!==step))continue;
  if(step===3&&index!==last){
   const chip=document.createElement('span');chip.textContent=label;extra.append(chip);continue;
  }
  const row=document.createElement(index===last?'button':'div'),title=document.createElement('b'),value=document.createElement('span');
  if(index===last){
   row.setAttribute('aria-label','Editar '+label+' · '+read(key));
   row.onclick=()=>{editing=true;go(step);fields[key].focus()};
  }
  row.className='info';
  title.textContent=key==='bio'?'Acerca de':key==='menu_digital'?'Menú o catálogo':label;
  value.append(title,read(key));row.append(icon(key),value);(step===2?$('contact'):extra).append(row);
 }
 frame.dataset.initials=(name||'Tu contacto').split(/\s+/).slice(0,2).map(s=>s[0]).join('').toUpperCase();
}
function enterCard(){
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 const easing='cubic-bezier(.23,1,.32,1)';
 [frame,$('name'),$('role'),$('contact')].forEach((node,k)=>{
   node.getAnimations().forEach(a=>a.cancel());
   node.animate([{opacity:0,transform:k?'translateY(10px)':'scale(.94)'},{opacity:1,transform:'none'}],
   {duration:250,delay:k*40,fill:'backwards',easing});
 });
}
function show(i){
 index=i;
 const [title,hint,action]=steps[i];
 $('step').textContent='Paso '+(i+1)+' de '+steps.length;
 document.querySelector('article').classList.toggle('compact',i>=2&&i<last);
 document.querySelectorAll('nav i').forEach((bar,n)=>bar.classList.toggle('done',n<=i));
 $('title').textContent=title;
 $('hint').textContent=hint;
 $('error').textContent='';
 $('photos').hidden=i!==0;
 $('networks').hidden=i!==3;
 $('edits').hidden=i!==last;
 $('jump').hidden=i!==last;
 for(const [step,key] of config)fields[key].parentElement.hidden=step!==i||!visible(step,key);
 $('next').textContent=editing?'Volver a la revisión':!i&&!photo?'Continuar sin imagen':action;
 $('next').setAttribute('aria-label',$('next').textContent);
 $('open').hidden=i===last||editing;
 $('back').hidden=!i||editing||(live&&i===last);
 $('save').hidden=!live||i!==last;
 $('notice').textContent=live&&options.notice?options.notice:'';
 $('back').textContent=i===last?'Volver al paso anterior':'Atrás';
 render();reveal($('panel'));if(i===last)enterCard();else if(i===2)reveal($('contact'));
}
function updatePicture(){
 picture.hidden=!photo;
 if(photo)picture.src=photo;
 else picture.removeAttribute('src');
 picture.alt=live?'Foto del contacto':photo===sample?'Retrato de ejemplo':'Imagen local';
 frame.classList.toggle('empty',!photo);
 frame.classList.toggle('fit',!!photo&&fit);
 $('mode').hidden=!photo;
 $('mode').textContent=fit?'Encuadrar':'Ver completa';
 $('clear').hidden=live&&!replacement;
 $('clear').textContent=live?'Deshacer cambio':photo?'Quitar foto':'Usar ejemplo';
 $('next').textContent=editing?'Volver a la revisión':photo?steps[0][2]:'Continuar sin imagen';
 $('next').setAttribute('aria-label',$('next').textContent);
 enterCard();
}
$('upload').onclick=()=>$('file').click();
$('file').onchange=async e=>{
 const f=e.target.files[0];e.target.value='';if(!f)return;
 const id=++revision;
 if(!['image/jpeg','image/png','image/webp'].includes(f.type)||f.size>10000000){$('error').textContent='Elige JPG, PNG o WebP de hasta 10 MB.';return}
 const url=URL.createObjectURL(f),img=new Image();img.src=url;
 try{await img.decode()}catch{URL.revokeObjectURL(url);if(id===revision)$('error').textContent='No se pudo leer la imagen. Prueba otra.';return}
 if(id!==revision||index!==0){URL.revokeObjectURL(url);return}
 if(replacement)URL.revokeObjectURL(photo);
 replacement=f;photo=url;fit=true;$('error').textContent='';updatePicture();
};
$('mode').onclick=()=>{fit=!fit;updatePicture()};
$('clear').onclick=()=>{revision++;if(replacement)URL.revokeObjectURL(photo);replacement=null;photo=live?sample:photo?'':sample;fit=false;$('error').textContent='';updatePicture()};
function go(i){
 show(i);$('title').focus({preventScroll:true});
 window.scrollTo(0,0);
 if(i!==last&&$('title').getBoundingClientRect().bottom>innerHeight)$('title').scrollIntoView({block:'center'});
}
function valid(){
 if(index===1&&!read('nombre')&&!read('empresa')){$('error').textContent='Escribe un nombre o una empresa.';fields.nombre.focus();return false}
 for(const [step,key,label,type] of config){
  if(step!==index||!visible(step,key)||!read(key)||(live&&read(key)===initial[key]))continue;
  const f=fields[key];f.value=read(key);
  if(type==='url'){
   const value=f.value.includes('://')?f.value:'https://'+f.value;
   try{
    const url=new URL(value);
    if(!['http:','https:'].includes(url.protocol)||!url.hostname.includes('.')||url.username||url.password)throw Error();
    f.value=value;
   }catch{f.setCustomValidity('Pega un enlace web válido.')}
  }
  if(!f.checkValidity()){f.setAttribute('aria-invalid','true');$('error').textContent=label+' · '+f.validationMessage;f.focus();return false}
 }
 return true;
}
$('next').onclick=()=>{
 if(!valid())return;
 if(index===last){editing=false;go(0);return}
 previous=index;const target=editing?last:index+1;editing=false;go(target);
};
$('open').onclick=()=>{if(valid()){previous=index;go(last)}};
$('back').onclick=()=>{if(live&&!valid())return;editing=false;go(index===last?previous:index-1)};
if(live)$('save').onclick=async()=>{
 const changes=[];
 for(const [step,key,label] of config){
  const value=visible(step,key)?read(key):'';
  if(value===String(initial[key]||'').trim())continue;
  if(!value){
   $('error').textContent='Para retirar un dato existente ('+label+'), solicítalo en el chat. Restáuralo antes de enviar otros cambios.';return;
  }
  changes.push({key,label,value,step});
 }
 if(!changes.length&&!replacement){$('notice').textContent='No hay cambios pendientes.';return}
 $('error').textContent='';document.querySelector('article').inert=true;
 $('save').textContent='Enviando…';
 try{await options.save(changes,replacement)}
 catch(e){$('error').textContent=e.message}
 finally{document.querySelector('article').inert=false;$('save').textContent='Enviar cambios al chat'}
};


$('badge').textContent=live?'Editar tarjeta':'Prueba local · Sin guardar';
updatePicture();
show(live?last:0);
if(!live)enterCard();
}
