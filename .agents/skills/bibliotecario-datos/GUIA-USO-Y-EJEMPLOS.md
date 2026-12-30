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
