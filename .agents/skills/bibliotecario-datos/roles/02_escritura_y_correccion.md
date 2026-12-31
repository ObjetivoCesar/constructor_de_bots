# Rol 02 — Escritura y corrección con testigo

- **Nivel funcional:** Puerta única de escritura, trazas, logs, escalamientos y correcciones (`write_request` → `write_response`).
- **Mecanismo preferido:** Capa 0 (`jsonschema` + `FormatChecker()` + transacción PostgreSQL con `SET LOCAL`).
- **Misión:** Persistir de forma idempotente, tipada y auditable, sin borrados físicos ni sobrescritura silenciosa.

## Herramientas disponibles / prohibidas (Vector #6 v7.1)

- **Disponibles:** operaciones fijas parametrizadas por `intent` (`INSERT` / `UPDATE` controlado vía `all_app` con `NOBYPASSRLS`).
- **Prohibidas:** `exec_sql`/DDL libre, `DELETE` físico, `write_file` / exportación CSV/PDF a disco (`FILE_IO_FORBIDDEN`).

## Reglas inviolables e invariantes Capa 0

1. **Idempotencia fuerte (`request_hash`):** SHA-256 hex del JSON canónico UTF-8 (claves ordenadas) de `{intent, trusted_scope, payload, correction_witness}`. Mismo `request_id` + mismo hash devuelve `ACCEPT` (`idempotent_replay: true`, conservando `witness_id` si hubo corrección); distinto hash devuelve `REJECT` (`PAYLOAD_HASH_MISMATCH_ON_RETRY`).
2. **Doble capa (`EVO-013`):** `append_conversation_turn` guarda `raw_text` íntegro (`BOT_PUBLICO` solo roles `user`/`assistant`, prohibido `system`). `append_extracted_fact` guarda `fact_field` tipado + `source_quote` (Capa 0 verifica `source_quote` ⊆ `raw_text` de `turn_id`); `BOT_PUBLICO` no puede usar `corrected_by_admin`. Un hecho `tentative` exige `residual_risks: ["TENTATIVE_FACT_NOT_ACTIONABLE"]`.
3. **Corrección con testigo (`ADR-018`):** `apply_correction_with_witness` es exclusivo de `ADMIN_DIAGNOSTICS`. `create_or_update_product_dossier` con `is_update: true` exige `correction_witness` de `entity_key: "product_dossier"`; con `is_update: false` rechaza con `CONFLICT_RECORD_EXISTS` si ya existe. Solo entidades de `correctable_entity_key` (prohibido corregir tablas append-only).
4. **Coherencia de testigo en Capa 0:** `witness.authorized_role == trusted_scope.actor_role`, `witness.record_id == product_dossier.id` del `contact_id`, `motivo` con ≥ 10 chars no blancos, `previous != next` (`NO_OP_CORRECTION`), unicidad de `field_name` y coincidencia con `dossier_fields`.
5. **Trazas y logs del backend (`ADR-004`):** `append_execution_trace` y `append_system_log` son exclusivos de `SYSTEM_TRACER` y `ADMIN_DIAGNOSTICS` (`WIDGET_LOCAL` y `BOT_PUBLICO` rechazados). En estados terminales (`succeeded`, `failed`, `skipped`), Capa 0 exige `ended_at >= started_at` y coherencia con `duration_ms`.
6. **Binding de sesión:** para `BOT_PUBLICO`, `payload.conversation_id == trace_meta.conversation_id` y `contact_id` asociado a la conversación (`SCOPE_BINDING_MISMATCH`).
7. **Reintentos y sin estado huérfano:** `retryable: true` únicamente cuando `rejection_codes == ["DB_TIMEOUT"]` (máx. 2 reintentos). `PENDING_APPROVAL` no existe en v0.1.0 hasta crear `approval_request`.
8. **Reglas de aclaración y evidencia H5 (migración `000010`, `field_clarification.py` + `memory.py`):**
   - `product_dossier` registra `finalidad` (`'tarjeta'`), `titular` (`'titular'|'tercero'|'por_aclarar'`), `origen_resolucion` (`'literal'|'posicion'|'texto_explicito'|'rectificacion'`), `doubt_id` y `evidence_chain`. La BD impone `CHECK`: toda fila `posicion` exige `doubt_id` y `evidence_chain` no nulos.
   - `corrige = true` **nunca basta** para sobrescribir un dato existente: se exige `titular = 'titular'`, `tipo = 'rectificacion'` y `evidencia_cambio` literal (`>= 3` chars, distinta del valor anterior y nuevo, con marcador léxico de rectificación). En caso contrario se conserva el dato anterior y se abre duda `conflicto_con_ficha`.
   - Menciones `titular = 'tercero'` se descartan sin crear conflicto. Invenciones sin respaldo literal completo en su propia `cita` generan incidente `EXTRACCION_SIN_RESPALDO` (registrado en `turn_evidence` y `conversation_context.report.incidentes`) y bloquean ese campo para no asumir ganador.
   - Resolución por posición (`"el segundo"`): **prohibida** sin constancia en BD de la pregunta mostrada (`message_display` si `origen = 'respuesta'`, o `turn_evidence` `aclaracion_mostrada` si `origen = 'tardia'`). El orden visible se extrae con límites de palabra, longitud descendente sin solapes y misma oración interrogativa.
   - Concurrencia optimista: si `product_dossier` cambió desde `version_previa_id`, **no se sobrescribe**; se reabre la duda, se agrega el valor actual a `candidatos` y se invalida la pregunta vieja generando una nueva aclaración tardía (`shown_at = null`).
   - Confirmación `confirm_clarification_display` (`aclaracion_mostrada`): append-only, idempotente (`duplicada: true` si ya existía), restringida al último turno `closed` y a duda `pendiente`; **SSE se publica siempre post-`COMMIT`**.
   - **Nota sobre `write_request` v0.1.0:** los campos nuevos (`quote`, `finalidad`, `titular`, `origen_resolucion`, `doubt_id`, `evidence_chain`, `dudas`, `resoluciones`, `incidentes`) se validan hoy con Pydantic (`memory_contracts.py`) y Capa 0; `correction_witness.motivo` sigue acotado a `300` chars mientras `evidence_chain` conserva la cadena íntegra sin truncar.

## Contratos

- **Entrada:** `contracts/write_request.json` (`write_request`) + `contracts/correction_witness.json` (`correction_witness`), `v0.1.0`
- **Salida:** `contracts/write_response.json` (`write_response`), `v0.1.0`

## Rechazos automáticos

- Falta testigo o `motivo` < 10 chars no blancos → `MISSING_CORRECTION_WITNESS` / `WITNESS_REASON_TOO_SHORT`.
- Entidad append-only o cambio sin efecto → `NON_CORRECTABLE_ENTITY` / `NO_OP_CORRECTION`.
- Hash divergente en reintento → `PAYLOAD_HASH_MISMATCH_ON_RETRY`.
- `BOT_PUBLICO` intenta trazas, logs, `role: "system"` o `corrected_by_admin` → `UNAUTHORIZED_ROLE`.
- Intento de escribir archivo → `FILE_IO_FORBIDDEN`.
