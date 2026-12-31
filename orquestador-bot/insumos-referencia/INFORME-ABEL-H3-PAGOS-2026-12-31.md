# Informe para Abel · H3 pagos y entrega · 31 de diciembre de 2026

## 1. Resumen

- H1 y H2 quedaron validados por César. Abel confirmó limpieza de `TEST-ALL-H1-2E2D9EF-001-` y `TEST-ALL-H2-2E2D9EF-001-` con `0` filas restantes en `registraya_cd_*`.
- **Transferencia H3.1 verificada:** orden `TEST-ALL-H3-2E2D9EF-001-ORDER-001`, 4025 centavos USD, `verified:true`, repetición idempotente y sin emisión.
- **PayPal bloqueado:** las credenciales configuradas autentican contra PayPal **live**, no sandbox. No se creó ninguna orden PayPal.
- **PayPhone bloqueado:** la Cajita mostró `(TEST) USD 42.50`, pero ActivaQR no pudo confirmar la transacción de prueba. No se repitió el pago.
- **Transferencia con comprobante:** la subida funcionó, pero no verificó automáticamente el pago. Tras confirmación administrativa simulada, se creó la vCard y ambos QR respondieron 200. **El correo falló** con `email_delivery.success:false` y `error:"fetch failed"`.
- H3 sigue abierto. No se avanza a H4 ni se cierra sin validación de César. No hubo dinero real, tarjetas reales ni WhatsApp. No se modificaron prompts, aplicaciones ni configuración de ActivaQR.

## 2. Transferencia H3.1 · comprobada

- Orden: `TEST-ALL-H3-2E2D9EF-001-ORDER-001`.
- Abel la confirmó administrativamente.
- ALL comprobó `verified:true`, proveedor `transfer`, 4025 centavos USD y conservación del estado tras repetir `chat/create`.
- Evidencia local: `tmp/h3-transfer-evidence-H3-2E2D9EF-001.json`.
- Abel puede eliminar esta orden: la comprobación ya terminó.

## 3. PayPal · configuración incorrecta para pruebas

### Comprobación realizada

Con `NEXT_PUBLIC_PAYPAL_CLIENT_ID` y `PAYPAL_SECRET` presentes en `activaqr-app`, sin mostrar sus valores:

- `https://api-m.sandbox.paypal.com/v1/oauth2/token` → `401 invalid_client`.
- `https://api-m.paypal.com/v1/oauth2/token` → `200`, `token_present=true`.

**Conclusión:** el par configurado autentica en producción. No corresponde a una aplicación sandbox.

### Acción requerida de Abel

1. Configurar en ActivaQR credenciales de una aplicación **PayPal sandbox**.
2. Confirmar que el backend usa `https://api-m.sandbox.paypal.com` para órdenes y captura.
3. Avisar a ALL cuando esté aplicado. Entonces se creará una orden de prueba, se completará la aprobación sandbox, se capturará y se comprobarán importe, estado e idempotencia.

No se creó ninguna orden PayPal ni se inició sesión en una cuenta.

## 4. PayPhone · confirmación fallida

### Datos de la prueba

- Orden: `TEST-ALL-H3-2E2D9EF-001-PAYPHONE-001`.
- Proveedor: `payphone`; importe: 4250 centavos USD.
- La repetición de `chat/create` conservó orden e importe.
- La Cajita mostró `(TEST) USD 42.50`.
- Transacción devuelta por PayPhone: `95404909`.
- `clientTransactionId`: `pp_4187bc26c9d9_ff8abdbf`.

### Resultado

ActivaQR llamó a `POST /api/payments/payphone/confirm` y recibió:

```json
{
  "success": false,
  "code": "payment_pending",
  "error": "PayPhone no pudo confirmar el pago. Estado: La transacción no existe, verifique que el identificador enviado sea correcto."
}
```

- HTTP: `402`.
- `payments/status?order_id=...&provider=payphone`: `verified:false`.
- Una reconfirmación controlada de la misma transacción, tras 15 segundos, dio el mismo resultado.
- `PAYPHONE_TOKEN` y `NEXT_PUBLIC_PAYPHONE_TOKEN` coinciden; `PAYPHONE_STORE_ID` y `NEXT_PUBLIC_PAYPHONE_STORE_ID` también coinciden. No se expusieron sus valores.

### Acción requerida de Abel

Revisar por qué la transacción de prueba `95404909` no existe para el endpoint de confirmación: entorno/token utilizado por el backend, mapeo de `id`/`clientTransactionId` y registro en PayPhone Developer → Probadores → Transacciones. No se repetirá el pago desde ALL.

Evidencia local: `tmp/h3-payphone-failure-H3-2E2D9EF-001.json`.

## 5. Transferencia con comprobante y entrega

### 5.1 Orden y comprobante

- Orden: `TEST-ALL-H3-2E2D9EF-001-TRANSFER-IMG-002`.
- Correo de prueba autorizado por César: `manejoderedesreyes@gmail.com`.
- Se subió `h3-comprobante-sintetico-002.png`, marcado visiblemente como **«COMPROBANTE SINTÉTICO - PRUEBA / NO ES UNA TRANSFERENCIA REAL»**.
- La página mostró **«¡Comprobante enviado!»**.
- El archivo se subió a BunnyCDN bajo el prefijo `uploads/comprobantes-test-all-h3-2e2d9ef-001-transfer-img-002/`.
- Después de subirlo, `payments/status` seguía `verified:false`.

**Hallazgo:** la carga del comprobante no verifica automáticamente el pago. La página indica que el Contacto Digital se activa cuando el equipo confirme la transferencia.

### 5.2 Confirmación simulada para probar la entrega

Para probar la entrega sin dinero real se ejecutó la confirmación administrativa de prueba sobre la orden sintética. Después:

- `payments/status`: `verified:true`.
- `bot-create`: `success:true`, `action:"created"`, `status:"pagado"`, `plan:"digital"`.
- Slug: `cliente-prueba-all-aaj9`.
- `edit_code` presente; no se copia en la evidencia.
- `vcf_url`: HTTP 200, con `BEGIN:VCARD`/`END:VCARD`.
- `card_url`: HTTP 200.
- `qr_url`: HTTP 200.
- `qr_whatsapp_url`: HTTP 200.
- `edit_url`: presente.

No se envió WhatsApp.

### 5.3 Fallo de correo

Respuesta de `bot-create`:

```json
{
  "email_delivery": {
    "attempted": true,
    "success": false,
    "error": "fetch failed"
  }
}
```

Log del contenedor:

```text
[vcard-delivery] Error crítico enviando vCard al cliente: TypeError: fetch failed
  [cause]: Error: 48222889D67D0000:error:0A00010B:SSL routines:ssl3_get_record:wrong version number
  code: 'ERR_SSL_WRONG_VERSION_NUMBER'
```

Configuración observada, sin leer usuario ni contraseña:

- Existen `EMAIL_FROM`, `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS`, `SMTP_PORT` y `SMTP_SECURE`.
- `SMTP_PORT=465`.
- `SMTP_SECURE=true`.

Esa combinación es la habitual para TLS implícito. Por tanto, **no se afirma que el puerto sea el error**. Hay que revisar el destino del `fetch` interno de `vcard-delivery` y la cadena TLS/SSL del servicio de correo.

### Acción requerida de Abel

1. Revisar el `fetch` interno que falla en `vcard-delivery` y su causa `ERR_SSL_WRONG_VERSION_NUMBER`.
2. Comprobar conectividad/autenticación SMTP y que el endpoint usado para enviar el correo tenga el protocolo correcto.
3. Indicar cómo reintentar **solo el correo** sin duplicar la orden ni la vCard.
4. Confirmar si `auto_email_sent` debe cambiar a `1` tras una entrega exitosa.

Evidencia local: `tmp/h3-transfer-delivery-H3-2E2D9EF-001.json`.

## 6. Limpieza solicitada a Abel

Conservar temporalmente lo necesario para diagnosticar y después eliminar:

- `TEST-ALL-H3-2E2D9EF-001-ORDER-001` — transferencia H3.1 ya comprobada; se puede eliminar.
- `TEST-ALL-H3-2E2D9EF-001-PAYPHONE-001` — conservar para revisar la transacción `95404909`.
- `TEST-ALL-H3-2E2D9EF-001-TRANSFER-IMG-001` — orden preparada sin comprobante; se puede eliminar.
- `TEST-ALL-H3-2E2D9EF-001-TRANSFER-IMG-002` — orden con comprobante y vCard; conservar hasta diagnosticar el correo.
- vCard con slug `cliente-prueba-all-aaj9`.
- Comprobante subido bajo `uploads/comprobantes-test-all-h3-2e2d9ef-001-transfer-img-002/`.
- Cualquier registro asociado al prefijo `TEST-ALL-H3-2E2D9EF-001-`.

## 7. Evidencias locales

- `tmp/h3-transfer-evidence-H3-2E2D9EF-001.json` — transferencia H3.1 verificada.
- `tmp/h3-payphone-failure-H3-2E2D9EF-001.json` — fallo de confirmación PayPhone.
- `tmp/h3-transfer-upload-prepare-H3-2E2D9EF-001-TRANSFER-IMG-002.json` — orden de transferencia con comprobante.
- `tmp/h3-transfer-delivery-H3-2E2D9EF-001.json` — emisión, vCard/QR y fallo de correo.
- `tmp/h3-comprobante-sintetico-002.png` — imagen sintética utilizada.

No se incluyen credenciales, `edit_code` ni URLs privadas en este informe.

---

## Resultado de la verificación conjunta · commit 0f8a94a

- **PayPhone verificado:** orden `TEST-ALL-H3-0F8A94A-001-PAYPHONE-001`, 4250 centavos USD. La Cajita mostró `(TEST) USD 42.50`, el pago terminó con «¡Pago aceptado!» y `payments/status` devolvió `verified:true`. Transacción `95406617`. Evidencia: `tmp/h3-payphone-status-H3-0F8A94A-001.json`.
- **PayPal sandbox verificado:** orden `TEST-ALL-H3-0F8A94A-001-PAYPAL-001` en `https://sandbox.activaqr.178.238.238.158.sslip.io`, 4025 centavos USD. Aprobación con cuenta Personal sandbox, «¡Pago aceptado!» y `verified:true`. `bot-create` con `send_email:false` creó la vCard `cliente-prueba-all-2ba2`; `vcf_url`, `card_url`, `qr_url` y `qr_whatsapp_url` respondieron 200. Evidencias: `tmp/h3-paypal-status-H3-0F8A94A-001.json` y `tmp/h3-paypal-emit-H3-0F8A94A-001.json`. No se usó PayPal live.
- **Transferencia:** H3.1 ya estaba verificada. Abel reporta corregido el correo con `POST /api/admin/registros/resend-email` y `auto_email_sent=1`; ALL no revalidó ese endpoint porque la vCard anterior fue eliminada.
- H3 queda **verificado técnicamente, pendiente de validación de César**. No se avanza a H4.

### Limpieza del nuevo runId

Solicitar a Abel eliminar `TEST-ALL-H3-0F8A94A-001-`, incluidas:

- `TEST-ALL-H3-0F8A94A-001-PAYPHONE-001`.
- `TEST-ALL-H3-0F8A94A-001-PAYPAL-001`.
- vCard `cliente-prueba-all-2ba2`.
- Cualquier registro asociado al prefijo.

No hubo dinero real, tarjetas reales ni WhatsApp.