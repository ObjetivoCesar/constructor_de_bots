# Instrucción para ActivaQR · API de continuidad sobre `whatsapp_continuity`

**Destinatario:** agente o desarrollador de ActivaQR (repositorio `Contacto-QR-main`, backend `/api/bibliotecario/v1/...`).  
**Alcance:** implementar en ActivaQR la API que usa la tabla `whatsapp_continuity` ya creada en `activaqr_prod`. No modificar el repositorio del Constructor de bots. No crear ni alterar tablas.

## Estado de partida ya existente

La tabla `whatsapp_continuity` existe en MySQL `activaqr_prod` con: `company_id`, `product_id`, `contact_id`, `conversation_id` `char(36) NOT NULL`; `created_at` y `updated_at` `datetime(6)`; PK `(company_id, product_id, contact_id)`; UNIQUE `(company_id, product_id, conversation_id)`; FKs a `registraya_cd_contacts(id)` y `registraya_cd_conversations(id)`. Está vacía. Falta exponer la operación del Bibliotecario que la utilice.

## Objetivo

Exponer dos operaciones en `/api/bibliotecario/v1/whatsapp-continuity` para que el Constructor de bots (ALL), que no se conecta a MySQL y solo usa la API de ActivaQR, pueda:

1. Resolver qué conversación canónica existe para un contacto verificado y un producto.
2. Registrar la correspondencia de forma idempotente cuando se crea la conversación.

## Reglas comunes

- Usar la misma autenticación del Bibliotecario (`x-api-key` con la clave del Bibliotecario) y el mismo control de ámbito `company_id`/`product_id` que `/api/bibliotecario/v1/conversations`.
- `company_id` y `product_id` son UUID obligatorios en todas las peticiones; rechazar con el patrón de errores existente si faltan, son inválidos o están fuera del ámbito autorizado.
- Respuestas con el sobre habitual: `{"ok": true, "data": {...}}` o `{"ok": false, "code": "...", "error": "..."}`.
- No devolver teléfonos, correos, perfiles, mensajes ni datos personales. No exponer SQL, stack traces, nombres de variables de entorno ni claves en respuestas ni logs de prueba.
- `contact_external_ref` es el `external_ref` con el que ActivaQR ya guarda al contacto (ALL envía `ALL-<uuid>`). `external_conversation_id` es el identificador externo con el que ActivaQR ya guarda la conversación (ALL envía `ALL-<uuid>`). No aceptar teléfono ni identidad escritos en el chat como sustituto de estos campos.
- No confundir esta tabla con la tabla local homónima del Constructor de bots (PostgreSQL, migración 14). Esta tarea vive solo en ActivaQR y su MySQL `activaqr_prod`.

## Protocolo de trabajo (LLM → LLM)

1. **Verificar antes de programar.** Lee en el código real de ActivaQR cómo se guardan `external_ref` de `registraya_cd_contacts` y el identificador externo en `registraya_cd_conversations`, y cómo se resuelve el ámbito `company_id`/`product_id` en `/api/bibliotecario/v1/conversations`. No supongas nombres de columnas ni rutas.
2. **Si el esquema o las rutas no coinciden con este contrato, no improvises ni reinterpretes.** Responde `ESTADO: AJUSTE_NECESARIO` con la lista exacta de tabla/columna/ruta real y la propuesta concreta. Espera confirmación antes de programar.
3. **Si todo coincide**, implementa lo indicado, pruébalo con datos sintéticos y responde `ESTADO: LISTO`.
4. **Si hay un impedimento externo** (credencial, entorno, dependencia, código que no puedes leer), responde `ESTADO: BLOQUEADO` con la causa exacta y qué necesitas para desbloquearlo. No uses estados ambiguos ni pidas aclaraciones abiertas.
5. **La respuesta debe ser autocontenida**: ALL no lee tu repositorio; todo lo que ALL necesita para consumir la API debe estar en la respuesta y en el contrato/OpenAPI actualizado.
6. **No avances por tu cuenta** a despliegue en producción ni a cambios de esquema o de endpoints existentes. Esta instrucción no autoriza ninguna de esas acciones.

## Operación 1 · Resolver

`GET /api/bibliotecario/v1/whatsapp-continuity?company_id=<uuid>&product_id=<uuid>&contact_external_ref=<string>`

- Buscar el contacto en ActivaQR dentro de `company_id` por `external_ref = contact_external_ref`.
- Si existe el contacto, buscar en `whatsapp_continuity` por `(company_id, product_id, contact_id)`.
- Si hay fila, devolver HTTP 200:

```json
{
  "ok": true,
  "data": {
    "found": true,
    "company_id": "...",
    "product_id": "...",
    "contact_id": "<uuid interno de ActivaQR>",
    "conversation_id": "<uuid interno de ActivaQR>",
    "contact_external_ref": "ALL-...",
    "external_conversation_id": "ALL-...",
    "created_at": "2027-01-01T00:00:00.000Z",
    "updated_at": "2027-01-01T00:00:00.000Z"
  }
}
```

- Si el contacto no existe o no hay fila, devolver HTTP 200 con `ok: true` y `found: false`: `contact_id` lleva el UUID interno si el contacto existe (`null` si no existe) y `conversation_id`, `external_conversation_id`, `created_at` y `updated_at` van en `null`.
- Esta operación no escribe nada.

## Operación 2 · Registrar (idempotente)

`POST /api/bibliotecario/v1/whatsapp-continuity`

Body JSON:

```json
{
  "company_id": "<uuid>",
  "product_id": "<uuid>",
  "contact_external_ref": "ALL-<uuid>",
  "external_conversation_id": "ALL-<uuid>"
}
```

- Resolver el contacto por `(company_id, contact_external_ref)` y la conversación por `(company_id, product_id, external_conversation_id)`.
- Validar que la conversación pertenece a ese contacto y producto.
- Insertar en `whatsapp_continuity` la correspondencia `(company_id, product_id, contact_id, conversation_id)` en transacción, apoyándose en las restricciones únicas existentes.
- Si no existía fila: HTTP 201, `ok: true`, `code: "created"` y `data` con el mismo objeto de la operación 1 (`found: true`).
- Si ya existía exactamente la misma correspondencia: HTTP 200, `ok: true`, `code: "repeated"` y el mismo `data`; no modificar `created_at`.
- Si existía fila para ese contacto/producto con otra `conversation_id`: no sobrescribir. HTTP 409, `ok: false`, `code: "continuity_conflict"` y `data: {"existing": <objeto de la correspondencia existente>}`.
- Si la conversación ya está asignada a otro contacto en `whatsapp_continuity` (violación del UNIQUE por conversación): HTTP 409, `ok: false`, `code: "conversation_already_bound"`, sin cambios.
- Si no existe el contacto: HTTP 404, `ok: false`, `code: "contact_not_found"`.
- Si no existe la conversación: HTTP 404, `ok: false`, `code: "conversation_not_found"`.
- Si la conversación no pertenece a ese contacto/producto: HTTP 409, `ok: false`, `code: "conversation_contact_mismatch"`.
- Soporte concurrencia: dos `POST` simultáneos no deben duplicar ni sobrescribir; el segundo responde `repeated`, `continuity_conflict` o `conversation_already_bound` según lo que decidan las claves únicas.

## Fuera de alcance

- No modificar el esquema ni los datos de `registraya_cd_contacts`, `registraya_cd_conversations`, `registraya_cd_turns`, `registraya_cd_messages` ni `whatsapp_continuity`.
- No cambiar el comportamiento de `POST /api/bibliotecario/v1/conversations`, `PATCH /contacts`, turnos ni mensajes. La continuidad se registra solo con la API nueva.
- No conceder SQL libre, no exponer MySQL y no añadir borrado ni expiración automática de la correspondencia.
- No tocar el repositorio del Constructor de bots.

## Pruebas y entrega

- Actualizar contrato/OpenAPI y documentación del Bibliotecario con ambas rutas, request, response y códigos de error.
- Probar con datos sintéticos (`TEST-ALL-<runId>-` o equivalente) y limpiar lo sintético: creación, repetición, conflicto con otra conversación, conversación de otro contacto, ámbito inválido y clave inválida. No usar contactos ni conversaciones reales.
- Entregar commit de ActivaQR, archivos/rutas modificados, extracto del contrato u OpenAPI, evidencia de pruebas y confirmación de que no hubo cambios de esquema. No desplegar en producción sin autorización de César.

## Formato obligatorio de respuesta de ActivaQR

Responder en este orden, sin resumen comercial ni prosa adicional:

1. `ESTADO:` `LISTO` | `AJUSTE_NECESARIO` | `BLOQUEADO`.
2. `SUPUESTOS_VERIFICADOS:` solo si es `LISTO`, nombres reales de tabla/columnas usadas y archivo donde los verificaste.
3. Si es `AJUSTE_NECESARIO`: lista exacta de campos, tablas o rutas donde el contrato no coincide con el esquema real y la propuesta concreta con nombres exactos. No programar todavía si hay desviación de rutas o campos.
4. Si es `BLOQUEADO`: causa exacta y qué necesitas.
5. Si es `LISTO`: commit, archivos modificados y rutas implementadas.
6. Ejemplos reales de request/response para `created`, `repeated`, `found:false` y `continuity_conflict`.
7. Evidencia de pruebas y limpieza de datos sintéticos.
8. Confirmación de que no se modificó el esquema ni endpoints existentes.
9. Dependencias o riesgos para que ALL consuma la API.

Usa exactamente esos rótulos en mayúsculas para que ALL pueda procesar la respuesta sin ambigüedad.
