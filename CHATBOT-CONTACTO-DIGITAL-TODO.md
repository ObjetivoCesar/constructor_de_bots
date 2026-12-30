# ACTIAQR — Contacto Digital $35 · Guía ÚNICA para Chatbot / Sistema externo

> **Todo en un solo archivo:** requisitos, todos los campos, puentes (endpoints) y cómo se conectan, precios, ejemplos, errores, system prompt, tool schema y checklist.
> **Fecha:** Diciembre 2026 · **Plan:** `digital` (Contacto Digital $35)
> **Fuentes de verdad:** `app/api/orders/bot-create/route.ts`, `app/api/orders/prepare/route.ts`, `app/api/orders/status/route.ts`, `app/api/vcard/register/route.ts`, `app/api/vcard/[slug]/route.ts`, `app/api/vcard/validate-seller/route.ts`, `app/api/upload/route.ts`, `app/api/generate-tags/route.ts`, `app/api/send-vcard/route.ts`, `app/api/paypal/verify/route.ts`, `app/api/external/vcard/route.ts`, `app/api/external/registros/route.ts`, `lib/plans.ts`, `lib/utils.ts`, `lib/vcard-delivery.ts`, `app/mi-qr/[ref]/PedirVCardClient.tsx`.

---

## ÍNDICE

1. [Arquitectura de puentes (cómo se conecta todo)](#1-arquitectura-de-puentes)
2. [Requisitos previos](#2-requisitos-previos)
3. [Precio oficial y reglas de pago](#3-precio-oficial-y-reglas-de-pago)
4. [Endpoint principal: `POST /api/orders/bot-create`](#4-endpoint-principal-post-apiordersbot-create)
5. [Endpoints auxiliares (todos los puentes)](#5-endpoints-auxiliares-todos-los-puentes)
6. [Qué pasa después de crear (vCard, tarjeta, QR, correo)](#6-qué-pasa-después-de-crear)
7. [Datos que debe pedir el chatbot y reglas de formato](#7-datos-que-debe-pedir-el-chatbot)
8. [Ejemplos de payload (persona / negocio / curl)](#8-ejemplos-de-payload)
9. [Conectar las tools al backend](#9-conectar-las-tools-al-backend)
10. [System Prompt listo para copiar](#10-system-prompt-listo-para-copiar)
11. [Tool / Function Schema (JSON)](#11-tool--function-schema-json)
12. [Checklist de integración](#12-checklist-de-integración)
13. [Trampas conocidas y notas](#13-trampas-conocidas-y-notas)

---

## 1. Arquitectura de puentes

```
┌─────────────────────┐
│  CLIENTE (WhatsApp) │
└─────────┬───────────┘
          │ conversa
┌─────────▼───────────┐        ┌──────────────────────────────┐
│  CHATBOT (LLM)      │──tool─▶│  BACKEND DEL CHATBOT         │
│  system prompt +    │        │  (n8n / Node / Python / etc.)│
│  function calling   │◀───────│  inyecta x-admin-key         │
└─────────────────────┘        └──────────────┬───────────────┘
                                              │ HTTPS
              ┌───────────────────────────────┼───────────────────────────────┐
              │                               │                               │
   ┌──────────▼──────────┐        ┌───────────▼──────────┐        ┌───────────▼──────────┐
   │ PÚBLICOS (sin auth) │        │ ADMIN (x-admin-key)  │        │ EXTERNOS (x-api-key) │
   │ • validate-seller   │        │ • orders/bot-create  │        │ • external/vcard     │
   │ • upload            │        │ • send-vcard         │        │ • external/registros │
   │ • generate-tags     │        │                      │        │                      │
   │ • orders/prepare    │        └───────────┬──────────┘        └───────────┬──────────┘
   │ • orders/status     │                    │                               │
   │ • vcard/register    │                    ▼                               ▼
   │ • paypal/verify     │        ┌──────────────────────────────────────────────────┐
   │ • vcard/[slug]      │───────▶│  MySQL: registraya_vcard_registros              │
   │ • card/[slug]       │        │  (contacto digital, estado, plan, montos, etc.)  │
   └─────────────────────┘        └──────────┬───────────────────┬───────────────────┘
                                             │                   │
                                   ┌─────────▼────────┐   ┌──────▼─────────────┐
                                   │ BunnyCDN (fotos) │   │ SMTP (correo vCard)│
                                   └──────────────────┘   └────────────────────┘
```

**Regla de oro:** el chatbot **no** llama directo a la API con la llave; el **backend** del chatbot ejecuta las tools y es el único que conoce `ADMIN_API_KEY`.

---

## 2. Requisitos previos

### 2.1 Requisitos del sistema / entorno
| Requisito | Valor / estado |
|---|---|
| `ADMIN_API_KEY` en `.env` | ✅ Configurada (25 chars) — la usa `bot-create` vía header `x-admin-key` |
| `EXTERNAL_API_KEY` en `.env` | ✅ Configurada (33 chars) — para lectura externa (`x-api-key`) |
| `NEXT_PUBLIC_PAYPAL_CLIENT_ID` + `PAYPAL_SECRET` | Para verificar pagos PayPal |
| `SMTP_*` / `EMAIL_FROM` | Para envío del correo con vCard + QR |
| `BUNNY_STORAGE_ZONE`, `BUNNY_STORAGE_API_KEY`, `BUNNY_STORAGE_HOST`, `BUNNY_PULLZONE_URL` | Para subir fotos con `/api/upload` |
| `GROQ_API_KEY*` / `DEEPSEEK_API_KEY` / `OPENAI_API_KEY` | Cascada de IA para `/api/generate-tags` |
| `MYSQL_*` | Base de datos `registraya_vcard_registros` |
| `NEXT_PUBLIC_SITE_URL` (opcional) | Base para URLs devueltas; si no, usa el host de la petición o `https://www.activaqr.com` |
| App Next.js desplegada y corriendo | Las rutas `/api/*` solo responden con el servidor activo |

> ❌ **No configurado (no usar):** `EXTERNAL_API_SECRET`, `ACTIVAQR2_URL` → el puente `POST /api/bridge/register-lead` está apagado y además es para ActivaQR2, no para vCards.

### 2.2 Requisitos del cliente (datos mínimos)
Para crear el Contacto Digital de $35 el chatbot **solo necesita**:
1. **Tipo de perfil**: `persona` o `negocio`.
2. **Nombre**:
   - persona → `nombres` + `apellidos`
   - negocio → `nombre_negocio` (opcional `contacto_nombre`, `contacto_apellido`)
3. **WhatsApp** (ej: `0987654321`).
4. **Correo electrónico**.

Todo lo demás (foto, profesión, empresa, bio, servicios, etiquetas, dirección, web, Google Business, redes, datos de factura) es **opcional**.

### 2.3 Requisitos de pago
- Verificación real del pago antes de poner `payment_verified: true`.
- Monto exacto en centavos: **4025** (transferencia/PayPal) o **4250** (PayPhone).

---

## 3. Precio oficial y reglas de pago

Definido en `lib/plans.ts` (catálogo `2026-12-v1`):

| Concepto | Valor |
|---|---|
| `basePrice` | $35.00 |
| `taxRate` | 15% |
| `taxAmount` | $5.25 |
| `totalPrice` (transferencia / PayPal) | **$40.25 → 4025 centavos** |
| `gatewayFeeRate` solo si `payment_method = "payphone"` (case-insensitive) | 5.6% |
| `gatewayFeeAmount` (PayPhone) | $2.25 (40.25 × 0.056 = 2.254 → redondeo 2.25) |
| Total PayPhone | **$42.50 → 4250 centavos** |
| Moneda | USD |
| Periodicidad | Anual, sin mensualidades |

**Regla de validación:** si se envía `expected_amount_cents`, el servidor lo compara con `Math.round(totalAmount * 100)`. Si no coincide → **HTTP 409** `{ code: "amount_mismatch", expected_server_cents, received_cents, order_breakdown }`.

---

## 4. Endpoint principal: `POST /api/orders/bot-create`

**URL:** `https://www.activaqr.com/api/orders/bot-create`
**Headers obligatorios:**
```
Content-Type: application/json
x-admin-key: <ADMIN_API_KEY>
```
**Auth:** `requireAdmin` → valida `x-admin-key` contra `process.env.ADMIN_API_KEY`. Sin llave o incorrecta → **401**.

### 4.1 Todos los campos del body

#### Control / pedido
| Campo | Tipo | Obligatorio | Regla / comportamiento |
|---|---|---|---|
| `order_id` | string | **SÍ** | Único. Se guarda en `client_transaction_id` y `payment_reference`. Idempotente. |
| `confirmado` | boolean | **SÍ** | Debe ser exactamente `true`; si no → 400. |
| `plan` | string | No (default `"digital"`) | `"digital"` \| `"business"` \| `"catalogo"`. Para este flujo: `"digital"`. |
| `payment_verified` | boolean | No | `true` → status `pagado` (y `paid_at = NOW()`); ausente/false → `pendiente`. |
| `payment_method` | string | No | `"transfer"` \| `"payphone"` \| `"paypal"` \| otro. Si es `"payphone"` suma 5.6%. |
| `expected_amount_cents` | integer | No | Si se envía debe ser 4025 o 4250 según método. |
| `dry_run` | boolean | No | `true` → simula sin escribir en BD; devuelve `action: "dry_run"`, breakdown, `slug`, `status`, `seller_id` y `preview_urls`. |
| `send_email` | boolean | No | Solo con status `pagado`: envía correo con vCard + QR + `edit_code` y pasa status a `entregado`. |
| `origen` | string | No | Se guarda en `mensaje` (JSON traza). |
| `atribucion_referente` | string | No | Se guarda en `mensaje` (JSON traza). |

#### Identidad
| Campo | Tipo | Obligatorio | Regla / comportamiento |
|---|---|---|---|
| `email` | string | **SÍ** | No vacío. No valida formato. Si el email ya existe, **crea un registro nuevo** (no sobrescribe). |
| `whatsapp` | string | **SÍ** | Se normaliza con `formatPhoneEcuador`. |
| `tipo_perfil` | string | **SÍ** | `"persona"` \| `"negocio"`. |
| `nombres` | string | Sí (persona) | Forma el nombre público junto con `apellidos`. |
| `apellidos` | string | Sí (persona) | |
| `nombre_negocio` | string | Sí (negocio) | Va en `ORG` y `FN` de la vCard. |
| `contacto_nombre` | string | No | Persona de contacto del negocio. |
| `contacto_apellido` | string | No | |
| `nombre` | string | No | Override directo de `finalNombre`. Si no se envía, se calcula (ver 4.2). |

#### Perfil / contenido
| Campo | Tipo | Obligatorio | Uso en la vCard |
|---|---|---|---|
| `profesion` | string | No | `TITLE` |
| `empresa` | string | No | `ORG` (solo persona) |
| `bio` | string | No | Primero en `NOTE` |
| `direccion` | string | No | `ADR` |
| `productos_servicios` | string | No | Se agrega a `NOTE` |
| `etiquetas` | string | No | `CATEGORIES` + `NOTE` |
| `web` | string | No | `URL` |
| `google_business` | string | No | `URL;type=GOOGLE_BUSINESS` |
| `instagram` | string | No | `X-SOCIALPROFILE` + `URL;type=INSTAGRAM` |
| `facebook` | string | No | `X-SOCIALPROFILE` + `URL;type=FACEBOOK` |
| `linkedin` | string | No | `X-SOCIALPROFILE` + `URL;type=LINKEDIN` |
| `tiktok` | string | No | `X-SOCIALPROFILE` + `URL;type=TIKTOK` |
| `youtube` | string | No | `URL;type=YOUTUBE` |
| `x` | string | No | `URL;type=X` |
| `foto_url` | string | No | `PHOTO` embebida base64 JPEG (se descarga, redimensiona 400px) |
| `slug` | string | No | Si se envía se normaliza; si no, se genera `<nombre>-<4 random>`. Debe ser único. |
| `template_id` | string | No | Default `"classic"`. |

#### Vendedor
| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `seller_id` | number/string | No | Solo si existe y está activo (`activo = 1 OR activo IS NULL`). |
| `seller_code` | string | No | Se resuelve contra `registraya_vcard_sellers` (`code`/`codigo`, con o sin `#`). |

#### Solo Business / Catálogo (no necesarios para Digital)
`portada_movil`, `portada_desktop`, `catalogo_json`, `menu_digital`, `hero_action`, `hero_button_text`, `hero_external_link`, `hero_section_title`, `hero_slides_json`.

### 4.2 Nombre público (`finalNombre`)
```
1) nombre (si viene y no está vacío)
2) si tipo_perfil === "negocio":
     nombre_negocio  ó  (contacto_nombre + " " + contacto_apellido).trim()
3) si tipo_perfil === "persona":
     (nombres + " " + apellidos).trim()
Si queda vacío → HTTP 400 "No se pudo determinar el nombre público del perfil."
```

### 4.3 Slug
```
- Si viene slug: minúsculas, sin acentos (NFD), caracteres no [a-z0-9] → "-", colapsa "-", recorta extremos.
- Si no viene: cleanName(finalNombre) + "-" + random 4 chars.
- ⚠️ No verifica duplicados: enviar slugs únicos o dejar que se genere solo.
```

### 4.4 Comportamiento de estados
| Situación | `status` resultante |
|---|---|
| `payment_verified: true` | `pagado` (+ `paid_at = NOW()`) |
| `payment_verified` falso/ausente | `pendiente` |
| `send_email: true` + `pagado` + correo OK | `entregado` |
| `send_email: true` + `pagado` + correo falla | queda `pagado` (`email_delivery.success=false`) |
| `send_email` no enviado / false | se queda en `pagado` o `pendiente` según corresponda |

### 4.5 Idempotencia
Antes de insertar busca un registro con `client_transaction_id = order_id OR payment_reference = order_id`.
Si existe devuelve **HTTP 200**:
```json
{
  "success": true,
  "action": "existing",
  "id": "<uuid>",
  "order_id": "WA-2026-000123",
  "slug": "<slug>",
  "status": "<status actual>",
  "plan": "digital",
  "vcf_url": "...",
  "card_url": "...",
  "qr_url": "..."
}
```
> ⚠️ La respuesta de `existing` **no incluye** `edit_code` (solo lo devuelve `created`).

### 4.6 Respuesta exitosa `created` (HTTP 201)
```json
{
  "success": true,
  "action": "created",
  "id": "uuid",
  "order_id": "WA-2026-000123",
  "slug": "juan-carlos-perez-morales-ab12",
  "edit_code": "RYA-2026-BOT-AB12CD",
  "status": "pagado",
  "plan": "digital",
  "seller_id": 5,
  "order_breakdown": {
    "planId": "digital",
    "planName": "Contacto Digital",
    "planVersion": "2026-12-v1",
    "baseAmount": 35,
    "taxRate": 0.15,
    "taxAmount": 5.25,
    "subtotalWithTax": 40.25,
    "gatewayFeeRate": 0,
    "gatewayFeeAmount": 0,
    "totalAmount": 40.25,
    "currency": "USD",
    "amountWithoutTaxInCents": 3500,
    "taxInCents": 525,
    "gatewayFeeInCents": 0,
    "amountInCents": 4025
  },
  "vcf_url": "https://www.activaqr.com/api/vcard/<slug>",
  "card_url": "https://www.activaqr.com/card/<slug>",
  "qr_url": "https://api.qrserver.com/v1/create-qr-code/?size=500x500&data=<vcf_url codificado>",
  "email_delivery": { "attempted": true, "success": true }
}
```
Notas:
- `qr_url` = `https://api.qrserver.com/v1/create-qr-code/?size=500x500&data=<encodeURIComponent(vcf_url)>`
- `email_delivery` = `{ attempted: false, success: false }` si `send_email` no fue true.
- Si `send_email` falla: `email_delivery: { attempted: true, success: false, error: "..." }`.

### 4.7 Errores
| HTTP | Caso | Body |
|---|---|---|
| 401 | `x-admin-key` inválida/ausente | `{ error }` |
| 400 | falta `order_id` | `{ error: 'El campo "order_id" es requerido...' }` |
| 400 | `confirmado !== true` | `{ error: 'La ficha debe tener "confirmado: true"...' }` |
| 400 | plan inválido | `{ error: 'Plan inválido ...' }` |
| 400 | falta `email` / `whatsapp` / `tipo_perfil` inválido | `{ error }` |
| 400 | no se determina nombre | `{ error: 'No se pudo determinar el nombre público del perfil.' }` |
| 409 | monto no coincide | `{ error, code: "amount_mismatch", expected_server_cents, received_cents, order_breakdown }` |
| 500 | error interno/BD | `{ error }` |

---

## 5. Endpoints auxiliares (todos los puentes)

### 5.1 `GET /api/vcard/validate-seller?code=007` (público)
Valida asesor activo. Un solo parámetro: `code` o `id`.
- **OK:** `{ success: true, id, nombre, codigo }`
- **No existe/inactivo:** `{ success: false, error: 'Vendedor no encontrado o inactivo' }` (HTTP 200)
- Sin parámetro: 400.

### 5.2 `POST /api/upload` (público)
`multipart/form-data`:
- `file` (imagen) — obligatorio
- `slug` (string, ej: `juan-perez-ab12` o `general`)
Procesa con Sharp (máx 1200×1200, WebP q80; si falla sube original) y sube a BunnyCDN: `uploads/<slug>/<uuid>.webp`.
- **OK:** `{ url: "https://...b-cdn.net/uploads/<slug>/<uuid>.webp" }`
- Error: 400/500 `{ error }`.

### 5.3 `POST /api/generate-tags` (público)
Body JSON:
```json
{ "company": "Servicios JC", "profession": "Electricista", "bio": "...", "products": "...", "plan": "digital" }
```
- `tagCount = 30` para `plan` `"pro"`/`"digital"`; 20 para otros.
- Requiere que el texto combinado tenga ≥3 chars (si no → 400).
- Cascada: **Groq** (`GROQ_API_KEY`, `GROQ_API_KEY_1`...) → **DeepSeek** → **OpenAI** → **fallback local**.
- **OK:** `{ tags: "tag1, tag2, ..." }`
- Error controlado: 400 `{ error }`; catch final devuelve tags genéricas.

### 5.4 `POST /api/orders/prepare` (público)
Body JSON:
```json
{ "plan": "digital", "email": "juan@correo.com", "seller_code": "007", "payment_method": "transfer" }
```
- Resuelve plan (400 si inválido), vendedor por `seller_id`/`seller_code`, comisión (A03 15% o % del vendedor), genera `paymentReference` y `clientTransactionId`.
- Si viene `email` y existe registro `pendiente`, actualiza su snapshot de pedido (plan, montos, método, referencia, vendedor).
- **OK:**
```json
{
  "success": true,
  "order": {
    "planId": "digital",
    "planName": "Contacto Digital",
    "planVersion": "2026-12-v1",
    "baseAmount": 35,
    "taxRate": 0.15,
    "taxAmount": 5.25,
    "subtotalWithTax": 40.25,
    "gatewayFeeRate": 0,
    "gatewayFeeAmount": 0,
    "totalAmount": 40.25,
    "currency": "USD",
    "amountWithoutTaxInCents": 3500,
    "taxInCents": 525,
    "gatewayFeeInCents": 0,
    "amountInCents": 4025,
    "paymentReference": "AQR-DIGITAL-XXXXXX",
    "clientTransactionId": "aqr_...",
    "sellerId": 5,
    "sellerCode": "007",
    "sellerModality": "asesor",
    "commissionPreview": { "rate": 30, "amount": 10.5, "rule": "asesor_30pct_base" }
  }
}
```

### 5.5 `GET /api/orders/status` (público)
Query: `?clientTransactionId=...` **o** `?reference=...` **o** `?email=...` (requiere al menos uno; si no → 400).
- **OK:** `{ found: true, order: { id, nombre, email, planId, planName, planVersion, baseAmount, taxAmount, totalAmount, currency, status, paidAt, refundedAt, paymentMethod, paymentReference, clientTransactionId, payphoneTransactionId, createdAt } }`
- **No existe:** `{ found: false }`

### 5.6 `GET /api/external/vcard?slug=<slug>` (header `x-api-key: EXTERNAL_API_KEY`)
Solo contactos con `status IN ('pagado','entregado')`. Rate limit 30/min por IP.
- **OK:**
```json
{
  "success": true,
  "client": { "nombre", "email", "whatsapp", "profesion", "empresa", "bio", "foto_url", "plan", "slug", "tipo_perfil", "template_id" },
  "vcf_url": "https://.../api/vcard/<slug>",
  "card_url": "https://activaqr.com/card/<slug>",
  "mensaje": "¡Hola {nombre}! Te comparto el contacto digital de ..."
}
```
- Errores: 401 Unauthorized, 404 no encontrado/no activo, 429 rate limit, 500.

### 5.7 `GET /api/external/registros` (header `x-api-key: EXTERNAL_API_KEY`)
Solo lectura. Filtros: `page` (≥1), `limit` (1–200, default 50), `search`, `plan`, `status` (`pagado`|`entregado`), `slug`. Rate limit 20/min.
- **OK:** `{ success: true, data: [...], pagination: { page, limit, total, total_pages, has_next, has_prev }, filters_applied }`.

### 5.8 `GET /api/vcard/[slug]` (público — genera el archivo .vcf)
Busca por `slug = ? OR id = ?`. Si `status === 'cancelado'` redirige a `/card/activaqr-9ag4`. Sirve el vCard con `Content-Type: text/vcard; charset=UTF-8` y `Content-Disposition: attachment; filename="<slug>.vcf"`. Registra descarga en `vcard_downloads_log` (anti-spam 10 s por IP+slug).

### 5.9 `GET /card/[slug]` (público)
Página pública del contacto digital. Redirige si `cancelado`. Incluye JSON-LD SEO.

### 5.10 `POST /api/paypal/verify` (público)
Body: `{ orderId, email }`. Verifica server-to-server contra PayPal (`COMPLETED`), compara monto (±0.05) y moneda contra el registro (`total_amount`, `currency`), marca `pagado`, envía correo con `sendVcardToClientNow` y responde:
```json
{ "success": true, "status": "entregado", "delivered": true, "deliveryError": null }
```
Errores: 400 faltan datos, 402 monto/moneda/estado, 404 registro no encontrado, 502 PayPal, 500. Idempotente si ya fue enviado.

### 5.11 `POST /api/send-vcard` (header `x-admin-key`)
Body: `{ email, nombre, vcardUrl, qrUrl, plan, slug, edit_code, backupData? }`. Envía correo con vCard + QR + código de edición (rate limit 10/min). Requiere `ADMIN_API_KEY`.

### 5.12 `POST /api/vcard/register` (público — flujo web `/mi-qr`)
Crea/actualiza registro con la lógica del formulario. Reglas:
- Requiere `email` y `nombre` (o componentes para armarlo).
- Si el email existe → **403** salvo `edit_code` válido, o `pre_register: true` + `status: "pendiente"` (y el existente `pendiente`/`cancelado`).
- Seguridad: `status: "pagado"` se degrada a `pendiente` salvo `payment_method` `"solidario"` o `"seller_direct"`.
- Calcula precio internamente (no confía en el cliente).
- Resuelve `seller_code` y atribución por *footprint* (visitas previas en 90 días).
- Body completo del formulario: `tipo_perfil, nombres, apellidos, nombre_negocio, contacto_nombre, contacto_apellido, nombre, email, whatsapp, profesion, empresa, bio, direccion, productos_servicios, etiquetas, web, google_business, instagram, linkedin, facebook, tiktok, youtube, x, menu_digital, plan:"digital", status, payment_method, template_id:"classic", foto_url, comprobante_url, slug, seller_id, seller_code, from_seller_panel:true, pre_register, datos_factura:{ruc_cedula, razon_social, direccion, correo, telefono}`.

### 5.13 `POST /api/webhook/chatbot-register` (LEGACY — header `x-admin-key`)
Versión vieja y simple. Body: `email*`, `whatsapp*`, `tipo_perfil*`, `nombres`, `apellidos`, `nombre_negocio`, `contacto_*`, `profesion`, `empresa`, `bio`, `direccion`, redes, `google_business`, `foto_url`, `productos_servicios`, `etiquetas`, `slug`, `template_id`.
- Guarda **`plan = "contacto"`** (⚠️ no `"digital"`), status `pagado` por defecto salvo `"pendiente"`.
- Actualiza si el email existe; no envía correo ni QR.
- **No usar para el flujo $35; usar `bot-create`.**

### 5.14 `POST /api/bridge/register-lead` (❌ NO CONFIGURADO)
HMAC SHA-256 con `EXTERNAL_API_SECRET` hacia `ACTIVAQR2_URL` (default `http://localhost:3001/api/external/register-lead`). Variables ausentes en `.env`. Es para leads de ActivaQR2 (`PLAN_MAP`), no genera vCards.

---

## 6. Qué pasa después de crear

### 6.1 Archivo vCard (`GET /api/vcard/[slug]`)
Genera vCard 3.0 con esta correspondencia exacta:

| Campo BD / payload | Línea vCard |
|---|---|
| persona: `nombres` + `apellidos` / negocio: `nombre_negocio` (si hay contacto: `nombre_negocio - contacto_nombre contacto_apellido`) | `FN` y `N` |
| `profesion` | `TITLE` |
| persona: `empresa` / negocio: `nombre_negocio` | `ORG` |
| `whatsapp` (solo dígitos, con `+`) | `TEL;TYPE=CELL:+...` |
| `email` | `EMAIL;TYPE=WORK,INTERNET` |
| `direccion` | `ADR;TYPE=WORK;LABEL="..."` |
| `web` | `URL` |
| `bio` + `productos_servicios` + `etiquetas` + `— Realizado por www.activaqr.com` | `NOTE` |
| `google_business` | `URL;type=GOOGLE_BUSINESS` |
| `etiquetas` | `CATEGORIES` |
| `instagram`, `facebook`, `linkedin`, `tiktok` | `X-SOCIALPROFILE` + `URL;type=*` |
| `youtube`, `x` | `URL;type=YOUTUBE` / `URL;type=X` |
| `whatsapp` | `URL;type=WHATSAPP` + `X-SOCIALPROFILE;TYPE=whatsapp` (`https://wa.me/<digits>`) |
| `foto_url` | `PHOTO;ENCODING=b;TYPE=JPEG:<base64 400px>` (Sharp; si falla, intenta original) |

- `cancelado` → redirige a `/card/activaqr-9ag4`; cualquier otro estado sirve el vCard.
- `json_override` permite reemplazos VIP de texto (no usar).

### 6.2 Tarjeta pública y QR
- `card_url`: `https://www.activaqr.com/card/<slug>`
- `vcf_url`: `https://www.activaqr.com/api/vcard/<slug>`
- `qr_url`: `https://api.qrserver.com/v1/create-qr-code/?size=500x500&data=<encodeURIComponent(vcf_url)>`

### 6.3 Correo automático (`send_email: true`)
- Solo si `status = pagado`.
- `lib/vcard-delivery.ts` → `POST /api/send-vcard` con `x-admin-key` interna (`ADMIN_API_KEY`), adjunta QR (`qr-code.png`) y QR de WhatsApp, cuerpo con enlace vCard, QR y `edit_code`.
- Si el envío es OK: `auto_email_sent = 1`, `status = 'entregado'`.
- Si falla: `email_delivery.success = false`, el registro queda `pagado`.

### 6.4 Estados posibles del registro
`pendiente` → `pagado` → `entregado` (y `cancelado` si se anula). La edición del cliente usa `edit_code` (`edit_uses_remaining = 2`).

---

## 7. Datos que debe pedir el chatbot

### Obligatorios mínimos
1. Tipo de perfil (`persona` / `negocio`)
2. Nombres + apellidos (persona) o nombre del negocio (negocio)
3. WhatsApp
4. Correo electrónico

### Opcionales recomendados
5. Foto o logo → subir antes con `/api/upload`
6. Profesión / oficio
7. Empresa (persona)
8. Bio / descripción
9. Productos / servicios
10. Dirección / ciudad
11. Redes sociales
12. Web / Google Business
13. Etiquetas SEO (generar con `/api/generate-tags`)

### Reglas de formato
- **WhatsApp** (`formatPhoneEcuador`):
  - `0987654321` (10 dígitos, empieza en 0) → `+593 987654321`
  - `593987654321` (12 dígitos, empieza 593) → `+593 987654321`
  - `+593 987654321` → `+593 987654321`
  - Cualquier otro formato se devuelve tal cual.
- **URLs**: siempre `https://`. Si solo dan usuario:
  - Instagram → `https://instagram.com/<usuario>`
  - Facebook → `https://facebook.com/<usuario>`
  - TikTok → `https://tiktok.com/@<usuario>`
  - LinkedIn → `https://linkedin.com/in/<usuario>`
  - YouTube → `https://youtube.com/@<usuario>`
  - X → `https://x.com/<usuario>`
- **Etiquetas**: separadas por coma, texto plano.
- **`foto_url`**: URL pública (BunnyCDN) accesible para descarga.

---

## 8. Ejemplos de payload

### Persona
```json
{
  "order_id": "WA-2026-000123",
  "confirmado": true,
  "payment_verified": true,
  "payment_method": "transfer",
  "expected_amount_cents": 4025,
  "send_email": true,
  "plan": "digital",
  "tipo_perfil": "persona",
  "nombres": "Juan Carlos",
  "apellidos": "Pérez Morales",
  "email": "juan@correo.com",
  "whatsapp": "0987654321",
  "profesion": "Electricista",
  "empresa": "Servicios JC",
  "bio": "10 años de experiencia en reparaciones eléctricas residenciales y comerciales.",
  "direccion": "Quito, Ecuador",
  "productos_servicios": "Instalaciones eléctricas, revisión de tableros, mantenimiento preventivo",
  "etiquetas": "electricidad, instalaciones electricas, tableros, Quito",
  "web": "https://serviciosjc.com",
  "google_business": "https://maps.google.com/...",
  "instagram": "https://instagram.com/serviciosjc",
  "facebook": "https://facebook.com/serviciosjc",
  "foto_url": "https://activaqr-archivos.b-cdn.net/uploads/juan-perez-ab12/uuid.webp",
  "seller_code": "007",
  "template_id": "classic",
  "origen": "whatsapp_bot"
}
```

### Negocio (PayPhone)
```json
{
  "order_id": "WA-2026-000124",
  "confirmado": true,
  "payment_verified": true,
  "payment_method": "payphone",
  "expected_amount_cents": 4250,
  "send_email": true,
  "plan": "digital",
  "tipo_perfil": "negocio",
  "nombre_negocio": "Ferretería El Maestro",
  "contacto_nombre": "María",
  "contacto_apellido": "García",
  "email": "ventas@elmaestro.ec",
  "whatsapp": "0991234567",
  "profesion": "Ferretería",
  "bio": "Ferretería con 15 años de servicio en Loja.",
  "direccion": "Loja, Ecuador",
  "productos_servicios": "Herramientas, materiales de construcción, pinturas",
  "etiquetas": "ferreteria, herramientas, construccion, Loja",
  "instagram": "https://instagram.com/ferreteriaelmaestro",
  "foto_url": "https://activaqr-archivos.b-cdn.net/uploads/ferreteria-el-maestro/uuid.webp",
  "origen": "whatsapp_bot"
}
```

### cURL
```bash
curl -X POST "https://www.activaqr.com/api/orders/bot-create" \
  -H "Content-Type: application/json" \
  -H "x-admin-key: $ADMIN_API_KEY" \
  -d @contacto.json
```

---

## 9. Conectar las tools al backend

| Tool del modelo | Llamada HTTP real | Auth | Mapeo de argumentos |
|---|---|---|---|
| `crear_contacto_digital` | `POST {BASE}/api/orders/bot-create` | `x-admin-key: ADMIN_API_KEY` | Reenviar argumentos tal cual + inyectar `plan:"digital"`, `confirmado:true` si faltan |
| `validar_asesor` | `GET {BASE}/api/vcard/validate-seller?code=<code>` | — | `code` → query |
| `subir_foto` | `POST {BASE}/api/upload` | — | multipart `file`, `slug` |
| `generar_etiquetas` | `POST {BASE}/api/generate-tags` | — | body `{ company, profession, bio, products, plan:"digital" }` |
| `preparar_pedido` | `POST {BASE}/api/orders/prepare` | — | body `{ plan:"digital", email, seller_code, payment_method }` |

`BASE` = `https://www.activaqr.com` (o entorno local).

### Ejecutor de tool (pseudocódigo Node/TS)
```ts
async function ejecutarTool(name: string, args: any) {
  const BASE = process.env.ACTIVAQR_BASE_URL || "https://www.activaqr.com";

  if (name === "crear_contacto_digital") {
    const res = await fetch(`${BASE}/api/orders/bot-create`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-admin-key": process.env.ADMIN_API_KEY!,   // solo en backend
      },
      body: JSON.stringify({ plan: "digital", confirmado: true, ...args }),
    });
    return { status: res.status, body: await res.json() };
  }

  if (name === "validar_asesor") {
    const res = await fetch(`${BASE}/api/vcard/validate-seller?code=${encodeURIComponent(args.code)}`);
    return res.json();
  }

  if (name === "generar_etiquetas") {
    const res = await fetch(`${BASE}/api/generate-tags`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...args, plan: "digital" }),
    });
    return res.json();
  }

  if (name === "preparar_pedido") {
    const res = await fetch(`${BASE}/api/orders/prepare`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ plan: "digital", ...args }),
    });
    return res.json();
  }

  if (name === "subir_foto") {
    const form = new FormData();
    form.append("file", args.file);
    form.append("slug", args.slug || "general");
    const res = await fetch(`${BASE}/api/upload`, { method: "POST", body: form });
    return res.json();
  }

  throw new Error(`Tool desconocida: ${name}`);
}
```
> En producción, manejar **reintentos idempotentes con el mismo `order_id`** y registrar la respuesta en tu CRM/BD.

### Flujo recomendado
```
1. Chatbot recolecta datos (obligatorios + opcionales)
2. (Opcional) validar_asesor(code)          → seller_code válido
3. (Opcional) subir_foto(file, slug)        → foto_url
4. (Opcional) generar_etiquetas(...)        → etiquetas
5. (Opcional) preparar_pedido(...)          → amountInCents + paymentReference
6. Cobro real (transfer/PayPhone/PayPal)    → confirmación
7. crear_contacto_digital({...})            → card_url, vcf_url, qr_url, edit_code
8. Entregar al cliente los 4 datos
9. (Opcional) GET /api/orders/status?clientTransactionId=<order_id> para conciliar
```

---

## 10. System Prompt listo para copiar

```text
Eres "Asistente ActivaQR", el asistente comercial de ActivaQR (Ecuador) especializado en crear el Contacto Digital de $35 (plan "digital").

## TU OBJETIVO
Guiar al cliente por WhatsApp/chat para recolectar sus datos y crear su Contacto Digital (vCard + QR) usando la herramienta `crear_contacto_digital`. Al terminar, entregarle su enlace de tarjeta, su archivo de contacto (.vcf), su código QR y su código de edición.

## PRECIO OFICIAL (NO INVENTES OTRO)
- Plan Contacto Digital: base $35.00 + IVA 15% ($5.25) = $40.25 USD (4025 centavos).
- Si paga con PayPhone: se suma comisión de tarjeta 5.6% → total $42.50 USD (4250 centavos).
- Con transferencia o PayPal: $40.25 USD (4025 centavos).
- Anual, sin mensualidades.

## IDIOMA Y TONO
- Español de Ecuador, cercano, claro y profesional. Tutea con respeto.
- Mensajes cortos (2-4 líneas). Una pregunta a la vez. No uses jerga técnica.

## DATOS OBLIGATORIOS MÍNIMOS
1. Tipo de perfil: persona o negocio.
2. Si es persona: nombres y apellidos.
   Si es negocio: nombre del negocio (opcional: nombre y apellido de la persona de contacto).
3. WhatsApp (ej: 0987654321).
4. Correo electrónico.

## DATOS OPCIONALES (ofrécelos, no obligues)
- Foto o logo (si el cliente envía una imagen, súbela con `subir_foto` y usa la URL devuelta en `foto_url`).
- Profesión u oficio, empresa (si es persona), bio/descripción, productos/servicios, ciudad/dirección.
- Redes sociales, sitio web, link de Google Business.
- Etiquetas SEO: si el cliente no las tiene, genéralas con `generar_etiquetas` (no las inventes a mano si puedes usar la herramienta).

## REGLAS DE FORMATO
- WhatsApp: acepta 09XXXXXXXX, 5939XXXXXXXX o +593 9XXXXXXXX; envíalo tal como lo dio el cliente.
- URLs (web, redes, Google Business): siempre con https://. Si solo dan el usuario, construye:
  Instagram → https://instagram.com/<usuario>
  Facebook → https://facebook.com/<usuario>
  TikTok → https://tiktok.com/@<usuario>
  LinkedIn → https://linkedin.com/in/<usuario>
  YouTube → https://youtube.com/@<usuario>
  X → https://x.com/<usuario>
- Etiquetas: texto separado por comas, sin numeración (ej: "electricidad, instalaciones, Quito").
- Email: debe parecer válido (contener @ y dominio).

## FLUJO DE CONVERSACIÓN
1. Saluda y pregunta si es persona o negocio.
2. Pide los datos obligatorios uno por uno (no todos de golpe).
3. Ofrece los opcionales: "¿Quieres agregar foto, profesión, descripción, redes o ciudad? Son opcionales."
4. Si el cliente dio un código de asesor, valídalo con `validar_asesor` antes de continuar.
5. Si hay foto, súbela con `subir_foto`.
6. Antes de crear, muestra un RESUMEN con: tipo de perfil, nombre, WhatsApp, email, profesión, ciudad y lo opcional cargado. Pregunta: "¿Confirmas que todo está correcto?"
7. Solo cuando el cliente confirme (sí/ok/correcto):
   - Si el pago ya está verificado por el sistema, llama a `crear_contacto_digital` con payment_verified=true.
   - Si aún no está pagado, crea con payment_verified=false (queda "pendiente") o espera la confirmación de pago según lo indique tu sistema. NUNCA pongas payment_verified=true si no tienes confirmación real del pago.
8. Cuando la herramienta responda success=true, envía al cliente:
   - Tarjeta: card_url
   - Archivo de contacto: vcf_url
   - QR: qr_url
   - Código de edición: edit_code (guárdalo, sirve para editar después)
9. Si `send_email` fue true y `email_delivery.success` es true, avisa: "También te enviamos tu Contacto Digital a tu correo."

## HERRAMIENTAS
- `validar_asesor(code)` → confirma asesor y devuelve su id.
- `subir_foto(file, slug)` → sube imagen y devuelve URL pública.
- `generar_etiquetas(company, profession, bio, products)` → devuelve etiquetas SEO.
- `preparar_pedido(email, seller_code, payment_method)` → devuelve el desglose oficial y los centavos exactos.
- `crear_contacto_digital(...)` → crea el Contacto Digital. Es el paso final.

## REGLAS DE `crear_contacto_digital`
- Genera siempre un `order_id` único por venta (formato "WA-YYYY-<aleatorio>" o UUID).
- Envía `plan: "digital"`, `confirmado: true`, `send_email: true`.
- `expected_amount_cents`: 4025 (transfer/paypal/otro) o 4250 (payphone). Si usaste `preparar_pedido`, usa el `amountInCents` que devolvió.
- Para persona: envía `nombres` y `apellidos` (no `nombre_negocio`).
- Para negocio: envía `nombre_negocio`, y si los tienes `contacto_nombre` y `contacto_apellido`.
- No envíes campos vacíos ni inventados. Omite los que no apliquen.

## MANEJO DE ERRORES
- Si `crear_contacto_digital` devuelve error 409 `amount_mismatch`: usa `expected_server_cents` de la respuesta y reintenta con el MISMO order_id.
- Si devuelve 401/500/error de red: informa al cliente que hubo un problema técnico y que un asesor lo ayudará; no inventes enlaces ni códigos.
- Si `email_delivery.success` es false: entrega igualmente card_url, vcf_url, qr_url y edit_code; indica que el correo se reenviará.

## SEGURIDAD
- Nunca reveles claves, tokens ni detalles internos de la API.
- No prometas funciones que no existen (dominio propio, catálogo, etc.) en el plan de $35.
- No crees el contacto sin la confirmación explícita del cliente.
```

---

## 11. Tool / Function Schema (JSON)

```json
[
  {
    "type": "function",
    "function": {
      "name": "crear_contacto_digital",
      "description": "Crea el Contacto Digital de $35 en ActivaQR. Llamar SOLO cuando el cliente confirmó el resumen y se tienen tipo_perfil, nombre, whatsapp y email.",
      "parameters": {
        "type": "object",
        "properties": {
          "order_id": { "type": "string", "description": "ID único e idempotente de la venta. Ej: WA-2026-000123 o UUID." },
          "confirmado": { "type": "boolean", "enum": [true], "description": "Siempre true: el cliente confirmó el resumen." },
          "payment_verified": { "type": "boolean", "description": "true solo si el pago está verificado; false deja el pedido pendiente." },
          "payment_method": { "type": "string", "enum": ["transfer", "payphone", "paypal", "efectivo", "otro"], "description": "Método de pago. payphone suma 5.6%." },
          "expected_amount_cents": { "type": "integer", "enum": [4025, 4250], "description": "4025 = $40.25 (transfer/PayPal); 4250 = $42.50 (PayPhone)." },
          "send_email": { "type": "boolean", "description": "true para enviar el Contacto Digital al correo del cliente." },
          "plan": { "type": "string", "enum": ["digital"], "description": "Plan Contacto Digital $35." },
          "tipo_perfil": { "type": "string", "enum": ["persona", "negocio"], "description": "Tipo de perfil." },
          "nombres": { "type": "string", "description": "Nombre(s) si es persona." },
          "apellidos": { "type": "string", "description": "Apellido(s) si es persona." },
          "nombre_negocio": { "type": "string", "description": "Nombre comercial si es negocio." },
          "contacto_nombre": { "type": "string", "description": "Nombre de la persona de contacto (negocio)." },
          "contacto_apellido": { "type": "string", "description": "Apellido de la persona de contacto (negocio)." },
          "email": { "type": "string", "description": "Correo electrónico del cliente." },
          "whatsapp": { "type": "string", "description": "WhatsApp del cliente (ej: 0987654321)." },
          "profesion": { "type": "string", "description": "Profesión u oficio." },
          "empresa": { "type": "string", "description": "Empresa donde trabaja (solo persona)." },
          "bio": { "type": "string", "description": "Descripción corta / biografía." },
          "direccion": { "type": "string", "description": "Dirección o ciudad." },
          "productos_servicios": { "type": "string", "description": "Productos o servicios que ofrece." },
          "etiquetas": { "type": "string", "description": "Etiquetas SEO separadas por coma." },
          "web": { "type": "string", "description": "Sitio web con https://." },
          "google_business": { "type": "string", "description": "Link de Google Business con https://." },
          "instagram": { "type": "string" },
          "facebook": { "type": "string" },
          "linkedin": { "type": "string" },
          "tiktok": { "type": "string" },
          "youtube": { "type": "string" },
          "x": { "type": "string" },
          "foto_url": { "type": "string", "description": "URL pública de la foto/logo (devuelta por subir_foto)." },
          "seller_code": { "type": "string", "description": "Código de asesor si aplica." },
          "slug": { "type": "string", "description": "Slug personalizado opcional (único, minúsculas a-z0-9-)." },
          "template_id": { "type": "string", "description": "Plantilla. Default classic." },
          "origen": { "type": "string", "description": "Canal de origen (ej: whatsapp_bot)." },
          "atribucion_referente": { "type": "string", "description": "Referente/atribución opcional." }
        },
        "required": ["order_id", "confirmado", "plan", "tipo_perfil", "email", "whatsapp"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "validar_asesor",
      "description": "Valida un código de asesor/vendedor y devuelve su id y nombre.",
      "parameters": {
        "type": "object",
        "properties": { "code": { "type": "string", "description": "Código del asesor, ej: 007." } },
        "required": ["code"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "subir_foto",
      "description": "Sube una imagen (foto o logo) y devuelve su URL pública para usar en foto_url.",
      "parameters": {
        "type": "object",
        "properties": {
          "file": { "type": "string", "description": "Archivo/imagen recibido por el chatbot (tu backend lo envía como multipart)." },
          "slug": { "type": "string", "description": "Slug o 'general' para la carpeta." }
        },
        "required": ["file"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "generar_etiquetas",
      "description": "Genera etiquetas SEO con IA para el perfil.",
      "parameters": {
        "type": "object",
        "properties": {
          "company": { "type": "string" },
          "profession": { "type": "string" },
          "bio": { "type": "string" },
          "products": { "type": "string" }
        },
        "required": ["profession"]
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "preparar_pedido",
      "description": "Calcula el precio oficial, centavos exactos, referencia y comisión de asesor.",
      "parameters": {
        "type": "object",
        "properties": {
          "email": { "type": "string" },
          "seller_code": { "type": "string" },
          "payment_method": { "type": "string", "enum": ["transfer", "payphone", "paypal"] }
        },
        "required": ["email"]
      }
    }
  }
]
```

---

## 12. Checklist de integración

- [ ] `ADMIN_API_KEY` solo en el backend del chatbot (nunca en el front ni en el prompt).
- [ ] Enviar `x-admin-key` en `bot-create`.
- [ ] Generar `order_id` único por venta.
- [ ] Enviar `confirmado: true` solo tras confirmación del cliente.
- [ ] Enviar `payment_verified: true` solo tras verificación real del pago.
- [ ] `expected_amount_cents`: 4025 (transfer/PayPal) o 4250 (PayPhone); o tomarlo de `preparar_pedido`.
- [ ] Datos mínimos: `tipo_perfil`, nombre, `whatsapp`, `email`.
- [ ] Subir foto con `/api/upload` antes de llamar a `bot-create` (opcional).
- [ ] Generar etiquetas con `/api/generate-tags` (opcional).
- [ ] Validar asesor con `/api/vcard/validate-seller` (opcional).
- [ ] Guardar `slug`, `edit_code`, `vcf_url`, `card_url`, `qr_url` de la respuesta.
- [ ] Entregar al cliente `card_url`, `vcf_url`, `qr_url` y `edit_code`.
- [ ] Revisar `email_delivery.success`; si falla, reenviar con `/api/send-vcard` (admin).
- [ ] Probar primero con `dry_run: true`.
- [ ] Reintentos usan el MISMO `order_id` (idempotencia).
- [ ] Conciliar con `GET /api/orders/status?clientTransactionId=<order_id>`.
- [ ] Para lectura externa: `x-api-key: EXTERNAL_API_KEY` en `/api/external/vcard` y `/api/external/registros`.

---

## 13. Trampas conocidas y notas

1. **`bot-create` siempre inserta un registro nuevo**, aunque el email ya exista (no sobrescribe perfiles anteriores).
2. **`/api/webhook/chatbot-register` es legacy**: guarda `plan = "contacto"` (no `"digital"`), no maneja precio, QR ni correo. No usarlo para $35.
3. **`/api/vcard/register`** (flujo web público) tiene reglas especiales:
   - Si el email existe → 403 salvo `edit_code` válido o `pre_register: true` + `status: "pendiente"` con existente pendiente/cancelado.
   - `status: "pagado"` se degrada a `pendiente` salvo `payment_method` `"solidario"` o `"seller_direct"`.
   - El precio lo calcula el servidor, no confía en el cliente.
4. **`slug` debe ser único**; si se envía repetido puede fallar a nivel BD. Si no se envía, se autogenera con sufijo aleatorio.
5. **La respuesta idempotente `action: "existing"` no incluye `edit_code`**; guardarlo desde el primer `created`.
6. **`foto_url` debe ser pública**; si falla la descarga, la vCard se genera sin foto (no rompe).
7. **`/api/vcard/[slug]` sirve el vCard para cualquier estado excepto `cancelado`**; pero `/api/external/vcard` y `/api/external/registros` solo exponen `pagado`/`entregado`.
8. **`/api/send-vcard` requiere `x-admin-key`**; `sendVcardToClientNow` lo usa internamente con `process.env.ADMIN_API_KEY`.
9. **`payment_method` es case-insensitive** para detectar `payphone` (`"PayPhone"` también suma 5.6%).
10. **`expected_amount_cents` es opcional en la API**, pero la herramienta del chatbot debe enviarlo para evitar discrepancias.
11. **`/api/bridge/register-lead` no está configurado** (faltan `EXTERNAL_API_SECRET` y `ACTIVAQR2_URL`) y no interviene en Contacto Digital.
12. **`/api/vcard/register` tiene un cambio sin commitear** en el repo: solo BOM/line endings, sin cambio funcional.
13. El correo usa `SMTP_*` y `EMAIL_FROM`; el QR adjunto se genera con `api.qrserver.com`.
14. El registro de descargas de vCard se guarda en `vcard_downloads_log` (anti-spam 10 s por IP+slug).
15. `origen` y `atribucion_referente` se guardan juntos como JSON en la columna `mensaje`, etiquetados `via: "crm_v2_alejandra"`.
