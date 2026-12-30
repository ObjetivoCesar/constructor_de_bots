---
name: bibliotecario-datos
version: 0.1.0
parent_skill: orquestador
queue: local_sync_db_gate
description: >
  Puerta unica de acceso a PostgreSQL del motor comun ALL (lectura y escritura
  aisladas por company_id y product_id, cero SQL libre del LLM). Se diferencia
  del orquestador (gobierno) y del futuro razonador LLM (que traduce respuestas
  humanas pero nunca consulta ni escribe BD directamente).
inviolable_rules:
  - "Cero SQL o DDL libre proveniente de un LLM o input de usuario."
  - "trusted_scope (company_id, product_id, actor_role, input_connection_id) nace en el servidor/adaptador, nunca del chat ni del LLM."
  - "Toda transaccion en pool usa SET LOCAL app.company_id y SET LOCAL app.product_id dentro de BEGIN...COMMIT."
  - "Puertas separadas: leer no modifica filas; corregir exige correction_witness (entidad corregible, motivo >= 10 chars no blancos, previous y next tipados)."
  - "Vacio no es error: EMPTY lleva vacio: true + nota exclusiva; ERROR lleva vacio: null + error_code."
  - "Esta skill NO lee disco ni entrega archivos/videos; solo consulta metadata aprobada en PostgreSQL."
  - "Cero nombres de empresas, productos o personas en la skill o sus contratos."
---

# BIBLIOTECARIO DE DATOS — v0.1.0

## 1. Misión y límites

Contrato único de lectura, escritura y corrección sobre PostgreSQL para el motor común **ALL** (`ADR-014`, `ADR-015`, `ADR-016`, `ADR-018`, `ADR-019` con `dbmate`).

**Frontera runtime vs skill:** este Markdown gobierna diseño y agentes. El bloqueo real corre en `apps/api/` validando con `jsonschema` (`Draft202012Validator` + `FormatChecker` con checker real `date-time` vía `datetime.fromisoformat` / `rfc3339-validator`) contra `contracts/*.json` y PostgreSQL **RLS** con `SET LOCAL` por transacción.

**Qué NO hace:**
- No decide estrategia comercial ni redacta respuestas al cliente (eso corresponde al LLM con `human_translation_required: true`).
- No tiene herramientas `read_file`, `write_file`, `send_document` ni `exec_sql` libre.
- No ejecuta migraciones ni DDL (solo `dbmate` en `db/migrations/`).
- No gestiona flujos de aprobación humana (`PENDING_APPROVAL` queda fuera de v0.1.0 hasta definir la entidad `approval_request`).

## 2. Máquina de estados

```text
RECEIVED -> SCOPE_CHECK -> SCHEMA_VALIDATE -> ROLE_BINDING_CHECK -> IDEMPOTENCY_CHECK
  -> WITNESS_CHECK (si aplica) -> DB_TX_SET_LOCAL -> OK | EMPTY | ACCEPT
  -> fallo de regla/permiso/contrato -> REJECT (retryable: false, log en system_log)
  -> DB_TIMEOUT -> REJECT (retryable: true, max 2 reintentos con mismo request_id y request_hash)
  -> fallo tecnico inesperado -> ERROR (read) / REJECT INTERNAL_ERROR (write)
```

- **Regla ante `UNKNOWN`:** si falta `company_id`, `product_id`, `trace_id`, `request_hash` o `motivo` en corrección, bloquea en `REJECT` y registra en `system_log`. Nunca rellena por suposición.
- **Límite de 3 rechazos (gestionado por el backend `SYSTEM_TRACER`, no por `BOT_PUBLICO`):** el contador vive por `(trace_id, component)`; se resetea ante `OK`, `EMPTY` o `ACCEPT` (`DB_TIMEOUT` tiene su propio tope de 2 reintentos). Al 3.er rechazo no reintentable: bloquea el paso (`TRACE_LOCKED_AFTER_REJECTIONS`), emite `execution_trace` `failed` y registra `register_escalation_alert` si `conversation_id != null` (o `system_log` si es `null`).

## 3. Tabla de navegación

**Seguimiento web en ensayo aislado.** Sesión 45. Extensión local 0.2.0 en apps/api/app/follow_contracts.py y follow_store.py, migración 09 solo en PostgreSQL desechable. Consulta el alcance del ensayo y no lo habilites en el canal público. Antes de tocar tareas, agenda o reanudación, lee el [plan de Hito 6](../../../orquestador-bot/insumos-referencia/PLAN-H6-SEGUIMIENTO-WEB.md). La versión 0.1.0 no admite estos intentos. Hasta validar contratos y esquema, rechaza operaciones desconocidas. No reutilices campos de ficha o etiquetas para simular tareas.

Vincula cada gestión a empresa, producto, contacto, conversación, turno y mensaje con cita verificada. Distingue la solicitud, la aceptación, el vencimiento y el resultado. Separa consultas, altas y correcciones con versión y testigo. El adaptador de calendario genera archivos fuera de esta puerta. Una descarga no acredita importación, aviso ni consentimiento para contacto externo. La agenda solo accede por operaciones autorizadas. El retorno requiere comprobar identidad y permisos sobre el hilo original.

| Archivo | Propósito |
|---|---|
| [router.md](router.md) | Coste y capa exacta (Capa 0 determinística vs LLM) |
| [errores.md](errores.md) | Hallazgos reales PG18 y calibración |
| [roles/01_lectura_aislada.md](roles/01_lectura_aislada.md) | Contrato de lectura, whitelist, `EMPTY` y límite agente↔archivo |
| [roles/02_escritura_y_correccion.md](roles/02_escritura_y_correccion.md) | Contrato de escritura, idempotencia, testigo y `FILE_IO_FORBIDDEN` |
| [contracts/common_defs.json](contracts/common_defs.json) | `$defs` v0.1.0 (`trusted_scope`, `typed_value`, `gate_error_code`) |
| [contracts/read_request.json](contracts/read_request.json) | Solicitud cerrada por intent (`oneOf`) |
| [contracts/read_response.json](contracts/read_response.json) | Respuesta excluyente (`OK` \| `EMPTY` \| `ERROR`) |
| [contracts/write_request.json](contracts/write_request.json) | Solicitud cerrada por intent (`oneOf`) |
| [contracts/write_response.json](contracts/write_response.json) | Respuesta cerrada (`ACCEPT` \| `REJECT`) |
| [contracts/correction_witness.json](contracts/correction_witness.json) | Testigo obligatorio de corrección |
| [GUIA-USO-Y-EJEMPLOS.md](GUIA-USO-Y-EJEMPLOS.md) | Explicación en lenguaje claro y 3 ejemplos canónicos (fuera del límite de 15k de prompt) |
