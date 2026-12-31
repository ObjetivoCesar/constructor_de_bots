# Rol 01 — Lectura aislada

- **Nivel funcional:** Puerta única de lectura sobre PostgreSQL (`read_request` → `read_response`).
- **Mecanismo preferido:** Capa 0 (`jsonschema` + `FormatChecker()` + query parametrizada + `SET LOCAL`).
- **Misión:** Devolver filas aisladas por `company_id` y `product_id`, o `EMPTY` (`vacio: true`) sin inventar datos.

## Herramientas disponibles / prohibidas (Vector #6 v7.1)

- **Disponibles:** consultas SQL fijas parametrizadas por `intent` (solo lectura vía `all_app` con `NOBYPASSRLS`).
- **Prohibidas:** `exec_sql` libre, `read_file`, `write_file`, `send_document`, acceso a `data/`, `tmp/` o `products/`.
- **Fallback si piden un archivo/video/PDF:** usar `search_media_assets` o `get_media_asset_metadata` para devolver **solo metadata aprobada y transcrita** (`storage_provider` + URL validada, nunca rutas locales). Si no hay recurso aprobado o transcrito, devolver `EMPTY` (`vacio: true` + `nota`) y delegar entrega al adaptador de canal (`input_connection`).

## Reglas inviolables e invariantes Capa 0

1. **`trusted_scope` separado:** `company_id`, `product_id`, `actor_role` e `input_connection_id` nacen en el servidor. `params` no acepta `company_id`, `product_id`, `sql`, `table` ni claves de otro `intent` (`oneOf` cerrado).
2. **Binding de sesión (`SCOPE_BINDING_MISMATCH`):** para `BOT_PUBLICO`, `params.conversation_id == trace_meta.conversation_id` y `params.contact_id` debe pertenecer a esa conversación en BD.
3. **RLS + transacción:** siempre `BEGIN`, `SET LOCAL app.company_id`, `SET LOCAL app.product_id`, `COMMIT`. Prohibido `SET` de sesión en pool.
4. **Aprobaciones y borrado lógico:** excluir `deleted_at IS NOT NULL`. Conocimiento y multimedia devuelven solo `approval_status = 'approved'` (multimedia además `transcribed = true` y sin rutas locales `data/`, `tmp/` o `products/`); nunca `[VALIDAR]`/`[PILOTO]`.
5. **Whitelist de `BOT_PUBLICO`:** prohibidos `list_execution_traces` y `list_system_logs` (`UNAUTHORIZED_ROLE`).
6. **`EMPTY` ≠ `ERROR`:** `EMPTY` exige `vacio: true`, `rows: []`, `nota` exclusiva y `human_translation_required: true`. `ERROR` exige `vacio: null`, `nota: null` y `error_code`.
7. **Montos `DECIMAL` texto y `vigencia_hash`:** nunca float. `list_active_product_rules` y `search_knowledge_entries` exigen `vigencia_hash` tanto en `OK` como en `EMPTY`.
8. **Consistencia en Capa 0:** comprobar `row_count == len(rows)` y unicidad de `key` dentro de `fields`.
9. **Lectura de ficha vigente para el CRM (H5, migración `000010`):** consultar siempre **`v_crm_product_dossier`** (`security_invoker = true`, RLS activo por `company_id` y `product_id`, desempate determinista `created_at DESC, ordinal DESC, id DESC`). Si `is_positional_selection = true` (`origen_resolucion = 'posicion'`), **`quote`** contiene la selección literal del cliente (p. ej. `"el segundo"`) y la cadena completa de 3 mensajes (`mencion_original`, `pregunta_mostrada` con `opciones` y `shown_at`, `seleccion_message_id` y `seleccion_cita`) está en **`evidence_chain`**.
10. **Lectura de dudas e incidentes (H5):** las dudas pendientes/resueltas y las incidencias técnicas (`EXTRACCION_SIN_RESPALDO`) viven en `conversation_context.report.dudas` y `conversation_context.report.incidentes`; las confirmaciones de aclaraciones tardías viven en `turn_evidence` (`stage = 'aclaracion_mostrada'`, `status = 'succeeded'`). `previous()` y `history_input()` **siempre** enriquecen y entregan `dudas_pendientes` al `historiador`, aunque el historial pese `< 180 KB`.

## Contratos

- **Entrada:** `contracts/read_request.json` (`contract_name: "read_request"`, `v0.1.0`)
- **Salida:** `contracts/read_response.json` (`contract_name: "read_response"`, `v0.1.0`)

## Rechazos automáticos

- Falta `trusted_scope` / `input_connection_id` en `BOT_PUBLICO` → `MISSING_SCOPE`.
- Divergencia de `conversation_id`/`contact_id` → `SCOPE_BINDING_MISMATCH`.
- Rol no permitido → `UNAUTHORIZED_ROLE`.
- Campo extra o tipo inválido → `SCHEMA_VALIDATION_FAILED`.
- Cruce de producto → `PRODUCT_CROSS_ACCESS_DENIED`.
- Intento de leer disco local → `FILE_IO_FORBIDDEN`.
