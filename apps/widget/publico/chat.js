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
let cid, pending, busy = false;
let greeting;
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
  campo.disabled = busy || !retomar.hidden || !cid;
  $("enviar").disabled = campo.disabled || !campo.value.trim();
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
document.querySelector("form").onsubmit = event => {
  event.preventDefault();
  if ($("enviar").disabled || busy) return;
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
