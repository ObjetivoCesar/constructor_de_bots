# Mapeo ALL ↔ ActivaQR · Contacto Digital · contrato v1

31 de diciembre de 2026 · Borrador para revisión de César y respuesta de Abel. Fuente documental recuperada del repositorio `Rutten1131/Activaqr-fast`, commit `b0ae09a`. No se ejecutaron endpoints, no se usaron credenciales y no se modificó código. El reporte de 45/45 comprobaciones pertenece a Abel; no es validación funcional de ALL.

> **Iteración posterior:** César propuso eliminar la ficha separada y actualizar directamente la fila del cliente. El [plan por hitos de cliente único](PLAN-HITOS-ALL-ACTIVAQR-CLIENTE-UNICO.md) sustituye como propuesta el enfoque de completar `dossiers` descrito en §4.1. La inspección read-only confirmó que `registraya_cd_contacts` es la candidata para ese perfil; queda pendiente de aprobación de César y contrato de Abel.

## 1. Decisiones cerradas

- ActivaQR es el único registro persistente de contactos, conversaciones, turnos, mensajes, ficha e historial de Contacto Digital. ALL escribe y consume mediante las APIs; no mantiene una segunda base operativa equivalente.
- El correo del cliente siempre se registra como público. `publish:false` se rechaza con `400 publish_not_allowed`.
- `conversation_context`, `extracted_fact`, `aclaracion_mostrada`, `handoff`, `attribution` y `checkout_version` permanecen en ALL.
- Los recordatorios no forman parte de v1.
- No se requiere acceso MySQL desde ALL.

## 2. Ámbitos

| Valor | Producción | Pruebas conjuntas |
|---|---|---|
| `company_id` | `74a8c00d-76cd-4161-b4b2-d3fd0b257168` | mismo |
| `product_id` | `c00755dd-3c9b-4465-8d76-1fba6890dad6` | `36071772-c042-49cd-ba2a-da79fedbd4cb` |
| `connection_id` | `all-contacto-digital-prod` | `all-contacto-digital-test` |
| `provider` | `whatsapp` | `whatsapp` |

`BIBLIOTECARIO_API_KEY` se envía como `x-api-key` a `/api/bibliotecario/**`; `ADMIN_API_KEY` como `x-admin-key` a pagos y `bot-create`. Solo backend. Los ámbitos de prueba y producción se configuran, no se infieren del texto ni del modelo.

## 3. Mapeo propuesto

| ALL | ActivaQR | Regla propuesta |
|---|---|---|
| conversación local, solo correlación | `external_conversation_id` | Estable por conversación. Producción: `ALL-<conversation_uuid>`. Prueba: `TEST-ALL-<runId>-CONV-<uuid>`. Repetir recupera la conversación. |
| contacto local, solo correlación | `contact.external_ref` | Estable por contacto. Producción: `ALL-<contact_uuid>`. Prueba con prefijo de la corrida. No usar nombre como identidad. |
| `conversation.id` devuelto por ActivaQR | `conversations/{id}` | Guardar únicamente la referencia remota necesaria para las siguientes operaciones. |
| turno local | `turn_key` | `ALL-<turn_uuid>`; en prueba, prefijo de la corrida. Conservar `input_event_id` y `trace_id` de correlación. |
| estado del turno | `state` + PATCH | Usar los estados reales de ALL; actualizar al avanzar/mostrar/cerrar. No inventar estados remotos. |
| mensaje local | `message_key` | `ALL-<message_uuid>`; en prueba, prefijo de la corrida. `turn_id` enlaza al turno remoto. |
| confirmación de pantalla | `shown`, `shown_at`, `display_key` | `assistant` se marca mostrado solo cuando el widget confirma que lo presentó. Un reenvío idempotente puede añadir la marca. |
| ficha de Contacto Digital | `dossiers` | **BLOQUEADO:** falta contrato de campos, ver §4.1. |
| referencia de tarjeta | `card_reference` y `slug` | **BLOQUEADO:** definir reserva/identidad antes del pago, ver §4.2. |
| correo del cliente | `card-email-choices` | `email`, `publish:true` u omitido, `decision_key` estable por tarjeta. Nunca `publish:false`. |
| venta/version de checkout | `order_id` | Propuesta: `ALL-<conversation_uuid>-V<version>`; en prueba `TEST-ALL-<runId>-<conversation_uuid>-V<version>`. Reutilizar en `chat/create`, `status`, `capture` y `bot-create`. |
| método e importe | `payment_method`, `expected_amount_cents` | PayPal 4025, transferencia 4025, PayPhone 4250. El backend los fija; el modelo no los elige. |
| extras de tarjeta | `bot-create` | Bio, productos/servicios, etiquetas, redes, Google Business, menú y `foto_url` van en `bot-create`, no en `chat/create`. |
| solicitud de vCard por escaneo/entrega | `vcard-requests` | Flujo separado de la compra. No crear una solicitud por cada venta salvo que Abel confirme que ese es el significado operativo. |

## 4. Bloqueos que deben resolverse antes de implementar

### 4.1 La ficha remota no contiene los campos de la ficha de ALL

El `PUT /dossiers` documentado solo acepta `finalidad`, `titular`, `origen_resolucion`, `doubt_id` y `evidence_chain`. No acepta ni devuelve los campos que ALL necesita recuperar:

- `tipo_perfil`, `nombre`/`nombres`/`apellidos` o `empresa`/`nombre_negocio`.
- `telefono`, `correo`, `profesion`, `cargo`, `ciudad`, `direccion`, `web`.
- `bio`, `productos_servicios`, `etiquetas`, `google_business`.
- `instagram`, `facebook`, `linkedin`, `tiktok`, `youtube`, `x`, `menu_digital`, `foto_url`.

Además hay una colisión semántica:

- En ALL, `finalidad` es `tarjeta` por campo.
- En el ejemplo de ActivaQR, `finalidad` es `Contacto Digital` para toda la ficha.
- En ALL, `titular` es `titular|tercero|por_aclarar` por campo.
- En el ejemplo de ActivaQR, `titular` contiene el nombre de la persona.

Por tanto, no se puede afirmar que el contrato actual permita guardar y reconstruir la ficha completa ni que sus campos H5 sean equivalentes.

**Propuesta para Abel:** aceptar en `PUT/GET /dossiers` un objeto `fields` indexado por `field_key`, conservando para cada campo `value`, `quote`, `message_id`, `turn_id`, `finalidad`, `titular`, `origen_resolucion`, `doubt_id` y `evidence_chain`. Si la intención es transportar la ficha completa dentro de `evidence_chain`, debe documentar el esquema exacto, límites y lectura íntegra; ALL no lo inferirá.

### 4.2 `card_reference` se necesita antes de que exista la tarjeta emitida

`dossiers` y `card-email-choices` exigen `card_reference` antes del pago, mientras que el slug definitivo se conoce normalmente al llamar `bot-create`. La documentación dice que `bot-create` acepta `slug`, pero no garantiza que lo respete si está ocupado ni cómo reservarlo.

**Propuesta para Abel:** confirmar que ALL puede generar un `card_reference`/slug candidato, usarlo en ficha/correo antes del pago y enviarlo como `slug` en `bot-create`, recibiendo exactamente el mismo valor. Si no, se necesita una operación de reserva o una referencia estable distinta del slug y su reconciliación posterior.

### 4.3 Reintentos de ficha

`PUT /dossiers` siempre crea una versión nueva. No documenta clave de idempotencia. Un timeout después de guardar podría duplicar versiones al reintentar.

**Propuesta para Abel:** añadir `dossier_key`/`request_id` idempotente o documentar una comprobación segura de la última versión antes de reintentar.

### 4.4 Verificación de transferencia en el adaptador local

El ejemplo de `payments/status` para transferencia verificada devuelve `provider_transaction_id: null`. El adaptador local `checkout.py` actualmente exige ese valor para dar por verificado cualquier método. Debe aceptar evidencia válida alternativa para transferencia (`status`, `amount_cents`, `currency`, `verified_at`, `receipt_url`/confirmación administrativa) sin relajar PayPal/PayPhone.

La consulta de estado debe filtrar por `provider` cuando exista más de un intento para el mismo `order_id`, y `bot-create` debe seguir validando método e importe.

### 4.5 Correo fallido después de crear la tarjeta

`bot-create` puede devolver `action:"created"` con `email_delivery.success:false`; `action:"existing"` no incluye `email_delivery`. Hace falta que Abel indique cómo reintentar únicamente el correo sin crear otra orden ni otra tarjeta.

## 5. Impacto local identificado, sin ejecutar

- `public_chat.py` ya usa `payments/chat/create` y `payments/status`, pero usa solo ocho caracteres del UUID en `order_id`, no valida allí importe/moneda y no completa `bot-create` en ese recorrido.
- `checkout.py` conserva creación por rutas específicas de método. PayPal espera `approve_url`, mientras el contrato unificado entrega `payment_url`; debe migrarse al contrato unificado cuando se autorice.
- `ACTIVAQR_CHAT_EXTRAS_ENABLED` no debe enviar extras a `chat/create`: el contrato solo documenta allí `order_id`, `method`, `name`, `email`, `whatsapp`. Los extras pertenecen a `bot-create`.
- La migración local `20261231000011_card_email_choice.sql` y la pregunta de ocultar/publicar quedan superadas por la decisión de correo siempre público. No se borran ni modifican en esta iteración documental.
- Los dos circuitos locales deben converger en un único adaptador de pagos/emisión, no recibir parches divergentes.

## 6. Prueba conjunta propuesta

Usar `runId`, ámbito de pruebas y prefijo `TEST-ALL-<runId>-` en todos los identificadores indicados por Abel. Datos completamente sintéticos, `send_email:false`, sin mensajes reales de WhatsApp, sin cobros reales y sin usar tarjetas personales.

1. Conversación: crear y repetir; comprobar mismo `id`.
2. Turnos: crear, repetir, cambiar `state`.
3. Mensajes: usuario y asistente; repetir; marcar mostrado; leer `only_displayed=true`.
4. Ficha: dos versiones e historial, únicamente después de resolver §4.1 y §4.3.
5. Correo: registrar `publish:true`, leer y comprobar rechazo de `publish:false`.
6. Pago de transferencia: `chat/create`, `status:false`, confirmación administrativa de Abel, `status:true` con el proveedor filtrado.
7. Bloqueo: `bot-create` antes de verificar en otro `order_id` de prueba → `402 payment_not_verified`.
8. Emisión: `bot-create` con `send_email:false`; comprobar `card_url`, `vcf_url` (`BEGIN:VCARD`), ambos QR, `edit_url`, `edit_code`; repetir → `existing` con `edit_code`.
9. `vcard-requests`: crear, repetir, registrar intentos y consultar historial como flujo separado.
10. Enviar a Abel `runId`, mapeo y evidencias; Abel limpia por SQL los datos de prueba.

PayPal/PayPhone con dinero real y OCR con comprobante real quedan para una autorización y prueba posterior separada.

## 7. Respuesta pendiente de Abel

1. ¿Dónde se guardan y recuperan todos los campos de la ficha? ¿Cuál es la semántica oficial de `finalidad` y `titular`?
2. ¿Cómo se reserva o garantiza `card_reference`/slug antes del pago y cómo se asegura que `bot-create` lo respete?
3. ¿Cómo se hace idempotente `PUT /dossiers` ante timeout/reintento?
4. ¿Cómo se reintenta solo el correo si `email_delivery.success:false`?
5. Confirmar que la prueba usa `send_email:false`, no dispara WhatsApp/correo y que los registros sintéticos de pago/vCard se eliminan al cerrar.

Hasta responder 1–3 no se debe implementar la persistencia remota de ficha. El resto del mapeo puede revisarse sin ejecutar llamadas externas.