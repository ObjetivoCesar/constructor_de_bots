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
// La bienvenida no debe retrasar una conversación que ya está lista.
window.addEventListener("pageshow", e => { if (e.persisted) abrir(); });
setTimeout(abrir, reduced || location.search.includes("handoff=expired") ? 0 : 900);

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
let pendingPhoto = null; // {blob, previewUrl, mime, name, localUrl}
let lastFicha = {};
let localPhotoUrl = null;
let extrasEnabled = false;
let uploadEnabled = false;
let localPreviewEnabled = false;
const storageKey = () => "chat-pending-" + cid;

async function post(path, body, signal) {
  const response = await fetch("/api/chat/" + path, {
    method: "POST", cache: "no-store", credentials: "same-origin",
    headers: {"Content-Type":"application/json"},
    body: JSON.stringify(body ?? null), signal,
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
    // Al volver de /reset no restaurar el formulario ni los adjuntos del hilo anterior.
    clearTimeout(timerTransfer);
    try {
      for (const key of [storageKey(), transferKey(), "preview-photo-" + cid]) sessionStorage.removeItem(key);
    } catch {}
    campo.value = "";
    pending = null;
    limpiarFotoPendiente();
    location.replace(location.pathname);
    throw new Error("session");
  }
  abrir();
  if (expired && (snapshot.returning || snapshot.payment || snapshot.messages.length)) {
    document.querySelector("aside").hidden = true;
    history.replaceState(null, "", location.pathname);
  }
  cid = snapshot.conversation;
  totales = snapshot.payment_totals || {};
  mostrarPedido(snapshot.payment);
  uploadEnabled = snapshot.upload_enabled === true;
  localPreviewEnabled = !uploadEnabled && snapshot.local_photo_preview === true;
  if (localPreviewEnabled && !localPhotoUrl && !snapshot.ficha?.foto_url) {
    try { localPhotoUrl = sessionStorage.getItem("preview-photo-" + cid); } catch {}
  }
  extrasEnabled = snapshot.chat_extras_enabled === true;
  if (snapshot.ficha && typeof snapshot.ficha === "object") {
    lastFicha = snapshot.ficha;
    if (!localPreviewEnabled || lastFicha.foto_url) {
      try { sessionStorage.removeItem("preview-photo-" + cid); } catch {}
      if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl);
      localPhotoUrl = null;
    }
  }
  if (!greeting && !snapshot.returning) {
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
  renderPreviewCard();
  renderEmailChoice(snapshot.email_choice);
  if (!greeting && snapshot.returning) {
    greeting = true;
    if (!snapshot.last || snapshot.last.state === "closed") bienvenida(snapshot);
  } else if (snapshot.last?.id !== $("continuidad")?.dataset.turn) {
    $("continuidad")?.remove();
  }
  for (const a of pendingConfirm) {
    programarConfirmacionAclaracion(a);
  }
}

function saludoRetorno(name, payment) {
  const hello = name ? "¡Hola de nuevo, " + name + "! " : "¡Hola de nuevo! ";
  if (payment?.delivery) return hello + "Tu Contacto Digital ya está listo. Puedes abrir la tarjeta, guardar el contacto o ver el QR aquí abajo.";
  if (payment) return hello + "Tienes un Contacto Digital pendiente de confirmación de pago. ¿Quieres continuar con el pedido o cambiar algún dato antes de seguir?";
  return hello + "Podemos continuar donde nos quedamos. ¿Qué te gustaría revisar?";
}

function bienvenida(snapshot) {
  const panel = crear("article");
  panel.id = "continuidad";
  panel.dataset.turn = snapshot.last?.id || "";
  panel.append(crear("span", saludoRetorno(snapshot.name, pedido)));
  if (!pedido?.delivery) {
    if (pedido) {
      const seguir = crear("button", "Continuar con mi pedido");
      seguir.type = "button";
      seguir.onclick = () => { panel.remove(); abrirPagos(); };
      panel.append(seguir, botonCambio());
    }
    if (pedido || Object.keys(lastFicha).length) {
      const revisar = crear("button", "Revisar o cambiar datos");
      revisar.type = "button";
      revisar.onclick = () => {
        panel.remove();
        clearTimeout(timerTransfer);
        try { sessionStorage.removeItem(transferKey()); } catch {}
        $("seguimiento").hidden = true;
        aviso.textContent = "Escribe qué dato quieres cambiar. Puedes volver al pedido cuando quieras.";
        if (window.VCardPreview.normalize(previewFicha()).ready) abrirFicha();
        else campo.focus();
      };
      panel.append(revisar);
    }
  }
  chat.insertBefore(panel, typing);
  chat.scrollTop = chat.scrollHeight;
}

function renderEmailChoice(choice) {
  const old = $("email-choice");
  if (!choice) { old?.remove(); return; }
  const panel = crear("article");
  panel.id = "email-choice";
  const question = "¿Quieres que publiquemos tu correo en la tarjeta para que las personas lo vean y puedan escribirte?";
  const status = choice.publish === true ? "Visible en tu tarjeta" :
    choice.publish === false ? "Solo para entrega. Tu correo está oculto en la vista previa. El pago automático queda en pausa porque la tarjeta y la entrega aún usan el mismo correo." : question;
  panel.append(crear("span", status), crear("strong", choice.address));
  for (const [publish, label] of [[true, "Sí, mostrar en mi tarjeta"], [false, "Solo para entrega"]]) {
    if (choice.publish === publish) continue;
    const button = crear("button", label);
    button.type = "button";
    button.disabled = busy || recording;
    button.onclick = async () => {
      if (busy || recording) return;
      busy = true;
      controls();
      try {
        const updated = await post(cid + "/email-choice", {field_id: choice.id, publish});
        await render(updated);
        aviso.textContent = "";
      } catch (err) {
        aviso.textContent = err.message === "409" ? "El correo cambió. Recarga y revisa la dirección." :
          "No pudimos guardar tu elección. Inténtalo de nuevo.";
      } finally {
        busy = false;
        controls();
      }
    };
    panel.append(button);
  }
  old?.remove();
  chat.insertBefore(panel, typing);
  chat.scrollTop = chat.scrollHeight;
}

function previewFicha() {
  const f = Object.assign({}, lastFicha);
  if (localPhotoUrl) f.foto_url = localPhotoUrl;
  return f;
}

function fichaAnterior() {
  mostrar(window.VCardPreview.create(previewFicha(), pedido?.delivery ? {} : {onEdit() {
    $("panel").close();
    aviso.textContent = "Escribe el dato correcto. Por ejemplo, «Me equivoqué, mi nombre es Ana».";
    campo.focus();
  }}));
}

function abrirFicha() {
  if (pedido?.delivery || !crypto.randomUUID) return fichaAnterior();
  if (busy || pending || recording || !retomar.hidden || !cid) {
    aviso.textContent = "Espera a que termine el envío antes de editar.";
    return;
  }
  if (campo.value.trim() || pendingPhoto) {
    aviso.textContent = "Envía o descarta el borrador del chat antes de editar la tarjeta.";
    return;
  }
  const current = cid, original = previewFicha();
  const panel = $("panel"), frame = crear("iframe");
  frame.title = "Editar Contacto Digital";
  const cancel = event => { if (busy) event.preventDefault(); };
  panel.addEventListener("cancel", cancel);
  panel.addEventListener("close", () => {
    panel.removeEventListener("cancel", cancel);
    panel.classList.remove("edit-open");
    frame.remove();
  }, {once:true});
  async function save(changes, file) {
    if (busy || pending || recording || !retomar.hidden || current !== cid || pedido?.delivery ||
        JSON.stringify(original) !== JSON.stringify(previewFicha())) {
      throw new Error("La conversación cambió. Vuelve al chat y revisa la tarjeta actual.");
    }
    if (campo.value.trim() || pendingPhoto) throw new Error("Tienes un borrador en el chat. Envíalo o descártalo antes de editar.");
    const text = changes.length ? "Datos para mi Contacto Digital:\n" +
      changes.map(({key,label,value}) => (original[key] ? "Corrijo " : "Agrego ") + label + ": " + value).join("\n") :
      "Te envío mi foto/logo para mi Contacto Digital.";
    if (text.length > 20000) throw new Error("El texto es demasiado largo. Acorta los enlaces o la descripción.");
    let token, expectedPhoto;
    if (file) {
      if (!uploadEnabled) throw new Error("La subida de fotos no está disponible.");
      busy = true;
      $("volver").disabled = true;
      controls();
      try {
        const {blob,ext} = await comprimirImagen(file);
        if (blob.size > 2 * 1024 * 1024) throw new Error("Elige una imagen más liviana.");
        const result = await subirFotoPendiente({blob,name:"logo"+ext});
        if (!result?.uploaded || !result.photo_token || !result.url) throw new Error("No se confirmó la foto. Vuelve a intentarlo.");
        token = result.photo_token;
        expectedPhoto = result.url;
      } finally {
        busy = false;
        $("volver").disabled = false;
        controls();
      }
    }
    if (cid !== current || !frame.isConnected || pedido?.delivery) throw new Error("Vuelve a abrir la tarjeta.");
    prepararEnvio(text, token);
    panel.close();
    await avanzar();
    if (cid !== current || !retomar.hidden || pending) return;
    const missing = changes.filter(({key,value}) => String(lastFicha[key] || "").trim() !== value).map(c => c.label);
    if (expectedPhoto && lastFicha.foto_url !== expectedPhoto) missing.push("Foto");
    aviso.textContent = missing.length ? "Revisa en el chat los datos aún sin confirmar: " + missing.join(", ") + "." :
      "La ficha del chat refleja tus cambios.";
  }
  frame.onload = () => {
    if (!frame.isConnected) return;
    const mount = frame.contentWindow.montarContacto;
    if (!mount) {
      panel.classList.remove("edit-open");
      frame.remove();
      return fichaAnterior();
    }
    const notice = [];
    if (localPhotoUrl) notice.push("Foto temporal, solo visible aquí.");
    if (!extrasEnabled) notice.push("Esta entrega no incluye los campos opcionales.");
    if ($("email-choice") && !lastFicha.correo) notice.push("Revisa la visibilidad del correo en el chat.");
    mount(original, {save, upload:uploadEnabled, notice:notice.join(" ")});
  };
  frame.src = "editor.html?v=1";
  panel.classList.add("edit-open");
  mostrar(frame);
}

function renderPreviewCard() {
  if (!window.VCardPreview) return;
  const f = previewFicha();
  const norm = window.VCardPreview.normalize(f);
  const btn = $("preview-btn");
  if (btn) {
    btn.hidden = !norm.ready;
    btn.textContent = pedido?.delivery ? "Ver tarjeta" : "Editar tarjeta";
  }
  const old = document.getElementById("vcard-compact-slot");
  if (!norm.ready) {
    old?.remove();
    return;
  }
  const openFull = abrirFicha;
  const card = window.VCardPreview.create(f, { compact: true, onOpen: openFull });
  card.id = "vcard-compact-slot";
  if (old) old.replaceWith(card);
  else chat.insertBefore(card, typing);
}
if ($("preview-btn")) {
  $("preview-btn").onclick = () => {
    if (!window.VCardPreview) return;
    const f = previewFicha();
    if (window.VCardPreview.normalize(f).ready) abrirFicha();
  };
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
  const hayFoto = !!pendingPhoto;
  campo.disabled = bloqueado || recording;
  $("pagar-btn").disabled = bloqueado || recording;
  document.querySelectorAll("#email-choice button").forEach(b => b.disabled = bloqueado || recording);
  $("fotos").querySelectorAll("button").forEach(b => b.disabled = bloqueado);
  $("adjuntar").disabled = bloqueado || recording;
  $("camara").disabled = bloqueado || recording;
  $("mic-btn").disabled = bloqueado;
  $("mic-btn").classList.toggle("grabando", recording);
  $("mic-btn").setAttribute("aria-label", recording ? "Detener y enviar audio" : "Grabar audio");
  $("enviar").disabled = bloqueado || recording || (!hayTexto && !hayFoto);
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
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 35000);
      try {
        snapshot = await post("open", null, controller.signal);
      } finally {
        clearTimeout(timeout);
        abrir();
      }
      await render(snapshot);
      restaurarSeguimiento();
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
    let fotoGuardada = false;
    if (pending) {
      snapshot = await post(cid + "/send", pending);
      if (pending.photo_token && snapshot.conversation === cid) {
        if (!snapshot.ficha?.foto_url) throw new Error("photo");
        fotoGuardada = true;
      }
      await render(snapshot);
      try { sessionStorage.removeItem(storageKey()); } catch { /* El servidor ya confirmó. */ }
      pending = null;
      campo.value = "";
      ajustarCampo();
      await cerrarTurno(snapshot);
    }
    delete retomar.dataset.resume;
    aviso.textContent = fotoGuardada ? "Foto o logo guardado para tu Contacto Digital."
      : localPhotoUrl ? "Foto solo para la vista previa en esta pestaña. No se publica." : "";
  } catch (err) {
    retomar.dataset.resume = "1";
    if (err.message === "photo") {
      aviso.textContent = "No se confirmó el guardado del logo. Pulsa Reintentar antes de continuar.";
    } else if (err.message === "401") {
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
    if (pick === "receipt") abrirComprobante();
  };
});

function advertirExtras(wrap) {
  if (localPhotoUrl) {
    wrap.append(crear("p", "La foto de vista previa no se incluirá en el Contacto Digital."));
  }
  if (!extrasEnabled && Object.keys(lastFicha).some(key =>
      !["nombre","empresa","profesion","ciudad","cargo","telefono","correo","web","direccion"].includes(key))) {
    wrap.append(crear("p", "La foto y los datos opcionales se ven en la vista previa, pero este enlace de pago todavía no los envía a ActivaQR."));
  }
}

function abrirComprobante() {
  limpiarFotoPendiente();
  if (pedido) {
    if (pedido.method !== "transfer" || pedido.delivery) {
      $("panel").close();
      aviso.textContent = "Revisa el pedido que ya tienes en el chat. No repitas el pago.";
      return;
    }
    return abrirPagos();
  }
  const wrap = crear("div");
  wrap.append(crear("strong", "Comprobante de transferencia"),
    crear("p", "Selecciona el archivo en la página de transferencia de ActivaQR. La imagen del chat no se envía. Si ya pagaste, no vuelvas a transferir."));
  const link = crear("button", "Preparar transferencia");
  link.onclick = () => revisarMetodo("transfer");
  advertirExtras(wrap);
  wrap.append(link);
  mostrar(wrap);
}

let timerTransfer;
const transferKey = () => "chat-transfer-" + cid;
let pedido = null;
let comprobando = false;
let actualizandoMetodo = false;
let totales = {};
const medios = {transfer:"Transferencia", payphone:"PayPhone", paypal:"PayPal"};

function botonCambio() {
  const btn = crear("button", "Cambiar método");
  btn.type = "button";
  btn.className = "pay-change";
  btn.disabled = comprobando || actualizandoMetodo;
  btn.onclick = () => elegirMetodo();
  return btn;
}
function entregaConfirmada(data) {
  return data?.verified === true && data.delivery &&
    ["card_url", "vcf_url", "qr_url"].every(key => typeof data.delivery[key] === "string" && data.delivery[key]);
}
function mostrarPedido(data, mensaje = "") {
  // También al restaurar el chat exigimos confirmación y entrega completa del servidor.
  if (data?.delivery && !entregaConfirmada(data)) {
    data = {...data, verified: false, delivery: null};
    mensaje = "Falta confirmar la entrega. Vuelve a comprobar sin repetir el pago.";
  }
  if (pedido && !data) return;
  pedido = data;
  const box = $("pedido");
  box.hidden = !data;
  box.replaceChildren();
  if (!data) return;
  $("pagar-btn").textContent = data.delivery ? "Listo" : "Pedido";
  $("pagar-btn").setAttribute("aria-label", data.delivery ? "Ver entrega" : "Ver pedido");
  if (data.delivery) {
    $("continuidad")?.remove();
    clearTimeout(timerTransfer);
    try { sessionStorage.removeItem(transferKey()); } catch {}
    $("seguimiento").hidden = true;
    box.append(crear("p", "Pago confirmado · Tu Contacto Digital está listo"));
    for (const [key, label] of [["card_url","Ver tarjeta"],["vcf_url","Guardar contacto"],["qr_url","Ver QR"]]) {
      const link = crear("a", label);
      if (key === "vcf_url") {
        link.href = "/api/chat/" + cid + "/contacto.vcf";
        link.download = "contacto.vcf";
        link.dataset.contactDownload = "1";
      } else {
        link.href = data.delivery[key];
        link.target = "_blank";
      }
      link.rel = "noopener noreferrer";
      box.append(link);
    }
    return;
  }
  box.append(crear("span", medios[data.method] + " · USD " + data.amount_usd), botonEstado(), botonCambio());
  if (data.requested_method) {
    box.append(crear("p", "Cambio a " + medios[data.requested_method] + " sin confirmar. Reintenta desde Pedido. No uses enlaces anteriores."));
  }
  if (mensaje) box.append(crear("p", mensaje));
}
// También funciona con los enlaces clonados del panel «Listo».
document.addEventListener("click", async event => {
  const link = event.target.closest("a[data-contact-download]");
  if (!link || !pedido?.delivery) return;
  event.preventDefault();
  const source = pedido.delivery.vcf_url;
  const wrap = crear("div");
  const status = crear("p", "Preparando el archivo de contacto…");
  status.setAttribute("role", "status");
  const copy = crear("button", "Copiar enlace del contacto");
  copy.type = "button";
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(source);
      status.textContent = "Enlace copiado. Pégalo en el navegador de tu teléfono.";
    } catch {
      const field = crear("input");
      field.readOnly = true;
      field.value = source;
      field.setAttribute("aria-label", "Enlace del contacto");
      copy.replaceWith(field);
      field.select();
    }
  };
  wrap.append(crear("strong", "Guardar contacto"), status, copy);
  $("panel").classList.remove("pay-open");
  mostrar(wrap);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);
  $("panel").addEventListener("close", () => controller.abort(), {once:true});
  try {
    const response = await fetch(link.href, {cache:"no-store", credentials:"same-origin", signal:controller.signal});
    if (!response.ok || !response.headers.get("content-type")?.startsWith("text/vcard")) throw new Error();
    const file = new File([await response.blob()], "contacto.vcf", {type:"text/vcard"});
    if (!wrap.isConnected || controller.signal.aborted) return;
    const download = crear("button", "Descargar contacto (.vcf)");
    download.onclick = () => {
      const a = crear("a");
      a.href = URL.createObjectURL(file);
      a.download = file.name;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    };
    status.textContent = "Si WhatsApp bloquea la descarga, copia el enlace y ábrelo en el navegador de tu teléfono.";
    wrap.insertBefore(download, copy);
    if (navigator.canShare?.({files:[file]})) {
      const share = crear("button", "Abrir con otra aplicación");
      share.onclick = async () => {
        try { await navigator.share({files:[file]}); }
        catch (err) {
          if (err.name !== "AbortError") status.textContent = "Intenta descargar el archivo o copiar el enlace.";
        }
      };
      wrap.insertBefore(share, download);
    }
  } catch {
    status.textContent = "No pudimos preparar el archivo. Puedes copiar el enlace y abrirlo en tu navegador.";
  } finally {
    clearTimeout(timeout);
  }
});

async function consultarEstado() {
  if (comprobando || actualizandoMetodo || !pedido || pedido.delivery) return "";
  comprobando = true;
  document.querySelectorAll("button[data-status]").forEach(b => {
    b.disabled = true;
    b.textContent = "Comprobando…";
  });
  let mensaje;
  try {
    const res = await fetch("/api/chat/" + cid + "/pay/status", {
      method: "POST", cache: "no-store", credentials: "same-origin"
    });
    const info = await res.json();
    if (!res.ok || info.order_id !== pedido.order_id || info.method !== pedido.method) {
      mensaje = typeof info.detail === "string" ? info.detail : "No se pudo verificar el pedido.";
      mensaje += " No repitas el pago.";
    } else if (entregaConfirmada(info)) {
      pedido = info;
      if ($("panel").open && $("panel").querySelector("button[data-status]")) $("panel").close();
      mensaje = "ActivaQR confirmó el pago.";
    } else {
      pedido = info;
      mensaje = "Confirmación pendiente. Vuelve a comprobar en unos minutos sin pagar otra vez.";
    }
  } catch {
    mensaje = "No pudimos consultar el estado. Intenta de nuevo sin repetir el pago.";
  } finally {
    comprobando = false;
    mostrarPedido(pedido, mensaje);
    document.querySelectorAll("button[data-status]").forEach(b => {
      b.disabled = false;
      b.textContent = "Ya pagué, comprobar";
    });
  }
  return mensaje;
}
function botonEstado() {
  const btn = crear("button", "Ya pagué, comprobar");
  btn.type = "button";
  btn.dataset.status = "1";
  btn.disabled = comprobando;
  btn.onclick = () => {
    $("panel").close();
    $("panel").classList.remove("pay-open");
    consultarEstado();
  };
  return btn;
}
function restaurarSeguimiento() {
  if (pedido?.method !== "transfer" || pedido.delivery) return;
  try {
    const data = JSON.parse(sessionStorage.getItem(transferKey()));
    if (data && Number.isFinite(data.start) && [10,20,30].includes(data.minutes)) {
      if (Date.now() >= data.start + 1200000 && data.minutes === 10) data.minutes = 20;
      programarSeguimiento(data);
    }
  } catch {}
}
function programarSeguimiento(data) {
  clearTimeout(timerTransfer);
  const box = $("seguimiento");
  box.hidden = false;
  box.textContent = data.message;
  try { sessionStorage.setItem(transferKey(), JSON.stringify(data)); } catch {}
  if (data.minutes > 20) return;
  const key = transferKey();
  timerTransfer = setTimeout(async () => {
    if (key !== transferKey() || pedido?.delivery || pedido?.method !== "transfer") return;
    const message = await consultarEstado();
    if (key !== transferKey() || pedido?.delivery || pedido?.method !== "transfer") return;
    programarSeguimiento({start: data.start, minutes: data.minutes + 10, message});
  }, Math.max(0, data.start + data.minutes * 60000 - Date.now()));
}

async function abrirPagos() {
  if (actualizandoMetodo || comprobando) return;
  if (!cid) {
    aviso.textContent = "Espera a que se abra la conversación para pagar.";
    return;
  }
  const wrap = document.createElement("div");
  if (pedido?.delivery) {
    for (const item of $("pedido").children) wrap.append(item.cloneNode(true));
    return mostrar(wrap);
  }
  if (pedido?.requested_method) return revisarMetodo(pedido.requested_method);
  if (pedido) {
    wrap.append(crear("strong", "Tu pedido de Contacto Digital"));
    if (pedido.method === "transfer") wrap.append(crear("p", "Selecciona el comprobante en la página de ActivaQR. Si ya transferiste, no repitas el pago."));
    const out = crear("div");
    wrap.append(out);
    mostrar(wrap);
    return iniciarPago(pedido.method, out);
  }
  elegirMetodo();
}

function elegirMetodo() {
  if (actualizandoMetodo || comprobando || pedido?.delivery) return;
  if (pedido?.requested_method) return revisarMetodo(pedido.requested_method);
  $("panel").classList.remove("pay-open");
  const wrap = crear("div");
  wrap.append(crear("strong", pedido ? "Cambiar método de pago" : "Elige tu método de pago"));
  if (pedido) {
    wrap.append(crear("p", "Actual · " + medios[pedido.method] + " · USD " + pedido.amount_usd));
    wrap.append(crear("p", "Si aún no pagaste, elige otro método. Cierra las pestañas de pago anteriores."));
    wrap.append(crear("small", "Si ya pagaste o enviaste un comprobante, usa «Ya pagué, comprobar»."));
  } else {
    advertirExtras(wrap);
  }
  const list = crear("div");
  list.className = "pay-methods";
  for (const [method, label] of Object.entries(medios)) {
    if (method === pedido?.method) continue;
    const b = crear("button");
    b.type = "button";
    b.className = "pay-card";
    b.append(crear("span", label), crear("span", totales[method] ? "USD " + totales[method] : ""));
    b.onclick = () => revisarMetodo(method);
    list.append(b);
  }
  wrap.append(list);
  if (pedido) wrap.append(botonEstado());
  mostrar(wrap);
}

function revisarMetodo(method) {
  const actual = pedido;
  const reintento = !!actual?.requested_method;
  const wrap = crear("div");
  wrap.append(crear("strong", medios[method] + (totales[method] ? " · USD " + totales[method] : "")));
  wrap.append(crear("p", !actual ? "Al confirmar se generará el enlace de pago."
    : reintento ? "El resultado del cambio está pendiente. Reintenta sin pagar de nuevo."
    : "Cierra las pestañas anteriores. Confirma solo si no has pagado ni enviado un comprobante. Usa únicamente el nuevo enlace."));
  const confirmar = crear("button", !actual ? "Confirmar y generar enlace"
    : reintento ? "Reintentar cambio" : "No he pagado, confirmar cambio");
  const volver = botonCambio();
  volver.hidden = reintento;
  const out = crear("div");
  out.setAttribute("role", "status");
  confirmar.onclick = async () => {
    if (actualizandoMetodo || comprobando || pedido?.method_version !== actual?.method_version || pedido?.order_id !== actual?.order_id || pedido?.delivery) return abrirPagos();
    actualizandoMetodo = true;
    confirmar.disabled = volver.disabled = true;
    try {
      if (!actual) {
        await iniciarPago(method, out);
        if (pedido) {
          confirmar.remove();
          volver.remove();
        }
        return;
      }
      out.textContent = "Comprobando el cambio…";
      const res = await fetch("/api/chat/" + cid + "/pay/change-method", {
        method: "POST", cache: "no-store", credentials: "same-origin",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({order_id: actual.order_id, method,
          current_method: actual.method, method_version: actual.method_version})
      });
      const data = await res.json();
      if (!res.ok) {
        out.textContent = typeof data.detail === "string" ? data.detail : "Actualiza el chat para revisar el pedido.";
        mostrarPedido({...actual, payment_url:null, requested_method:method}, out.textContent);
        volver.hidden = true;
        confirmar.textContent = "Reintentar cambio";
        return;
      }
      if (data.order_id !== actual.order_id || (!data.change_error && data.method !== method)) throw new Error();
      actualizandoMetodo = false;
      if (data.change_error) {
        $("panel").close();
        mostrarPedido(data, data.change_error);
        return;
      }
      clearTimeout(timerTransfer);
      try { sessionStorage.removeItem(transferKey()); } catch {}
      $("seguimiento").hidden = true;
      $("continuidad")?.remove();
      mostrarPedido(data, "Método actualizado. Usa solo el nuevo enlace.");
      if ($("panel").open) await abrirPagos();
    } catch {
      out.textContent = "No pudimos confirmar el cambio. Reintenta sin volver a pagar.";
      mostrarPedido({...actual, payment_url:null, requested_method:method});
      volver.hidden = true;
      confirmar.textContent = "Reintentar cambio";
    } finally {
      actualizandoMetodo = false;
      confirmar.disabled = volver.disabled = false;
      if (pedido) document.querySelectorAll(".pay-change").forEach(b => b.disabled = false);
    }
  };
  wrap.append(confirmar, volver, out);
  if (reintento) wrap.append(botonEstado());
  mostrar(wrap);
}

async function iniciarPago(method, out) {
  out.replaceChildren(crear("p", "Generando enlace de pago…"));
  try {
    let data = pedido;
    if (!data) {
      const res = await fetch("/api/chat/" + cid + "/pay", {
        method: "POST", cache: "no-store", credentials: "same-origin",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({method}),
      });
      data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "No se pudo generar el enlace de pago.");
      }
      mostrarPedido(data);
    }
    if (data.delivery) { $("panel").close(); return; }
    if (data.requested_method) { $("panel").close(); return; }
    if (data.method !== method) throw new Error("Revisa el pedido que ya tienes en el chat.");
    out.parentElement?.querySelector(":scope > p")?.remove();
    const title = out.parentElement?.querySelector("strong");
    if (title) title.textContent = "Tu pedido de Contacto Digital";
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
    if (method === "transfer" && data.payment_url) {
      const sent = crear("button", "Recordarme la revisión en 10 y 20 minutos");
      sent.type = "button";
      sent.onclick = () => {
        programarSeguimiento({start: Date.now(), minutes: 10,
          message: "Consultaré el estado a los 10 y 20 minutos. Mantén esta pestaña abierta. No repitas el pago."});
        $("panel").close();
      };
      items.push(sent);
    }
    if (!out.parentElement?.querySelector(":scope > button[data-status]")) items.push(botonEstado(), botonCambio());
    out.replaceChildren(...items);
  } catch (err) {
    const p = crear("p", err.message || "Error al generar el enlace de pago.");
    p.className = "pay-result";
    out.replaceChildren(p);
  }
}
chat.addEventListener("pointerdown", () => { if (!menuAdj.hidden) toggleMenu(false); });

async function comprimirImagen(file) {
  const bitmap = await createImageBitmap(file);
  const maxSide = 1200;
  let w = bitmap.width;
  let h = bitmap.height;
  if (Math.max(w, h) > maxSide) {
    const scale = maxSide / Math.max(w, h);
    w = Math.max(1, Math.round(w * scale));
    h = Math.max(1, Math.round(h * scale));
  }
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(bitmap, 0, 0, w, h);
  if (typeof bitmap.close === "function") bitmap.close();
  const toBlob = (type, quality) => new Promise(ok => canvas.toBlob(ok, type, quality));
  let blob = await toBlob("image/webp", 0.8);
  let mime = "image/webp";
  if (!blob || blob.type !== "image/webp") {
    blob = await toBlob("image/jpeg", 0.82);
    mime = "image/jpeg";
  }
  if (!blob) throw new Error("No se pudo comprimir la imagen.");
  return {blob, mime, ext: mime === "image/webp" ? ".webp" : ".jpg"};
}

function limpiarFotoPendiente() {
  if (pendingPhoto?.previewUrl) URL.revokeObjectURL(pendingPhoto.previewUrl);
  pendingPhoto = null;
  $("fotos").replaceChildren();
  controls();
}

async function previewFotos(files) {
  const file = Array.from(files || []).find(f => f.type.startsWith("image/"));
  if (busy || !file) return;
  limpiarFotoPendiente();
  busy = true;
  controls();
  aviso.textContent = "Optimizando imagen…";
  try {
    const {blob, mime, ext} = await comprimirImagen(file);
    if (blob.size > 2 * 1024 * 1024) {
      aviso.textContent = "La imagen sigue siendo muy pesada (>2 MB). Prueba otra foto más liviana.";
      return;
    }
    limpiarFotoPendiente();
    const previewUrl = URL.createObjectURL(blob);
    pendingPhoto = {blob, mime, ext, previewUrl, name: "logo" + ext};
    const cont = $("fotos");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.setAttribute("aria-label", "Quitar imagen");
    const img = document.createElement("img");
    img.src = previewUrl;
    img.alt = "Logo o foto seleccionada";
    btn.append(img);
    btn.onclick = () => {
      limpiarFotoPendiente();
      aviso.textContent = "";
    };
    cont.append(btn);
    const kb = Math.max(1, Math.round(blob.size / 1024));
    aviso.textContent = `Foto lista (${kb} KB optimizada). Pulsa Enviar para subirla.`;
    controls();
  } catch {
    aviso.textContent = "No pudimos leer esa imagen. Prueba con una foto JPEG, PNG o WebP.";
  } finally {
    busy = false;
    controls();
  }
}
$("archivos").onchange = event => { previewFotos(event.target.files); event.target.value = ""; };
$("captura").onchange = event => { previewFotos(event.target.files); event.target.value = ""; };

async function subirFotoPendiente(photo = pendingPhoto) {
  if (!photo || !cid) return null;
  const form = new FormData();
  form.append("file", photo.blob, photo.name);
  const res = await fetch("/api/chat/" + cid + "/photo", {
    method: "POST", cache: "no-store", credentials: "same-origin", body: form,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "No se pudo subir la imagen.");
  }
  return data;
}

function prepararEnvio(text, photoToken = null) {
  pending = {request_id: crypto.randomUUID(), text};
  if (photoToken) pending.photo_token = photoToken;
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

document.querySelector("form").onsubmit = async event => {
  event.preventDefault();
  if ($("enviar").disabled || busy || recording) return;
  const rawText = campo.value;
  if (!rawText.trim() && !pendingPhoto) return;
  if (!menuAdj.hidden) toggleMenu(false);
  if ([...rawText].length > 20000 || rawText.includes("\0")) {
    aviso.textContent = "Divide el mensaje en partes de hasta 20.000 caracteres sin caracteres nulos.";
    return;
  }
  let photoToken = null;
  let outgoingText = rawText;
  if (pendingPhoto && rawText.trim().toLowerCase() === "/reset") limpiarFotoPendiente();
  if (pendingPhoto && !pendingPhoto.confirmed) {
    const wrap = crear("div");
    const thumb = $("fotos").querySelector("img").cloneNode();
    thumb.style.maxHeight = "22dvh";
    const ok = crear("button", uploadEnabled ? "Sí, usar como foto o logo" : "Vista previa en esta pestaña");
    ok.hidden = (!uploadEnabled && !localPreviewEnabled) || !!pedido?.delivery;
    const receipt = crear("button", "Es un comprobante");
    const cancel = crear("button", "Quitar imagen");
    ok.onclick = () => {
      $("panel").close();
      pendingPhoto.confirmed = true;
      document.querySelector("form").requestSubmit();
    };
    receipt.onclick = abrirComprobante;
    cancel.onclick = () => { $("panel").close(); limpiarFotoPendiente(); aviso.textContent = ""; };
    const question = pedido?.delivery ? "Tu tarjeta ya fue emitida. Para cambiar el logo, utiliza la edición de la tarjeta."
      : uploadEnabled ? (lastFicha.foto_url
        ? "¿Quieres reemplazar la foto o el logo de tu Contacto Digital? La nueva imagen será pública."
        : "¿Quieres usar esta imagen en tu Contacto Digital? Se guardará en ActivaQR y será pública.")
      : localPreviewEnabled ? "En este ensayo la imagen solo se verá en esta pestaña."
      : "La subida a ActivaQR no está disponible. Conserva la imagen para volver a intentarlo.";
    receipt.hidden = !!pedido?.delivery;
    wrap.append(thumb, crear("p", question), ok, receipt, cancel);
    mostrar(wrap);
    return;
  }
  if (pendingPhoto) {
    busy = true;
    controls();
    aviso.textContent = "Subiendo foto optimizada…";
    try {
      if (pedido?.delivery || (!uploadEnabled && !localPreviewEnabled)) {
        throw new Error("No se guardó la imagen en ActivaQR.");
      }
      const up = uploadEnabled ? await subirFotoPendiente() : {simulated: true};
      if (up?.uploaded && up.url && up.photo_token) {
        photoToken = up.photo_token;
        outgoingText = rawText.trim() ? rawText : "Te envío mi foto/logo para mi Contacto Digital.";
        limpiarFotoPendiente();
      } else if (localPreviewEnabled && up?.simulated) {
        if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl);
        localPhotoUrl = URL.createObjectURL(pendingPhoto.blob);
        const key = "preview-photo-" + cid;
        try {
          sessionStorage.removeItem(key);
          const encoded = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result);
            reader.onerror = reject;
            reader.readAsDataURL(pendingPhoto.blob);
          });
          sessionStorage.setItem(key, encoded);
        } catch { /* La vista previa en memoria sigue disponible. */ }
        outgoingText = rawText;
        limpiarFotoPendiente();
        renderPreviewCard();
        aviso.textContent = "Foto solo para la vista previa en esta pestaña. No se publica." +
          (window.VCardPreview.normalize(previewFicha()).ready ? "" : " Escribe tu nombre o negocio para ver la vista previa.");
        if (!outgoingText.trim()) { busy = false; controls(); return; }
      } else {
        throw new Error("La foto no se guardó. Intenta de nuevo.");
      }
    } catch (err) {
      busy = false;
      controls();
      aviso.textContent = err.message || "No se pudo subir la imagen. Intenta de nuevo.";
      return;
    }
    busy = false;
  }
  prepararEnvio(outgoingText, photoToken);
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
