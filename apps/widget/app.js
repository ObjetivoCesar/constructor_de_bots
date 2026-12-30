(() => {
  "use strict";

  const MAX_HISTORY = 20;

  const state = {
    dialogue: [],
    traces: new Map(),
    history: [],
    historyError: null,
    selectedId: null,
    activeNode: "input_event",
    loadingTraceId: null,
    traceRequestSeq: 0,
    lastReceipt: null,
    sending: false,
    audioSending: false,
    refreshingHistory: false,
    toastTimer: null,
    activeTab: "probar",
    mode: "text",
    recorder: null,
    chunks: [],
    audioBlob: null,
    audioUrl: null,
    recordTimer: null,
    recordStartedAt: 0,
  };

  const els = {};

  const DATE_TIME_FMT = new Intl.DateTimeFormat("es-EC", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  });
  const HISTORY_FMT = new Intl.DateTimeFormat("es-EC", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  });
  const TIME_FMT = new Intl.DateTimeFormat("es-EC", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  });
  const NUMBER_FMT = new Intl.NumberFormat("es-EC");

  const ESCAPES = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  };

  function esc(value) {
    if (value === null || value === undefined) return "";
    return String(value).replace(/[&<>"']/g, (ch) => ESCAPES[ch]);
  }

  function first(list) {
    return Array.isArray(list) && list.length ? list[0] : null;
  }

  function last(list) {
    return Array.isArray(list) && list.length ? list[list.length - 1] : null;
  }

  function asDate(value) {
    if (!value) return null;
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? null : date;
  }

  function dateValue(value) {
    const date = asDate(value);
    return date ? date.getTime() : 0;
  }

  function fmtDateTime(value) {
    const date = asDate(value);
    return date ? DATE_TIME_FMT.format(date) : "—";
  }

  function fmtHistoryDate(value) {
    const date = asDate(value);
    return date ? HISTORY_FMT.format(date) : "Sin fecha";
  }

  function fmtTime(value, withMs = false) {
    const date = asDate(value);
    if (!date) return "—";
    const text = TIME_FMT.format(date);
    return withMs ? `${text}.${String(date.getMilliseconds()).padStart(3, "0")}` : text;
  }

  function shortId(value) {
    if (!value) return "—";
    return `${String(value).slice(0, 8)}…`;
  }

  function dateTimeTag(value) {
    const date = asDate(value);
    if (!date) return value ? esc(value) : '<span class="muted">—</span>';
    return `<time datetime="${esc(value)}" title="${esc(value)}">${esc(DATE_TIME_FMT.format(date))}</time>`;
  }

  function timeTag(value) {
    const date = asDate(value);
    if (!date) return '<span class="muted">—</span>';
    return `<time datetime="${esc(value)}" title="${esc(value)}">${esc(fmtTime(value, true))}</time>`;
  }

  function statusMeta(status) {
    switch (status) {
      case "succeeded":
        return { tone: "ok", label: "Completada" };
      case "failed":
        return { tone: "fail", label: "Falló" };
      case "pending":
        return { tone: "warn", label: "Pendiente" };
      case "running":
        return { tone: "warn", label: "En curso" };
      case "waiting_human":
        return { tone: "warn", label: "Espera humana" };
      case "skipped":
        return { tone: "off", label: "Omitida" };
      default:
        return { tone: "off", label: status || "Sin estado" };
    }
  }

  function logLevelMeta(level) {
    switch (level) {
      case "INFO":
        return { tone: "ok", label: "OK" };
      case "WARNING":
        return { tone: "warn", label: "Aviso" };
      case "ERROR":
        return { tone: "fail", label: "Error" };
      case "CRITICAL":
        return { tone: "fail", label: "Crítico" };
      default:
        return { tone: "off", label: level || "Sin nivel" };
    }
  }

  function eventTitle(eventType) {
    switch (eventType) {
      case "input.received":
        return "Entrada de texto registrada";
      case "input.audio_received":
        return "Audio recibido";
      case "stt.transcription":
        return "Transcripción de audio";
      case "knowledge.consulted":
        return "Conocimiento consultado";
      case "context.evaluated":
        return "Contexto y ruta";
      case "reasoning.completed":
        return "Razonamiento de la consulta";
      case "dossier.extracted":
        return "Extracción de ficha";
      case "llm.completion":
        return "Respuesta del LLM";
      default:
        return eventType || "Etapa registrada";
    }
  }

  function selectedTrace() {
    return state.selectedId ? state.traces.get(state.selectedId) || null : null;
  }

  function cacheElements() {
    els.sseStatus = document.getElementById("sse-status");
    els.sseStatusText = document.getElementById("sse-status-text");
    els.form = document.getElementById("message-form");
    els.message = document.getElementById("message");
    els.charCount = document.getElementById("char-count");
    els.sendButton = document.getElementById("send-button");
    els.sendLabel = document.getElementById("send-button-label");
    els.formError = document.getElementById("form-error");
    els.receipt = document.getElementById("receipt");
    els.responseEmpty = document.getElementById("response-empty");
    els.tabsBar = document.querySelector(".tabs-bar");
    els.tabButtons = Array.from(document.querySelectorAll(".tab-button"));
    els.tabPanels = Array.from(document.querySelectorAll(".tab-panel"));
    els.refreshButton = document.getElementById("refresh-history");
    els.historyList = document.getElementById("history-list");
    els.currentStatus = document.getElementById("current-status");
    els.currentTrace = document.getElementById("current-trace");
    els.mapError = document.getElementById("map-error");
    els.flow = document.getElementById("map-flow");
    els.nodeDetail = document.getElementById("node-detail");
    els.timeline = document.getElementById("timeline");
    els.toast = document.getElementById("toast");
    els.endpointChip = document.getElementById("endpoint-chip");
    els.modeText = document.getElementById("mode-text");
    els.modeAudio = document.getElementById("mode-audio");
    els.panelText = document.getElementById("panel-text");
    els.panelAudio = document.getElementById("panel-audio");
    els.recorderStatus = document.getElementById("recorder-status");
    els.recordTimer = document.getElementById("record-timer");
    els.recordStart = document.getElementById("record-start");
    els.recordStop = document.getElementById("record-stop");
    els.audioFile = document.getElementById("audio-file");
    els.audioPreview = document.getElementById("audio-preview");
    els.sendAudio = document.getElementById("send-audio");
    els.sendAudioLabel = document.getElementById("send-audio-label");
    els.audioError = document.getElementById("audio-error");
  }

  // ---------- Avisos y estado ----------

  function showToast(message, isError = false) {
    window.clearTimeout(state.toastTimer);
    els.toast.textContent = message;
    els.toast.className = `toast is-visible${isError ? " is-error" : ""}`;
    state.toastTimer = window.setTimeout(() => {
      els.toast.className = "toast";
    }, 2800);
  }

  function setConnection(mode, label) {
    els.sseStatus.className = `conn conn-${mode}`;
    els.sseStatusText.textContent = label;
  }

  const TAB_NAMES = ["probar", "respuesta", "pipeline", "timeline"];

  function scrollToTabs() {
    if (!els.tabsBar) return;
    const top = els.tabsBar.getBoundingClientRect().top + window.scrollY - 10;
    const reduceMotion =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: Math.max(0, top), behavior: reduceMotion ? "auto" : "smooth" });
  }

  function activateTab(name, { focus = false, scroll = false } = {}) {
    if (!TAB_NAMES.includes(name)) return;
    state.activeTab = name;
    els.tabButtons.forEach((button) => {
      const selected = button.dataset.tab === name;
      button.classList.toggle("is-active", selected);
      button.setAttribute("aria-selected", String(selected));
      button.tabIndex = selected ? 0 : -1;
      if (selected && focus) button.focus();
    });
    els.tabPanels.forEach((panel) => {
      const active = panel.id === `panel-${name}`;
      panel.classList.toggle("is-active", active);
      panel.hidden = !active;
    });
    if (scroll) scrollToTabs();
  }

  function handleTabKeydown(event) {
    const currentIndex = TAB_NAMES.indexOf(state.activeTab);
    let nextIndex = null;
    if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % TAB_NAMES.length;
    else if (event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + TAB_NAMES.length) % TAB_NAMES.length;
    else if (event.key === "Home") nextIndex = 0;
    else if (event.key === "End") nextIndex = TAB_NAMES.length - 1;
    else return;
    event.preventDefault();
    activateTab(TAB_NAMES[nextIndex], { focus: true });
  }

  function showFormError(message) {
    els.formError.textContent = message;
    els.formError.hidden = false;
  }

  function hideFormError() {
    els.formError.textContent = "";
    els.formError.hidden = true;
  }

  function showAudioError(message) {
    els.audioError.textContent = message;
    els.audioError.hidden = false;
  }

  function hideAudioError() {
    els.audioError.textContent = "";
    els.audioError.hidden = true;
  }

  function showMapError(message) {
    els.mapError.textContent = message;
    els.mapError.hidden = false;
  }

  function clearMapError() {
    els.mapError.textContent = "";
    els.mapError.hidden = true;
  }

  function updateCharCount() {
    const count = els.message.value.length;
    els.charCount.textContent = `${NUMBER_FMT.format(count)} / 20.000`;
  }

  function setSending(sending) {
    state.sending = sending;
    document.getElementById('new-dialog').disabled = sending;
    els.sendButton.disabled = sending;
    els.sendButton.setAttribute("aria-busy", String(sending));
    els.sendLabel.textContent = sending ? "Interpretando el mensaje…" : "Consultar y responder";
  }

  function setAudioSending(sending) {
    state.audioSending = sending;
    document.getElementById('new-dialog').disabled = sending;
    els.sendAudio.disabled = sending || !state.audioBlob;
    els.sendAudio.setAttribute("aria-busy", String(sending));
    els.sendAudioLabel.textContent = sending ? "Transcribiendo y consultando…" : "Transcribir y responder";
  }

  // ---------- Datos y resúmenes ----------

  function summaryFromTrace(trace) {
    const inputEvent = first(trace.input_events);
    const executionTraces = Array.isArray(trace.execution_traces) ? trace.execution_traces : [];
    const systemLogs = Array.isArray(trace.system_logs) ? trace.system_logs : [];
    const lastTrace = last(executionTraces);
    const lastLog = last(systemLogs);
    return {
      trace_id: trace.trace_id,
      received_at: inputEvent ? inputEvent.received_at : null,
      channel_code: inputEvent ? inputEvent.channel_code : null,
      entry_point: inputEvent ? inputEvent.entry_point : null,
      trace_status: lastTrace ? lastTrace.status : null,
      duration_ms:
        lastTrace && lastTrace.duration_ms !== null && lastTrace.duration_ms !== undefined
          ? lastTrace.duration_ms
          : null,
      log_level: lastLog ? lastLog.log_level : null,
      log_code: lastLog ? lastLog.log_code : null,
    };
  }

  function sortHistory() {
    state.history.sort((a, b) => dateValue(b.received_at) - dateValue(a.received_at));
    state.history = state.history.slice(0, MAX_HISTORY);
  }

  function ingestTrace(trace, { select = false, openTab = null } = {}) {
    if (!trace || !trace.trace_id) return;
    state.traces.set(trace.trace_id, trace);
    state.history = [summaryFromTrace(trace), ...state.history.filter((item) => item.trace_id !== trace.trace_id)];
    sortHistory();
    state.historyError = null;

    if (select) {
      state.traceRequestSeq += 1;
      state.selectedId = trace.trace_id;
      state.activeNode = "input_event";
      state.loadingTraceId = null;
      clearMapError();
    }
    renderAll();
    if (select && openTab) activateTab(openTab, { scroll: true });
  }

  function selectTrace(traceId, { openTab = null } = {}) {
    if (!state.traces.has(traceId)) {
      loadTrace(traceId, { openTab });
      return;
    }
    state.traceRequestSeq += 1;
    state.selectedId = traceId;
    state.activeNode = "input_event";
    state.loadingTraceId = null;
    clearMapError();
    renderAll();
    if (openTab) activateTab(openTab, { scroll: true });
  }

  function selectNode(nodeName) {
    const trace = selectedTrace();
    if (!trace) return;
    const exists = buildMapNodes(trace).some((node) => node.key === nodeName);
    if (!exists) return;
    state.activeNode = nodeName;
    renderMap();
    renderNodeDetail();
    updateTimelineActive();
  }

  // ---------- Carga de datos ----------

  function friendlyError(payload, status) {
    if (payload && typeof payload.detail === "string" && payload.detail.trim()) {
      return payload.detail;
    }
    if (payload && Array.isArray(payload.detail) && payload.detail.length) {
      const firstMessage = payload.detail[0] && payload.detail[0].msg;
      if (firstMessage) return `Revisa el mensaje: ${firstMessage}`;
    }
    if (status === 413) return "El audio supera el tamaño máximo local.";
    if (status === 422) return "El backend rechazó el formato de la entrada (HTTP 422).";
    return `No se pudo completar la operación (HTTP ${status}).`;
  }

  async function readJson(response) {
    try {
      return await response.json();
    } catch (error) {
      return null;
    }
  }

  async function loadTrace(traceId, { quiet = false, openTab = null } = {}) {
    const seq = ++state.traceRequestSeq;
    state.loadingTraceId = traceId;
    renderHistory();

    let response;
    try {
      response = await fetch(`/api/v1/local/traces/${encodeURIComponent(traceId)}`, {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
    } catch (error) {
      if (seq !== state.traceRequestSeq) return false;
      state.loadingTraceId = null;
      renderHistory();
      const message = "No se pudo conectar con el backend local (127.0.0.1:8000) para abrir la ejecución.";
      showMapError(message);
      if (!quiet) showToast(message, true);
      return false;
    }

    const payload = await readJson(response);
    if (seq !== state.traceRequestSeq) return false;
    state.loadingTraceId = null;

    if (!response.ok) {
      renderHistory();
      const message = friendlyError(payload, response.status);
      showMapError(message);
      if (!quiet) showToast(message, true);
      return false;
    }

    ingestTrace(payload, { select: true, openTab });
    return true;
  }

  async function refreshHistory({ autoSelect = false } = {}) {
    if (state.refreshingHistory) return;
    state.refreshingHistory = true;
    renderHistory();

    try {
      const response = await fetch("/api/v1/local/traces?limit=20", {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      const payload = await readJson(response);
      if (!response.ok) {
        throw new Error(friendlyError(payload, response.status));
      }

      const incoming = payload && Array.isArray(payload.traces) ? payload.traces : [];
      const byId = new Map(incoming.map((item) => [item.trace_id, item]));

      for (const existing of state.history) {
        if (!byId.has(existing.trace_id) && state.traces.has(existing.trace_id)) {
          byId.set(existing.trace_id, existing);
        }
      }

      state.history = Array.from(byId.values());
      sortHistory();
      state.historyError = null;
    } catch (error) {
      state.historyError =
        error instanceof TypeError
          ? "No se pudo conectar con el backend local (127.0.0.1:8000)."
          : error instanceof Error
            ? error.message
            : "No se pudo consultar el historial.";
    } finally {
      state.refreshingHistory = false;
      renderHistory();
    }

    if (autoSelect && !state.selectedId && state.history.length) {
      await loadTrace(state.history[0].trace_id, { quiet: true });
    }
  }

  // ---------- Confirmación y respuesta ----------

  function dbeaverQuery(traceId) {
    const safeId = String(traceId);
    return [
      "SELECT 'input_event' AS tabla, id, trace_id, received_at AS fecha",
      "FROM input_event",
      `WHERE trace_id = '${safeId}'`,
      "  AND deleted_at IS NULL",
      "UNION ALL",
      "SELECT 'execution_trace' AS tabla, id, trace_id, started_at AS fecha",
      "FROM execution_trace",
      `WHERE trace_id = '${safeId}'`,
      "UNION ALL",
      "SELECT 'system_log' AS tabla, id, trace_id, occurred_at AS fecha",
      "FROM system_log",
      `WHERE trace_id = '${safeId}'`,
      "ORDER BY tabla, fecha;",
    ].join("\n");
  }

  function reasoningOutcomeLabel(outcome) {
    switch (outcome) {
      case "matched":
        return "Con fuente";
      case "partial":
        return "Parcial";
      case "blocked":
        return "Confirmación humana";
      case "no_match":
        return "Sin fuente";
      case "failed":
        return "Falló";
      default:
        return outcome || "Sin estado";
    }
  }

  function reasoningIntentsHtml(intents) {
    const list = Array.isArray(intents) ? intents.filter((intent) => intent && typeof intent === "object") : [];
    if (!list.length) return "";
    return `<div class="reasoning-list">${list.map((intent) => `
      <div class="reasoning-item">
        <span class="reasoning-item-head">
          <strong>${esc(intent.label || "Intención")}</strong>
          <span>${esc(reasoningOutcomeLabel(intent.outcome))}</span>
        </span>
        ${intent.question ? `<p>${esc(intent.question)}</p>` : ""}
        ${intent.faq_id ? `<code>FAQ ${esc(intent.faq_id)}</code>` : '<code>Sin FAQ</code>'}
      </div>`).join("")}</div>`;
  }

  function dossierStatusMeta(status) {
    switch (status) {
      case "presente":
        return { tone: "ok", label: "Presente" };
      case "omitido":
        return { tone: "warn", label: "Omitido" };
      case "pendiente":
        return { tone: "off", label: "Pendiente" };
      default:
        return { tone: "off", label: status || "Pendiente" };
    }
  }

  function dossierFieldRowHtml(field, { stored = false, compact = false } = {}) {
    if (!field || typeof field !== "object") return "";
    const status = field.status || "pendiente";
    const meta = dossierStatusMeta(status);
    const hasValue = status === "presente" && field.value !== null && field.value !== undefined && field.value !== "";
    const formatWarn = field.format_status === "revisar";
    const parts = [];
    if (!compact) {
      if (hasValue) {
        parts.push(`<strong class="dossier-value">${esc(field.value)}</strong>`);
      } else if (status === "pendiente") {
        parts.push('<span class="dossier-hint">No aparece en el mensaje.</span>');
      } else if (status === "omitido") {
        parts.push('<span class="dossier-hint">El mensaje indicó que no se incluye.</span>');
      }
      if (!stored && field.evidence && status !== "pendiente") {
        parts.push(
          `<span class="dossier-evidence"><span>Evidencia literal</span>\u00ab${esc(field.evidence)}\u00bb</span>`,
        );
      }
    }
    if (formatWarn) {
      parts.push(
        `<span class="dossier-format">${esc(stored ? "Formato a revisar" : field.format_note || "Formato a revisar")}</span>`,
      );
    } else if (!stored && !compact && field.format_note) {
      parts.push(`<span class="dossier-format is-ok">${esc(field.format_note)}</span>`);
    }
    return `
      <div class="dossier-field tone-${meta.tone}${compact ? " is-compact" : ""}">
        <div class="dossier-field-head">
          <span class="dossier-field-label">${esc(field.label || field.key || "Campo")}${
            !compact && field.required_for === "persona"
              ? ' <small>(si es persona)</small>'
              : !compact && field.required_for === "negocio"
                ? ' <small>(si es negocio)</small>'
                : ""
          }</span>
          <span class="dossier-badge tone-${meta.tone}">${esc(meta.label)}</span>
        </div>
        ${parts.length ? `<div class="dossier-field-body">${parts.join("")}</div>` : ""}
      </div>`;
  }

  function dossierFieldsListHtml(fields, options = {}) {
    const list = Array.isArray(fields)
      ? fields.filter((field) => field && typeof field === "object")
      : [];
    if (!list.length) return "";
    return `<div class="dossier-fields${options.compact ? " is-compact" : ""}">${list
      .map((field) => dossierFieldRowHtml(field, options))
      .join("")}</div>`;
  }

  function dossierResultHtml({
    status,
    fields,
    summary,
    errorCode,
    errorMessage,
    stored = false,
  }) {
    if (!status || status === "not_consulted") return "";
    if (status === "failed") {
      return `
        <div class="alert alert-warn">
          <strong>No se pudo extraer la ficha de este mensaje.</strong><br>
          ${esc(errorCode || "DOSSIER_FAILED")} \u2014 ${esc(errorMessage || "Fallo de extracci\u00f3n.")}
          No se inventaron datos.
        </div>`;
    }
    if (status === "empty") {
      return `
        <div class="dossier-empty">
          <strong>Ficha detectada:</strong> no se encontraron datos de Contacto Digital con evidencia literal en este mensaje.
        </div>`;
    }
    const list = Array.isArray(fields)
      ? fields.filter((field) => field && typeof field === "object")
      : [];
    const data = summary && typeof summary === "object" ? summary : {};
    const byKey = new Map(list.map((field) => [field.key, field]));
    const profile = data.profile || null;
    const minimumFields = list.filter((field) => {
      if (field.group !== "minimum") return false;
      if (profile === "negocio" && field.required_for === "persona") return false;
      if (profile === "persona" && field.required_for === "negocio") return false;
      return true;
    });
    const extraFields = list.filter(
      (field) => field.group !== "minimum" && field.status !== "pendiente",
    );
    const extraPending = list.filter(
      (field) => field.group !== "minimum" && field.status === "pendiente",
    ).length;
    const missingLabels = (Array.isArray(data.missing_required) ? data.missing_required : []).map(
      (key) => (byKey.get(key) && byKey.get(key).label) || key,
    );
    const present = Number.isFinite(data.present_count)
      ? data.present_count
      : list.filter((field) => field.status === "presente").length;
    const omitted = Number.isFinite(data.omitted_count)
      ? data.omitted_count
      : list.filter((field) => field.status === "omitido").length;
    const pending = Number.isFinite(data.pending_count)
      ? data.pending_count
      : list.filter((field) => field.status === "pendiente").length;
    const rejected = Number.isFinite(data.evidence_rejected_count)
      ? data.evidence_rejected_count
      : 0;
    const minimumComplete = data.minimum_status === "completo";
    return `
      <section class="dossier-card" aria-label="Ficha detectada en el mensaje">
        <div class="dossier-head">
          <div>
            <span class="response-kicker">FICHA DETECTADA EN ESTE MENSAJE${stored ? " \u00b7 SIN VALORES GUARDADOS" : " \u00b7 SOLO EN PANTALLA"}</span>
            <h3 class="dossier-title">Datos para Contacto Digital</h3>
          </div>
          <div class="dossier-counts" aria-label="Resumen de campos">
            <span class="dossier-count tone-ok"><strong>${esc(present)}</strong> presentes</span>
            <span class="dossier-count tone-warn"><strong>${esc(omitted)}</strong> omitidos</span>
            <span class="dossier-count tone-off"><strong>${esc(pending)}</strong> pendientes</span>
          </div>
        </div>
        <div class="dossier-minimum ${minimumComplete ? "is-complete" : "is-incomplete"}">
          ${
            minimumComplete
              ? "<strong>Datos m\u00ednimos completos.</strong> El mensaje ya entrega tipo de perfil, nombre, WhatsApp y correo."
              : `<strong>Faltan datos m\u00ednimos:</strong> ${esc(missingLabels.join(", ") || "revisar los campos pendientes")}.`
          }
        </div>
        ${
          rejected
            ? `<p class="dossier-rejected">Se descartaron ${esc(rejected)} propuesta(s) sin evidencia literal verificado; quedaron como pendientes.</p>`
            : ""
        }
        <div class="dossier-section">
          <span class="dossier-section-title">Datos m\u00ednimos</span>
          ${dossierFieldsListHtml(minimumFields, { stored })}
        </div>
        ${
          extraFields.length
            ? `<div class="dossier-section">
                <span class="dossier-section-title">Recomendados y opcionales detectados</span>
                ${dossierFieldsListHtml(extraFields, { stored })}
              </div>`
            : `<p class="dossier-extra-empty">No se mencionaron campos recomendados u opcionales.</p>`
        }
        ${
          extraPending
            ? `<p class="dossier-extra-pending">${esc(extraPending)} campo(s) opcional(es) siguen pendientes y no se muestran.</p>`
            : ""
        }
        <p class="dossier-privacy">
          ${
            stored
              ? "Vista de solo lectura: los valores y la evidencia literal no se guardaron. En PostgreSQL solo quedaron nombres de campos, estados y conteos."
              : "Estos valores y su evidencia literal est\u00e1n solo en esta pantalla. En PostgreSQL solo se guardan nombres de campos, estados y conteos."
          }
        </p>
      </section>`;
  }

  const routes = {
    atencion: "Atención directa", social: "Conversación social",
    producto: "Contacto Digital", aclarar: "Aclaración",
    otro_servicio: "Otro servicio · posible oportunidad para César", proveedor: "Proveedor para César",
    equivocado: "Destinatario equivocado",
  };

  function remember(data, text) {
    if (!text || !data.reply_text || !data.context?.routes?.length) return;
    state.dialogue.push({cliente:text, alejandra:data.reply_text});
    state.dialogue = state.dialogue.slice(-6);
    document.getElementById("turn-count").textContent = "Contexto temporal · " + state.dialogue.length + " / 6";
    const box = document.getElementById("dialog-history");
    box.innerHTML = state.dialogue.map((turn,i) =>
      '<p><b>' + (i+1) + ' · Tú</b> ' + esc(turn.cliente) + '</p><p><b>Alejandra</b> ' + esc(turn.alejandra) + '</p>'
    ).join("");
  }

  function contextHtml(c) {
    if (!c) return "";
    const list = c.routes.map((key,i) => {
      const refs = c.references[i];
      const action = {
        identidad:"Identidad de Alejandra", seguimiento:"Gestión previa por verificar",
        invitacion:"Invitación para César", comentario:"Comentario sobre la atención",
        humano:"Solicitud de una persona", ubicacion:"Ubicación de ActivaQR",
        acepta:"Interés en hablar con César", rechaza:"Contacto rechazado", preguntar:"Pregunta pendiente"}[c.actions?.[i]];
      const need = c.needs?.[i];
      const quote = need?.evidencia;
      const signals = [need?.saludo && "Saludo", need?.gesto === "elogio" && "Elogio o buenos deseos",
        need?.gesto === "cierre" && "Despedida", need?.origen && "Origen declarado · " + need.origen]
        .filter(Boolean).join(" · ");
      return '<p><b>' + esc(routes[key]) + '</b> · ' +
        (refs.length ? 'Contexto citado · ' + esc(refs.join(", ")) : 'Mensaje independiente') +
        (action ? '<br>' + esc(action) : '') +
        (signals ? '<br><small>' + esc(signals) + '</small>' : '') +
        (quote ? '<br>«' + esc(quote) + '»' : '') + '</p>';
    }).join("");
    return '<section class="turn-info"><strong>Contexto y ruta</strong> · ' + esc(c.history_count) +
      ' intercambio(s) previo(s)' + (list || '<p>No se obtuvo una decisión válida.</p>') +
      '<small>' + (c.library ? 'Consulta a la biblioteca' : 'Biblioteca omitida') +
      (c.model ? ' · ' + esc(c.model) : '') + ' · Sin avisos a terceros</small></section>';
  }

  function llmResultHtml(data) {
    if (data.context && data.knowledge_status === "not_consulted") {
      return '<div class="response-card"><span class="response-kicker">ALEJANDRA · PRUEBA LOCAL</span><p class="response-text">' +
        esc(data.reply_text) + '</p></div>';
    }
    if (["blocked", "no_match", "failed"].includes(data.knowledge_status)) {
      if (data.knowledge_status === "blocked") {
        return `
          <div class="alert alert-warn">
            <strong>Esta condición necesita confirmación humana.</strong><br>
            ${esc(data.reply_text)}
          </div>
          ${sourceRefsHtml(data.source_refs)}
          ${reasoningIntentsHtml(data.reasoning_intents)}`;
      }
      if (data.knowledge_status === "no_match") {
        return `
          <div class="alert alert-warn">
            <strong>No encontré una fuente autorizada suficiente.</strong><br>
            ${esc(data.reply_text)}
          </div>
          ${reasoningIntentsHtml(data.reasoning_intents)}`;
      }
      return `
        <div class="alert alert-error">
          <strong>No se pudo completar el razonamiento de la consulta.</strong><br>
          ${esc(data.knowledge_error_code || "ERROR")} · ${esc(data.knowledge_error_message || "Fallo de consulta.")}
          No se inventó una respuesta factual.
        </div>`;
    }
    if (data.llm_status === "succeeded") {
      const sourceHtml = ["matched", "partial"].includes(data.knowledge_status)
        ? `${sourceRefsHtml(data.source_refs)}${reasoningIntentsHtml(data.reasoning_intents)}`
        : "";
      return `
        <div class="response-card">
          <span class="response-kicker">${["matched", "partial"].includes(data.knowledge_status) ? "RESPUESTA CON FUENTE AUTORIZADA" : "RESPUESTA REAL DEL LLM"}</span>
          <p class="response-text">${esc(data.reply_text)}</p>
          <span class="response-meta">${esc(data.provider)} · ${esc(data.model)}</span>
        </div>
        ${sourceHtml}`;
    }
    if (data.llm_status === "failed") {
      return `
        <div class="alert alert-error">
          <strong>El mensaje llegó, pero el LLM no respondió.</strong><br>
          ${esc(data.llm_error_code || "ERROR")} · ${esc(data.llm_error_message || "Fallo del proveedor.")}
        </div>
        ${sourceRefsHtml(data.source_refs)}`;
    }
    return `
      <div class="alert alert-error">
        <strong>No se llamó al LLM.</strong><br>
        La transcripción de audio falló; no hay respuesta que mostrar.
      </div>`;
  }

  function sourceRefsHtml(refs) {
    const list = Array.isArray(refs) ? refs.filter((ref) => ref && typeof ref === "object") : [];
    if (!list.length) return "";
    return `<div class="source-list">${list.map((ref) => {
      const autonomous = ref.authorization === "autonomous";
      const hash = ref.snapshot_sha256 ? String(ref.snapshot_sha256).slice(0, 12) : "";
      return `
        <div class="source-ref">
          <span class="source-ref-kicker">${autonomous ? "FUENTE AUTORIZADA" : "FUENTE LOCALIZADA · CONFIRMACIÓN HUMANA"}</span>
          <strong>${esc(ref.document || "Fuente de conocimiento")}</strong>
          <span>${esc(ref.locator || `${ref.part || ""} · FAQ ${ref.faq_id || "—"}`)}</span>
          ${hash ? `<code>sha256 ${esc(hash)}…</code>` : ""}
        </div>`;
    }).join("")}</div>`;
  }

  function transcriptionHtml(data) {
    if (data.input_kind !== "audio") return "";
    if (data.stt_status === "succeeded") {
      return `
        <div class="transcript-card">
          <span class="response-kicker">TRANSCRIPCIÓN REAL DE GROQ</span>
          <p class="response-text">${esc(data.transcription_text)}</p>
          <span class="response-meta">Solo visible en esta pestaña; no se guardó.</span>
        </div>`;
    }
    return `
      <div class="alert alert-error">
        <strong>El audio llegó, pero no se pudo transcribir.</strong><br>
        ${esc(data.stt_error_code || "ERROR")} · ${esc(data.stt_error_message || "Fallo de transcripción.")}
      </div>`;
  }

  function receiptCardHead(kicker, title, traceId) {
    return `
      <div class="card-head">
        <div>
          <p class="section-kicker">${esc(kicker)}</p>
          <h2 class="card-title">${esc(title)}</h2>
        </div>
        <button type="button" class="btn-copy" data-copy="${esc(traceId)}">Copiar trace_id</button>
      </div>`;
  }

  function technicalIdsRowsHtml(rows) {
    return rows
      .map(([label, value]) => {
        const hasValue = value !== null && value !== undefined && value !== "";
        return `
        <div class="receipt-row">
          <dt>${esc(label)}</dt>
          <dd><code>${esc(hasValue ? value : "—")}</code></dd>
          ${hasValue ? `<button type="button" class="copy-mini" data-copy="${esc(value)}" aria-label="Copiar ${esc(label)}">Copiar</button>` : ""}
        </div>`;
      })
      .join("");
  }

  function technicalDetailsHtml(metaHtml, rows) {
    return `
      <details class="technical-details">
        <summary>Ver identificadores y datos técnicos</summary>
        <p class="technical-meta">${metaHtml}</p>
        <dl class="receipt-ids">${technicalIdsRowsHtml(rows)}</dl>
      </details>`;
  }

  function dbHelpHtml(traceId) {
    const query = dbeaverQuery(traceId);
    const tableRows = [
      [
        "input_event",
        "El aviso de que llegó una entrada",
        "1 fila con canal, fecha, identificadores y is_test=true.",
      ],
      [
        "execution_trace",
        "Las etapas que realmente se ejecutaron",
        "1 o más filas: entrada, razonamiento, consulta de fuentes, redacción, extracción de ficha y transcripción si hubo audio.",
      ],
      [
        "system_log",
        "El resultado interno de la operación",
        "1 fila INFO, WARNING o ERROR según el resultado de la consulta.",
      ],
    ];
    const dbRowsHtml = tableRows
      .map(
        ([table, meaning, detail]) => `
        <div class="db-row">
          <dt><code>${esc(table)}</code></dt>
          <dd>
            <strong>${esc(meaning)}</strong>
            <span>${esc(detail)}</span>
          </dd>
        </div>`,
      )
      .join("");

    return `
      <div class="db-help">
        <h3>Dónde quedó en la base <code>all_local</code></h3>
        <p class="db-help-intro">
          Es <strong>una sola base</strong> con tres tablas. Todas las filas de esta operación comparten el mismo
          <code>trace_id</code>:
        </p>
        <code class="trace-block">${esc(traceId)}</code>
        <dl class="db-map">${dbRowsHtml}</dl>
        <p class="dbeaver-title">Para verlo con tus ojos en DBeaver</p>
        <ol class="dbeaver-steps">
          <li>Abre tu conexión local con <code>all_readonly</code>.</li>
          <li>Abre un <strong>Editor SQL</strong>, pega la consulta y ejecútala con <strong>Ctrl+Enter</strong>.</li>
          <li>Deben aparecer <strong>4 o más filas</strong>: 1 de <code>input_event</code>, 1 o más de <code>execution_trace</code> y 1 de <code>system_log</code>.</li>
        </ol>
        <button type="button" class="btn-copy btn-copy-query" data-copy="${esc(query)}">
          Copiar consulta para DBeaver
        </button>
      </div>`;
  }

  function receiptKnowledgeLine(data) {
    if (data.context && !data.context.library) return "La decisión se tomó antes de consultar fuentes.";
    switch (data.knowledge_status) {
      case "matched":
        return "El razonador identificó las intenciones y el LLM redactó solo con las FAQ seleccionadas.";
      case "partial":
        return "El razonador separó las intenciones: se respondió la parte con fuente y quedó constancia de lo pendiente.";
      case "blocked":
        return "Las intenciones requieren confirmación humana; no se prometieron datos pendientes.";
      case "no_match":
        return "El razonador no encontró fuentes autorizadas suficientes; no se inventó una respuesta factual.";
      case "failed":
        return "El razonamiento falló; el mapa conserva la etapa como fallida.";
      default:
        return "No hubo razonamiento porque la entrada no llegó a esa etapa.";
    }
  }

  function renderLastReceipt({ data, text, inputKind, audioSize }) {
    const inputBlock =
      inputKind === "audio"
        ? `
          <div class="receipt-text-wrap">
            <span class="receipt-label">Audio enviado (solo se procesó en memoria; no se guardó)</span>
            <p class="receipt-text">${esc(audioSize ? `${NUMBER_FMT.format(audioSize)} bytes` : "Audio de prueba")}</p>
          </div>`
        : `
          <div class="receipt-text-wrap">
            <span class="receipt-label">Esto es lo que escribiste (solo se ve en esta pestaña; no se guardó)</span>
            <p class="receipt-text">${esc(text)}</p>
          </div>`;

    const idsRows = [
      ["trace_id", data.trace_id],
      ["input_event.id", data.input_event_id],
      ["execution_trace.event_id", data.execution_trace_event_id],
      ["system_log.id", data.system_log_id],
    ];
    const metaHtml = `HTTP 201 · status: accepted · Contrato ${esc(data.contract_version)} · Recibido ${dateTimeTag(data.received_at)}`;

    els.receipt.innerHTML = `
      ${receiptCardHead("02 · Respuesta", "Lo que respondió el sistema", data.trace_id)}

      <div class="receipt-primary" aria-label="Respuesta, fuentes y ficha detectada">
        ${llmResultHtml(data)}
        <button type="button" class="ghost-button" id="continue-dialog">Continuar conversación</button>
        ${contextHtml(data.context)}
        ${dossierResultHtml({
          status: data.dossier_status,
          fields: data.dossier_fields,
          summary: data.dossier_summary,
          errorCode: data.dossier_error_code,
          errorMessage: data.dossier_error_message,
        })}
      </div>

      <div class="receipt-secondary">
        <section class="receipt-panel" aria-label="Tu entrada y explicación">
          <div class="receipt-head">
            <span class="receipt-icon" aria-hidden="true">✓</span>
            <div>
              <span class="receipt-kicker">COMPROBANTE DE RECEPCIÓN</span>
              <strong>Tu entrada llegó correctamente</strong>
            </div>
          </div>
          ${inputBlock}
          ${transcriptionHtml(data)}
          <div class="plain-result">
            <h3>Qué pasó, en simple</h3>
            <p>
              Tu entrada llegó al backend local a las <strong>${esc(fmtTime(data.received_at))}</strong>.
              ${data.input_kind === "audio" ? "Groq transcribió el audio. " : ""}
              ${esc(receiptKnowledgeLine(data))}
              <strong>El texto, el audio, la transcripción, la respuesta y los valores de la ficha no se guardan:</strong>
              el contexto temporal se pierde al recargar.
            </p>
          </div>
        </section>
        <section class="receipt-panel receipt-panel-data" aria-label="Dónde quedó en la base">
          ${dbHelpHtml(data.trace_id)}
          ${technicalDetailsHtml(metaHtml, idsRows)}
        </section>
      </div>
    `;
    els.receipt.hidden = false;
    els.responseEmpty.hidden = true;
  }

  function renderStoredTraceResponse(trace) {
    const inputEvent = first(trace.input_events);
    const executionTraces = Array.isArray(trace.execution_traces) ? trace.execution_traces : [];
    const systemLogs = Array.isArray(trace.system_logs) ? trace.system_logs : [];
    const lastTrace = last(executionTraces);
    const lastLog = last(systemLogs);
    const reasoningRow =
      [...executionTraces].reverse().find((row) => row.event_type === "reasoning.completed") || null;
    const output =
      reasoningRow && reasoningRow.output_summary && typeof reasoningRow.output_summary === "object"
        ? reasoningRow.output_summary
        : {};
    const intents = Array.isArray(output.intents) ? output.intents : [];
    const resolution = output.resolution || null;

    const llmRows = executionTraces.filter((row) => row.event_type === "llm.completion");
    const sourceRow =
      [...llmRows].reverse().find((row) => Array.isArray(row.source_refs) && row.source_refs.length) ||
      (reasoningRow && Array.isArray(reasoningRow.source_refs) && reasoningRow.source_refs.length ? reasoningRow : null);
    const sourceRefs = sourceRow ? sourceRow.source_refs : [];
    const lastLlm = last(llmRows);
    const dossierRow =
      [...executionTraces].reverse().find((row) => row.event_type === "dossier.extracted") || null;
    const dossierOutput =
      dossierRow && dossierRow.output_summary && typeof dossierRow.output_summary === "object"
        ? dossierRow.output_summary
        : {};
    const storedDossier = dossierRow
      ? dossierResultHtml({
          status:
            dossierOutput.outcome ||
            (dossierRow.status === "skipped"
              ? "empty"
              : dossierRow.status === "failed"
                ? "failed"
                : "extracted"),
          fields: dossierOutput.fields || [],
          summary: dossierOutput.summary || {},
          errorCode: dossierRow.error_code,
          errorMessage: dossierRow.error_message,
          stored: true,
        })
      : "";

    const primaryBlocks = [];
    const decision = [...executionTraces].reverse().find(r => r.event_type === "context.evaluated");
    if (decision) primaryBlocks.push(contextHtml({...decision.output_summary, model: decision.model}));
    if (sourceRefs.length) {
      primaryBlocks.push(`
        <div class="detail-primary-block">
          <span class="detail-primary-kicker">Fuentes de la respuesta</span>
          ${sourceRefsHtml(sourceRefs)}
        </div>`);
    }
    if (intents.length) {
      primaryBlocks.push(`
        <div class="detail-primary-block">
          <span class="detail-primary-kicker">Intenciones detectadas</span>
          ${reasoningIntentsHtml(intents)}
        </div>`);
    }
    if (storedDossier) {
      primaryBlocks.push(storedDossier);
    }
    const primaryHtml = primaryBlocks.length
      ? `<div class="receipt-primary">${primaryBlocks.join("")}</div>`
      : `<div class="receipt-primary"><div class="plain-result">
          <h3>Resultado guardado</h3>
          <p>${esc(lastLlm ? lastLlm.safe_summary : lastTrace ? lastTrace.safe_summary : "La traza no tiene una respuesta textual guardada.")}</p>
        </div></div>`;

    const summaryLines = [];
    if (resolution) {
      summaryLines.push(`Resultado del razonamiento: <strong>${esc(reasoningOutcomeLabel(resolution))}</strong>.`);
    }
    if (lastLlm) summaryLines.push(esc(lastLlm.safe_summary));
    else if (lastTrace) summaryLines.push(esc(lastTrace.safe_summary));
    if (lastLog) {
      summaryLines.push(`Log: <strong>${esc(lastLog.log_level)}</strong> · <code>${esc(lastLog.log_code)}</code>`);
    }

    const idsRows = [
      ["trace_id", trace.trace_id],
      ["input_event.id", inputEvent ? inputEvent.id : null],
      ["execution_trace.event_id", lastTrace ? lastTrace.event_id : null],
      ["system_log.id", lastLog ? lastLog.id : null],
    ];
    const metaHtml = `Solo lectura · ${esc(executionTraces.length)} etapa(s) en execution_trace · Recibido ${dateTimeTag(inputEvent ? inputEvent.received_at : null)}`;

    els.receipt.innerHTML = `
      ${receiptCardHead("02 · Respuesta", "Respuesta de la ejecución seleccionada", trace.trace_id)}
      <div class="alert alert-info">
        <strong>El texto de la respuesta y el mensaje no se guardan (Hito 6).</strong><br>
        Esta vista muestra lo que sí quedó en PostgreSQL: fuentes, intenciones y resultado.
      </div>
      ${primaryHtml}
      <div class="receipt-secondary">
        <section class="receipt-panel" aria-label="Resumen guardado">
          <div class="plain-result">
            <h3>Qué dice la evidencia guardada</h3>
            <p>${summaryLines.join("<br>") || "La traza no tiene un resumen guardado."}</p>
          </div>
        </section>
        <section class="receipt-panel receipt-panel-data" aria-label="Dónde quedó en la base">
          ${dbHelpHtml(trace.trace_id)}
          ${technicalDetailsHtml(metaHtml, idsRows)}
        </section>
      </div>
    `;
    els.receipt.hidden = false;
    els.responseEmpty.hidden = true;
  }

  function renderReceipt() {
    if (!els.receipt) return;
    const trace = selectedTrace();
    const last = state.lastReceipt;
    if (last && (!trace || last.data.trace_id === trace.trace_id)) {
      renderLastReceipt(last);
      return;
    }
    if (trace) {
      renderStoredTraceResponse(trace);
      return;
    }
    els.receipt.hidden = true;
    els.receipt.innerHTML = "";
    if (els.responseEmpty) els.responseEmpty.hidden = false;
  }

  // ---------- Historial ----------

  function renderHistory() {
    els.refreshButton.disabled = state.refreshingHistory;

    if (!state.history.length) {
      if (state.historyError) {
        els.historyList.innerHTML = `
          <div class="empty-box is-error">
            <strong>No se pudo cargar el historial</strong>
            <span>${esc(state.historyError)}</span>
          </div>`;
      } else {
        els.historyList.innerHTML = `
          <div class="empty-box">
            <strong>Aún no hay ejecuciones</strong>
            <span>Escribe o graba un mensaje; al registrarse aparecerá aquí y podrás volver a abrirlo.</span>
          </div>`;
      }
      return;
    }

    els.historyList.innerHTML = state.history
      .map((item) => {
        const isActive = item.trace_id === state.selectedId;
        const isLoading = item.trace_id === state.loadingTraceId;
        const tone = item.trace_status
          ? statusMeta(item.trace_status).tone
          : item.log_level
            ? logLevelMeta(item.log_level).tone
            : "off";

        const tags = [];
        if (item.trace_status) tags.push(item.trace_status);
        if (item.duration_ms !== null && item.duration_ms !== undefined) tags.push(`${item.duration_ms} ms`);
        if (item.log_code) tags.push(item.log_code);
        if (!tags.length) tags.push("sin evidencia");

        return `
          <button
            type="button"
            class="history-item${isActive ? " is-active" : ""}${isLoading ? " is-loading" : ""}"
            data-trace-id="${esc(item.trace_id)}"
            aria-pressed="${isActive}"
            title="trace_id: ${esc(item.trace_id)}"
          >
            <span class="history-row1">
              <span class="history-led tone-${tone}" aria-hidden="true"></span>
              <span class="history-time" title="${esc(item.received_at || "")}">${esc(fmtHistoryDate(item.received_at))}</span>
              <code class="history-id">${esc(shortId(item.trace_id))}</code>
            </span>
            <span class="history-row2">
              ${tags.map((tag) => `<span class="mini-tag">${esc(tag)}</span>`).join("")}
            </span>
          </button>`;
      })
      .join("");
  }

  // ---------- Mapa dinámico de etapas reales ----------

  function emptyMapNodes() {
    return [
      { key: "input_event", table: "input_event", title: "Entrada recibida", state: "off", label: "En espera", meta: "Sin ejecución", kind: "empty", row: null },
      { key: "execution_trace", table: "execution_trace", title: "Etapas del backend", state: "off", label: "En espera", meta: "Sin ejecución", kind: "empty", row: null },
      { key: "system_log", table: "system_log", title: "Log del sistema", state: "off", label: "En espera", meta: "Sin ejecución", kind: "empty", row: null },
    ];
  }

  function buildMapNodes(trace) {
    if (!trace) return emptyMapNodes();

    const nodes = [];
    const inputEvent = first(trace.input_events);
    const executionTraces = Array.isArray(trace.execution_traces) ? trace.execution_traces : [];
    const systemLogs = Array.isArray(trace.system_logs) ? trace.system_logs : [];

    if (inputEvent) {
      nodes.push({
        key: "input_event",
        table: "input_event",
        title: "Entrada recibida",
        state: "ok",
        label: "OK",
        meta: `${inputEvent.channel_code} · ${inputEvent.entry_point}`,
        kind: "input",
        row: inputEvent,
      });
    } else {
      nodes.push({
        key: "input_event",
        table: "input_event",
        title: "Entrada recibida",
        state: "fail",
        label: "Sin fila",
        meta: "No se encontró en input_event",
        kind: "input",
        row: null,
      });
    }

    if (!executionTraces.length) {
      nodes.push({
        key: "execution_trace",
        table: "execution_trace",
        title: "Etapas del backend",
        state: "fail",
        label: "Sin fila",
        meta: "No se encontró en execution_trace",
        kind: "trace",
        row: null,
      });
    }

    for (const row of executionTraces) {
      const meta = statusMeta(row.status);
      const provider = row.provider ? ` · ${row.provider}/${row.model || "—"}` : "";
      nodes.push({
        key: `trace:${row.event_id}`,
        table: "execution_trace",
        title: eventTitle(row.event_type),
        state: meta.tone === "off" ? "warn" : meta.tone,
        label: row.status === "succeeded" ? "OK" : meta.label,
        meta: `${row.component} · ${row.duration_ms ?? "—"} ms${provider}`,
        kind: "trace",
        row,
      });
    }

    if (!systemLogs.length) {
      nodes.push({
        key: "system_log",
        table: "system_log",
        title: "Log del sistema",
        state: "fail",
        label: "Sin fila",
        meta: "No se encontró en system_log",
        kind: "log",
        row: null,
      });
    }

    for (const row of systemLogs) {
      const meta = logLevelMeta(row.log_level);
      nodes.push({
        key: `log:${row.id}`,
        table: "system_log",
        title: "Log del sistema",
        state: meta.tone,
        label: meta.tone === "ok" ? "OK" : meta.label,
        meta: `${row.log_level} · ${row.log_code}`,
        kind: "log",
        row,
      });
    }

    return nodes;
  }

  function connectorHtml(leftNode, rightNode) {
    const active = leftNode.state !== "off" && rightNode.state !== "off";
    const tone = rightNode.state === "fail" ? "fail" : rightNode.state === "warn" ? "warn" : "ok";
    return `<div class="connector${active ? " active" : ""}"${active ? ` data-tone="${tone}"` : ""} aria-hidden="true"><span></span></div>`;
  }

  function renderHeader(trace) {
    if (!trace) {
      els.currentTrace.innerHTML = '<span class="muted">Sin ejecución seleccionada</span>';
      els.currentStatus.hidden = true;
      return;
    }

    const executionTraces = Array.isArray(trace.execution_traces) ? trace.execution_traces : [];
    const systemLogs = Array.isArray(trace.system_logs) ? trace.system_logs : [];
    const lastTrace = last(executionTraces);
    const lastLog = last(systemLogs);
    const failed =
      (lastTrace && lastTrace.status === "failed") ||
      (lastLog && (lastLog.log_level === "ERROR" || lastLog.log_level === "CRITICAL"));
    const rawStatus = failed ? "failed" : lastTrace ? lastTrace.status : "sin traza";
    const tone = failed ? "fail" : lastTrace ? statusMeta(lastTrace.status).tone : "fail";

    els.currentTrace.innerHTML = `
      <code>${esc(trace.trace_id)}</code>
      <button type="button" class="copy-mini" data-copy="${esc(trace.trace_id)}" aria-label="Copiar trace_id">Copiar</button>`;
    els.currentStatus.hidden = false;
    els.currentStatus.className = `status-pill tone-${tone}`;
    els.currentStatus.textContent = rawStatus;
  }

  function renderMap() {
    const trace = selectedTrace();
    const nodes = buildMapNodes(trace);

    els.flow.innerHTML = nodes
      .map((node, index) => {
        const connector = index > 0 ? connectorHtml(nodes[index - 1], node) : "";
        return `${connector}
          <button type="button" class="node state-${node.state}" data-node="${esc(node.key)}" aria-pressed="${state.activeNode === node.key}">
            <span class="node-top">
              <span class="node-table">${esc(node.table)}</span>
              <span class="led" aria-hidden="true"></span>
            </span>
            <strong class="node-title">${esc(node.title)}</strong>
            <span class="node-meta">${esc(node.meta)}</span>
            <span class="node-state">${esc(node.label)}</span>
          </button>`;
      })
      .join("");

    const progress = nodes.filter((node) => node.state !== "off").length;
    els.flow.dataset.progress = String(progress);
    renderHeader(trace);
  }

  // ---------- Detalle del nodo ----------

  function missingSpan() {
    return '<span class="muted">—</span>';
  }

  function valueCode(value, copy = false) {
    if (value === null || value === undefined || value === "") return missingSpan();
    const copyButton = copy
      ? `<button type="button" class="copy-mini" data-copy="${esc(value)}" aria-label="Copiar valor">Copiar</button>`
      : "";
    return `<code>${esc(value)}</code>${copyButton}`;
  }

  function kv(rows) {
    return `<dl class="kv">${rows
      .map(([label, html]) => `<div class="kv-row"><dt>${esc(label)}</dt><dd>${html}</dd></div>`)
      .join("")}</dl>`;
  }

  function tracePrimaryHtml(row) {
    if (!row) return "";
    const output = row.output_summary && typeof row.output_summary === "object"
      ? row.output_summary
      : {};
    const blocks = [];
    if (row.event_type === "reasoning.completed") {
      if (Array.isArray(output.intents) && output.intents.length) {
        blocks.push(`
          <div class="detail-primary-block">
            <span class="detail-primary-kicker">Intenciones detectadas</span>
            ${reasoningIntentsHtml(output.intents)}
          </div>`);
      }
      const refsHtml = sourceRefsHtml(row.source_refs);
      if (refsHtml) {
        blocks.push(`
          <div class="detail-primary-block">
            <span class="detail-primary-kicker">Fuentes de la etapa</span>
            ${refsHtml}
          </div>`);
      }
    } else if (row.event_type === "knowledge.consulted" || row.event_type === "llm.completion") {
      const refsHtml = sourceRefsHtml(row.source_refs);
      if (refsHtml) {
        blocks.push(`
          <div class="detail-primary-block">
            <span class="detail-primary-kicker">Fuentes de la etapa</span>
            ${refsHtml}
          </div>`);
      }
    } else if (row.event_type === "dossier.extracted") {
      const fields = Array.isArray(output.fields) ? output.fields : [];
      if (fields.length) {
        blocks.push(`
          <div class="detail-primary-block">
            <span class="detail-primary-kicker">Campos de ficha (sin valores guardados)</span>
            ${dossierFieldsListHtml(fields, { stored: true, compact: true })}
          </div>`);
      }
    }
    return blocks.length ? `<div class="detail-primary">${blocks.join("")}</div>` : "";
  }

  function traceExtraRows(row) {
    const output = row.output_summary && typeof row.output_summary === "object"
      ? row.output_summary
      : {};
    if (row.event_type === "context.evaluated") {
      return [
        ["Rutas", esc(output.routes.map(k => routes[k]).join(" · ") || "Sin decisión")],
        ["Historial recibido", esc(output.history_count)],
        ["Referencias por ruta", esc(output.references.map(r => r.join(", ") || "Solo actual").join(" / "))],
        ["Biblioteca", output.library ? "Consultar" : "Omitir"],
      ];
    }
    if (row.event_type === "reasoning.completed") {
      return [
        ["resolution", valueCode(output.resolution)],
        ["intent_count", valueCode(output.intent_count)],
        ["matched_count", valueCode(output.matched_count)],
        ["pending_count", valueCode(output.pending_count)],
        ["source_count", valueCode(output.source_count)],
      ];
    }
    if (row.event_type === "knowledge.consulted") {
      return [
        ["selection_outcome", valueCode(output.selection_outcome)],
        ["faq_id", valueCode(output.faq_id)],
        ["source_count", valueCode(output.source_count)],
        ["answerable", valueCode(String(output.answerable))],
      ];
    }
    if (row.event_type === "dossier.extracted") {
      const summary = output.summary && typeof output.summary === "object" ? output.summary : {};
      const missing = Array.isArray(summary.missing_required)
        ? summary.missing_required.join(", ")
        : "";
      return [
        ["outcome", valueCode(output.outcome)],
        ["profile", valueCode(summary.profile)],
        ["minimum_status", valueCode(summary.minimum_status)],
        ["present_count", valueCode(summary.present_count)],
        ["omitted_count", valueCode(summary.omitted_count)],
        ["pending_count", valueCode(summary.pending_count)],
        ["evidence_rejected_count", valueCode(summary.evidence_rejected_count)],
        ["missing_required", valueCode(missing || null)],
      ];
    }
    return [];
  }

  function renderNodeDetail() {
    const trace = selectedTrace();
    if (!trace) {
      els.nodeDetail.innerHTML = `
        <div class="detail-empty">
          <strong>Inspecciona cada etapa</strong>
          Envía texto o audio, o abre una ejecución anterior. Luego haz clic en una etapa para ver los campos reales que guardó PostgreSQL.
        </div>`;
      return;
    }

    const nodes = buildMapNodes(trace);
    let node = nodes.find((item) => item.key === state.activeNode);
    if (!node) {
      node = nodes[0];
      state.activeNode = node.key;
    }

    const row = node.row;
    let title = "";
    let rowsHtml = "";
    let note = "";

    if (node.kind === "input") {
      title = "input_event · Entrada recibida";
      if (row) {
        rowsHtml = kv([
          ["id", valueCode(row.id, true)],
          ["trace_id", valueCode(row.trace_id, true)],
          ["conversation_id", valueCode(row.conversation_id, true)],
          ["message_id", valueCode(row.message_id, true)],
          ["received_at", dateTimeTag(row.received_at)],
          ["channel_code", valueCode(row.channel_code)],
          ["entry_point", valueCode(row.entry_point)],
          ["campaign_code", valueCode(row.campaign_code)],
          ["is_test", `${valueCode(String(row.is_test))}${row.is_test ? ' <span class="muted">(prueba sintética)</span>' : ""}`],
          ["client_timezone", valueCode(row.client_timezone)],
        ]);
      } else {
        rowsHtml = '<div class="detail-empty">No se encontró una fila en <code>input_event</code> para esta traza.</div>';
      }
      note = "El texto y el audio no se guardan en input_event: la persistencia de conversaciones corresponde al Hito 6.";
    } else if (node.kind === "trace") {
      title = `execution_trace · ${eventTitle(row ? row.event_type : "")}`;
      if (row) {
        const attributes = row.attributes && typeof row.attributes === "object" ? row.attributes : {};
        rowsHtml = `${tracePrimaryHtml(row)}${kv([
          ["id", valueCode(row.id, true)],
          ["event_id", valueCode(row.event_id, true)],
          ["event_type", valueCode(row.event_type)],
          ["component", valueCode(row.component)],
          ["status", valueCode(row.status)],
          ["provider", valueCode(row.provider)],
          ["model", valueCode(row.model)],
          ["prompt_version", valueCode(row.prompt_version)],
          ["started_at", dateTimeTag(row.started_at)],
          ["ended_at", dateTimeTag(row.ended_at)],
          ["duration_ms", row.duration_ms !== null && row.duration_ms !== undefined ? `${esc(row.duration_ms)} ms` : missingSpan()],
          ["tokens_in", valueCode(row.tokens_in)],
          ["tokens_out", valueCode(row.tokens_out)],
          ["error_code", valueCode(row.error_code)],
          ["error_message", row.error_message ? esc(row.error_message) : missingSpan()],
          ["safe_summary", esc(row.safe_summary)],
          ["key_alias", valueCode(attributes.key_alias)],
          ["parent_span_id", row.parent_span_id ? valueCode(row.parent_span_id, true) : '<span class="muted">— (raíz)</span>'],
          ...traceExtraRows(row),
        ])}`;
      } else {
        rowsHtml = '<div class="detail-empty">No se encontró una fila en <code>execution_trace</code> para esta traza.</div>';
      }
      note = row && row.event_type === "reasoning.completed"
        ? "Plan estructurado del razonador real: intenciones y FAQ propuestas. No se muestra razonamiento interno literal."
        : row && row.event_type === "knowledge.consulted"
          ? "Resultado estructurado de la selección real. La fuente la construye el backend; no se muestra razonamiento interno."
          : row && row.event_type === "dossier.extracted"
            ? "Solo nombres de campos, estados y conteos. Los valores y la evidencia literal no se guardaron en PostgreSQL."
            : "Resumen seguro de la etapa: sin texto, audio, claves, secretos ni razonamiento interno.";
    } else if (node.kind === "log") {
      title = "system_log · Log escrito";
      if (row) {
        rowsHtml = kv([
          ["id", valueCode(row.id, true)],
          ["trace_id", valueCode(trace.trace_id, true)],
          ["log_level", valueCode(row.log_level)],
          ["log_code", valueCode(row.log_code)],
          ["component", valueCode(row.component)],
          ["contract_version", valueCode(row.contract_version)],
          ["occurred_at", dateTimeTag(row.occurred_at)],
          ["log_message", esc(row.log_message)],
        ]);
      } else {
        rowsHtml = '<div class="detail-empty">No se encontró una fila en <code>system_log</code> para esta traza.</div>';
      }
      note = "Fila append-only para el rol de la aplicación (all_app).";
    } else {
      title = "Sin ejecución";
      rowsHtml = '<div class="detail-empty">Envía texto o audio para generar una ejecución real.</div>';
      note = "El mapa no inventa etapas: solo pinta filas devueltas por el backend.";
    }

    els.nodeDetail.innerHTML = `
      <div class="detail-head">
        <div>
          <span class="detail-kicker">Detalle de la etapa</span>
          <h3 class="detail-title">${esc(title)}</h3>
        </div>
        <span class="detail-badge tone-${node.state}">${esc(node.label)}</span>
      </div>
      ${rowsHtml}
      <p class="detail-note">${esc(note)}</p>
    `;
  }

  // ---------- Línea de tiempo ----------

  function traceSourceHint(row) {
    const refs = Array.isArray(row.source_refs) ? row.source_refs : [];
    const faqId = refs.length && refs[0] ? refs[0].faq_id : null;
    return faqId ? ` · FAQ ${faqId}` : "";
  }

  function buildTimelineEvents(trace) {
    const events = [];

    for (const inputEvent of trace.input_events || []) {
      events.push({
        time: inputEvent.received_at,
        table: "input_event",
        node: "input_event",
        title: "Entrada recibida",
        desc: `${inputEvent.channel_code} · ${inputEvent.entry_point} · is_test=${inputEvent.is_test}`,
        tone: "ok",
      });
    }

    for (const executionTrace of trace.execution_traces || []) {
      const meta = statusMeta(executionTrace.status);
      const duration =
        executionTrace.duration_ms !== null && executionTrace.duration_ms !== undefined
          ? ` · ${executionTrace.duration_ms} ms`
          : "";
      const provider = executionTrace.provider
        ? ` · ${executionTrace.provider}/${executionTrace.model || "—"}`
        : "";
      const errorCode = executionTrace.error_code ? ` · ${executionTrace.error_code}` : "";
      const sourceHint = traceSourceHint(executionTrace);
      events.push({
        time: executionTrace.ended_at || executionTrace.started_at,
        table: "execution_trace",
        node: `trace:${executionTrace.event_id}`,
        title: eventTitle(executionTrace.event_type),
        desc: `${executionTrace.component} · ${executionTrace.status}${duration}${provider}${sourceHint}${errorCode}`,
        tone: meta.tone,
      });
    }

    for (const systemLog of trace.system_logs || []) {
      const meta = logLevelMeta(systemLog.log_level);
      events.push({
        time: systemLog.occurred_at,
        table: "system_log",
        node: `log:${systemLog.id}`,
        title: systemLog.log_code,
        desc: `${systemLog.log_level} · ${systemLog.log_message}`,
        tone: meta.tone,
      });
    }

    return events.sort((a, b) => dateValue(a.time) - dateValue(b.time));
  }

  function renderTimeline() {
    const trace = selectedTrace();
    if (!trace) {
      els.timeline.innerHTML = `
        <li>
          <div class="timeline-empty">
            Aún no hay eventos para mostrar. Envía texto o audio y verás aquí la entrada, la consulta de conocimiento, la transcripción si aplica, el LLM y el log reales.
          </div>
        </li>`;
      return;
    }

    const events = buildTimelineEvents(trace);
    if (!events.length) {
      els.timeline.innerHTML = `
        <li>
          <div class="timeline-empty">La API devolvió la traza sin filas de evidencia.</div>
        </li>`;
      return;
    }

    els.timeline.innerHTML = events
      .map(
        (event) => `
        <li class="tl-item">
          <span class="tl-dot tone-${event.tone}" aria-hidden="true"></span>
          <button
            type="button"
            class="tl-body${event.node === state.activeNode ? " is-active" : ""}"
            data-node="${esc(event.node)}"
            data-origin="timeline"
          >
            <span class="tl-head">
              <span class="tl-table">${esc(event.table)}</span>
              ${timeTag(event.time)}
            </span>
            <strong class="tl-title">${esc(event.title)}</strong>
            <span class="tl-desc">${esc(event.desc)}</span>
          </button>
        </li>`,
      )
      .join("");
  }

  function updateTimelineActive() {
    els.timeline.querySelectorAll("[data-node]").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.node === state.activeNode);
    });
  }

  function renderAll() {
    renderHistory();
    renderReceipt();
    renderMap();
    renderNodeDetail();
    renderTimeline();
  }

  // ---------- Envío de texto ----------

  function detectTimezone() {
    try {
      return Intl.DateTimeFormat().resolvedOptions().timeZone || null;
    } catch (error) {
      return null;
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (state.sending || state.audioSending) return;

    hideFormError();
    const text = els.message.value.trim();
    if (!text) {
      showFormError("Escribe un mensaje antes de enviar.");
      els.message.focus();
      return;
    }

    setSending(true);

    const body = { text, history: state.dialogue };
    const timezone = detectTimezone();
    if (timezone) body.client_timezone = timezone;
    const locale = (navigator.language || "").trim();
    if (locale && locale.length <= 35) body.locale = locale;

    try {
      const response = await fetch("/api/v1/local/messages", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify(body),
      });
      const data = await readJson(response);

      if (!response.ok) {
        throw new Error(friendlyError(data, response.status));
      }

      remember(data, text);
      state.lastReceipt = { data, text, inputKind: "text", audioSize: null };
      renderReceipt();
      activateTab("respuesta", { scroll: true });
      els.message.value = "";
      updateCharCount();

      if (state.traces.has(data.trace_id)) {
        selectTrace(data.trace_id);
      } else {
        const loaded = await loadTrace(data.trace_id, { quiet: true });
        if (!loaded) {
          if (state.traces.has(data.trace_id)) {
            selectTrace(data.trace_id);
          } else {
            showFormError(
              "El backend confirmó el registro (HTTP 201), pero no se pudo cargar el detalle de la traza. Pulsa «Actualizar» en el historial.",
            );
          }
        }
      }
    } catch (error) {
      const message =
        error instanceof TypeError
          ? "No se pudo conectar con el backend local. Verifica que el contenedor api esté encendido en 127.0.0.1:8000."
          : error instanceof Error
            ? error.message
            : "Ocurrió un error inesperado al enviar.";
      showFormError(message);
    } finally {
      setSending(false);
    }
  }

  // ---------- Audio ----------

  function setMode(mode) {
    if (mode !== "audio" && state.recorder && state.recorder.state === "recording") {
      stopRecording();
    }
    state.mode = mode;
    const isText = mode === "text";
    els.modeText.classList.toggle("is-active", isText);
    els.modeAudio.classList.toggle("is-active", !isText);
    els.modeText.setAttribute("aria-selected", String(isText));
    els.modeAudio.setAttribute("aria-selected", String(!isText));
    els.panelText.hidden = !isText;
    els.panelAudio.hidden = isText;
    els.endpointChip.textContent = isText
      ? "POST /api/v1/local/messages"
      : "POST /api/v1/local/audio-messages";
  }

  function audioFilenameFor(mimeType) {
    if (mimeType.includes("ogg")) return "widget-audio.ogg";
    if (mimeType.includes("wav")) return "widget-audio.wav";
    if (mimeType.includes("mpeg") || mimeType.includes("mp3")) return "widget-audio.mp3";
    if (mimeType.includes("mp4") || mimeType.includes("m4a")) return "widget-audio.m4a";
    if (mimeType.includes("flac")) return "widget-audio.flac";
    return "widget-audio.webm";
  }

  function setAudioBlob(blob) {
    if (state.audioUrl) {
      URL.revokeObjectURL(state.audioUrl);
      state.audioUrl = null;
    }
    state.audioBlob = blob;
    if (blob) {
      state.audioUrl = URL.createObjectURL(blob);
      els.audioPreview.src = state.audioUrl;
      els.audioPreview.hidden = false;
      els.sendAudio.disabled = false;
      els.recorderStatus.textContent = `Audio listo (${NUMBER_FMT.format(blob.size)} bytes).`;
    } else {
      els.audioPreview.removeAttribute("src");
      els.audioPreview.hidden = true;
      els.sendAudio.disabled = true;
      els.recorderStatus.textContent = "Listo para grabar o elegir un archivo.";
    }
  }

  function stopRecordTimer() {
    if (state.recordTimer) {
      window.clearInterval(state.recordTimer);
      state.recordTimer = null;
    }
  }

  function updateRecordTimer() {
    const elapsed = Math.max(0, Math.floor((Date.now() - state.recordStartedAt) / 1000));
    const minutes = String(Math.floor(elapsed / 60)).padStart(2, "0");
    const seconds = String(elapsed % 60).padStart(2, "0");
    els.recordTimer.textContent = `${minutes}:${seconds}`;
  }

  async function startRecording() {
    hideAudioError();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !("MediaRecorder" in window)) {
      showAudioError("Este navegador no permite grabar audio. Puedes elegir un archivo de audio.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const candidates = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/webm", "audio/ogg"];
      const mimeType = candidates.find((candidate) => MediaRecorder.isTypeSupported(candidate)) || "";
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      state.recorder = recorder;
      state.chunks = [];

      recorder.addEventListener("dataavailable", (event) => {
        if (event.data && event.data.size) state.chunks.push(event.data);
      });
      recorder.addEventListener("stop", () => {
        const type = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(state.chunks, { type });
        stream.getTracks().forEach((track) => track.stop());
        stopRecordTimer();
        els.recordStart.disabled = false;
        els.recordStop.disabled = true;
        setAudioBlob(blob);
      });

      recorder.start();
      state.recordStartedAt = Date.now();
      els.recordTimer.textContent = "00:00";
      state.recordTimer = window.setInterval(updateRecordTimer, 500);
      els.recordStart.disabled = true;
      els.recordStop.disabled = false;
      els.recorderStatus.textContent = "Grabando…";
      hideAudioError();
    } catch (error) {
      showAudioError("No se pudo acceder al micrófono. Revisa el permiso o elige un archivo de audio.");
    }
  }

  function stopRecording() {
    if (state.recorder && state.recorder.state !== "inactive") {
      state.recorder.stop();
    }
  }

  async function handleAudioSubmit() {
    if (state.sending || state.audioSending || !state.audioBlob) return;
    hideAudioError();
    setAudioSending(true);

    const body = new FormData();
    body.append("history", JSON.stringify(state.dialogue));
    body.append("file", state.audioBlob, audioFilenameFor(state.audioBlob.type || "audio/webm"));

    try {
      const response = await fetch("/api/v1/local/audio-messages", {
        method: "POST",
        headers: { Accept: "application/json" },
        body,
      });
      const data = await readJson(response);
      if (!response.ok) {
        throw new Error(friendlyError(data, response.status));
      }

      remember(data, data.transcription_text);
      state.lastReceipt = {
        data,
        text: "",
        inputKind: "audio",
        audioSize: state.audioBlob.size,
      };
      renderReceipt();
      activateTab("respuesta", { scroll: true });

      if (state.traces.has(data.trace_id)) {
        selectTrace(data.trace_id);
      } else {
        const loaded = await loadTrace(data.trace_id, { quiet: true });
        if (!loaded && state.traces.has(data.trace_id)) {
          selectTrace(data.trace_id);
        }
      }
    } catch (error) {
      const message =
        error instanceof TypeError
          ? "No se pudo conectar con el backend local para enviar el audio."
          : error instanceof Error
            ? error.message
            : "Ocurrió un error inesperado al enviar el audio.";
      showAudioError(message);
    } finally {
      setAudioSending(false);
    }
  }

  // ---------- SSE ----------

  function connectEvents() {
    if (!("EventSource" in window)) {
      setConnection("err", "Tiempo real no disponible");
      return;
    }

    let hadOpened = false;
    const source = new EventSource("/api/v1/local/events/stream");

    source.onopen = () => {
      setConnection("ok", "Tiempo real conectado");
      if (hadOpened) {
        refreshHistory({ autoSelect: !state.selectedId });
      }
      hadOpened = true;
    };

    source.onerror = () => {
      setConnection("err", "Tiempo real · reconectando…");
    };

    source.addEventListener("trace", (event) => {
      try {
        const message = JSON.parse(event.data);
        if (message && message.type === "trace_recorded" && message.trace && message.trace.trace_id) {
          ingestTrace(message.trace, { select: !state.selectedId });
        } else {
          console.error("Evento SSE con forma inesperada");
        }
      } catch (error) {
        console.error("Evento SSE inválido", error);
      }
    });
  }

  // ---------- Portapapeles y eventos ----------

  function fallbackCopy(text) {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const copied = document.execCommand("copy");
    area.remove();
    if (!copied) throw new Error("No se pudo copiar");
  }

  async function copyText(value) {
    const text = String(value === null || value === undefined ? "" : value);
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        fallbackCopy(text);
      }
      showToast("Copiado al portapapeles");
    } catch (primaryError) {
      try {
        fallbackCopy(text);
        showToast("Copiado al portapapeles");
      } catch (fallbackError) {
        showToast("No se pudo copiar automáticamente. Selecciona el texto y cópialo.", true);
      }
    }
  }

  function bindEvents() {
    document.getElementById("new-dialog").addEventListener("click", () => {
      if (!state.sending && !state.audioSending) location.reload();
    });
    els.receipt.addEventListener("click", (event) => {
      if (!event.target.closest("#continue-dialog")) return;
      activateTab("probar", {scroll:true});
      const box = document.getElementById("dialog-history");
      box.scrollTop = box.scrollHeight;
      if (state.mode === "text") els.message.focus();
    });
    els.form.addEventListener("submit", handleSubmit);
    els.message.addEventListener("input", () => {
      updateCharCount();
      hideFormError();
    });

    els.tabButtons.forEach((button) => {
      button.addEventListener("click", () => activateTab(button.dataset.tab));
    });
    els.tabsBar.addEventListener("keydown", handleTabKeydown);

    els.refreshButton.addEventListener("click", () => {
      refreshHistory({ autoSelect: !state.selectedId });
    });

    els.modeText.addEventListener("click", () => setMode("text"));
    els.modeAudio.addEventListener("click", () => setMode("audio"));
    els.recordStart.addEventListener("click", startRecording);
    els.recordStop.addEventListener("click", stopRecording);
    els.sendAudio.addEventListener("click", handleAudioSubmit);
    els.audioFile.addEventListener("change", () => {
      hideAudioError();
      const file = els.audioFile.files && els.audioFile.files[0];
      if (file) setAudioBlob(file);
    });

    document.addEventListener("click", (event) => {
      const copyButton = event.target.closest("[data-copy]");
      if (copyButton) {
        event.preventDefault();
        copyText(copyButton.dataset.copy);
        return;
      }

      const nodeButton = event.target.closest("[data-node]");
      if (nodeButton) {
        selectNode(nodeButton.dataset.node);
        if (nodeButton.dataset.origin === "timeline") {
          activateTab("pipeline", { scroll: true });
        }
        return;
      }

      const historyButton = event.target.closest("[data-trace-id]");
      if (historyButton) {
        const traceId = historyButton.dataset.traceId;
        if (traceId === state.selectedId && state.traces.has(traceId)) {
          selectTrace(traceId, { openTab: "pipeline" });
        } else {
          loadTrace(traceId, { openTab: "pipeline" });
        }
      }
    });
  }

  function init() {
    cacheElements();
    bindEvents();
    updateCharCount();
    setMode("text");
    activateTab("probar");
    renderAll();
    connectEvents();
    refreshHistory({ autoSelect: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();