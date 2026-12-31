# Entregable para Abel · H1 · Fila única del cliente

## Solicitud concreta

Necesitamos que ActivaQR implemente tres cambios para eliminar la ficha separada del flujo de Contacto Digital:

1. Agregar columnas nuevas a `registraya_cd_contacts`.
2. Exponer una operación de actualización parcial del contacto.
3. Permitir que `bot-create` emita usando `contact_id` y los datos vigentes de esa fila.

No debe reutilizarse ninguna columna existente para otro propósito. No debe borrarse ninguna tabla en esta primera migración.

## 1. Migración aditiva

Agregar a `registraya_cd_contacts` las siguientes columnas nuevas, nullable y sin alterar las existentes:

| Grupo | Columnas |
|---|---|
| Perfil | `tipo_perfil`, `nombre`, `nombres`, `apellidos`, `nombre_negocio`, `empresa`, `ocupacion`, `cargo`, `ciudad` |
| Contacto | `whatsapp`, `email`, `direccion`, `web` |
| Contenido | `bio`, `productos_servicios`, `etiquetas`, `google_business`, `instagram`, `facebook`, `linkedin`, `tiktok`, `youtube`, `x`, `menu_digital`, `foto_url` |
| Emisión | `card_reference`, `vcard_registro_id` |

`ocupacion` se mapeará a `profesion` al emitir la tarjeta. `email` será el correo público del cliente.

`registraya_cd_product_dossiers`, `registraya_cd_correction_witnesses` y `registraya_cd_card_email_choices` salen del flujo de ALL, pero no se eliminan físicamente en esta migración.

## 2. Contrato de actualización parcial

### `PATCH /api/bibliotecario/v1/contacts/{id}`

Body:

```json
{
  "company_id": "UUID",
  "product_id": "UUID",
  "source_message_id": "UUID opcional",
  "nombres": "Juan Carlos",
  "ocupacion": "Electricista",
  "email": "prueba@example.invalid"
}
```

Reglas:

- Solo se actualizan los campos presentes.
- Un campo omitido no cambia.
- Un `null` explícito limpia ese campo.
- No se exige enviar la fila completa.
- No se exige `correction_witness`, `evidence_chain` ni `dossiers`.
- La respuesta devuelve el contacto completo actualizado.
- Un campo desconocido o tipo inválido devuelve `400`.

### Relectura

`GET /api/bibliotecario/v1/conversations/{id}` debe devolver el contacto con todos los campos nuevos para recuperar la conversación tras una recarga.

## 3. Reserva de referencia y emisión por `contact_id`

Al recibir `card_reference` en el `PATCH`, ActivaQR debe validarla y reservarla para ese contacto dentro del ámbito. Si está ocupada, responder `409`.

`POST /api/orders/bot-create` debe aceptar `contact_id` y:

- Leer los datos vigentes de `registraya_cd_contacts`.
- Usar `card_reference` como `slug`, sin cambiarla.
- Mapear `ocupacion` → `profesion`.
- Mantener las validaciones de `order_id`, pago verificado, método e importe.
- Mantener idempotencia y devolver `action:"existing"` con `edit_code`.

No se escribe en `registraya_vcard_registros` antes del pago verificado.

## 4. Criterios de aceptación de Abel

1. La migración solo agrega columnas; no renombra ni cambia las existentes.
2. `information_schema.COLUMNS` muestra las columnas nuevas.
3. Un `PATCH` parcial cambia solo lo enviado y la relectura devuelve los mismos valores.
4. Dos contactos no mezclan datos.
5. `card_reference` queda reservada y `bot-create` la respeta como `slug`.
6. `bot-create` funciona con `contact_id` y no exige `dossiers`.
7. Se actualizan contrato/OpenAPI y se entrega el commit correspondiente.
8. Las pruebas de regresión de ActivaQR pasan antes de aplicar la migración en producción.

## 5. Prueba conjunta posterior

Con datos sintéticos y prefijo `TEST-ALL-<runId>-`:

1. Crear conversación y contacto.
2. Actualizar nombre, ocupación, correo y redes por partes.
3. Recargar y comprobar que se recuperan los mismos valores.
4. Crear pago de transferencia de prueba y esperar confirmación administrativa hasta `verified:true`.
5. Llamar `bot-create` con `contact_id` y `send_email:false`.
6. Comprobar `card_url`, `vcf_url` con `BEGIN:VCARD`, ambos QR, `edit_url` y `edit_code`.
7. Repetir y comprobar `action:"existing"` con `edit_code`.
8. Confirmar que no hubo correo/WhatsApp real y solicitar limpieza por `runId`.

Si no hay `verified:true` legítimo, la prueba se detiene antes de `bot-create`.