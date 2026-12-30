# Auditoría de skills de base de datos de Horminor (`orminorth`)

**Microobjetivo:** 1.4 — Auditoría de `bibliotecario-datos` y `custodio-bd-horminor`  
**Fecha:** 2026-12-25  
**Alcance:** Solo lectura de las skills y contratos JSON en `orminorth/.agents/skills/` (no se audita el ERP contable completo, no se ejecuta código, no se lee `.env` real).  
**Estado:** Verificado técnicamente en archivos de skill/contrato (pendiente de validación de César).

---

## 1. Archivos leídos directamente

### `bibliotecario-datos` (puerta única de **lectura**)
- `SKILL.md` (145 líneas)
- `router.md` (30 líneas)
- `errores.md` (17 líneas)
- `roles/01_catalogo.md` (53 líneas)
- `roles/02_guardian.md` (52 líneas)
- `roles/03_privacidad.md` (41 líneas)
- `roles/04_migraciones.md` (47 líneas)
- `contracts/consulta.json` (916 líneas, JSON Schema Draft 2020-12, v1.4.0)
- `contracts/ficha_dato.json` (360 líneas, JSON Schema Draft 2020-12, v1.3.0)

### `custodio-bd-horminor` (puerta única de **escritura y corrección**)
- `contracts/custodio_query_request.json` (95 líneas, v1.3.0)
- `contracts/custodio_mutation_request.json` (588 líneas, v1.3.0)
- `contracts/custodio_correction_witness.json` (196 líneas, v1.3.0)
- `contracts/custodio_gate_response.json` (95 líneas, v1.3.0)

### Verificación superficial de existencia en código
- En `services/core-api/app/custodio/` existen: `__init__.py`, `catalog_hygiene.py`, `contracts.py`, `gate.py`, `ledger.py`, `witness.py` (NO se leyeron internamente en este microobjetivo).

### Lo que NO se comprobó
- No se leyó `docs/CATALOGO_CONSULTAS.json`, `docs/BASE_DE_DATOS.md` ni `scripts/db_migrate.py`.
- No se auditó el código interno de `custodio/gate.py`, `ledger.py`, `witness.py` ni si existe una implementación física de `bibliotecario-datos` en `app/`.
- No se ejecutó ninguna consulta, migración ni prueba.

---

## 2. Cómo funcionan en conjunto (en lenguaje simple)

Horminor separa tajantemente **leer datos** de **escribir/corregir datos** usando dos "guardianes" hechos con código normal (sin dejar que la IA escriba SQL libre):

1. **El Bibliotecario (`bibliotecario-datos`) — Solo lectura:**
   - Recibe una petición con un **nombre de consulta de una lista cerrada** (enum de 22 consultas), un **contexto de quién pide** (`persona`, `rol`, `actor_id`, `cliente_id`) y **parámetros validados**.
   - **Prohíbe SQL libre:** el LLM nunca escribe SQL ni inventa nombres de consultas.
   - **Separa canal público de interno:** si `persona = PUBLICO`, exige obligatoriamente `rol = BOT_PUBLICO` y solo deja pasar 2 consultas de lista blanca (`recetas_precio_publico` y `empresa_info`).
   - **Devuelve una "ficha de dato" estructurada**, nunca un párrafo conversacional. La ficha incluye:
     - qué tabla/vista real se consultó (`fuente_vista_tabla`),
     - qué filtros se aplicaron,
     - la fecha/hora exacta de la consulta,
     - si vino vacía (`vacio: true` + `nota` obligatoria — **nunca** rellena un vacío con `0` o `"N/A"`),
     - los montos como texto decimal (ej. `"55043.60"`) para evitar errores de redondeo,
     - y `vigencia_hash` (SHA-256) obligatorio en precios públicos.
   - **Reglas de migraciones (`roles/04_migraciones.md`):** archivos numerados `0NN_descripcion.sql`, una migración aplicada nunca se edita (se corrige hacia adelante), se prueba en un clon con `ROLLBACK` antes de la base real y se registra en `schema_migrations`.

2. **El Custodio (`custodio-bd-horminor`) — Escritura y corrección con testigo:**
   - Toda escritura entra por un contrato cerrado (`custodio_mutation_request.json`) con `request_id` (UUID para evitar duplicados), `channel` e `intent` específico.
   - Toda corrección sobre registros ya guardados exige `custodio_correction_witness.json`: tabla destino, ID del registro, **`motivo` obligatorio (mín. 10 caracteres)** y campos exactos que cambian. **No se sobrescribe en silencio: queda un testigo.**
   - Respuesta estándar (`custodio_gate_response.json`): solo puede ser `ACCEPT` (0 rechazos), `REJECT` (al menos 1 código de rechazo de lista cerrada) o `PENDING_JULIO_APPROVAL` (con ID de solicitud de aprobación). Además informa `residual_risks` (riesgos residuales) por separado.

---

## 3. Hallazgos menores observados en las skills (inconsistencias documentales)

Sin ser fallos graves de lógica, se detectan pequeñas desalineaciones de versión/estado en `bibliotecario-datos` (útiles para evitar ese error en ALL):
- `ficha_dato.json` declara `"version": "1.3.0"`, pero `esquema_version` en sus propiedades exige `"enum": ["1.1.0"]`, y tanto `SKILL.md` como `roles/02_guardian.md` dicen `(v1.2.0)`.
- `roles/04_migraciones.md` y `SKILL.md` mencionan reglas de migración y auditoría, pero `custodio-bd-horminor` en esta carpeta `.agents/skills/` solo tiene `contracts/` (no tiene `SKILL.md` propio en esa ruta).
- `roles/03_privacidad.md` habla de `SUPERADMIN`, `CONTADORA`, `SECRETARIA`, `BODEGA`, `BOT_PUBLICO` y también de `CLIENTE` (este último no figura en el enum `rol` de `consulta.json`).

---

## 4. Contraste directo con `EVO-013` (transcripción íntegra + filas separadas etiquetadas)

Aquí está el punto clave del Microobjetivo 1.4: **¿qué cubren las skills de Horminor y qué NO cubren para ALL?**

| Necesidad de ALL (`EVO-013`) | ¿La cubre Horminor (`bibliotecario` / `custodio`)? | Qué debemos hacer en ALL |
|---|---|---|
| **Guardar transcripción íntegra de cada reunión/conversación** (una fila por interacción, `TEXT`, sin borrar ni concatenar en una celda) | **No.** `bibliotecario-datos` está diseñado para **números y consultas operativas** (saldos, caja, inventario, precios), no para conversaciones/reuniones largas ni búsquedas por tema. | Diseñar en ALL una tabla específica de interacciones (`interactions` o equivalente, una fila por conversación/reunión con texto completo íntegro) separada de la ficha del lead. |
| **Etiquetas / temas en filas separadas enlazadas** (con `company_id`, `product_id`, `contact_id`, canal, fecha y frase origen) | **Parcialmente como principio.** Horminor aplica el principio correcto en `cerebro_correcciones` y `client_facts` (auditado en 1.2: filas append-only con evidencia/cita), pero **no** tiene un patrón de etiquetas temáticas para conversaciones. | Reutilizar el patrón *append-only + cita literal* de Horminor para nuestra tabla separada de etiquetas/hechos enlazados a cada interacción. |
| **Aislamiento por `company_id` y `product_id`** | **No (single-tenant).** Solo aísla por `cliente_id` (cliente final dentro de una sola empresa). | En ALL, todo contrato de lectura y escritura deberá exigir **`company_id` y `product_id`** obligatorios (chequeo determinístico → módulo de logs si faltan). |
| **Prohibir SQL libre del LLM y usar lista cerrada de consultas/escrituras** | **Sí — altísima calidad.** | **Rescatar 100% el patrón** en ALL (en versión ligera y agnóstica de empresa). |
| **Distinguir `vacio: true` de error / no rellenar con 0** | **Sí — altísima calidad.** | **Rescatar 100% el patrón** en ALL. |
| **Corrección con testigo (`motivo`, nunca sobrescribir en silencio)** | **Sí — altísima calidad.** | **Rescatar el principio** en ALL para cambios de precio, estado, expediente o reglas editadas desde frontend. |
| **Separar `PUBLICO` (bot externo) de `INTERNO`** | **Sí.** | **Rescatar el principio** en ALL (canales externos nunca ven costos, notas internas ni datos de otros clientes/productos). |
| **Cero nombres de empresa en el motor** | **No.** Horminor está hecho para una sola constructora (`CEMENTO`, `ARENA`, `PENDING_JULIO_APPROVAL`, `concrete_recipes`). | **No copiar nombres ni tablas de Horminor.** Solo rescatar la arquitectura y reglas genéricas. |

---

## 5. Recomendación de síntesis para ALL (propuesta, aún NO es ADR)

1. **Rescatar de `bibliotecario-datos`:** puerta única de lectura sin SQL libre, contratos cerrados por intención, `vacio: true` con nota (nunca rellenar), `fuente` + `filtros` + `consultado_en`, `vigencia_hash` para precios/reglas cambiantes, whitelist para bot público y migraciones numeradas inmutables (`0NN_*.sql`).
2. **Rescatar de `custodio-bd-horminor`:** puerta única de escritura con `request_id` (anti-duplicados), corrección con testigo (`motivo` obligatorio), respuesta estructurada (`ACCEPT` / `REJECT` / `PENDING_APPROVAL` + `rejection_codes`).
3. **Agregar lo que Horminor NO trae para ALL:**
   - Aislamiento obligatorio **`company_id` + `product_id`** (verificado determinísticamente y enviado al **módulo de logs** si falta).
   - **Modelo de doble capa de `EVO-013`:** fila íntegra de conversación/reunión (texto completo) + filas separadas de etiquetas/hechos con cita literal.
   - **Cero nombres de empresas ni de productos** dentro del motor común (en vez de `PENDING_JULIO_APPROVAL`, usar `PENDING_APPROVAL` con `company_id` y responsable configurable).
   - **Una sola versión canónica por contrato** (evitar el desfase `1.3.0` vs `1.2.0` vs `1.1.0` visto en `ficha_dato.json`).

---

## 6. Precisiones de César (2026-12-25)

1. **Cómo interpretar `vacio: true` (frontera bibliotecario vs LLM):**
   - El **bibliotecario** solo entrega un hecho neutro (`vacio: true` + `nota`), sin inventar ni rellenar con `0` o `"N/A"`.
   - El **LLM que atiende al cliente** debe tener una regla explícita en su skill/prompt para **traducir ese vacío a una respuesta humana natural** (ej.: *"No tengo ese dato exacto a la mano ahora; si gustas, puedo consultarlo con atención al cliente"*), **nunca** responder literal *"encontré 0 datos"* o *"N/A"*.
2. **Alcance actual: solo bot público (sin bot interno todavía):**
   - El bot interno de Horminor (para Julio, secretaria, bodega/producción) es solo referencia de aprendizaje; **en ALL por ahora solo construiremos el bot público** que atiende a clientes de una empresa y producto específicos. El bot interno queda para después.
3. **Hipótesis de conversación de César (corta por sesión, pero recurrente en el tiempo):**
   - La persona suele llegar caliente tras ver un reel/material. En vez de dar textos largos, el bot envía un **video** si pide explicación y avanza al cierre.
   - Por eso una sesión individual puede ser corta, **pero el mismo cliente puede volver días o semanas después** (ej. al escanear el QR en otro lugar).
   - **Uso real de fechas entre sesiones:** comparar la fecha del último chat con la nueva permite retomar con contexto humano (ej.: *"Jorge, hace casi 15 días no conversábamos; cuéntame, ¿ya te decidiste?"*).
4. **Hallazgos `F-08`, `F-09` y `F-10` agregados al informe de Abel:**
   - Se incorporaron en `orquestador-bot/auditorias/gato/FALLOS-E-INFORME-ABEL.md` para que Abel normalice las versiones de `ficha_dato.json`, el rol `CLIENTE` y el `SKILL.md` de `custodio-bd-horminor`.

---

## 7. Auditoría complementaria: Hefesto (`GuiaLoja/Archivos/.agents/skills/hefesto-tecnologia`)

### Archivos leídos directamente (solo lectura)
- `SKILL.md` (204 líneas, v6.1)
- `subniveles/arquitecto-datos/SKILL.md` (252 líneas, v2.0.0)
- `subniveles/arquitecto-datos/storage_request.schema.json` (454 líneas, v2.0)
- `subniveles/arquitecto-datos/sql/000_bootstrap_governance.sql` (65 líneas)
- `subniveles/hefesto-builder/SKILL.md` (77 líneas, v1.0.0)

### Qué aporta de NUEVO Hefesto frente a Horminor (para rescatar en ALL)
1. **Los agentes NO escriben SQL ni para crear tablas (Protocolo de los 3 Filtros):**
   - En vez de escribir `CREATE/ALTER TABLE`, envían una solicitud tipada (`StorageRequest`) que pasa por 3 filtros mecánicos:
     - **Filtro 1 (Existencia):** revisar si la entidad ya existe con otro nombre o sinónimo.
     - **Filtro 2 (Columna vs JSONB):** prohibir meter en JSONB cualquier dato por el que se vaya a filtrar, unir, ordenar o agregar (`FILTER2_VIOLATION`).
     - **Filtro 3 (Molde canónico):** toda tabla lleva `id`, `metadata jsonb` (objeto ≤16 KB), `created_at`, `updated_at`, `deleted_at`, claves únicas parciales (`WHERE deleted_at IS NULL`) y `COMMENT` en tabla/columnas.
2. **Enums como `text + CHECK` (no `CREATE TYPE ... ENUM`):** cambiar valores permitidos cuesta mucho menos en PostgreSQL.
3. **Eliminación lógica (`deleted_at`) + índices parciales + `lock_timeout='3s'`:** evita borrados físicos accidentales y bloqueos largos en migraciones.
4. **Tabla `ops.ddl_audit` + `EVENT TRIGGER`:** deja rastro de todo cambio de esquema, incluso si alguien intentó hacerlo por fuera del runner.
5. **Controles de datos personales (PII) con `legal_basis` (LOPDP-EC):** exigir justificación legal si una tabla guarda datos personales.
6. **Honestidad de estado (`hefesto-builder`):** declarar explícitamente qué intents no están implementados y enviarlos a `QUARANTINED` (nunca improvisar ni desplegar por silencio).

### Qué NO se comprobó ni debe copiarse sin filtro
- No se leyó `gate/gate.py`, `runner/apply.sh` ni los tests de `arquitecto-datos`. El propio `SKILL.md` advierte que el runner y `000_bootstrap_governance.sql` **no fueron ejecutados aún contra PostgreSQL 16 real**.
- No copiar toda la complejidad de firmas SSH `ed25519-sk` ni Dual-DB MariaDB→PG para la **etapa local** de ALL; esos mecanismos sirven cuando exista un equipo y un VPS de producción.
- No copiar `public.market_objectives`, `core.agenda_event` ni nombres propios de GuIAloja.

