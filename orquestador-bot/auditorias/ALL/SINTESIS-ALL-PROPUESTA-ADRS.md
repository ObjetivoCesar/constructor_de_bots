# Síntesis ALL — Propuesta concreta de arquitectura y ADRs (cierre Hito 1)

**Fecha:** 2026-12-26 (actualizado con observaciones de César sobre migraciones, nomenclatura, estándar de carpetas y compatibilidad entre agentes).  
**Estado:** **PROPUESTA** — **ninguno** de estos ADRs está aprobado todavía. No se modifica `decisiones.md`, `plan-maestro-hitos.md` ni se crea código o BD hasta aprobación explícita de César.  
**Base de evidencia:** las 4 fuentes auditadas en Hito 1 (`gato`, `proyecto-predeterminado`, `horminor-bd` + `hefesto`, y `ActivaQR_Expediente_y_FAQ_2026-12-26.md`).

---

## 1. Explicación sencilla: migraciones vs tablas vs IDs vs relaciones

Para evitar confusiones al hablar de bases de datos, piensa en un **archivador físico**:

| Concepto | Qué es en palabras simples | Ejemplo real |
|---|---|---|
| **Migración de BD** | Es una **instrucción numerada y fechada** que cambia la estructura del archivador (agregar una carpeta o una casilla nueva) **sin borrar** lo que ya está guardado. Se ejecuta en orden y nunca se edita después de aplicada. | `001_create_company.sql` → luego `002_add_last_interaction_at.sql`. |
| **Nombre de la tabla** | Es el **nombre de la carpeta** dentro del archivador. Es fijo y estándar para todos los negocios. **No lleva número de migración ni nombre de empresa.** | `contact`, `conversation`, `product_dossier`. |
| **Identificador técnico (`id`)** | Es el **número único (invisible al usuario)** que el sistema usa por dentro para no equivocarse nunca, aunque el negocio cambie de nombre comercial. | `company_id = 3f2b...` |
| **Código legible (`code` / `slug`)** | Es la **etiqueta corta para humanos** (única dentro de su nivel). Sirve para leer logs, URLs y carpetas sin memorizar UUIDs. | `company_code = "activaqr"`, `product_code = "contacto-digital"`. |
| **Columna de relación (FK)** | Es el **vínculo** que dice *"esta fila pertenece a tal empresa y a tal producto"*. Impide dejar registros huérfanos o mezclados. | En `conversation`, las columnas `company_id` y `product_id` apuntan a `company.id` y `product_instance.id`. |

### Ejemplo de cómo evoluciona la BD sin perder información
1. **Día 1 — Migración `001_initial_core.sql`:** crea la tabla `conversation` con `id`, `company_id`, `product_id`, `contact_id`, `status`, `created_at`. Se guardan 50 conversaciones reales.
2. **Día 30 — Migración `002_add_last_interaction_at.sql`:** César necesita saber cuántos días pasaron desde el último chat. **NO** se borra ni se recrea la tabla; la migración agrega la columna `last_interaction_at` a la misma tabla `conversation`. Las 50 conversaciones siguen intactas.
3. **Día 60 — Nuevo producto (ej. `barberia-x / agenda`):** **NO** se ejecuta ninguna migración ni se crea `barberia_x_conversations`. Solo se inserta una fila en `company` y otra en `product_instance`.

---

## 2. Propuestas de decisión (ADRs en estado PROPUESTA)

### ADR-014 (**Aprobada en `decisiones.md`**, 2026-12-26) — Stack técnico base
- **Propuesta base recomendada (en revisión con César):**
  - **Lenguaje / API / Validación:** **Python + FastAPI + Pydantic** (por las necesidades reales de ALL: validar JSON del LLM, async nativo y contratos claros; no solo porque se use en otro proyecto).
  - **Base de datos:** **PostgreSQL 18** (en lugar de PostgreSQL 16; al partir de cero conviene una versión madura con mayor horizonte de soporte, sujeto a verificar compatibilidad al iniciar Hito 2).
  - **Entorno local:** **Docker local aislado** (sin conexiones a producción).
  - **Inspección visual:** **Adminer** solo en local y **con usuario de solo lectura** (los cambios estructurales pasan únicamente por migraciones).
- **Separado de este ADR (se decidirá en ADRs específicos):**
  - **Herramienta de migraciones:** se mantiene el enfoque de **migraciones SQL numeradas e inmutables**, **sin** inventar un runner propio (`schema_migration` manual). Pendiente comparar **Flyway** (SQL puro, muy estándar, pero añade Java) vs alternativas ligeras SQL puro (ej. `dbmate`) o **Alembic** (nativo Python).
  - **Reglas de diseño de BD (`deleted_at`, `text + CHECK`, `lock_timeout`):** se deciden en el ADR de modelo de datos, **no** como reglas universales de stack.
  - **Widget local y mapa dinámico (SSE):** se deciden en su propio ADR de frontend/observabilidad (Hito 3).
- **Ventajas:** stack moderno, claro, con soporte extendido, reproducible en Docker y con Adminer seguro en solo lectura.
- **Riesgos:** al elegir la herramienta de migraciones debemos evitar añadir complejidad innecesaria (ej. Java en un proyecto Python si una opción SQL pura ligera basta).
- **Pendiente de decisión:** confirmación de César sobre **Python + FastAPI + Pydantic + PostgreSQL 18 + Docker local + Adminer solo lectura**.

---

### ADR-015 (**Aprobada en `decisiones.md`**, 2026-12-26) — Aislamiento multiempresa y multiproducto (una sola BD)
- **Propuesta técnica:** una sola base PostgreSQL donde **toda tabla aislada** exige `company_id` (y `product_id` cuando corresponda al producto).
- **Guarda determinística + módulo de logs:** si una lectura o escritura llega sin `company_id` o `product_id`, el código la bloquea y registra el incidente en `system_log`.
- **Cero nombres de empresas en el motor:** prohibido cualquier `if company == 'activaqr'` o lógica de negocio hardcodeada.
- **Permisos 24/7 pre-configurados:** el cruce de datos entre productos de una misma empresa viene **prohibido por defecto** en la configuración de la empresa.
- **Alcance actual:** **solo bot público** (el bot interno tipo Horminor queda para después).
- **Ventajas:** un solo motor, una sola migración mejora a todos los productos, cero riesgo de mezclar datos si la guarda es obligatoria.
- **Riesgos:** un bug en una consulta sin filtro `WHERE company_id = ...` podría exponer datos; se mitiga con el **bibliotecario de datos** (puerta única sin SQL libre) y, en producción futura, con Row Level Security (RLS) de PostgreSQL.
- **Pendiente de decisión:** aprobar modelo de BD única con `company_id`/`product_id` obligatorios.

---

### ADR-016 (**Aprobada en `decisiones.md`**, 2026-12-26) — Nomenclatura de tablas: comunes y cortas (vs tablas por empresa)
- **Análisis de la observación de César:** crear tablas como `activaqr_clientes` y `barberos_clientes` provoca:
  1. Nombres largos y duplicados por cada nuevo negocio.
  2. Duplicar migraciones (cada mejora tendría que repetirse en 10, 20 o 50 tablas).
  3. Imposibilidad de tener un motor único ALL y consultas transversales futuras.
- **Propuesta técnica:** **tablas comunes estándar** (inglés técnico, `snake_case`, cortas, en singular) + **identificadores `company_id` y `product_id`** + **códigos legibles** (`company_code`, `product_code`).

#### Clasificación clara: tablas globales vs aisladas

| Alcance | Tablas propuestas | Identificadores obligatorios | Ejemplo / qué guarda |
|---|---|---|---|
| **Globales (de la fábrica ALL)** | `company`, `product_template`, `schema_migration` | `id` (+ `code` legible único) | Empresas registradas (`activaqr`), moldes reutilizables (`commercial-assistant`), control de migraciones aplicadas. |
| **Aisladas por Empresa** | `product_instance`, `contact`, `contact_identity` | `company_id` | Productos de esa empresa (`contacto-digital`); 1 persona por empresa identificada por `(company_id, platform, platform_user_id)`. |
| **Aisladas por Empresa + Producto** | `input_connection`, `input_event`, `product_dossier`, `conversation`, `conversation_turn`, `extracted_fact`, `knowledge_entry`, `media_asset`, `product_rule`, `execution_trace`, `system_log` | `company_id` + `product_id` | Entradas/canales, expediente independiente (`1 contacto → N expedientes`), cabecera con fecha de última interacción, turnos íntegros (`TEXT`), etiquetas/hechos con cita literal, FAQ aprobadas, videos, reglas editables, trazas reales del mapa y logs. |

*(En el Hito 2 crearemos **únicamente** las tablas que necesite el microobjetivo activo, no todas de golpe.)*

- **Ejemplo concreto:** en `contact`:
  - Fila 1: `company_id = <uuid_activaqr>`, `company_code = "activaqr"`, `full_name = "Jorge"`.
  - Fila 2: `company_id = <uuid_barberia_x>`, `company_code = "barberia-x"`, `full_name = "Jorge"`.
  - Son **dos filas separadas** en la misma tabla `contact`; nunca se ven entre sí ni se crean tablas distintas.
- **Ventajas:** nombres cortos y estables, escalar a 100 empresas sin crear 100 juegos de tablas, una sola migración aplica a todos, y búsqueda limpia por `company_code` / `product_code`.
- **Riesgos:** requiere que `company_id` y `product_id` viajen siempre desde la puerta de entrada (`input_connection`) y nunca se confíen al texto del usuario o al LLM.
- **Pendiente de decisión:** confirmar si se aprueba `snake_case` en inglés singular y la separación global / empresa / empresa+producto.

---

### ADR-017 (**Aprobada en `decisiones.md`**, 2026-12-26) — Estándar oficial de carpetas y compatibilidad entre agentes
- **Estándar detallado:** creado como propuesta en [`docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md`](../../docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md).
- **Puntos clave:**
  - Código compartido/motor: `apps/api/`, `apps/widget/`, `packages/` (cuando aplique).
  - BD y migraciones: `db/migrations/`, `db/seeds/`.
  - Config y plantillas: `config/product-templates/`.
  - Datos/FAQ por producto (sin código del motor): `products/<company_code>/<product_code>/`.
  - Marca ALL y empresas: `assets/all/` y `assets/companies/<company_code>/`.
  - Memoria y auditorías: `orquestador-bot/`.
  - Temporales y datos locales (ignorados por Git): `tmp/`, `data/`.
- **Compatibilidad entre agentes (Antigravity, Codex, OpenCode):**
  - **Propuesta:** crear un **`AGENTS.md` breve en la raíz** como punto de entrada común para todas las herramientas (solo índice/punteros hacia `.agents/skills/orquestador/SKILL.md`, `docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md` y `orquestador-bot/references/glosario.md`).
  - Mantener `.agents/rules/orquestador.md` únicamente como disparador `always_on` de Antigravity, **sin duplicar las reglas completas** en múltiples archivos.
- **Ventajas:** cualquier agente (Codex, OpenCode, Antigravity) trabaja bajo el mismo mapa; cero copias de código por empresa; raíz ordenada.
- **Riesgos:** si un agente ignora el `AGENTS.md` raíz o se crean duplicados en `.agents/AGENTS.md` con texto distinto, habrá contradicción. Se mitiga dejando una sola fuente de reglas.
- **Pendiente de decisión:** aprobar `ESTANDAR-ORGANIZACION-PROYECTO.md` y autorizar la creación del `AGENTS.md` puntero en la raíz (y simplificación de `.agents/AGENTS.md` para evitar duplicados).

---

### ADR-018 (**Aprobada en `decisiones.md`**, 2026-12-26) — Arquitectura del bot público y reglas de BD (sin cambios respecto a la versión previa)
1. Puertas separadas (lectura vs escritura) y **cero SQL libre** desde el LLM.
2. **Frontera ante vacíos (`EVO-015`):** la BD devuelve `vacio: true` + `nota`; el LLM lo traduce a respuesta humana (nunca `"0 datos"` ni `"N/A"`).
3. **Una llamada extra al LLM** antes que errar producto o intención (`EVO-013`).
4. **Sesiones cortas pero recurrentes:** guardar y comparar `last_interaction_at`.
5. Videos y datos `[VALIDAR]` / `[PILOTO]` bloqueados hasta aprobación.
6. Correcciones con testigo (`motivo` obligatorio), una sola versión por contrato y los **3 Filtros de Hefesto** al diseñar tablas nuevas.

---

## 3. Qué NO entra todavía
- No se crean código, contenedores Docker, bases de datos ni `AGENTS.md` raíz hasta aprobación explícita de César.
- No se conectan WhatsApp, Zernio, redes sociales, pagos ni producción.
- No se construyen *Business*, *Catálogo*, *E-commerce*, bot interno ni CRM transversal *Gato v2*.

---

## 4. Decisiones pendientes de César para cerrar Hito 1
1. ¿Apruebas **`ADR-014`** (Python + FastAPI + PostgreSQL 16 + Adminer + migraciones `0NN_*.sql`)?
2. ¿Apruebas **`ADR-015`** y **`ADR-016`** (tablas comunes cortas + clasificación global / empresa / empresa+producto + `company_id`/`product_id`/`code`)?
3. ¿Apruebas **`ADR-017`** y **`docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md`** (incluido `AGENTS.md` raíz como puntero único)?
4. ¿Apruebas **`ADR-018`** (reglas del bot público y BD)?
