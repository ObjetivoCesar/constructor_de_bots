# ESTÁNDAR DE CREACIÓN DE SKILLS v7.1

> **Qué es:** el patrón con el que se construyen todas las skills de GuIAloja (las 19 del equipo de DIANA y las de HEFESTO).
> **Origen:** `DOCUMENTO 1` de `PROMPT_GAUNTLET_OPUS_CONSTRUCTOR_Y_CHAT_ATLAS.md`, a su vez extraído de `guialoja-architecture/SKILL.md` (fuente de verdad constitucional).
> **Portabilidad:** este archivo no depende de GuIAloja. Sirve para cualquier proyecto.
> **Historial:** v7.0 → v7.1 (2026-11-22) — Regla Inviolable #7 (límite de chars) + §3.2 job_type en pipeline + §4 checklist ampliado + §5 vector #6 de árbitro.

---

## 1. Reglas del Gauntlet (inviolables)

1. Trabajo autónomo, sin pedir permiso a cada paso.
2. **Loop cerrado:** PLANIFICA → CONSTRUYE → ÁRBITRO ADVERSARIAL → CORRIGE → REPITE.
3. **No entregar la primera versión.** El árbitro debe haber vetado y tú haber corregido al menos una ronda antes de mostrar algo.
4. El árbitro tiene **identidad separada** (otro modelo o al menos otro contexto) y juega al Red Team de tu propio trabajo.
5. **Cero placeholders.** Sin `// TODO`, sin `[PENDIENTE]`, sin ejemplos vacíos. Completo o no se incluye.
6. El listón: **grado producción**, listo para registrarse en el repositorio y ejecutarlo un agente real.
7. **Límite de caracteres es una regla, no una advertencia.** Toda skill que se inyecte en el prompt de un agente en producción tiene un techo de **15.000 caracteres**. Si `SKILL.md` + contenido de `roles/` combinados superan ese límite, el `router.md` define explícitamente qué se carga en contexto y qué se lee bajo demanda desde disco. Superar el techo en silencio es un fallo de arquitectura, no de operación.

---

## 2. El patrón de 5 componentes

Toda skill (departamento, división o sub-nivel) se estructura obligatoriamente así:

```
.agents/skills/<nombre-skill>/
├── SKILL.md          ← Directora u Orquestadora Ejecutiva (reglas, límites, máquina de estados)
├── router.md         ← AI Decision Router (matriz de costes por capa)
├── errores.md        ← Calibración continua y registro de anomalías
├── roles/            ← Módulos funcionales desacoplados (40–70 líneas c/u)
│   ├── 01_<rol>.md
│   ├── 02_<rol>.md
│   └── ...
└── contracts/        ← Contratos de datos JSON Schema 2020-12, tipados y versionados
    ├── <entrada>.json
    ├── <puente>.json
    └── <salida>.json
```

Si falta uno de los cinco, la skill no se aprueba.

**Skills que despachan trabajos al pipeline de ATLAS (`ops.pipeline_jobs`)** deben además declarar en su `router.md`:
- El `job_type` canónico que usan (ej: `PUBLISH_ARTICLE`, `TERRITORIAL_SWEEP`, `STAKEHOLDER_DISPATCH`, `BOARD_FOLLOWUP`).
- Las dependencias permitidas (`depends_on_job_id` → qué job_type puede bloquearse esperando a quién).
- El campo `run_at` y si aplica la **Silence Window** (22:00–07:30 Loja, `America/Guayaquil`).

---

## 3. Cómo se escribe cada componente

### 3.1 `SKILL.md` — la orquestadora

**Frontmatter YAML obligatorio:**

```yaml
---
name: <nombre-skill>                      # minúsculas, guiones, ≤64 caracteres
version: 1.0.0
parent_skill: <skill-madre>               # o null si es raíz
queue: <cola-de-ejecución>
description: >
  <mandato de 1 línea + cola + diferencia explícita con las skills vecinas>
inviolable_rules:
  - "<regla que nunca se rompe>"
---
```

**Cuerpo, en este orden:**
1. **Misión y límites** — qué hace y, sobre todo, qué **no** hace.
2. **Máquina de estados** — cada estado, su condición de entrada y sus transiciones.
3. **Tabla de navegación** — links a `roles/`, `contracts/`, `router.md`, `errores.md`.

**Regla de oro:** todo dato crítico `UNKNOWN` **bloquea la transición** o envía a cuarentena. Nunca se rellena por suposición.

### 3.2 `router.md` — el router de costes

Asigna cada tarea a la capa más barata que la resuelva bien:

| Capa | Mecanismo | Coste aprox. |
|---|---|---|
| 0 | Código determinista (validadores, gates, Zod/JSON Schema) | $0.00 |
| 1 | Clasificador rápido (Groq Llama, Gemini Flash structured output) | $0.04/M |
| 2 | Generativo económico (DeepSeek V3/R1) | $0.15/M |
| 3 | Razonamiento crítico y árbitro (Claude Sonnet/Opus) | $3.00/M |

Incluye una **tabla de mapeo**: cada tarea de la máquina de estados → mecanismo + coste unitario.

**Si la skill usa el pipeline de `ops.pipeline_jobs`**, añade una sección `## Pipeline` con:

```markdown
## Pipeline
| Campo           | Valor                        |
|-----------------|------------------------------|
| job_type        | TERRITORIAL_SWEEP            |
| puede_bloquear  | PUBLISH_ARTICLE              |
| silence_window  | Sí (22:00–07:30 Loja ECT)    |
| run_at_default  | inmediato (calculateRunAt(0))|
```

### 3.3 `roles/` — módulos funcionales

Archivos numerados, **40–70 líneas máximo** cada uno. Sin prompts gigantes.

Estructura fija por rol:
- Nivel funcional
- Mecanismo preferido (capa del router)
- Misión (una frase)
- Reglas inviolables
- Entradas y Salidas (contratos JSON)
- Rechazos automáticos

### 3.4 `contracts/` — JSON Schema 2020-12

Todo contrato incluye, sin excepción:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "contract_name": "<nombre>",
  "version": "1.0.0",
  "type": "object",
  "additionalProperties": false
}
```

`additionalProperties: false` **en todos los niveles**. Campos obligatorios explícitos. Enums estrictos. Cero campos libres. Un campo inventado debe tumbar la petición.

### 3.5 `errores.md` — registro de calibración

Cabecera con el departamento y su cola. Por cada anomalía:

| Campo | Uso |
|---|---|
| Tipo | naturaleza del fallo |
| Severidad | BAJA / MEDIA / ALTA / CRÍTICA |
| Causa raíz | por qué ocurrió, no qué se vio |
| Solución propuesta | cambio concreto |
| Estado | `PENDIENTE REVISIÓN` / `RESUELTO` |

---

## 4. Checklist de aprobación

- [ ] ¿Existen físicamente los 5 componentes?
- [ ] ¿Cada archivo de `roles/` está por debajo de 70 líneas?
- [ ] ¿Cada tarea tiene asignado su mecanismo y coste en `router.md`?
- [ ] ¿La skill está indexada en la skill madre?
- [ ] ¿El cambio quedó registrado en la bitácora de decisiones (`06_BITACORA_Y_DECISIONES.md`)?
- [ ] ¿El frontmatter tiene `name`, `version`, `description` y `inviolable_rules`?
- [ ] ¿Todos los contratos tienen `additionalProperties: false`?
- [ ] **[NUEVO v7.1]** ¿El total de caracteres de `SKILL.md` + `roles/` combinados está por debajo de 15.000? Si no, ¿`router.md` especifica qué se carga bajo demanda?
- [ ] **[NUEVO v7.1]** Si la skill despacha a `ops.pipeline_jobs`, ¿`router.md` declara `job_type`, dependencias y `silence_window`?

---

## 5. El árbitro adversarial (antes de entregar)

El árbitro ataca estos 6 vectores y hay que **mostrar qué encontró y qué se corrigió**:

1. **Solapamiento con otra skill** — ¿hace lo que ya hace un vecino? Define la frontera exacta.
2. **Escape de responsabilidad** — ¿hay algún camino por el que este rol produzca algo que tiene prohibido (SQL, despliegues, gastos)? Debe ser imposible.
3. **Ambigüedad de estados** — ¿qué pasa si el gate rechaza 3 veces? ¿si la firma tarda 72 h? La máquina de estados debe cubrirlo.
4. **Contratos abstractos** — ¿hay campos tan genéricos que permiten meter basura?
5. **Capa de IA mal asignada** — ¿alguna tarea de Capa 3 que en realidad resuelve Capa 1?
6. **[NUEVO v7.1] Ambigüedad semántica agente ↔ archivo** — Si el agente recibe una petición sobre un dato (ej: "muéstrame el informe de barrido"), ¿el rol distingue entre consultar la BD y servir un archivo en `data/`? Un agente sin `send_document_to_user` que responde peticiones de archivo con SQL es un escape de responsabilidad. La skill debe declarar explícitamente qué herramientas tiene disponibles y qué hace cuando le falta una.

---

## 6. Qué adaptar al cambiar de proyecto

| Elemento | En GuIAloja | En el proyecto nuevo |
|---|---|---|
| Ruta | `.agents/skills/<nombre>/` | la que use tu harness |
| `parent_skill` | `hefesto-tecnologia`, `diana-marketing` | tu skill madre |
| `queue` | `q_infra`, `q_traffic`, `q_sales`... | tus propias colas |
| Bitácora | `06_BITACORA_Y_DECISIONES.md` | tu registro de decisiones |
| **Límite de longitud** | **15.000 caracteres — Regla #7, no advertencia** | **defínelo el día uno** |
| **Pipeline de jobs** | `ops.pipeline_jobs` + `time_loja.js` (Hito 28) | tu tabla de scheduling |

---

## 7. Historial de versiones

| Versión | Fecha | Cambios |
|---|---|---|
| v7.0 | 2026-11-20 | Versión original. 6 Reglas del Gauntlet, 5 componentes, árbitro de 5 vectores. |
| v7.1 | 2026-11-22 | **Regla #7** (límite de chars promovida de advertencia a inviolable). **§2** añade contrato de skills con pipeline (`job_type`, dependencias, `silence_window`). **§4** checklist +2 ítems. **§5** árbitro +vector #6 (ambigüedad agente ↔ archivo). Motivado por Hitos 26–28: `time_loja.js`, `pipeline_worker.js`, voz HERA, caso PROMETEO ↔ barrido TikTok. |
