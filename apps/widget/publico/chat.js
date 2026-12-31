"use strict";
const $ = id => document.getElementById(id);
const main = document.querySelector("main");
const marca = window.marca;
for (const key of ["fondo","burbuja","acento","accion"]) {
  document.documentElement.style.setProperty("--" + key, marca[key]);
}
document.title = marca.empresa + " · " + marca.producto;
$("empresa").textContent = marca.empresa;
$("producto").textContent = marca.producto;
$("reiniciar").onclick = () => location.reload();

const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
function abrir() {
  if (!main.inert) return;
  main.inert = false;
  $("loader").style.opacity = 0;
  $("loader").style.pointerEvents = "none";
  setTimeout(() => $("loader").remove(), 350);
}
window.addEventListener("load", () => setTimeout(abrir, reduced ? 0 : 2100));
setTimeout(abrir, 4500);

function crear(tag, texto = "") {
  const node = document.createElement(tag);
  node.textContent = texto;
  return node;
}
function mostrar(elemento) {
  $("contenido").replaceChildren(elemento);
  $("panel").showModal();
}
function ampliar(img) {
  mostrar(img.cloneNode());
}
$("perfil").onclick = () => ampliar($("perfil").firstElementChild);
$("volver").onclick = () => {
  $("panel").classList.remove("pay-open");
  $("panel").close();
};
const campo = $("texto");
const chat = $("chat");
const aviso = $("aviso");
const retomar = $("retomar");
const expired = new URLSearchParams(location.search).get("handoff") === "expired";
const nodes = new Map();
let cid, pending, busy = false, recording = false;
let greeting, recorder = null, audioStream = null, audioChunks = [];
const storageKey = () => "chat-pending-" + cid;

async function post(path, body) {
  const response = await fetch("/api/chat/" + path, {
    method: "POST", cache: "no-store", credentials: "same-origin",
    headers: {"Content-Type":"application/json"},
    body: JSON.stringify(body ?? null),
  });
  if (!response.ok) {
    const recovery = response.headers.get("X-Turn-Recovery");
    throw new Error(recovery || String(response.status));
  }
  return response.json();
}

const typing = $("typing");
const pause = ms => new Promise(ok => setTimeout(ok, ms));
function escribir(visible) {
  typing.hidden = !visible;
  if (visible) chat.scrollTop = chat.scrollHeight;
}

async function bubble(id, role, text, at, live = false) {
  if (nodes.has(id)) return;
  const stamp = new Date(at).toLocaleTimeString("es-EC", {hour:"2-digit", minute:"2-digit"});
  const parts = role === "assistant" ? text.split(/((?:\r?\n)[ \t]*(?:\r?\n)+)/) : [text];
  // Conservar también los separadores para confirmar el texto exacto ante el motor.
  const pieces = [];
  nodes.set(id, pieces);
  for (const [index, part] of parts.entries()) {
    if (index % 2 || !part.trim()) {
      pieces.push(part);
      continue;
    }
    if (live && !reduced) {
      escribir(true);
      await pause(Math.min(1800, 450 + part.length * 10));
    }
    escribir(false);
    const item = crear("article");
    if (role === "user") item.className = "mio";
    const content = crear("span", part);
    pieces.push(content);
    item.append(content, crear("time", stamp));
    chat.insertBefore(item, typing);
    chat.scrollTop = chat.scrollHeight;
    if (live && !reduced && index < parts.length - 1) await pause(220);
  }
}

async function render(snapshot) {
  if (cid && snapshot.conversation !== cid) {
    // Una sesión distinta nunca hereda mensajes ni reintentos de esta pestaña.
    location.reload();
    throw new Error("session");
  }
  cid = snapshot.conversation;
  if (!greeting) {
    const hello = snapshot.name ? "¡Hola, " + snapshot.name + "! " : "¡Hola! ";
    await bubble("hello", "assistant", hello + marca.saludo, Date.now());
    greeting = true;
  }
  const clarifsByTurn = new Map();
  for (const a of snapshot.aclaraciones || []) {
    const list = clarifsByTurn.get(a.turn_id) || [];
    list.push(a);
    clarifsByTurn.set(a.turn_id, list);
  }
  const insertedClarifTurns = new Set();
  const pendingConfirm = [];
  for (const [idx, msg] of snapshot.messages.entries()) {
    const live = snapshot.last?.state === "generated" && msg === snapshot.messages.at(-1);
    await bubble(msg.id, msg.role, msg.text, msg.at, live);
    const next = snapshot.messages[idx + 1];
    // AD-14: intercalar aclaraciones tardías en su posición cronológica exacta.
    const sameTurnNext = next && msg.turn_id && next.turn_id === msg.turn_id;
    if (!sameTurnNext && msg.turn_id && clarifsByTurn.has(msg.turn_id)) {
      for (const a of clarifsByTurn.get(msg.turn_id)) {
        const key = "clarif:" + a.aclaracion_id;
        await bubble(key, "assistant", a.texto, a.shown_at || Date.now(), !a.shown_at);
        if (!a.shown_at && a.estado === "pendiente") pendingConfirm.push(a);
      }
      insertedClarifTurns.add(msg.turn_id);
    }
  }
  for (const [tid, list] of clarifsByTurn.entries()) {
    if (insertedClarifTurns.has(tid)) continue;
    for (const a of list) {
      const key = "clarif:" + a.aclaracion_id;
      await bubble(key, "assistant", a.texto, a.shown_at || Date.now(), !a.shown_at);
      if (!a.shown_at && a.estado === "pendiente") pendingConfirm.push(a);
    }
  }
  for (const a of pendingConfirm) {
    programarConfirmacionAclaracion(a);
  }
}

const aclaracionesConfirmadas = new Map();
function programarConfirmacionAclaracion(a) {
  const st = aclaracionesConfirmadas.get(a.aclaracion_id) || {done:false, inFlight:false, attempts:0};
  if (st.done || st.inFlight || st.attempts >= 3) return;
  const run = async () => {
    const cur = aclaracionesConfirmadas.get(a.aclaracion_id) || st;
    if (cur.done || cur.inFlight || cur.attempts >= 3) return;
    if (main.inert || $("loader")) {
      setTimeout(run, 150);
      return;
    }
    if (document.hidden) {
      document.addEventListener("visibilitychange", run, {once:true});
      return;
    }
    if ($("panel").open) {
      $("panel").addEventListener("close", run, {once:true});
      return;
    }
    const parts = nodes.get("clarif:" + a.aclaracion_id) || [];
    const spans = parts.filter(part => typeof part !== "string");
    spans.at(-1)?.scrollIntoView({block:"nearest"});
    await new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)));
    const visibleText = parts.map(part => typeof part === "string" ? part : part.textContent).join("");
    if (document.hidden || !spans.length || spans.some(node => !node.getClientRects().length) || visibleText !== a.texto) {
      document.addEventListener("visibilitychange", run, {once:true});
      return;
    }
    aclaracionesConfirmadas.set(a.aclaracion_id, {...cur, inFlight:true, attempts:cur.attempts + 1});
    try {
      await post(cid + "/" + a.turn_id + "/clarification-shown", {
        aclaracion_id: a.aclaracion_id,
        text: visibleText,
      });
      aclaracionesConfirmadas.set(a.aclaracion_id, {...cur, done:true, inFlight:false, attempts:cur.attempts + 1});
    } catch {
      const next = cur.attempts + 1;
      aclaracionesConfirmadas.set(a.aclaracion_id, {done:false, inFlight:false, attempts:next});
      if (next < 3) setTimeout(run, 2000 * next);
    }
  };
  run();
}

async function displayed(reply) {
  if (reply?.role !== "assistant") throw new Error("reply");
  while (main.inert || $("loader")) await new Promise(ok => setTimeout(ok, 80));
  while (document.hidden) {
    await new Promise(ok => document.addEventListener("visibilitychange", ok, {once:true}));
  }
  if ($("panel").open) await new Promise(ok => $("panel").addEventListener("close", ok, {once:true}));
  const parts = nodes.get(reply.id);
  const spans = parts.filter(part => typeof part !== "string");
  spans.at(-1)?.scrollIntoView({block:"nearest"});
  await new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)));
  const visible = parts.map(part => typeof part === "string" ? part : part.textContent).join("");
  if (document.hidden || !spans.length || spans.some(node => !node.getClientRects().length) || visible !== reply.text) {
    throw new Error("hidden");
  }
  return {message_id: reply.id, text: visible};
}

function controls() {
  const bloqueado = busy || !retomar.hidden || !cid;
  const hayTexto = !!campo.value.trim();
  campo.disabled = bloqueado || recording;
  $("adjuntar").disabled = bloqueado || recording;
  $("camara").disabled = bloqueado || recording;
  $("mic-btn").disabled = bloqueado;
  $("mic-btn").classList.toggle("grabando", recording);
  $("mic-btn").setAttribute("aria-label", recording ? "Detener y enviar audio" : "Grabar audio");
  $("enviar").disabled = bloqueado || recording || !hayTexto;
}
function ajustarCampo() {
  const alFinal = chat.scrollHeight - chat.scrollTop - chat.clientHeight < 40;
  campo.style.height = "auto";
  campo.style.height = campo.scrollHeight + "px";
  if (alFinal) chat.scrollTop = chat.scrollHeight;
  controls();
}
campo.oninput = ajustarCampo;
window.addEventListener("resize", ajustarCampo);
campo.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing && matchMedia("(pointer:fine)").matches) {
    event.preventDefault();
    if (!$("enviar").disabled) campo.form.requestSubmit();
  }
};

async function cerrarTurno(snapshot) {
  while (snapshot.last && snapshot.last.state !== "closed") {
    const turn = snapshot.last;
    const receipt = turn.state === "generated" ? await displayed(snapshot.messages.at(-1)) : null;
    escribir(turn.state === "processing");
    aviso.textContent = turn.state === "processing" ? "" : "Guardando conversación…";
    snapshot = await post(cid + "/" + turn.id + "/advance", receipt);
    await render(snapshot);
    if (snapshot.last?.id === turn.id && snapshot.last.state === turn.state) throw new Error("pending");
  }
}

async function avanzar() {
  if (busy) return;
  busy = true;
  retomar.hidden = true;
  controls();
  try {
    aviso.textContent = pending ? "Enviando…" : "Abriendo conversación…";
    let snapshot;
    if (!pending || retomar.dataset.resume) {
      snapshot = await post("open");
      await render(snapshot);
      if (!pending) {
        try { pending = JSON.parse(sessionStorage.getItem(storageKey()) || "null"); }
        catch { pending = null; }
      }
      if (pending && snapshot.last?.request_id === pending.request_id) {
        pending = null;
        try { sessionStorage.removeItem(storageKey()); } catch { /* Sin almacenamiento local. */ }
        campo.value = "";
      }
      await cerrarTurno(snapshot);
    }
    if (pending) {
      snapshot = await post(cid + "/send", pending);
      await render(snapshot);
      try { sessionStorage.removeItem(storageKey()); } catch { /* El servidor ya confirmó. */ }
      pending = null;
      campo.value = "";
      ajustarCampo();
      await cerrarTurno(snapshot);
    }
    delete retomar.dataset.resume;
    aviso.textContent = "";
  } catch (err) {
    retomar.dataset.resume = "1";
    if (err.message === "401") {
      aviso.textContent = "La sesión caducó. Vuelve a abrir el chat.";
      retomar.textContent = "Volver a abrir";
      retomar.onclick = () => location.reload();
    } else {
      aviso.textContent = err.message === "TURN_SAVED" ? "Tu mensaje quedó guardado. Pulsa Reintentar para continuar sin volver a enviarlo." :
        err.message === "TURN_SHOWN" ? "La respuesta ya se mostró. Pulsa Reintentar para terminar de guardarla." :
        err.message === "409" ? "Hay otra operación en curso. Al reintentar recuperaré la conversación." :
        err.message === "429" ? "Espera un momento antes de reintentar." :
        err.message === "hidden" ? "Vuelve al chat para continuar." :
        "No se pudo completar la conversación. Puedes volver a intentarlo.";
    }
    retomar.hidden = false;
  } finally {
    escribir(false);
    busy = false;
    controls();
    if (!campo.disabled && matchMedia("(pointer:fine)").matches) campo.focus();
  }
}
retomar.onclick = avanzar;
const menuAdj = $("menu-adjuntos");
function toggleMenu(open) {
  const next = open ?? menuAdj.hidden;
  menuAdj.hidden = !next;
  $("adjuntar").setAttribute("aria-expanded", String(next));
}
$("adjuntar").onclick = () => toggleMenu();
$("camara").onclick = () => { toggleMenu(false); $("captura").click(); };
$("mic-btn").onclick = () => { toggleMenu(false); alternarGrabacion(); };
$("pagar-btn").onclick = () => { toggleMenu(false); abrirPagos(); };
document.querySelectorAll(".sheet-item").forEach(item => {
  item.onclick = () => {
    toggleMenu(false);
    const pick = item.dataset.pick;
    if (pick === "galeria") $("archivos").click();
    if (pick === "camara") $("captura").click();
    if (pick === "audio") $("archivo-audio").click();
    if (pick === "pagar") abrirPagos();
  };
});

async function abrirPagos() {
  if (!cid) {
    aviso.textContent = "Espera a que se abra la conversación para pagar.";
    return;
  }
  const wrap = document.createElement("div");
  const title = crear("strong", "Elige tu método de pago");
  const sub = crear("small", "Contacto Digital · ActivaQR");
  const list = document.createElement("div");
  list.className = "pay-methods";
  const opciones = [
    ["payphone", "PayPhone (tarjeta)", "Ver total al elegir"],
    ["paypal", "PayPal", "Ver total al elegir"],
    ["transfer", "Transferencia bancaria", "Ver total al elegir"],
  ];
  const out = document.createElement("div");
  for (const [method, label, price] of opciones) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pay-card";
    const left = document.createElement("span");
    left.textContent = label;
    const right = document.createElement("span");
    right.textContent = price;
    b.append(left, right);
    b.onclick = () => iniciarPago(method, out);
    list.append(b);
  }
  wrap.append(title, sub, list, out);
  mostrar(wrap);
}

async function iniciarPago(method, out) {
  out.replaceChildren(crear("p", "Generando enlace de pago…"));
  try {
    const res = await fetch("/api/chat/" + cid + "/pay", {
      method: "POST", cache: "no-store", credentials: "same-origin",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({method}),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "No se pudo generar el enlace de pago.");
    }
    const items = [];
    if (data.message || data.order_id) {
      const box = document.createElement("div");
      box.className = "pay-result";
      box.textContent = data.message || ("Pedido: " + data.order_id + " · USD " + data.amount_usd);
      items.push(box);
    }
    if (data.payment_url && data.payment_url.startsWith("https://")) {
      if (method === "payphone") {
        $("panel").classList.add("pay-open");
        const frame = document.createElement("iframe");
        frame.className = "pay-frame";
        frame.title = "Pago seguro con PayPhone";
        frame.src = data.payment_url;
        frame.setAttribute("sandbox", "allow-scripts allow-same-origin allow-forms allow-popups allow-top-navigation-by-user-activation");
        items.push(frame);
      }
      const a = document.createElement("a");
      a.className = method === "payphone" ? "pay-link-alt" : "pay-link";
      a.href = data.payment_url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = method === "transfer" ? "Ver datos y subir comprobante" :
        (method === "payphone" ? "Abrir PayPhone en otra pestaña" : "Abrir enlace de pago");
      items.push(a);
    }
    const checkBtn = document.createElement("button");
    checkBtn.type = "button";
    checkBtn.textContent = "Verificar si ya se acreditó";
    checkBtn.onclick = async () => {
      checkBtn.disabled = true;
      try {
        const st = await fetch("/api/chat/" + cid + "/pay/status", {cache: "no-store", credentials: "same-origin"});
        const info = await st.json().catch(() => ({}));
        const msg = crear("p", info.verified ? "✅ Pago verificado correctamente." : "⏳ Pago aún pendiente de verificación.");
        out.append(msg);
      } finally {
        checkBtn.disabled = false;
      }
    };
    items.push(checkBtn);
    out.replaceChildren(...items);
  } catch (err) {
    const p = crear("p", err.message || "Error al generar el enlace de pago.");
    p.className = "pay-result";
    out.replaceChildren(p);
  }
}
chat.addEventListener("pointerdown", () => { if (!menuAdj.hidden) toggleMenu(false); });

function previewFotos(files) {
  if (!files?.length) return;
  const cont = $("fotos");
  for (const file of files) {
    if (!file.type.startsWith("image/")) continue;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.setAttribute("aria-label", "Quitar imagen");
    const img = document.createElement("img");
    img.src = URL.createObjectURL(file);
    img.alt = file.name || "Imagen seleccionada";
    btn.append(img);
    btn.onclick = () => { URL.revokeObjectURL(img.src); btn.remove(); };
    cont.append(btn);
  }
  aviso.textContent = "Vista previa lista. El envío y guardado de fotos se habilitará en el siguiente paso.";
}
$("archivos").onchange = event => { previewFotos(event.target.files); event.target.value = ""; };
$("captura").onchange = event => { previewFotos(event.target.files); event.target.value = ""; };

function prepararEnvio(text) {
  pending = {request_id: crypto.randomUUID(), text};
  // Si la pestaña bloquea el almacenamiento, el reintento aún conserva el ID en memoria.
  try { sessionStorage.setItem(storageKey(), JSON.stringify(pending)); } catch {}
}

function ofrecerReintentoAudio(file, hilo) {
  const acciones = crear("div");
  const reintentar = crear("button", "Reintentar transcripción");
  const descartar = crear("button", "Descartar audio");
  acciones.style.cssText = "display:flex;justify-content:space-around;background:white;border-radius:10px";
  acciones.append(reintentar, descartar);
  aviso.after(acciones);
  aviso.textContent = "No pudimos transcribir el audio. Lo conservamos solo en esta pestaña hasta que recargues.";
  function liberar() {
    acciones.remove();
    busy = false;
    aviso.textContent = "";
    controls();
  }
  descartar.onclick = liberar;
  reintentar.onclick = () => {
    liberar();
    if (cid === hilo) enviarAudioArchivo(file);
    else aviso.textContent = "La conversación cambió. El audio no se envió.";
  };
}

async function enviarAudioArchivo(file) {
  if (!file || !cid || busy) return;
  const hilo = cid;
  busy = true;
  controls();
  aviso.textContent = "Transcribiendo audio…";
  let response, data;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 90000);
  try {
    const form = new FormData();
    form.append("file", file, file.name || "audio.webm");
    response = await fetch("/api/chat/" + hilo + "/audio", {
      method: "POST", cache: "no-store", credentials: "same-origin", body: form, signal: controller.signal,
    });
    data = await response.json().catch(() => null);
  } catch {
    return ofrecerReintentoAudio(file, hilo);
  } finally {
    clearTimeout(timeout);
  }
  if (response.status >= 500 || [408,429].includes(response.status) ||
      (response.ok && (typeof data?.text !== "string" || !data.text.trim()))) {
    return ofrecerReintentoAudio(file, hilo);
  }
  busy = false;
  if (!response.ok || cid !== hilo || [...data.text].length > 20000 || data.text.includes("\0")) {
    aviso.textContent = typeof data?.detail === "string" ? data.detail : "No se envió el audio. Revisa la sesión o prueba con un audio más corto.";
    controls();
    return;
  }
  prepararEnvio(data.text);
  await avanzar();
}
$("archivo-audio").onchange = event => {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (file) enviarAudioArchivo(file);
};

function liberarMicrofono() {
  audioStream?.getTracks().forEach(t => t.stop());
  audioStream = null;
  recorder = null;
  recording = false;
  audioChunks = [];
  controls();
}

async function alternarGrabacion() {
  if (recording && recorder) {
    if (recorder.state !== "inactive") recorder.stop();
    return;
  }
  if (busy) return;
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    aviso.textContent = "Tu navegador no permite grabar audio aquí. Prueba desde el clip → Audio o abre en Chrome.";
    return;
  }
  busy = true;
  controls();
  try {
    audioStream = await navigator.mediaDevices.getUserMedia({audio: true});
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" :
      (MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4" : "");
    recorder = mime ? new MediaRecorder(audioStream, {mimeType: mime}) : new MediaRecorder(audioStream);
    audioChunks = [];
    recorder.ondataavailable = ev => { if (ev.data?.size) audioChunks.push(ev.data); };
    recorder.onerror = () => {
      recorder.onstop = recorder.ondataavailable = null;
      liberarMicrofono();
      aviso.textContent = "Se interrumpió la grabación. Vuelve a grabar el audio.";
    };
    recorder.onstop = () => {
      const type = recorder.mimeType || "audio/webm";
      const ext = type.includes("mp4") ? ".m4a" : (type.includes("ogg") ? ".ogg" : ".webm");
      const blob = new Blob(audioChunks, {type});
      liberarMicrofono();
      if (blob.size > 0) enviarAudioArchivo(new File([blob], "nota-voz" + ext, {type}));
      else aviso.textContent = "No se grabó audio. Vuelve a intentarlo.";
    };
    recorder.start();
    busy = false;
    recording = true;
    aviso.textContent = "Grabando audio… toca el botón rojo para enviar.";
    controls();
  } catch {
    aviso.textContent = "No se pudo acceder al micrófono. Revisa el permiso o abre en Chrome (⋮ → Abrir en Chrome).";
    busy = false;
    liberarMicrofono();
  }
}

document.querySelector("form").onsubmit = event => {
  event.preventDefault();
  if ($("enviar").disabled || busy || recording || !campo.value.trim()) return;
  if (!menuAdj.hidden) toggleMenu(false);
  if ([...campo.value].length > 20000 || campo.value.includes("\0")) {
    aviso.textContent = "Divide el mensaje en partes de hasta 20.000 caracteres sin caracteres nulos.";
    return;
  }
  prepararEnvio(campo.value);
  avanzar();
};

if (expired) {
  const warning = document.querySelector("aside");
  warning.hidden = false;
  warning.textContent = "Este enlace ya se usó o venció. Puedes continuar con tu sesión actual.";
}
if (location.origin === "http://127.0.0.1:8731") {
  location.replace("http://127.0.0.1:8000/chat/");
} else {
  avanzar();
}
