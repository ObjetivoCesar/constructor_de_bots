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
| Resolución de continuidad por contacto verificado | 0 | `public_chat.whatsapp_thread()`: consulta fija por empresa/producto/contacto, sin SQL del LLM | `$0.00` |
| Diagnóstico de evidencia/logs del Constructor en VPS | 0 | Consulta fija `READ ONLY` con ámbito local resuelto por códigos; ver [protocolo-diagnostico-vps.md](protocolo-diagnostico-vps.md) | `$0.00` |
| Registro de `execution_trace` y `system_log` | 0 | Vía `write_request.json` (`SYSTEM_TRACER`) — sin bypass | `$0.00` |
| Selección de `intent` / clasificación `OUT_OF_PRODUCT_SCOPE` vs `MISSING_AUTHORIZED_DATA` | 1 | Clasificador structured output (fuera de esta skill) | `$0.04/M` |
| Traducción humana de `EMPTY` (`vacio: true`) y respuestas | 2–3 | Redactor LLM (fuera de esta skill; nunca `"0 datos"` ni `"N/A"`; escalable según `ADR-018` #3) | `$0.15/M`–`$3.00/M` |

## Presupuesto de contexto (Regla #7 v7.1)

- `SKILL.md` + `roles/01_lectura_aislada.md` + `roles/02_escritura_y_correccion.md` deben permanecer **bajo 15.000 caracteres combinados**.
- `contracts/*.json` se cargan directamente en runtime Python y bajo demanda al editar contratos.
- Esta skill es síncrona local (`local_sync_db_gate`) y no despacha a una cola de jobs.

## Continuidad de canal verificado

La definición oficial de `whatsapp_continuity` está en `db/migrations/20270101000014_whatsapp_continuity.sql`; en el despliegue vive en la base PostgreSQL configurada para el motor. No es una columna de ficha ni sustituye a `attribution`.

- **Dónde consultarla:** únicamente mediante la operación interna `apps/api/app/public_chat.py::whatsapp_thread()`, llamada desde `session()` después de verificar el handoff. El LLM no ejecuta esa consulta ni recibe permiso para elegir tablas.
- **Cómo usarla:** al abrir con la persistencia de ActivaQR activa, primero se consulta la autoridad remota (`GET /api/bibliotecario/v1/whatsapp-continuity`); si existe correspondencia se adopta su `external_conversation_id` (`ALL-<uuid>`) y se repara el espejo local. Si no existe, buscar por `(company_id, product_id, contact_id)` del ámbito de servidor, recuperar un hilo anterior del mismo contacto verificado o crear uno y guardar la correspondencia local; luego, en la sincronización posterior a la apertura, se registra la correspondencia remota (`POST` idempotente). Si la consulta remota falla y hay espejo local, se usa el espejo; si no hay espejo, se devuelve error controlado para no abrir un hilo nuevo a ciegas. Nunca identificar por nombre, correo ni teléfono escrito en el chat.
- **Origen de cada entrada:** la continuidad no extrae ni reemplaza el enlace inicial. Cada turno conserva su propia atribución; el primer turno conserva el origen inicial y los posteriores conservan el QR por el que volvieron.
- **Vigencia:** la correspondencia no tiene `expires_at`. Las cookies y el handoff de 24 horas caducan el acceso, no los mensajes. El esquema actual no define borrado automático de conversaciones; la política de retención sigue pendiente y no debe inventarse una expiración.
- **Permisos:** `all_app` tiene `SELECT`, `INSERT` y `UPDATE` (necesario para reparar el espejo local cuando ActivaQR devuelve otra conversación canónica); RLS exige empresa y producto. No se añade un intent público de lectura/escritura para esta tabla.

## Frontera con ActivaQR: las tablas viven en `activaqr_prod` (MySQL)

- Las tablas `registraya_cd_contacts`, `registraya_cd_conversations`, `registraya_cd_turns`, `registraya_cd_messages`, las demás `registraya_cd_*` y la tabla `whatsapp_continuity` de ActivaQR pertenecen a ActivaQR y viven en su MySQL `activaqr_prod`. El Constructor no abre MySQL ni usa credenciales de esa base; cualquier lectura o escritura debe pasar por la API autenticada de ActivaQR respetando `company_id`/`product_id`.
- **No confundir dos tablas homónimas:**
  - `whatsapp_continuity` local del Constructor: PostgreSQL del motor, migración `db/migrations/20270101000014_whatsapp_continuity.sql`, consultada solo por `apps/api/app/public_chat.py::whatsapp_thread()`, con RLS por `app.company_id`/`app.product_id`.
  - `whatsapp_continuity` de ActivaQR: MySQL `activaqr_prod`, creada por ActivaQR el 2027-01-01 (su VPS en commit `bf71c78`, migración aplicada manualmente en producción y reportada con 0 filas). Columnas `char(36)`, `created_at`/`updated_at` `datetime(6)`, PK `(company_id, product_id, contact_id)`, única `(company_id, product_id, conversation_id)`, índices `idx_wc_contact`/`idx_wc_conversation`, FKs `fk_wc_contact` → `registraya_cd_contacts(id)` y `fk_wc_conversation` → `registraya_cd_conversations(id)`, InnoDB `utf8mb4_unicode_ci`. Rollback reportado: `DELETE /api/admin/migrations/whatsapp-continuity` (requiere `x-admin-key`, nunca guardar la clave aquí) o `scripts/migrations/20270101_whatsapp_continuity_down.sql` de ActivaQR. No está en el bucle automático de deploy de ActivaQR.
- ActivaQR implementó localmente (commit `d43a247`, no desplegado aún en su VPS) la API `/api/bibliotecario/v1/whatsapp-continuity`: `GET` resuelve por `contact_external_ref` y `POST` registra de forma idempotente con `contact_external_ref` + `external_conversation_id`, con ámbito `company_id`/`product_id` y `x-api-key`. Mientras no se despliegue, la ruta responde 404 en producción.
- El Constructor ya quedó adaptado localmente: `apps/api/app/activaqr_adapter.py` tiene `get_whatsapp_continuity()` y `register_whatsapp_continuity()`; `apps/api/app/activaqr_persistence.py` tiene `resolve_continuity()` y `register_continuity()`, y `sync_current(..., publish_continuity=True)` registra la continuidad al abrir; `public_chat.py::whatsapp_thread()` consulta la autoridad remota al abrir cuando la persistencia está activa y repara el espejo local (por eso la migración 14 concede `UPDATE`). Prohibido conectar MySQL directamente desde el Constructor. Pendiente de commit, validación funcional y despliegue del Constructor; la integración se probó con ActivaQR simulado en `scripts/prueba-continuidad-qr.py` (`isolated-remote`).
