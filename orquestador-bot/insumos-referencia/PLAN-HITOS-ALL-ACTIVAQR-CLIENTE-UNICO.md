# Plan por hitos · Integración ALL ↔ ActivaQR · cliente único

31 de diciembre de 2026 · Propuesta para revisión de César. Sustituye el enfoque de completar `registraya_cd_product_dossiers`: se elimina la ficha separada y la conversación actualiza directamente la fila del cliente. No autoriza cambios de código ni escrituras en producción.

## Decisión de ampliación

**Ampliar `registraya_cd_contacts` agregando columnas nuevas.** No se reutilizará `metadata`, `external_ref`, `display_name` ni ninguna otra columna existente para un significado distinto. Las columnas actuales conservan su propósito y las nuevas se crean específicamente para el perfil de Contacto Digital. `ocupacion` será una columna nueva; al emitir la tarjeta se mapeará a `profesion`, campo que ActivaQR ya utiliza. Todo queda documentado en la migración y en el contrato.

## Hito 1 · Contrato iniciado

Primer entregable: solicitud a Abel de una migración aditiva y un contrato de actualización parcial. Columnas nuevas propuestas, todas nullable y sin alterar las existentes:

- Identidad/perfil: `tipo_perfil`, `nombre`, `nombres`, `apellidos`, `nombre_negocio`, `empresa`, `ocupacion`, `cargo`, `ciudad`.
- Contacto: `whatsapp`, `email`, `direccion`, `web`.
- Contenido: `bio`, `productos_servicios`, `etiquetas`, `google_business`, `instagram`, `facebook`, `linkedin`, `tiktok`, `youtube`, `x`, `menu_digital`, `foto_url`.
- Relación con emisión: `card_reference`, `vcard_registro_id`.

Contrato solicitado:

1. `PATCH /api/bibliotecario/v1/contacts/{id}` con `company_id`, `product_id` y solo los campos que cambian. Devuelve el contacto completo actualizado. No exige enviar toda la fila ni testigos/fichas.
2. `GET /api/bibliotecario/v1/conversations/{id}` devuelve el contacto con todos los campos nuevos.
3. `card_reference` se valida/reserva para ese contacto; si está ocupado, `409`. `bot-create` con `contact_id` usa esa referencia como `slug` sin cambiarla.
4. `bot-create` acepta `contact_id`, toma los datos vigentes de la fila y mapea `ocupacion` → `profesion`. No se escribe en `registraya_vcard_registros` antes del pago verificado.
5. `registraya_cd_product_dossiers`, `registraya_cd_correction_witnesses` y `registraya_cd_card_email_choices` salen del flujo de ALL. No se borran físicamente en esta primera migración para no afectar dependencias desconocidas; se limpiarán después de validar.
6. Abel actualiza contrato/OpenAPI y ejecuta sus pruebas de compatibilidad antes de aplicar la migración en producción.

### Preparación local del Hito 1

`tmp/h1_cliente_unico_test.py` contiene la prueba sintética. Por defecto ejecuta `dry-run` sin red. Para la prueba real exige `--execute`, `H1_ALLOW_PROD_TEST=YES`, `H1_RUN_ID` y credenciales en variables de entorno; nunca lee `.env` ni imprime claves.

La prueba cubre conversación, turno, mensajes y mostrado, actualización parcial en dos pasos, relectura, reserva de `card_reference`, pago de transferencia, espera de confirmación administrativa, emisión por `contact_id`, VCF (`BEGIN:VCARD`), página de tarjeta y repetición `existing` con `edit_code`. La evidencia se sanea y no guarda `edit_code`, tokens ni enlaces privados.

Dry-run verificado el 31-dic-2026 con `H1_RUN_ID=H1-PREP-001`: `DRY_RUN_OK`, cero solicitudes y cero modificaciones. La ejecución real sigue bloqueada hasta que Abel confirme el nuevo contrato.

### Resultado de la ejecución real · runId H1-2E2D9EF-001

- Commit de Abel: `2e2d9ef`. Columnas nuevas verificadas en `registraya_cd_contacts` por `information_schema`.
- Fase de conversación ejecutada contra el contenedor de producción por loopback y fase completa repetida por la URL pública `https://activaqr.com`.
- Contacto sintético `6472fb8a-ad76-4480-b8bc-684adf11658c`; conversación `8c0636bb-d18b-45be-a05f-565fa786b1f`; turno `6944d6f5-2542-42e2-b181-1054910ca4f0`. Se comprobó en MySQL la fila del cliente, conversación, turno cerrado y dos mensajes mostrados.
- `PATCH` parcial conservó los campos omitidos, actualizó nombre/ocupación/contacto/redes y reservó `card_reference=test-all-h1-2e2d9ef-001-cliente`.
- Transferencia sintética `TEST-ALL-H1-2E2D9EF-001-ORDER-001`: confirmación administrativa **simulada** para la prueba, `verified:true`, 4025 USD. No hubo dinero real.
- `bot-create` con `contact_id`: `action:"created"`, slug igual a `card_reference`, `pagado`, `plan:"digital"`, `edit_code` presente, `vcard_registro_id=8dc8007e-eb1e-4a4d-b1a4-a076b2879f46`. Repetición: `action:"existing"`, mismo registro y `edit_code`.
- `vcf_url` respondió 200 con `BEGIN:VCARD`/`END:VCARD`; el contenido incluye nombre, ocupación `Electricista`, teléfono, correo e Instagram. `card_url` respondió 200. `auto_email_sent=0`.
- MySQL confirmó `registraya_cd_product_dossiers=0` y `registraya_cd_card_email_choices=0` para la referencia de prueba: la ficha quedó fuera del flujo.
- Evidencia saneada local: `tmp/h1-evidence-H1-2E2D9EF-001.json` y `tmp/h1-conversation-evidence-H1-2E2D9EF-001.json`.
- Hallazgo Cloudflare: el `User-Agent` por defecto de Python `urllib` fue bloqueado con `403 1010`. Con `User-Agent: ALL-H1-Integration-Test/1.0` y `python-httpx/0.28.1`, la API pública respondió `401` sin clave como se espera. El adaptador de ALL debe fijar un `User-Agent` identificable o Abel debe habilitar el tráfico servidor-a-servidor.
- H1 quedó validado funcionalmente por César al indicar «Vamos al hito 2» y aportar la captura de la vCard. Pendiente solo la limpieza de Abel del prefijo `TEST-ALL-H1-2E2D9EF-001-`.

### Resultado de la ejecución de H2 · runId H2-2E2D9EF-001

- Una pasada controlada del script corrigido terminó `H2_OK`. No se invocó el bot ni el LLM, no hubo WhatsApp, pagos ni `bot-create`, y no se modificaron prompts ni archivos de aplicación.
- Conversación repetida conservó el mismo `id`; turno repetido conservó `id`; `PATCH` de estado repetido devolvió `repeated`.
- El conflicto de turno se comprobó variando `metadata` (el `state` es mutable) y el conflicto de mensaje variando `raw_text`: ambos devolvieron `409 conflict`.
- Un mensaje de assistant con `shown:false` quedó fuera de `only_displayed` y apareció después de confirmar `shown:true`.
- La recarga simulada conservó un turno y no duplicó las claves de mensajes de la ejecución. La paginación comprobada fue `page=1`, `limit=1`, con `has_more:true`; no se recorrieron todas las páginas ni se hizo una recarga real de navegador.
- Conteos finales: 1 turno, 4 mensajes, 4 mostrados. Los cuatro mensajes incluyen los de ejecuciones parciales anteriores; la repetición final no los duplicó.
- Evidencia saneada: `tmp/h2-evidence-H2-2E2D9EF-001.json`. H2 queda **validado funcionalmente por César** al indicar «listo avancemos a los siguientes hitos»; limpieza de Abel confirmada posteriormente.

### H3 · Pagos robustos

- César indicó «listo avancemos a los siguientes hitos»: H2 queda validado funcionalmente. Abel confirmó después la limpieza de H1/H2 (`0` filas en `registraya_cd_*`) y dejó viva únicamente la orden H3 necesaria para las comprobaciones.
- **H3.1 transferencia verificada:** Abel confirmó administrativamente `TEST-ALL-H3-2E2D9EF-001-ORDER-001`. ALL comprobó `verified:true`, repetición con mismo `order_id`, proveedor `transfer`, importe 4025 centavos USD y conservación del estado. Evidencia: `tmp/h3-transfer-evidence-H3-2E2D9EF-001.json`. No hubo emisión.
- **H3.2 PayPal bloqueado:** `NEXT_PUBLIC_PAYPAL_CLIENT_ID` + `PAYPAL_SECRET` no autentican contra `api-m.sandbox.paypal.com` (`401 invalid_client`), pero sí contra `api-m.paypal.com` (`200`). Por tanto, las credenciales configuradas son **live**, no sandbox. No se creó ninguna orden PayPal ni se inició sesión en una cuenta. Se requiere que Abel configure credenciales sandbox y confirme el cambio.
- **H3.3 PayPhone bloqueado en confirmación:** se creó `TEST-ALL-H3-2E2D9EF-001-PAYPHONE-001` por 4250 centavos USD. La página mostró `(TEST) USD 42.50`. El proceso devolvió transacción `95404909` y `clientTransactionId=pp_4187bc26c9d9_ff8abdbf`; ActivaQR respondió `402 payment_pending` con «La transacción no existe». Una reconfirmación controlada de la misma transacción tras 15 segundos dio el mismo resultado. `payments/status` sigue `verified:false`. Los tokens/store de servidor y navegador coinciden, sin exponer valores. Evidencia: `tmp/h3-payphone-failure-H3-2E2D9EF-001.json`. No hubo segundo pago ni emisión.
- H3 queda **en curso con bloqueos externos**, sin cierre. PayPal requiere credenciales sandbox; PayPhone requiere revisión de Abel. La prueba puntual de transferencia con comprobante y entrega fue solicitada por César; no cierra H4.
- **H3.4 transferencia con comprobante:** se creó `TEST-ALL-H3-2E2D9EF-001-TRANSFER-IMG-002` con el correo de prueba autorizado. Se subió un PNG marcado «COMPROBANTE SINTÉTICO / NO ES UNA TRANSFERENCIA REAL». La página confirmó «Comprobante enviado», pero `payments/status` siguió `verified:false`: la subida no verifica automáticamente. Se aplicó confirmación administrativa **simulada** para probar la entrega, sin dinero real.
- Tras la confirmación simulada, `bot-create` con `send_email:true` al correo de prueba autorizado creó la vCard y los QR. `vcf_url`, `card_url`, `qr_url` y `qr_whatsapp_url` respondieron 200; el VCF contiene `BEGIN:VCARD`/`END:VCARD`. **`email_delivery.success:false`**, con `error:"fetch failed"`. El log muestra `[vcard-delivery] ... TypeError: fetch failed`, causa `ERR_SSL_WRONG_VERSION_NUMBER`. Existen variables SMTP; `SMTP_PORT=465` y `SMTP_SECURE=true`, combinación habitual de TLS implícito, por lo que no se atribuye el fallo al puerto. Evidencia: `tmp/h3-transfer-delivery-H3-2E2D9EF-001.json`. No se repitió la emisión ni se envió WhatsApp.
- Informe completo para Abel: `orquestador-bot/insumos-referencia/INFORME-ABEL-H3-PAGOS-2026-12-31.md`.
- César precisó que PayPhone lo debe arreglar Abel y pidió continuar con transferencias y PayPal. PayPal sigue bloqueado porque las credenciales configuradas autentican contra live, no sandbox. No se crea orden PayPal.

### Resolución y verificación conjunta · commit 0f8a94a

- Abel reportó commit `0f8a94a`: transferencia y correo corregidos, PayPal sandbox dedicado y confirmación PayPhone corregida. También reportó limpieza de todos los datos anteriores `TEST-ALL-H1/H2/H3-2E2D9EF-001-`.
- **PayPhone verificado:** nueva orden `TEST-ALL-H3-0F8A94A-001-PAYPHONE-001`, 4250 centavos USD. La Cajita mostró `(TEST) USD 42.50`, el pago terminó con «¡Pago aceptado!» y `payments/status` devolvió `verified:true`. Transacción `95406617`. Evidencia: `tmp/h3-payphone-status-H3-0F8A94A-001.json`.
- **PayPal sandbox verificado:** orden `TEST-ALL-H3-0F8A94A-001-PAYPAL-001` en `https://sandbox.activaqr.178.238.238.158.sslip.io`, 4025 centavos USD. La aprobación con cuenta Personal sandbox terminó con «¡Pago aceptado!» y `verified:true`. `bot-create` con `send_email:false` creó la vCard `cliente-prueba-all-2ba2`; `vcf_url`, `card_url`, `qr_url` y `qr_whatsapp_url` respondieron 200. Evidencias: `tmp/h3-paypal-status-H3-0F8A94A-001.json` y `tmp/h3-paypal-emit-H3-0F8A94A-001.json`. No se usó PayPal live.
- **Transferencia:** H3.1 quedó verificada. Abel reporta corregido el envío de correo con `POST /api/admin/registros/resend-email` y `auto_email_sent=1`; ALL no revalidó ese endpoint porque Abel eliminó la vCard de prueba anterior.
- H3 queda **verificado técnicamente, pendiente de validación de César**. No se avanza a H4. Limpieza pendiente del nuevo prefijo `TEST-ALL-H3-0F8A94A-001-`.
- César confirmó H3 y autorizó avanzar con todos los hitos. H3 queda **validado funcionalmente y cerrado**, con limpieza del nuevo prefijo pendiente de Abel.

## H4 · Emisión y edición sin correo

- Se reutilizó la vCard de prueba `cliente-prueba-all-bbho` y se comprobó `action:"existing"`, mismo `id`, slug y `edit_code`.
- `vcf_url`, `card_url`, `qr_url` y `qr_whatsapp_url` respondieron 200; el VCF contiene `BEGIN:VCARD`/`END:VCARD`.
- `POST /api/edit/validate-code` y `POST /api/edit/update` funcionaron; el campo de edición se llama `profession` en esa API. Se actualizó a `Electricista H4` y se releyó.
- No se probó correo ni reenvío: es responsabilidad de ActivaQR y César pidió no bloquear el flujo por ese tema. Evidencia: `tmp/h4-emision-edicion-H4-0F8A94A-001.json`.

## H5 · Historial de solicitudes de vCard

- `POST /api/bibliotecario/vcard-requests` creó una solicitud con `TEST-ALL-H5-0F8A94A-001-MSG-001`; repetición `repeated` con mismo `id` y contenido incompatible → `409 conflict`.
- Intentos `accepted` → `delivered`; repetición `repeated` y conflicto `409`. Historial con `include_attempts=true` devolvió la solicitud, dos intentos y paginación correcta.
- Evidencia: `tmp/h5-vcard-requests-H5-0F8A94A-001.json`.

## H6 · Adaptador único en ALL

- Se creó `apps/api/app/activaqr_adapter.py` como cliente único de pagos, emisión, Bibliotecario y `vcard-requests`.
- `apps/api/app/public_chat.py` y `apps/api/app/checkout.py` usan ese adaptador. Se eliminó la creación por rutas separadas `payments/{method}/create`; ahora ambos usan `payments/chat/create`.
- Se corrigió la validación de transferencia verificada: ya no exige `provider_transaction_id` (puede ser `null` tras confirmación administrativa). PayPal/PayPhone sí lo exigen.
- Se conserva la compuerta de seguridad: `GATEWAY=None` mantiene desactivados los cobros/emisión del laboratorio; no se activó producción.
- Se corrigió el contrato de extras: `payments/chat/create` ya no recibe campos adicionales; los extras se envían únicamente en `bot-create`. Se eliminó el uso de `ACTIVAQR_CHAT_EXTRAS_ENABLED` del flujo de pago.
- Pruebas: `tmp/h6_adapter_test.py` (`H6_ADAPTER_OK`), smoke contra sandbox y regresión `scripts/prueba-ficha-humana-local.ps1` completa. Evidencia: `tmp/h6-adapter-resultados.json`.
- H6 queda **implementado y verificado técnicamente, pendiente de validación personal de César**. No se modificaron prompts, widget, base de datos ni configuración de despliegue.
- Abel confirmó limpieza de los prefijos H3–H6 y cierre técnico por su parte. H4–H6 quedan pendientes de validación de César.
- Informe para Abel de H4–H6: `orquestador-bot/insumos-referencia/INFORME-ABEL-H4-H6-FLUJO-2026-12-31.md`.

## Hito 0 · Inspección read-only del VPS · completado

Excepción puntual de César para inspección de solo lectura. Se identificó el servicio MySQL del VPS y la base `activaqr_prod` (MySQL 8.0.46). No se leyeron `.env`, credenciales, filas de clientes ni valores personales. Solo se consultaron `information_schema`, nombres de tablas/columnas, índices y relaciones dentro de transacciones `READ ONLY`.

Hallazgos:

- `registraya_vcard_registros` existe y tiene 93 columnas. Contiene nombre, WhatsApp, correo, profesión, empresa, bio, dirección, web, redes, productos/servicios, etiquetas, Google Business, menú, foto, tipo de perfil, nombres/apellidos, nombre de negocio, slug, pago y edición.
- Esa tabla también contiene estado comercial, comisiones, vendedor, vigencia y otros datos de tarjetas emitidas. No es conveniente llenarla de borradores de conversaciones.
- `registraya_cd_contacts` es la fila de contacto enlazada con las conversaciones y está vacía. Hoy solo tiene `external_ref`, `display_name` y `metadata`; se propone **agregarle columnas nuevas**, sin reutilizar las existentes.
- `registraya_cd_product_dossiers` solo tiene metadatos H5 y no los campos de Contacto Digital. Confirmado tanto en documentación como en el esquema real.
- `registraya_cd_*` y las tablas de solicitudes están vacías. No hay migración de datos históricos que hacer para este cambio.
- `registraya_payment_orders` y `registraya_vcard_registros` son tablas operativas separadas de la conversación.

## Propuesta de arquitectura para el Hito 1

**Una fila de cliente, sin ficha.** Agregar a `registraya_cd_contacts` las columnas del perfil de Contacto Digital y dejar de usar `registraya_cd_product_dossiers` y `registraya_cd_correction_witnesses` en el flujo. Los mensajes originales de la conversación conservan la evidencia de cada cambio; no se necesita una segunda ficha versionada.

Columnas nuevas a cubrir: `tipo_perfil`, `nombre`/`nombres`/`apellidos` o `nombre_negocio`, `empresa`, `ocupacion`, `cargo`, `ciudad`, `whatsapp`, `email`, `direccion`, `web`, `bio`, `productos_servicios`, `etiquetas`, `google_business`, `instagram`, `facebook`, `linkedin`, `tiktok`, `youtube`, `x`, `menu_digital`, `foto_url`, `card_reference` y `vcard_registro_id`. Los nombres definitivos se fijan antes de migrar; no se aprovechan columnas ajenas. `ocupacion` se mapea a `profesion` en la emisión.

`registraya_vcard_registros` se conserva como registro de la tarjeta efectivamente emitida, no como borrador de leads. Así no se contamina la operación comercial ni se crean slugs, códigos de edición o estados de pago antes de tiempo.

Contrato requerido a Abel:

1. `PATCH /api/bibliotecario/v1/contacts/{id}` (o nombre equivalente) para actualización parcial por campo, con ámbito y `source_message_id` opcional para trazabilidad.
2. `GET /api/bibliotecario/v1/conversations/{id}` devuelve el contacto con todos los campos del perfil.
3. `bot-create` acepta `contact_id` y toma de esa fila los datos vigentes, o se documenta el mapeo equivalente sin volver a enviar una ficha paralela.
4. `registraya_cd_product_dossiers`, su historial y `card-email-choices` salen del flujo de ALL. El correo vive en la fila del cliente y siempre es público.
5. Actualizar contrato/OpenAPI y pruebas. No se toca el esquema desde ALL; la migración la ejecuta Abel en ActivaQR.

## Hitos funcionales

| Hito | Resultado observable | Estado |
|---|---|---|
| H0 | Esquema real contrastado con el contrato, sin datos personales ni escrituras | Completado |
| H1 | **Corte vertical sintético:** nueva comunicación → fila única de cliente actualizada por partes → relectura → pago de prueba verificado → vCard comprobable | **Validado funcionalmente por César · cerrado** |
| H2 | Conversación robusta: turnos, mensajes, mostrado, reintentos idempotentes y recuperación tras recarga | **Validado funcionalmente por César · cerrado** |
| H3 | Pagos robustos: PayPal, PayPhone y transferencia; importes, proveedor, estados e idempotencia | **Validado funcionalmente por César · cerrado; limpieza confirmada por Abel** |
| H4 | Emisión/entrega robusta: `created/existing`, dos QR, edición, correo fallido y reintentos sin duplicar | **Verificado técnicamente · limpieza confirmada · pendiente validación de César** |
| H5 | Historial separado de solicitudes/entregas de vCards (`vcard-requests`) | **Verificado técnicamente · limpieza confirmada · pendiente validación de César** |
| H6 | Adaptador único en ALL y retirada/corte de los circuitos locales duplicados, con validación personal de César | **Implementado y verificado técnicamente · limpieza confirmada · pendiente validación de César** |

## Prueba del Hito 1

1. Crear una comunicación sintética con `runId` y prefijo `TEST-ALL-<runId>-`.
2. Crear/recuperar conversación y contacto.
3. Enviar mensajes ficticios por partes; después de cada extracción, actualizar solo los campos nuevos en la fila del contacto.
4. Releer la conversación y comprobar que devuelve exactamente la misma fila y valores, sin llamar a `dossiers`.
5. Crear una intención de pago de transferencia de prueba con `order_id` estable.
6. Esperar `verified:true` mediante confirmación administrativa de Abel; nunca llamar `bot-create` con pago no verificado.
7. Llamar `bot-create` con `send_email:false`; comprobar `card_url`, `vcf_url` (`BEGIN:VCARD`), `qr_url`, `qr_whatsapp_url`, `edit_url` y `edit_code`; repetir y comprobar `existing` con `edit_code`.
8. Confirmar que no hubo correo/WhatsApp real y pedir a Abel la limpieza de todos los registros sintéticos.

Si no se puede obtener `verified:true` de forma legítima en la prueba, el Hito 1 se detiene antes de `bot-create` y se reporta el bloqueo. PayPal/PayPhone con dinero real y OCR real quedan fuera de este hito.

## Validación de la ampliación

- Migración aditiva: solo `ADD COLUMN`, sin renombrar, reutilizar ni cambiar tipos de columnas existentes.
- Columnas nuevas nullable o con default compatible; ninguna operación actual debe fallar por exigirlas.
- `information_schema.COLUMNS` debe mostrar las columnas nuevas con su nombre, tipo y nulabilidad documentados.
- La prueba de contrato debe comprobar actualización parcial, relectura, idempotencia y que los valores no se mezclan con otros contactos.
- Abel ejecuta primero la migración y sus pruebas en su entorno; ALL no aplica DDL en ActivaQR.
- Después del corte vertical se verifica `BEGIN:VCARD` y la repetición `existing` con `edit_code`.

## Decisión pendiente

H1 está en curso. El siguiente paso es enviar a Abel la lista de columnas nuevas y el contrato de actualización parcial para que confirme viabilidad, reserve `card_reference` y actualice su documentación. Después se ejecutará la prueba sintética del Hito 1. Todavía no se modifica el código de ALL.