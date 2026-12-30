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
$("volver").onclick = () => $("panel").close();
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
  if (!response.ok) throw new Error(String(response.status));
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
  for (const msg of snapshot.messages) {
    const live = snapshot.last?.state === "generated" && msg === snapshot.messages.at(-1);
    await bubble(msg.id, msg.role, msg.text, msg.at, live);
  }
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
  $("micro").hidden = hayTexto && !recording;
  $("flecha").hidden = !hayTexto || recording;
  const btn = $("enviar");
  btn.disabled = bloqueado;
  btn.classList.toggle("grabando", recording);
  btn.setAttribute("aria-label", recording ? "Detener y enviar audio" : (hayTexto ? "Enviar" : "Grabar audio"));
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

async function avanzar() {
  if (busy) return;
  busy = true;
  retomar.hidden = true;
  controls();
  try {
    aviso.textContent = pending ? "Enviando…" : "Abriendo conversación…";
    let snapshot;
    if (!pending) {
      snapshot = await post("open");
      await render(snapshot);
      pending = JSON.parse(sessionStorage.getItem(storageKey()) || "null");
      if (pending && snapshot.last?.request_id === pending.request_id) {
        pending = null;
        sessionStorage.removeItem(storageKey());
      }
    }
    if (pending) {
      snapshot = await post(cid + "/send", pending);
      await render(snapshot);
      sessionStorage.removeItem(storageKey());
      pending = null;
      campo.value = "";
      ajustarCampo();
    }
    while (snapshot.last && snapshot.last.state !== "closed") {
      const turn = snapshot.last;
      const receipt = turn.state === "generated" ? await displayed(snapshot.messages.at(-1)) : null;
      escribir(turn.state === "processing");
      aviso.textContent = turn.state === "processing" ? "" : "Guardando conversación…";
      snapshot = await post(cid + "/" + turn.id + "/advance", receipt);
      await render(snapshot);
      if (snapshot.last?.id === turn.id && snapshot.last.state === turn.state) throw new Error("pending");
    }
    aviso.textContent = "";
  } catch (err) {
    if (err.message === "401") {
      aviso.textContent = "La sesión caducó. Vuelve a abrir el chat.";
      retomar.textContent = "Volver a abrir";
      retomar.onclick = () => location.reload();
    } else {
      aviso.textContent = err.message === "hidden" ? "Vuelve al chat para continuar." :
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
document.querySelectorAll(".sheet-item").forEach(item => {
  item.onclick = () => {
    toggleMenu(false);
    const pick = item.dataset.pick;
    if (pick === "galeria") $("archivos").click();
    if (pick === "camara") $("captura").click();
    if (pick === "audio") $("archivo-audio").click();
  };
});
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

async function enviarAudioArchivo(file) {
  if (!file || !cid || busy) return;
  busy = true;
  controls();
  aviso.textContent = "Transcribiendo audio…";
  try {
    const form = new FormData();
    form.append("file", file, file.name || "audio.webm");
    const response = await fetch("/api/chat/" + cid + "/audio", {
      method: "POST", cache: "no-store", credentials: "same-origin", body: form,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !data.text) {
      throw new Error(typeof data.detail === "string" ? data.detail : "No se pudo transcribir el audio.");
    }
    pending = {request_id: crypto.randomUUID(), text: data.text};
    sessionStorage.setItem(storageKey(), JSON.stringify(pending));
    busy = false;
    await avanzar();
  } catch (err) {
    aviso.textContent = err.message || "No se pudo transcribir el audio.";
    busy = false;
    controls();
  }
}
$("archivo-audio").onchange = event => {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (file) enviarAudioArchivo(file);
};

async function alternarGrabacion() {
  if (recording && recorder) {
    recorder.stop();
    return;
  }
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    aviso.textContent = "Tu navegador no permite grabar audio aquí. Prueba desde el clip → Audio o abre en Chrome.";
    return;
  }
  try {
    audioStream = await navigator.mediaDevices.getUserMedia({audio: true});
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" :
      (MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4" : "");
    recorder = mime ? new MediaRecorder(audioStream, {mimeType: mime}) : new MediaRecorder(audioStream);
    audioChunks = [];
    recorder.ondataavailable = ev => { if (ev.data?.size) audioChunks.push(ev.data); };
    recorder.onstop = () => {
      recording = false;
      audioStream?.getTracks().forEach(t => t.stop());
      audioStream = null;
      const type = recorder.mimeType || "audio/webm";
      const ext = type.includes("mp4") ? ".m4a" : (type.includes("ogg") ? ".ogg" : ".webm");
      const blob = new Blob(audioChunks, {type});
      audioChunks = [];
      controls();
      if (blob.size > 0) enviarAudioArchivo(new File([blob], "nota-voz" + ext, {type}));
    };
    recorder.start();
    recording = true;
    aviso.textContent = "Grabando audio… toca el botón rojo para enviar.";
    controls();
  } catch {
    aviso.textContent = "No se pudo acceder al micrófono. Revisa el permiso o abre en Chrome (⋮ → Abrir en Chrome).";
    recording = false;
    controls();
  }
}

document.querySelector("form").onsubmit = event => {
  event.preventDefault();
  if ($("enviar").disabled || busy) return;
  if (!menuAdj.hidden) toggleMenu(false);
  if (recording || !campo.value.trim()) {
    alternarGrabacion();
    return;
  }
  pending = {request_id: crypto.randomUUID(), text: campo.value};
  sessionStorage.setItem(storageKey(), JSON.stringify(pending));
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
