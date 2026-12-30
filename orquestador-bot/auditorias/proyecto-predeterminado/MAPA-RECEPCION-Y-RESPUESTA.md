# Mapa de recepción y respuesta — `Proyecto predeterminado`

- **Fecha:** 2026-12-25
- **Relacionado:** [AUDITORIA-INTEGRACIONES.md](./AUDITORIA-INTEGRACIONES.md)

---

## 1. Diagrama del recorrido real (verificado en código)

```mermaid
flowchart LR
    IG["IG / TikTok / FB\n(comentarios y DMs)"] --> Z["Zernio API\n(primary + facebook)"]
    Z -- "POST /api/webhooks/zernio\n(HMAC-SHA256)" --> SRV["server.mjs\n(techo 256 KB + firma)"]
    SRV -- "ANTES de HTTP 200" --> WE["SQLite: webhook_events\n(status='pending')"]
    SRV -- "setImmediate" --> WK["Worker cada 4 s\nprocessPendingWebhooks()"]
    Z -- "Polling respaldo\n(comments 10 min / dms 5 min)" --> POLL["comments.mjs / dms.mjs"]
    WK --> NORM["normalizarComentario()\nnormalizarMensaje()"]
    POLL --> DEDUP["Deduplicación global\nexternal_id (igc:/dm:)"]
    NORM --> DEDUP
    DEDUP --> ID["identity.mjs\nlead_identities (platform + userId)"]
    ID --> CHAT["chat.mjs\ncomprenderYResponder()"]
    CHAT --> POL["policy.evaluar()\n+ 1 reintento + frenos anti-bucle"]
    POL -- "auto=true y bajo tope" --> MZ["MultiZernio._clientFor\n(platform / accountId)"]
    POL -- "riesgo/candado/visita" --> TG["Telegram (+ espejo Evolution WA)\nTarjeta de aprobación"]
    MZ --> Z
```

---

## 2. Recepción de mensajes (Punto 2)

### 2.1 Vía principal: Webhooks (`src/server.mjs` + `src/webhooks.mjs`)
1. **Endpoint:** `POST /api/webhooks/zernio`.
2. **Límite de tamaño:** `MAX_WEBHOOK_BYTES = 256 KB` (responde `413` si excede).
3. **Autenticación criptográfica:** cabecera `x-zernio-signature` verificada con **HMAC-SHA256** + `timingSafeEqual`. **Falla cerrada:** si `webhookSecret` está vacío, rechaza con `401`.
4. **Identificador de evento:** `x-zernio-event-id` → `payload.id` → fallback aleatorio `evt_<ts>_<rand>`.
5. **Persistencia antes de ACK:** `recordWebhookEvent()` inserta en `webhook_events` con `ON CONFLICT(event_id) DO UPDATE`. Si un evento previo había quedado `failed`, el reenvío de Zernio lo regresa a `pending` incrementando `attempts`.
6. **Respuesta rápida:** devuelve HTTP `200 { received: true, id }` y dispara `setImmediate(triggerWorker)`.
7. **Worker asíncrono:** `setInterval` cada `4 s` llama a `processPendingWebhooks()`.

### 2.2 Vía de respaldo: Polling (`src/main.mjs`, `src/comments.mjs`, `src/dms.mjs`)
- **Comentarios:** cada `COMMENTS_INTERVAL_MS` (default `600_000 ms` = 10 min en `main.mjs`). Usa ventana de solape de 5 minutos (`comments_since = now - 5 * 60_000`).
- **DMs:** cada `DMS_INTERVAL_MS` (default `300_000 ms` = 5 min en `main.mjs`). Usa `OVERLAP_MS = 120_000 ms` (2 min), debounce configurable (`DMS_DEBOUNCE_MS`, default `12_000 ms`) y verifica si el dueño ya contestó (`ownerAlreadyAnswered`) antes de responder.
- *Nota de consistencia:* `.env.example` documenta `COMMENTS_INTERVAL_MS=60000` y `DMS_INTERVAL_MS=90000`, mientras `main.mjs` usa defaults de 10 min y 5 min si no están definidas.

### 2.3 Normalización de payloads (`src/webhooks.mjs`)
- `pickText()` recorre cadenas y objetos anidados (`text`, `body`, `message`, `content`) para evitar errores cuando Zernio cambia la forma del campo.
- `dig()` navega rutas anidadas con seguridad.
- `normalizarComentario()` lee `platform` desde `comment.platform` → `node.platform` → `post.platform` → `account.platform` (corrige un bug real donde TikTok se guardaba como Instagram) y detecta cuenta propia con **4 variantes**: `isOwnAccount`, `isOwner`, `is_owner`, `is_own_account`.
- `normalizarMensaje()` resuelve `direction` real desde `message.direction` (`incoming` / `outgoing`) o `node.event === 'message.sent'`, e incluye `attachments` y `isDeleted`.

### 2.4 Identidad, hilos y deduplicación
- **Identidad de persona (`src/identity.mjs`):**
  1. Primero busca por `(platform, platform_user_id)` en `lead_identities`.
  2. Si no existe, busca por `(platform, external_handle)` y adopta el `platform_user_id`.
  3. **Regla dura:** nunca fusiona dos leads automáticamente por nombre visible; si hay colisión, registra `conflicto_identidad` en `events`.
- **Hilos (`src/memory.mjs`):**
  - Comentarios: `threadId = "${platform}:${handle}"` (`channel = 'otro'`).
  - DMs: `threadId = "dm:${platform}:${conversationId}"` (`channel = 'otro'`).
  - Cada mensaje guarda cadena de hashes (`hash_prev`, `hash_self`).
- **Deduplicación global por `external_id`:**
  - Comentario entrante: `igc:${commentId}` (único en toda la base).
  - Respuesta a comentario: `igr:${commentId}`.
  - Acuse de visita tentativa (comentario): `igt:${commentId}`.
  - DM entrante / saliente: `dm:${messageId}`.
  - Respuesta a DM: `dmr:${messageId}`.
  - Acuse de visita tentativa (DM): `dmt:${messageId}`.
  - Además, `yaEnCola()` / `alreadyQueued()` evita encolar una segunda tarjeta pendiente para el mismo `messageId`.

### 2.5 Reintentos, recuperación y errores (`src/webhooks.mjs`)
- **`COLA`:** `reclamadaMs = 5 min`, `reintentoMs = 60 s`, `maxIntentos = 3`, `ventanaReintentoMs = 24 h`.
- **`recuperarCola()`:** rescata filas colgadas en `processing` (>5 min) y reencola filas `failed` con `< 3` intentos dentro de 24 h.
- **Aviso al dueño:** solo alerta por Telegram cuando un evento alcanza `maxIntentos` (evita ruido en fallos transitorios pero impide pérdidas silenciosas).
- **Observabilidad:** `/api/health` expone `{ pendientes, fallidos }` de `webhook_events`.

---

## 3. Preparación y envío de la respuesta (Punto 3)

1. **`comprenderYResponder()` (`src/chat.mjs`):**
   - Puntúa riesgo determinista (`scoreComment`).
   - Resuelve `propertyId` (`leads.property_id` → `agent_actions` por `post_id` → regex).
   - Arma contexto (`buildLeadContext` + `agendaParaPrompt`).
   - Llama al LLM (`agent.responderLead`) una vez para obtener comprensión JSON + respuesta.
   - Aplica candado `policy.evaluar()`; si falla, **reintenta una sola vez** con la violación explícita.
   - Guarda memoria viva (`writeContext`, `fusionarDatos`) aunque la respuesta vaya a aprobación.
2. **Frenos anti-bucle antes de enviar:**
   - `esComentarioPropio()` + `ownHandles`.
   - `esEcoPropio()` (detecta el propio texto rebotando desde la API).
   - `demasiadasAutomaticas()` (tope por hilo) + `publicacionDesbocada()` (freno global de cuenta).
   - Adjuntos sin texto en DMs: **no se adivinan**; avisa al dueño y no responde.
3. **Selección de la conexión exacta de salida:**
   - **Comentarios:** `responderComentario()` envía `post.id`, `commentId` y `post.accountId` a `social.replyToComment()`. En tarjeta pendiente también guarda `account_id`, `post_id`, `comment_id` y `plataforma` en `agent_actions.payload`.
   - **DMs:** `responderDm()` envía `conv.id`, `conv.accountId` y `idempotencyKey = "dm:${platform}:${messageId}"` a `social.sendInboxMessage()`. En tarjeta pendiente guarda `account_id`, `conversacion`, `message_id` e `idempotency_key`.
   - **`MultiZernio._clientFor({ platform, accountId })`** garantiza que la respuesta salga por la **misma cuenta de Zernio** (`primary` o `facebook`) que recibió el mensaje.
4. **Respuesta privada desde comentario:** `Zernio.sendPrivateReply()` soporta el envío único de texto (ventana de 7 días en IG/FB; TikTok no lo soporta).
5. **Fallback seguro:** si el envío por API falla o se rompe el candado, nunca finge éxito — encola tarjeta en `agent_actions` y notifica por Telegram (+ espejo WhatsApp Evolution si está activo).
