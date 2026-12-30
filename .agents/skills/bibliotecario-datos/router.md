# Router de capas — `bibliotecario-datos` v0.1.0

Toda validación, acceso a datos, hash y control de seguridad se ejecuta en **Capa 0 (determinística)**. Nunca se delega a un LLM escribir SQL, validar `company_id`/`product_id`, comprobar citas ni calcular hashes.

| Tarea | Capa | Mecanismo | Coste aprox. (`v7.1` §3.2) |
|---|---|---|---|
| Inyección de `trusted_scope` desde `input_connection` | 0 | Adaptador backend (configuración, nunca chat) | `$0.00` |
| Validación de contratos con `FormatChecker` real (`date-time` vía `datetime.fromisoformat` / `rfc3339-validator`) | 0 | `jsonschema` Draft 2020-12 (`contracts/*.json`) | `$0.00` |
| Chequeo de rol, `SCOPE_BINDING_MISMATCH` y `row_count == len(rows)` | 0 | Gate determinístico en Python | `$0.00` |
| Cálculo de `request_hash` (JCS UTF-8) e idempotencia | 0 | SHA-256 + consulta previa por `request_id` | `$0.00` |
| Cálculo de `vigencia_hash` (reglas/conocimiento) | 0 | SHA-256 del conjunto ordenado devuelto | `$0.00` |
| Detección anti-SQL/DDL y `FILE_IO_FORBIDDEN` | 0 | Gate cerrado por `intent` (enums, cero SQL libre) | `$0.00` |
| Verificación literal `source_quote` ⊆ `raw_text` (`turn_id`) | 0 | Comparación exacta en backend antes de aceptar | `$0.00` |
| Chequeo `NO_OP_CORRECTION` y `CONFLICT_RECORD_EXISTS` | 0 | Comparación `previous` vs `next` / existencia en BD | `$0.00` |
| Contador de 3 rechazos y lock `TRACE_LOCKED_AFTER_REJECTIONS` | 0 | Orquestador backend (`SYSTEM_TRACER`) | `$0.00` |
| Plantilla neutra `nota` en `EMPTY` | 0 | Texto fijo por `intent` (sin inventar datos) | `$0.00` |
| Transacción PG18 con `SET LOCAL` + RLS (`all_app`) | 0 | Query fija parametrizada por `intent` | `$0.00` |
| Registro de `execution_trace` y `system_log` | 0 | Vía `write_request.json` (`SYSTEM_TRACER`) — sin bypass | `$0.00` |
| Selección de `intent` / clasificación `OUT_OF_PRODUCT_SCOPE` vs `MISSING_AUTHORIZED_DATA` | 1 | Clasificador structured output (fuera de esta skill) | `$0.04/M` |
| Traducción humana de `EMPTY` (`vacio: true`) y respuestas | 2–3 | Redactor LLM (fuera de esta skill; nunca `"0 datos"` ni `"N/A"`; escalable según `ADR-018` #3) | `$0.15/M`–`$3.00/M` |

## Presupuesto de contexto (Regla #7 v7.1)

- `SKILL.md` + `roles/01_lectura_aislada.md` + `roles/02_escritura_y_correccion.md` deben permanecer **bajo 15.000 caracteres combinados**.
- `contracts/*.json` se cargan directamente en runtime Python y bajo demanda al editar contratos.
- Esta skill es síncrona local (`local_sync_db_gate`) y no despacha a una cola de jobs.
