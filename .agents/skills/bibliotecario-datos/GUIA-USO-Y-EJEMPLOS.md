# Guía simple — Cómo pedirle datos al `bibliotecario-datos` (`v0.1.0`)

Esta guía es la **referencia única en lenguaje claro** para que César y cualquier futuro LLM o agente sepan exactamente cómo entra y sale una petición. **No** carga en el presupuesto de prompt de `roles/` (`15.000` chars).

---

## 1. Tu idea mental es correcta (con un detalle clave de seguridad)

Funciona como una **ventanilla de banco**:
- **Caja 1 — El sobre sellado (`trusted_scope` y `trace_meta`):** lo llena **el servidor**, *nunca* el LLM ni el usuario. Ahí van `company_id`, `product_id`, el rol (`BOT_PUBLICO`) y el `conversation_id` / `trace_id`.
- **Caja 2 — El ticket (`intent` + `params` o `payload`):** es lo **único** que elige el LLM, de un **menú cerrado**. No puede pedir una tabla libre, no puede escribir SQL y no puede inventar campos.

> **Regla única para todos los LLMs futuros:** ninguno puede pedir datos «a su manera». Todos arman únicamente la **Caja 2** usando los `intent` definidos en `contracts/read_request.json` y `contracts/write_request.json`. Si falta un campo o sobra uno, la ventanilla rechaza la petición antes de tocar PostgreSQL.

---

## 2. ¿Esta skill es definitiva o crecerá con Contacto Digital?

Es la **`v0.1.0` (el molde base)**. Cuando construyamos Contacto Digital y aparezcan tablas o preguntas nuevas:
- **NO** se crea una segunda skill ni se cambia la forma de pedir.
- Solo se **agrega el nuevo `intent`** (o `entity_key`) al mismo contrato, se sube la versión (`0.2.0`), se actualiza el validador y todos los LLMs siguen usando la misma ventanilla.

---

## 3. Tres ejemplos reales (validados contra los contratos `v0.1.0`)

### Ejemplo A — Pedir información (lectura: `search_knowledge_entries`)
```json
{
  "contract_version": "0.1.0",
  "request_id": "11111111-1111-4111-8111-111111111111",
  "trusted_scope": {
    "company_id": "11111111-1111-4111-8111-111111111111",
    "product_id": "22222222-2222-4222-8222-222222222222",
    "actor_role": "BOT_PUBLICO",
    "channel_type": "WIDGET_LOCAL",
    "input_connection_id": "33333333-3333-4333-8333-333333333333"
  },
  "trace_meta": {
    "trace_id": "44444444-4444-4444-8444-444444444444",
    "parent_span_id": null,
    "conversation_id": "55555555-5555-4555-8555-555555555555",
    "message_id": "33333333-3333-4333-8333-333333333333",
    "emitted_at": "2026-12-26T15:00:00Z"
  },
  "intent": "search_knowledge_entries",
  "params": {
    "query_text": "precio anual",
    "limit": 5
  }
}
```
*Lo único que decide el LLM aquí es `intent` y `params`. El resto lo sella el servidor.*

### Ejemplo B — Qué devuelve cuando NO hay dato (`EMPTY`, nunca inventa ni dice «0»)
```json
{
  "contract_version": "0.1.0",
  "request_id": "11111111-1111-4111-8111-111111111111",
  "trace_id": "44444444-4444-4444-8444-444444444444",
  "intent": "search_knowledge_entries",
  "status": "EMPTY",
  "source_keys": ["knowledge_entry"],
  "consulted_at": "2026-12-26T15:00:01Z",
  "vacio": true,
  "row_count": 0,
  "rows": [],
  "nota": "Sin entradas aprobadas para esta consulta; traducir a lenguaje humano.",
  "human_translation_required": true,
  "vigencia_hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "error_code": null,
  "error_message": null
}
```
*Cuando llega `human_translation_required: true`, el LLM debe responder amablemente (ej. ofrecer consultar con un asesor), nunca «0 datos» ni «N/A».*

### Ejemplo C — Guardar un mensaje del cliente (escritura: `append_conversation_turn`)
```json
{
  "contract_version": "0.1.0",
  "request_id": "11111111-1111-4111-8111-111111111111",
  "request_hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "trusted_scope": {
    "company_id": "11111111-1111-4111-8111-111111111111",
    "product_id": "22222222-2222-4222-8222-222222222222",
    "actor_role": "BOT_PUBLICO",
    "channel_type": "WIDGET_LOCAL",
    "input_connection_id": "33333333-3333-4333-8333-333333333333"
  },
  "trace_meta": {
    "trace_id": "44444444-4444-4444-8444-444444444444",
    "parent_span_id": null,
    "conversation_id": "55555555-5555-4555-8555-555555555555",
    "message_id": "33333333-3333-4333-8333-333333333333",
    "emitted_at": "2026-12-26T15:00:00Z"
  },
  "intent": "append_conversation_turn",
  "payload": {
    "conversation_id": "55555555-5555-4555-8555-555555555555",
    "client_turn_id": "turn-001",
    "role": "user",
    "raw_text": "Hola, quiero informacion."
  },
  "correction_witness": null
}
```
*El servidor calcula `request_hash` para evitar guardar el mismo mensaje dos veces si hay un reintento.*

---

## 4. Guía exacta para conectar tu CRM a la base de datos (estado post-H5, migración `000010`)

Esta sección documenta **exactamente qué leer, qué no leer y qué garantiza PostgreSQL** cuando tu CRM se conecte.

### 4.1. Regla de oro de aislamiento (obligatoria en cada transacción)
El CRM debe usar un rol **sin `BYPASSRLS`** (`all_readonly` para solo lectura o `all_app` si requiere escritura autorizada) y ejecutar en **cada transacción**:
```sql
BEGIN;
SELECT set_config('app.company_id', '<company_uuid>', true);
SELECT set_config('app.product_id', '<product_uuid>', true);
-- Consultas aquí (solo verás datos de esa empresa y producto)
COMMIT;
```

### 4.2. Tabla/vista oficial que debe leer el CRM

| Necesidad del CRM | Objeto oficial | Qué garantiza | Qué evitar |
|---|---|---|---|
| **Ficha vigente del contacto** | **`v_crm_product_dossier`** | `security_invoker = true` (aplica RLS), 1 fila vigente por `(company_id, product_id, contact_id, field_key, finalidad)`, desempate determinista `created_at DESC, ordinal DESC, id DESC`. | No hagas `SELECT ... FROM product_dossier` sin `v_crm_product_dossier` ni uses `quote` como si fuera siempre el nombre elegido. |
| **Historial de correcciones** | `correction_witness` | Valor previo, valor nuevo, motivo (acotado a `300` chars), `previous_id`/`next_id`, `authorized_role`. | No sobrescribas `product_dossier`; es append-only. |
| **Dudas pendientes/resueltas e incidentes** | `conversation_context.report` (`jsonb`) | `report->'dudas'` (estado, candidatos, pregunta, `pregunta_opciones`, `resolucion`) y `report->'incidentes'` (`EXTRACCION_SIN_RESPALDO`). | No asumas que una duda abierta significa campo vacío o que `product_dossier` contiene candidatos no confirmados. |
| **Aclaraciones tardías mostradas** | `turn_evidence` (`stage = 'aclaracion_mostrada'`, `status = 'succeeded'`) | Constancia única append-only de cuándo se mostró una aclaración tardía al cliente. | No mezcles aclaraciones no mostradas (`shown_at IS NULL`) como preguntas ya vistas. |
| **Mensajes originales y etiquetas** | `conversation_message` + `extracted_fact` | Texto íntegro por autor (`user`/`assistant`) y etiquetas tentativas con cita literal (`EVO-013`). | No trates `extracted_fact` como dato confirmado de ficha. |

### 4.3. Ejemplo real de fila en `v_crm_product_dossier` tras resolver `"el segundo"` (Caso B)
```json
{
  "company_id": "11111111-1111-4111-8111-111111111111",
  "product_id": "22222222-2222-4222-8222-222222222222",
  "contact_id": "...",
  "field_key": "empresa",
  "field_value": "Motor Azul",
  "quote": "el segundo",
  "finalidad": "tarjeta",
  "titular": "titular",
  "origen_resolucion": "posicion",
  "is_positional_selection": true,
  "doubt_id": "duda_...",
  "quote_warning": "quote contiene la selección literal (ej. el segundo); leer evidence_chain para el vínculo de 3 mensajes",
  "evidence_chain": {
    "doubt_id": "duda_...",
    "campo": "empresa",
    "finalidad": "tarjeta",
    "origen": "posicion",
    "posicion": 2,
    "valor_elegido": "Motor Azul",
    "mencion_original": [
      { "valor": "Taller Norte", "mensaje_id": "<msg_T1>", "cita": "Taller Norte", "titular": "titular" },
      { "valor": "Motor Azul", "mensaje_id": "<msg_T1>", "cita": "Motor Azul", "titular": "titular" }
    ],
    "pregunta_mostrada": {
      "id": "resp_...",
      "origen": "respuesta",
      "opciones": ["Taller Norte", "Motor Azul"],
      "message_id": "<msg_assistant_T1>",
      "shown_at": "2026-12-30T22:00:00Z"
    },
    "seleccion_turn_id": "<turn_T2>",
    "seleccion_message_id": "<msg_user_T2>",
    "seleccion_cita": "el segundo"
  }
}
```

### 4.4. Qué sigue pendiente antes de conectar el CRM en producción
1. **Re-auditoría adversarial** sobre las correcciones `AD-01`–`AD-19` de la sesión 49.
2. **Prueba con DeepSeek real** y validación funcional personal de César.
3. **Contratos JSON Schema `v0.2.0`** para elevar las validaciones Pydantic de `product_dossier`/`dudas`/`aclaracion_mostrada`/`follow_up` dentro de `write_request.json` y `read_request.json`.
4. **Deudas pre-VPS ya registradas** (`BD-003`, `BD-009`): revocar `DELETE`/restringir permisos amplios de `all_app` y volver append-only `execution_trace` en PostgreSQL.
