# Auditoría profunda de integraciones — `Proyecto predeterminado` (`Casa Pucará` / `Aroma de Montaña`)

- **Fecha:** 2026-12-25
- **Origen:** Hito 1 / Microobjetivo 1.3 (solo lectura; sin ejecutar el proyecto, sin leer `.env` real, sin conectar cuentas externas).
- **Ruta auditada:** `C:\Users\Cesar\Documents\Proyecto predeterminado`
- **Alcance:** Exclusivamente integración de entradas/salidas de comunicación (cuentas, perfiles, proveedores, webhooks, polling, normalización, deduplicación, reintentos, respuestas y diferenciación de productos en una misma cuenta).
- **Documentos relacionados:**
  - [MAPA-RECEPCION-Y-RESPUESTA.md](./MAPA-RECEPCION-Y-RESPUESTA.md)
  - [HALLAZGOS-REUTILIZABLES-ALL.md](./HALLAZGOS-REUTILIZABLES-ALL.md)

---

## 1. Archivos inspeccionados (evidencia de código)

| Archivo | Líneas leídas | Responsabilidad principal |
|---|---|---|
| `.env.example` | Completo (79) | Variables requeridas por proveedor (sin secretos) |
| `src/config.mjs` | Completo (99) | Carga `.env`, validación `assertServerConfig` (falla cerrada), config de Zernio dual, Evolution, Telegram, Groq y DeepSeek |
| `src/social.mjs` | Completo (409) | Cliente REST `Zernio` y enrutador dual `MultiZernio` (`primary` IG/TikTok + `facebook` FB) |
| `src/server.mjs` | Líneas 1–250, 445–520 | Endpoint `POST /api/webhooks/zernio`, HMAC, techo `256 KB`, persistencia previa a HTTP `200`, `/api/health` con estado de cola |
| `src/webhooks.mjs` | Completo (715) | Normalización anidada/plana, `verifySignature`, `recordWebhookEvent`, `processCommentWebhook`, `processDmWebhook`, cola y `recuperarCola` |
| `src/comments.mjs` | Completo (331) | Polling de comentarios, `resolvePostProperty()`, deduplicación global `igc:`, anti-eco y llamada a `responderComentario()` |
| `src/dms.mjs` | Completo (304) | Polling de DMs (`instagram`, `facebook`), debounce, detección de respuesta previa del dueño y llamada a `responderDm()` |
| `src/identity.mjs` | Completo (274) | Identidad real entre canales (`lead_identities` por `platform` + `platform_user_id`), conflictos sin fusión automática |
| `src/chat.mjs` | Completo (1058) | Comprensión + candado (`policy.evaluar`), resolución de `propertyId`, frenos anti-bucle, envío automático o tarjeta de aprobación |
| `src/memory.mjs` | Completo (115) | Conversaciones y mensajes con cadena de hashes (`hash_prev`, `hash_self`) |
| `src/whatsapp.mjs` | Completo (133) | Cliente `Evolution` **solo para notificaciones al dueño** (`conWhatsApp` wrapper de Telegram) |
| `src/telegram.mjs` | Completo (118) | Bot API por long polling (cabina de mando y aprobaciones del dueño) |
| `src/main.mjs` | Líneas 1–250 | Arranque cerrado, wiring de `MultiZernio`, worker de webhooks (4 s) y timers de polling de respaldo |
| `src/agent.mjs` | Líneas 1–120 | Motor `createAgent()` con dos modos (`ceo` y `comprador`), `propertyId`, registro en `agent_runs` |

**NO leído por seguridad:** `.env` real.

---

## 2. Cómo se configuran y manejan las conexiones (Punto 1)

### 2.1 Proveedores realmente implementados
| Proveedor | Rol real en código | Config / credenciales requeridas (nombres, no valores) | Implementado vs planeado |
|---|---|---|---|
| **Zernio (`primary`)** | Publicación + recepción/respuesta de comentarios y DMs (IG y TikTok) | `ZERNIO_API_KEY`, `ZERNIO_BASE_URL`, `ZERNIO_PROFILE_NAME`, `ZERNIO_WEBHOOK_SECRET` | **Implementado** (`Zernio` en `src/social.mjs`) |
| **Zernio (`facebook`)** | Segunda cuenta gratuita dedicada a la página de Facebook | `ZERNIO_FB_API_KEY`, `ZERNIO_FB_BASE_URL`, `ZERNIO_FB_PROFILE_NAME` | **Implementado** (`MultiZernio` en `src/social.mjs`) |
| **Telegram** | Cabina de mando del dueño, notificaciones y tarjetas de aprobación | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_OWNER_CHAT_ID` | **Implementado** (`src/telegram.mjs`) |
| **Evolution API** | **Solo notificaciones salientes al dueño** (espejo de alertas de Telegram) | `EVOLUTION_URL`, `EVOLUTION_API_KEY`, `EVOLUTION_INSTANCE`, `WHATSAPP_NOTIFY_TO`, `WHATSAPP_NOTIFICATIONS` | **Implementado solo para notificar** (`src/whatsapp.mjs`); NO atiende compradores |
| **WhatsApp Cloud API** | Mencionado en `.env.example` como Etapa 2 | `WHATSAPP_MODE`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_BUSINESS_ACCOUNT_ID` | **Solo variables en `.env.example`** (no hay cliente Cloud API en `src/`) |
| **Groq (Whisper)** | Transcripción de audio (presente en `config.mjs` y `src/audio.mjs`) | `GROQ_API_KEY` (o `groq`), `GROQ_WHISPER_MODEL` | **Configurado** (no auditado `src/audio.mjs` en este microobjetivo) |
| **Playwright / Facebook** | Variables en `.env.example` | `HANDS_BASE_URL`, `HANDS_SHARED_SECRET`, `FACEBOOK_PROFILE_DIR`, `FACEBOOK_GROUP_ALLOWLIST` | No auditado (fuera del alcance de APIs) |

### 2.2 Cómo funciona `MultiZernio` (dos cuentas gratuitas)
En `src/main.mjs` líneas 54–57:
- Si existe `ZERNIO_FB_API_KEY`, envuelve `primarySocial` y `facebook` en `MultiZernio`.
- `MultiZernio._clientFor({ platform, accountId })` decide qué cliente HTTP usar:
  1. Si `platform === 'facebook'`, usa `this.facebook`.
  2. Si viene un `accountId`, consulta `this._fbAccountIds` (poblado por `accounts()`): si pertenece a la cuenta de Facebook, usa `this.facebook`; si no, `this.primary`.
- **Cómo se identifica una cuenta:** mediante `_id` / `accountId` devuelto por `GET /accounts` de Zernio y filtrado por nombre de perfil (`ZERNIO_FB_PROFILE_NAME`).
- **Límite real:** `MultiZernio` solo soporta **2 cuentas fijas por variables de entorno** (`primary` y `facebook`), no un catálogo dinámico de N conexiones por empresa/producto.

### 2.3 Relación con campañas y dos productos en la misma cuenta (`pucara-casa` vs `pucara-finca`)
En `Proyecto predeterminado`, **Casa Pucará (`pucara-casa`)** y **Aroma de Montaña (`pucara-finca`)** comparten las **mismas cuentas sociales**. El código intenta distinguirlos en 3 lugares distintos:

1. **`src/comments.mjs` (`resolvePostProperty`, líneas 310–331)** — solo usado por el **polling** de comentarios:
   - Primero busca `post.id` dentro de `agent_actions` (`kind = 'publicacion'`, `status = 'ejecutada'`, `result LIKE '%post.id%'`) para leer `property_id`.
   - Si no lo encuentra, aplica regex al texto/caption del post (`/finca|hacienda|sambinuma|paltas|hectárea|cafetal/i`).
   - En `processComments()` (línea 184) además aplica una regex sobre el **texto del comentario** antes de llamar a `upsertLead` y `responderComentario`.
2. **`src/chat.mjs` (`comprenderYResponder`, líneas 79–112)** — usado por comentarios y DMs:
   - Toma `propertyId` si vino explícito; si no, lee `leads.property_id`.
   - Si sigue vacío o es `'pucara-casa'` y hay `origenDatos.post_id`, busca `post_id` en `agent_actions` (`result LIKE` / `payload LIKE`).
   - **Luego sobreescribe con regex sobre el mensaje** (`/finca|sambinuma|paltas|cafetal|hectarea/i` → `pucara-finca`; `/colinas del pucara|pucara/i` → `pucara-casa`).
   - Por defecto cae en `'pucara-casa'`.
3. **`src/identity.mjs` (`upsertLead`, líneas 74–76 y 154–156):**
   - Regla asimétrica hardcodeada: solo actualiza `leads.property_id` si el nuevo es distinto de `'pucara-casa'` y el actual era `'pucara-casa'`.

> **Hallazgo crítico confirmado en código:** `processCommentWebhook()` en `src/webhooks.mjs` **no llama a `resolvePostProperty()` ni pasa `propertyId` a `responderComentario()`**, a diferencia de `processComments()` en `src/comments.mjs`. Cuando el comentario entra por webhook (la vía rápida), la detección depende solo de lo que quedó en `leads.property_id` o de la búsqueda `LIKE` + regex en `chat.mjs`.

---

## 3. Identificación del origen comercial: qué llega real vs qué agrega el código (Punto 4)

| Dato | ¿Llega realmente de Zernio? | Evidencia en código | ¿Qué agrega el propio sistema? |
|---|---|---|---|
| **Plataforma** (`instagram`, `facebook`, `tiktok`) | **Sí** (dentro de `comment.platform`, `post.platform`, `account.platform` o `node.platform`) | `normalizarComentario()`, `normalizarMensaje()` en `src/webhooks.mjs` | Valor por defecto `'instagram'` si no viene |
| **Cuenta / perfil (`accountId`)** | **Sí** (`account.accountId`, `post.accountId`, `conversation.accountId`) | `src/webhooks.mjs` líneas 97–102, 165 | Enrutamiento en `MultiZernio._clientFor` |
| **Publicación (`postId`, `permalink`)** | **Sí, en comentarios** (`post.id`, `comment.postId`, `post.permalink`) | `src/webhooks.mjs` líneas 95–96, 134 | Cruce heurístico `LIKE %postId%` contra `agent_actions` para inferir `property_id` |
| **Anuncio / campaña (`ad_id`, `campaign_id`)** | **NO observado en el código** | No aparece ningún campo `ad_id` ni `campaign_id` en `normalizarComentario()` ni `normalizarMensaje()` | Nada; hoy no hay vínculo formal con campañas pagadas |
| **Automatización / origen comercial** | **NO llega del proveedor** | `resolvePostProperty()` y `chat.mjs` | Regex sobre caption/mensaje y `source_detail` (`comentario (webhook)`, `mensaje directo`) |
| **Identidad de persona (`platform_user_id`, `username`)** | **Sí** (`author.id`, `sender.id`, `conversation.participantId`) | `src/webhooks.mjs`, `src/identity.mjs` | Tabla `lead_identities` para unir comentarios + DMs del mismo usuario |

---

## 4. Limitaciones reales para multiempresa / multiproducto (Punto 10)

1. **Single-tenant en configuración y base de datos:** un solo archivo SQLite (`DB_PATH`), un solo dueño (`TELEGRAM_OWNER_CHAT_ID`), un solo `ZERNIO_WEBHOOK_SECRET`.
2. **Solo 2 cuentas Zernio fijas:** `MultiZernio` acopla el enrutamiento a `primary` (IG/TikTok) y `facebook` (FB), con `ownHandles` hardcodeado en `src/webhooks.mjs` (`lojanicaloja`, `casapucara`, etc.).
3. **Desambiguación de productos basada en regex y `LIKE`:** frágil para escalar a más productos o campañas que compartan el mismo vocabulario (ej. "código QR" en ActivaQR vs Barberos).
4. **Inconsistencia webhook vs polling:** `processCommentWebhook` no resuelve `propertyId` con `resolvePostProperty` como sí hace `processComments`.
5. **Un solo `leads.property_id` por persona:** si un mismo usuario pregunta primero por un producto y luego por otro, el modelo actual pisa o ignora el producto según la regla asimétrica de `identity.mjs`.
6. **Sin `ad_id`/`campaign_id`:** cuando el origen es un DM que no menciona el producto, el sistema no sabe qué anuncio lo trajo (a menos que el proveedor entregue metadata de campaña/referral).

---

## 5. Aspectos NO verificados en esta auditoría

- No se ejecutó el proyecto ni las pruebas en `tests/`.
- No se leyó `.env` real ni se verificó qué cuentas están activas en producción.
- No se inspeccionaron en detalle `src/audio.mjs`, `src/prompt.mjs`, `src/policy.mjs`, `src/risk.mjs`, `src/crm.mjs`, `src/agenda.mjs` ni `src/handlers.mjs`.
- No se confirmó contra documentación viva de Zernio si sus payloads actuales de Meta Ads incluyen campos de `referral` / `ad_id` que hoy el normalizador descarta.
