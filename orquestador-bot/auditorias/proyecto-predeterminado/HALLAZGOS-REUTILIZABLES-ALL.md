# Hallazgos reutilizables para ALL — Contraste con la hipótesis multiempresa/multiproducto

- **Fecha:** 2026-12-25
- **Estado:** Insumo de investigación (**NO** es arquitectura aprobada).
- **Relacionados:**
  - [AUDITORIA-INTEGRACIONES.md](./AUDITORIA-INTEGRACIONES.md)
  - [MAPA-RECEPCION-Y-RESPUESTA.md](./MAPA-RECEPCION-Y-RESPUESTA.md)
  - [HIPOTESIS-ARQUITECTURA-MULTIEMPRESA-MULTIPRODUCTO.md](../ALL/HIPOTESIS-ARQUITECTURA-MULTIEMPRESA-MULTIPRODUCTO.md)

---

## 1. Matriz de contraste: qué existe, qué se aprende y qué debemos diseñar nuevo

| Aspecto | Ya implementado en `Proyecto predeterminado` | Qué reutilizamos como aprendizaje en ALL | Qué debemos diseñar de cero para ALL | Todavía NO demostrado |
|---|---|---|---|---|
| **Webhooks durables** | `POST /api/webhooks/zernio` con HMAC `timingSafeEqual`, techo `256 KB`, falla cerrada y persistencia en `webhook_events` antes del HTTP `200`. | **Adoptar este patrón exacto** en el módulo de Inputs de ALL: persistir crudo + ACK rápido + worker asíncrono + `recuperarCola()`. | Hacer el endpoint parametrizable por conexión (`/webhooks/{provider}/{connection_id}` o lookup por `account_id`) con secreto HMAC **por conexión**. | Comportamiento bajo picos altos de tráfico y PostgreSQL multi-worker. |
| **Webhook + polling de respaldo** | Worker (4 s) + polling (10 min / 5 min) compartiendo deduplicación global `external_id`. | Usar polling como reconciliación opcional si el proveedor lo soporta, siempre con la misma clave de idempotencia global. | Definir si los proveedores futuros (Meta Cloud API, Evolution, Zernio) habilitan polling o solo webhook. | — |
| **Deduplicación y anti-bucle** | Marcas `igc:`, `igr:`, `igt:`, `dm:`, `dmr:`, `dmt:`; 4 aliases de `isOwnAccount`; `esEcoPropio`; frenos `demasiadasAutomaticas` y `publicacionDesbocada`. | **Imprescindible adoptar en ALL** desde el primer canal real para evitar respuestas dobles y bucles de autopublicación. | Parametrizar las cuentas propias (`own_handles` / `own_ids`) dentro de cada `input_connection`, nunca en código fijo. | — |
| **Normalización defensiva** | `pickText()`, `dig()`, `normalizarComentario()`, `normalizarMensaje()` tolerantes a payloads anidados y planos. | Cada adaptador de proveedor debe producir un único contrato interno **`NormalizedInboundEvent`** conservando `provider`, `channel`, `connection_id`, `account_id`, `origin_ref` y `raw_payload`. | Incluir campos explícitos de origen comercial (`post_id`, `ad_id`, `campaign_id`, `automation_id`, `referral`) cuando existan. | Si Zernio entrega `ad_id`/`referral` en campañas pagadas de IG/FB. |
| **Respuesta por conexión de origen** | `MultiZernio._clientFor({ platform, accountId })` + preservación de `account_id` en el payload de `agent_actions` + `idempotency-key` en DMs. | **Regla dura para ALL:** el evento de salida siempre debe apuntar a la **misma `input_connection_id`** que originó el mensaje. | Reemplazar el router fijo de 2 cuentas (`primary`/`facebook`) por un registro dinámico de N `input_connections` en BD con credenciales cifradas/referenciadas. | — |
| **Identidad entre canales** | `lead_identities` por `(platform, platform_user_id)` une comentarios y DMs sin fusionar por nombre visible. | Mantener tabla de identidades separada del expediente y **nunca fusionar personas por nombre parecido**. | Añadir `company_id` obligatorio (las identidades de una empresa no se mezclan con otra) y soportar que **un mismo contacto tenga expedientes distintos por producto**. | — |
| **Diferenciación de productos en una misma cuenta** | `resolvePostProperty()` (polling) + `LIKE %post_id%` + regex en `chat.mjs` para `pucara-casa` vs `pucara-finca`. | **Aprendizaje clave (y advertencia):** el problema real **sí ocurre** (misma cuenta con 2 productos). Pero resolverlo con regex dispersas y `LIKE` **no escala** y hoy falla en la rama de webhook. | Diseñar la jerarquía formal **`Proveedor → Canal → Conexión → Origen → Producto`**, y evaluar un **Razonador de Empresa** ligero (ver Sección 2). | Precisión real de desambiguación con LLM vs metadata de campaña en casos ambiguos. |

---

## 2. Replanteamiento de la hipótesis de ALL (4 piezas + Razonador de Empresa)

Con la evidencia combinada de **Gato (`orminorth`)** y **`Proyecto predeterminado`**, la hipótesis inicial se afina en **dos ideas clave** (aún en estudio, **no aprobadas**):

### 2.1 Separar 4 conceptos que no son lo mismo
1. **Empresa (`company` / tenant):** identidad, responsables, permisos, propiedad de los datos y cuentas propias.
2. **Plantilla de producto (`product_template`):** configuración inicial reutilizable (ej. *"asistente comercial con captura progresiva"*). No es una instancia viva ni almacena datos de clientes.
3. **Instancia de producto (`product`):** creada desde una plantilla; tiene su propio conocimiento, preguntas, videos, reglas, tono, expedientes y datos aislados (ej. *ActivaQR — Contacto Digital* vs *ActivaQR — Catálogo \$200*).
4. **Conexión de entrada (`input_connection`):** cuenta, perfil o número específico de un proveedor (`Zernio`, `WhatsApp Cloud API`, `Evolution`, `Widget`).

### 2.2 El rol del **Razonador de Empresa** (propuesta de César)
Cuando una misma cuenta de una empresa recibe tráfico de **dos productos distintos** (ej. *Contacto Digital* y *Catálogo \$200* dentro de **ActivaQR**, o *Casa Pucará* y *Aroma de Montaña* dentro del mismo perfil):

1. **Primero intenta resolución determinística por origen** (sin adivinar):
   - `Proveedor → Canal → Conexión → Origen (post_id / ad_id / campaign_id / automation_id) → product_id`.
2. **Si el origen no determina el producto de forma inequívoca** (ej. un DM orgánico a la cuenta general de ActivaQR):
   - Entra un **Razonador de Empresa ligero** que conoce *solo* quién es la empresa y qué productos activos tiene (resumen breve, no carga todo el conocimiento de todos los productos).
   - Evalúa el mensaje y el contexto de la conversación:
     - Si identifica el producto con confianza alta → enruta al motor del producto correspondiente.
     - Si sigue ambiguo (ej. *"quiero un código QR"* cuando la empresa vende dos líneas con QR) → **pide aclaración breve** antes de responder con precios o prometer funciones. **No inventa ni mezcla productos.**
3. **La respuesta siempre sale por la misma `input_connection_id`** por la que entró el mensaje.

---

## 3. Respuestas de César y requisitos adicionales descubiertos (2026-12-25)

1. **Payloads de anuncios en Zernio (`referral`, `ad_id`, `campaign_id`):**
   - César aún **no** ha ejecutado campañas pagadas, por lo que queda **no verificado**. Debe investigarse con documentación oficial de Zernio cuando se planifiquen campañas.
   - *Dato comercial reportado por César (verificar vigencia antes de producción):* WhatsApp suele ofrecer ventana gratuita de 7 días en campañas / IG y Messenger suelen ser gratuitos / Zernio reporta cuota de 10.000 mensajes salientes y \$1 por cada 10.000 adicionales.
2. **Publicaciones hechas fuera del bot y pérdida de hilos en comentarios (lección real de Make.com):**
   - Cuando llega un comentario sobre un post (aunque se haya publicado manualmente fuera del sistema), el adaptador de entrada debe intentar adjuntar:
     - **El texto/caption del post** para que el Razonador de Empresa entienda de qué trata.
     - **El hilo completo de respuestas anidadas (sub-comentarios)** bajo el comentario raíz, para evitar el fallo sufrido antes con Make.com (donde el bot respondía el primer comentario pero dejaba de responder cuando el usuario contestaba debajo de esa respuesta).
3. **Un mismo contacto con múltiples expedientes de producto (confirmado por César):**
   - Una misma persona (`contact` a nivel `company_id`) **comparte identidad de empresa**, pero mantiene **expedientes independientes por producto** (`1 contacto → N expedientes de producto`, sin mezclar datos, reglas ni conocimiento).
   - *Motivo comercial:* estrategia de entrada posicionando un solo producto (*Contacto Digital*) para que los mismos usuarios vayan descubriendo otros productos (*Catálogo \$200*, etc.) dentro del mismo canal.
4. **Pendientes que siguen abiertos:**
   - Nivel de autonomía por conexión/producto (automático vs tarjeta de aprobación).
   - Investigación oficial de Zernio sobre precios vigentes, ventanas de mensajería y soporte de `referral`/`ad_id`/hilos de comentarios anidados.
   - Completar las fuentes 3 (**skill de bases de datos de Horminor**) y 4 (**RAG de ActivaQR**) antes de la síntesis arquitectónica final de ALL.
