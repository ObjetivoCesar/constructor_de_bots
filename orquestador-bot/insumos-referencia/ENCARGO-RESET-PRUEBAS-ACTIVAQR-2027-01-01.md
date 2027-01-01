# Encargo para ActivaQR · `/reset` de pruebas para el contacto de César

**Destinatario:** Abel / desarrollador de ActivaQR (`Contacto-QR-main`, API del Bibliotecario y MySQL `activaqr_prod`).
**Fecha:** 2027-01-01.
**Autorización:** César autoriza preparar y enviar este encargo. La implementación, aplicación en producción y despliegue requieren autorización expresa de César.

## Decisión de César

César necesita probar repetidamente el flujo real de Contacto Digital y todos los métodos de pago con su número de prueba. Se descartó hacer el reinicio solo en la base local del Constructor porque dejaría datos y pagos pendientes en ActivaQR y no probaría el flujo real. El reset debe ejecutarse en ActivaQR, ser **exclusivamente de pruebas** y funcionar **solo para el número de César** mientras estabilizamos el flujo.

La pantalla del chat la sirve el Constructor. Por eso ALL interceptará el texto literal `/reset` en ese chat y llamará a la operación de ActivaQR descrita aquí; el comando no se guardará como mensaje ni se enviará al razonador. **ActivaQR es quien valida, autoriza y ejecuta el borrado real.** Si ActivaQR ya atiende `/reset` por su propio bot de WhatsApp, debe aplicar el mismo reset y confirmar a ALL la ruta/forma de invocación.

## Objetivo

Dejar el contacto de prueba de César en ActivaQR como nuevo para el producto Contacto Digital, de modo que el siguiente chat abra sin historial, sin continuidad anterior, sin pedido o pago pendiente, sin ficha ni tarjeta reutilizada y permita iniciar un pedido nuevo con cualquier método de pago.

## Reglas de seguridad y alcance

1. **Apagado por defecto:** el reset solo existe si ActivaQR tiene activo un flag de pruebas (`TEST_RESET_ENABLED=1` o nombre equivalente). Con el flag apagado, cualquier llamada responde error sin modificar datos.
2. **Solo el contacto de César:** además del flag, exigir una lista permitida configurada en el servidor con el `contact_external_ref` exacto del contacto de prueba de César dentro de `company_id`/`product_id` de Contacto Digital. La lista se configura por canal seguro y no se expone en respuestas ni logs. No aceptar teléfono, correo ni identificadores escritos en el chat como autorización.
3. **Doble control:** la petición usa la autenticación habitual del Bibliotecario (`x-api-key`). Tener la clave no basta: si el flag está apagado o el contacto no está en la lista permitida, responder `403 test_reset_not_allowed` sin revelar si el contacto existe.
4. **Alcance cerrado:** solo afecta al `(company_id, product_id, contact_id)` permitido de Contacto Digital. No toca otros contactos, productos ni empresas.
5. **Sin comando en el historial:** `/reset` no crea fila en `whatsapp_continuity`, ni conversación, ni turno, ni mensaje, ni pedido. No se envía al razonador ni genera respuesta comercial.
6. **Sin datos personales en logs ni respuestas:** registrar solo resultado, ámbito, contacto permitido, fecha y contadores; nunca teléfono, correo, textos de conversación ni secretos.
7. **Idempotencia:** repetir el reset cuando el contacto ya está limpio devuelve éxito con contadores en cero o `already_clean:true`, sin error y sin efectos laterales.

## Operación propuesta

`POST /api/bibliotecario/v1/test/reset`

Body JSON:

```json
{
  "company_id": "<uuid>",
  "product_id": "<uuid>",
  "contact_external_ref": "ALL-<uuid>"
}
```

Reglas:

- Resolver el contacto por `(company_id, contact_external_ref)` dentro del ámbito. Si no existe o no está permitido, responder `403 test_reset_not_allowed` o `404 contact_not_found` según corresponda, sin borrar nada.
- Validar flag y lista permitida antes de cualquier escritura.
- Ejecutar el reset en una transacción y con bloqueo que impida que una petición concurrente cree un mensaje o pago mientras se limpia.
- Respuesta HTTP 200:

```json
{
  "ok": true,
  "data": {
    "reset": true,
    "company_id": "<uuid>",
    "product_id": "<uuid>",
    "contact_external_ref": "ALL-<uuid>",
    "reset_at": "2027-01-01T00:00:00.000Z",
    "removed": {
      "continuity": 1,
      "conversations": 1,
      "turns": 6,
      "messages": 12,
      "payments": 1,
      "vcard_requests": 0,
      "cards": 0,
      "contact_reset": true
    }
  }
}
```

Los contadores deben reflejar el esquema real de ActivaQR; si alguna categoría no aplica o no existe, devolver 0 o el campo equivalente que indiques en la respuesta. Si el esquema real no permite este reset sin afectar otros productos o registros que deban conservarse, responder `ESTADO: AJUSTE_NECESARIO` con las tablas/columnas exactas y la alternativa concreta antes de programar.

## Qué debe quedar limpio en ActivaQR

Para el contacto permitido y solo dentro de `(company_id, product_id)` de Contacto Digital:

1. **Continuidad:** eliminar la fila de `whatsapp_continuity` de `(company_id, product_id, contact_id)`. Después del reset, `GET /api/bibliotecario/v1/whatsapp-continuity` debe devolver `found:false`.
2. **Conversaciones e historial:** eliminar las conversaciones del contacto en ese producto con sus turnos, mensajes y registros dependientes. Esto incluye todo el historial anterior, no solo el último hilo.
3. **Pagos y pedidos de prueba:** eliminar o anular los pedidos/pagos de prueba del contacto en ese producto, incluido el pedido de transferencia pendiente actual de prueba, de modo que no quede bloqueando ni confundiéndose con un pago nuevo. Si ActivaQR conserva pagos verificados por contabilidad, indicar la regla exacta para pruebas y cómo se liberan sin borrar registros reales.
4. **Ficha e identidad de Contacto Digital:** limpiar los campos de la ficha del contacto para ese producto y la identidad vinculada que impida una vinculación nueva limpia. El siguiente `/open` de ALL debe poder crear contacto/conversación nuevos usando el mismo `contact_external_ref` sin `identity_conflict`.
5. **Tarjetas y solicitudes de prueba:** eliminar las solicitudes de vCard y tarjetas de prueba emitidas para ese contacto/producto, o liberar su `card_reference`/slug, para que una nueva prueba de emisión no devuelva `existing` de una prueba anterior.
6. **Fuera de alcance:** no borrar datos de otros contactos; no tocar pagos verificados reales ni tarjetas reales; no cambiar el comportamiento de endpoints existentes para contactos no permitidos.

## Uso por ALL desde el chat

- ALL solo envía a ActivaQR el comando `/reset` cuando el contacto de la sesión coincide con el contacto permitido y el reset de pruebas está habilitado; si ActivaQR responde éxito, ALL abrirá un hilo nuevo local y no publicará la continuidad anterior.
- ALL no guarda estado de "reset" en su base ni usa la base local como autoridad. El estado real limpio vive en ActivaQR.
- Si ActivaQR decide manejar `/reset` directamente en su bot de WhatsApp, debe indicar cómo lo invoca César, qué devuelve al Constructor y cómo evita que una conversación anterior se reutilice al abrir el handoff.

## Pruebas y entrega

1. Probar con contactos sintéticos que:
   - flag apagado → `403 test_reset_not_allowed` y conteos sin cambios;
   - contacto no permitido con flag activo → `403` y conteos sin cambios;
   - contacto permitido sintético → se borran/limpian continuidad, conversaciones, turnos, mensajes, pagos y solicitudes/tarjetas de prueba; `GET whatsapp-continuity` devuelve `found:false`;
   - segunda llamada → éxito idempotente y sin cambios;
   - otro contacto del mismo producto conserva intactos sus datos.
2. Indicar si la prueba se hizo en local o en entorno de pruebas y si toca `activaqr_prod`. No ejecutar el reset sobre el contacto real de César hasta que César lo autorice y ALL le confirme el `contact_external_ref` vigente.
3. Entregar commit de ActivaQR, archivos/rutas modificados, contrato/OpenAPI actualizado, flag y forma de configurar la lista permitida, y confirmación de que no se modificaron otros endpoints.
4. No desplegar en producción ni activar el flag sin autorización expresa de César.

## Formato obligatorio de respuesta de ActivaQR

Responder en este orden, sin resumen comercial ni prosa adicional:

1. `ESTADO:` `LISTO` | `AJUSTE_NECESARIO` | `BLOQUEADO`.
2. `SUPUESTOS_VERIFICADOS:` solo si es `LISTO`, nombres reales de tablas/columnas/rutas y archivos donde los verificaste.
3. Si es `AJUSTE_NECESARIO`: lista exacta de tablas, columnas, restricciones o rutas donde el esquema real no permite el contrato y la propuesta concreta. No programar todavía si hay desviación de este tipo.
4. Si es `BLOQUEADO`: causa exacta y qué necesitas.
5. Si es `LISTO`: commit, archivos modificados, rutas implementadas, nombre del flag y mecanismo de lista permitida.
6. Ejemplos reales de request/response para: éxito con datos, éxito idempotente, flag apagado y contacto no permitido.
7. Evidencia de pruebas y confirmación de que el contacto real de César no se tocó sin autorización.
8. Confirmación de que no se modificó el esquema ni endpoints existentes fuera de lo autorizado.
9. Dependencias o riesgos para que ALL consuma la operación.

Usa exactamente esos rótulos en mayúsculas para que ALL procese la respuesta sin ambigüedad.
