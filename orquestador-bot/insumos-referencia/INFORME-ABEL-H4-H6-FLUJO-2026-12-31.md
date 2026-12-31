# Informe para Abel · H4–H6 flujo ALL ↔ ActivaQR · 31 de diciembre de 2026

## Resumen

- H3 quedó validado por César: transferencia, PayPal sandbox y PayPhone verificados.
- H4 quedó verificado técnicamente en emisión/edición, sin correo.
- H5 quedó verificado técnicamente: solicitudes de vCard, intentos e historial.
- H6 quedó implementado y verificado técnicamente: un solo adaptador de ALL para pagos/emisión/Bibliotecario.
- H4–H6 quedan pendientes de validación personal de César. No se avanza a nuevos hitos ni se cierran sin esa validación.
- Correo y OCR son responsabilidad de ActivaQR. No bloquean el flujo de ALL y no se reintentaron.

## H4 · Emisión y edición

- vCard de prueba: `cliente-prueba-all-bbho`.
- `bot-create` repetido: `action:"existing"`, mismo `id`, slug y `edit_code`.
- `vcf_url`, `card_url`, `qr_url` y `qr_whatsapp_url`: HTTP 200.
- VCF con `BEGIN:VCARD`/`END:VCARD`.
- `POST /api/edit/validate-code` y `POST /api/edit/update`: correctos.
- El campo de edición se llama `profession`; se actualizó a `Electricista H4` y se releyó.
- Evidencia: `tmp/h4-emision-edicion-H4-0F8A94A-001.json`.

## H5 · Historial de solicitudes de vCard

- Solicitud: `TEST-ALL-H5-0F8A94A-001-MSG-001`.
- `POST /api/bibliotecario/vcard-requests`: `created` y `repeated` con el mismo `id`.
- Contenido incompatible con la misma clave: `409 conflict`.
- Intentos `accepted` → `delivered`; repetición `repeated` y conflicto `409`.
- `GET` con `include_attempts=true`: una solicitud, dos intentos y paginación correcta.
- Evidencia: `tmp/h5-vcard-requests-H5-0F8A94A-001.json`.

## H6 · Adaptador único en ALL

Archivos:

- Nuevo: `apps/api/app/activaqr_adapter.py`.
- Modificados: `apps/api/app/public_chat.py` y `apps/api/app/checkout.py`.

Qué cambia:

- Un solo cliente HTTP para pagos, emisión, Bibliotecario y `vcard-requests`.
- Los dos circuitos usan `payments/chat/create`; se eliminó la creación separada por `payments/{method}/create`.
- Transferencia verificada ya no exige `provider_transaction_id`; PayPal/PayPhone sí.
- Se conserva `GATEWAY=None`: el laboratorio no activa cobros/emisión por defecto.
- Se corrigió el contrato de extras: `payments/chat/create` ya no recibe campos adicionales; los extras se envían únicamente en `bot-create`. Se eliminó el uso de `ACTIVAQR_CHAT_EXTRAS_ENABLED` del flujo de pago.
- No se modificaron prompts, widget, base de datos ni configuración de despliegue.

Pruebas:

- `tmp/h6_adapter_test.py` → `H6_ADAPTER_OK`.
- Smoke contra sandbox con datos `TEST-ALL-H6-0F8A94A-001-`: creación de pago, consulta, solicitud de vCard e intento.
- `scripts/prueba-ficha-humana-local.ps1` → todas las comprobaciones OK, incluida entrega simulada y extras en `bot-create`.
- Evidencia: `tmp/h6-adapter-resultados.json`.

Nota de prueba: `scripts/prueba-biblioteca-local.py` se detiene antes de la sección de pagos en una afirmación de ficha (`memory.dossier`) ajena a estos cambios. No se modificó esa prueba ni el código de ficha.

## Confirmaciones de Abel

- Limpieza de `TEST-ALL-H3-0F8A94A-001-`, `TEST-ALL-H4-0F8A94A-001-`, `TEST-ALL-H5-0F8A94A-001-` y `TEST-ALL-H6-0F8A94A-001-` completada: **0 filas de prueba** y **150 vCards reales intactas**.
- `payments/chat/create` solo lee `order_id`, `method`, `name`, `email`, `whatsapp` y, en transferencia, `receipt_url`/`comprobante_url`. Los extras se ignoran. ALL ya no los envía en esa operación; los incluye únicamente en `bot-create`.
- No se requieren endpoints nuevos para H4–H6.
- Correo/OCR quedan del lado de ActivaQR y no bloquean el flujo.

## Estado para César

- H3: validado y cerrado.
- H4, H5 y H6: verificados técnicamente y cerrados por ActivaQR, pendientes de validación personal de César.
- No queda ninguna acción técnica pendiente para Abel.