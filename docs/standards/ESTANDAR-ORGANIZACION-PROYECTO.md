# Estándar Oficial de Organización del Proyecto — ALL

- **Estado:** **APROBADO (`ADR-017`)** — 2026-12-26 (verificación práctica en Codex/OpenCode pendiente).
- **Fecha:** 2026-12-26
- **Propósito:** Definir **una única estructura de carpetas y reglas de ubicación** para que cualquier agente o herramienta (**Antigravity, Codex, OpenCode, Cursor u otros**) trabaje en el mismo orden, sin inventar carpetas ni duplicar código por empresa.

> **Regla de oro:** **No** se crea una copia del código por cada empresa ni por cada producto. Las empresas y productos viven como **registros en la base de datos** y **configuraciones/activos ligeros**, reutilizando el mismo motor común.

---

## 1. Mapa oficial de carpetas

```text
Constructor de bots/
├─ AGENTS.md                           # Punto de entrada común (Codex, OpenCode, Antigravity) — SOLO índice/punteros
├─ .agents/                            # Configuración específica de Antigravity (skills y reglas always_on)
│  ├─ skills/
│  │  ├─ orquestador/SKILL.md          # Skill activa única del Orquestador
│  │  └─ bibliotecario-datos/SKILL.md  # Puerta única de acceso a BD (contratos JSON Schema 2020-12)
│  └─ rules/orquestador.md             # Regla always_on que remite a la skill y al estándar
├─ docs/
│  └─ standards/
│     └─ ESTANDAR-ORGANIZACION-PROYECTO.md   # Este documento (fuente única de organización)
├─ orquestador-bot/                    # Memoria oficial (5 capas), auditorías e insumos históricos
│  ├─ references/                      # contrato, visión, plan, decisiones, glosario, bitácora, evolución, pendientes
│  ├─ historial-sesiones/              # Registro completo (no resumido) de cada sesión
│  ├─ auditorias/                      # Evidencia técnica de repositorios/fuentes auditadas
│  ├─ insumos-referencia/              # Material histórico (ej. 230 preguntas), nunca leído directo por el bot
│  └─ templates/                       # Plantillas locales de apoyo
├─ apps/                               # Aplicaciones ejecutables (motor compartido)
│  ├─ api/                             # Backend Python + FastAPI (cero nombres de empresas en el código)
│  └─ widget/                          # Widget web local + mapa dinámico real (Hito 3)
├─ packages/                           # Código compartido reutilizable (cuando exista más de una app)
│  └─ (vacío al inicio; no crear hasta que haga falta)
├─ db/
│  ├─ migrations/                      # Archivos SQL numerados e inmutables (001_..., 002_...)
│  └─ seeds/                           # Datos sintéticos de prueba local (nunca datos reales de clientes)
├─ config/                             # Esquemas de configuración y plantillas de producto
│  └─ product-templates/               # Moldes reutilizables (ej. commercial-assistant/)
├─ products/                           # SOLO datos/configuración/conocimiento por empresa y producto (SIN código del motor)
│  └─ activaqr/
│     └─ contacto-digital/             # FAQ aprobadas, reglas y notas de este producto
├─ assets/                             # Recursos visuales organizados
│  ├─ all/                             # Marca global ALL (logo oficial, iconos base)
│  └─ companies/                       # Recursos de cada empresa cuando existan
│     └─ activaqr/                     # Logo/branding de ActivaQR (sin mezclar con otras empresas)
├─ data/                               # SOLO datos locales en ejecución (IGNORADO por Git)
│  └─ postgres/                        # Volumen local si se monta en carpeta (preferible volumen Docker nombrado)
├─ tmp/                                # Archivos temporales y borradores descartables (IGNORADO por Git)
├─ compose.yaml                        # Docker Compose local (PostgreSQL 18 + Adminer solo lectura + dbmate)
├─ .env.example                        # Plantilla de variables sin secretos (SÍ se versiona)
├─ .env                                # Secretos locales reales (IGNORADO por Git — NUNCA leer ni publicar)
└─ .gitignore                          # Bloquea .env, data/, tmp/, cachés y volúmenes
```

---

## 2. Dónde vive cada cosa (tabla rápida para cualquier agente)

| Qué necesitas guardar o buscar | Ubicación oficial | ¿Se versiona en Git? |
|---|---|---|
| Código compartido entre apps | `packages/` (solo cuando exista una segunda app real) | Sí |
| Backend / API / motor común ALL | `apps/api/` | Sí |
| Frontend / widget local / mapa real | `apps/widget/` | Sí |
| Migraciones de base de datos (SQL numerado) | `db/migrations/` | Sí |
| Datos sintéticos de prueba local | `db/seeds/` | Sí |
| Plantillas/moldes de producto (sin datos reales) | `config/product-templates/` | Sí |
| Conocimiento/FAQ/configuración de un producto | `products/<company_code>/<product_code>/` | Sí |
| Logo y marca global de ALL | `assets/all/` | Sí |
| Logos y branding por empresa | `assets/companies/<company_code>/` | Sí |
| Estándares técnicos oficiales | `docs/standards/` | Sí |
| Memoria oficial, auditorías e historial | `orquestador-bot/` | Sí |
| Archivos temporales / descargas / pruebas sueltas | `tmp/` | **No** |
| Datos locales de PostgreSQL / ejecución | `data/` (o volumen Docker nombrado) | **No** |
| Secretos y claves API | `.env` | **No** |

---

## 3. Cómo se relacionan empresas y productos (sin crear carpetas infinitas)

1. **En la base de datos:** cada empresa es una fila en `company` (con `id` técnico + `company_code` corto, ej. `activaqr`). Cada producto es una fila en `product_instance` (con `id` técnico + `company_id` + `product_code`, ej. `contacto-digital`).
2. **En el repositorio:** una nueva empresa o producto **no** duplica `apps/api/` ni `db/`. Como máximo agrega una carpeta ligera de configuración/conocimiento en `products/<company_code>/<product_code>/` (y opcionalmente su logo en `assets/companies/<company_code>/`).
3. **Al incorporar un nuevo producto (ej. `barberia-x / agenda`):**
   - No se inventa una carpeta nueva en la raíz.
   - No se crea una tabla nueva `barberia_x_clientes`.
   - Se registra como fila en la BD y, si requiere archivos propios, va en `products/barberia-x/agenda/`.

---

## 4. Ubicaciones prohibidas

Cualquier agente debe **detenerse y corregir** si se intenta:
1. Guardar código de aplicación dentro de `orquestador-bot/`, `docs/` o `products/`.
2. Crear copias completas del bot/backend por empresa en la raíz (ej. `activaqr-bot/`, `barberos-bot/`).
3. Crear carpetas sueltas en la raíz fuera de este mapa (ej. `logos/`, `public/logos/`, `scripts-sueltos/`, `test123/`).
4. Guardar secretos, tokens o `.env` reales dentro de `docs/`, `assets/`, `apps/widget/`, chats o Git.
5. Mezclar insumos históricos (`orquestador-bot/insumos-referencia/`) con conocimiento aprobado de producción (`products/<company_code>/<product_code>/`).
6. Guardar datos reales de clientes en `db/seeds/` o en el repositorio.

---

## 5. Compatibilidad entre agentes (fuente única sin duplicar reglas)

Para que **Antigravity, Codex, OpenCode** y otros agentes respeten exactamente las mismas reglas **sin copiar y pegar textos largos en varios sitios**:

| Archivo | Rol | Qué contiene |
|---|---|---|
| **`AGENTS.md` (raíz del proyecto)** | Punto de entrada común para Codex, OpenCode y Antigravity | **Solo un índice corto** (15–25 líneas) que indica: 1) leer `.agents/skills/orquestador/SKILL.md`, 2) respetar `docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md`, y 3) consultar `orquestador-bot/references/glosario.md`. |
| **`.agents/skills/orquestador/SKILL.md`** | Skill oficial del Orquestador (Antigravity y cualquier agente compatible) | Misión, protocolo de inicio, metodología de 9 pasos y memoria en 5 capas. |
| **`.agents/rules/orquestador.md`** | Regla `always_on` específica de Antigravity | Puntero breve para garantizar la carga automática en Antigravity. |
| **`docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md`** | Estándar único de estructura de carpetas y ubicación de archivos | Este documento. |

> **Estado de `AGENTS.md` en raíz:** creado el 2026-12-26 tras aprobar `ADR-017`. Pendiente comprobar en una sesión nueva de **OpenCode** y el lunes en **Codex** si cada herramienta lo carga automáticamente al iniciar.

---

## 6. Riesgos y cómo se controlan

- **Riesgo:** que un agente cree una carpeta temporal fuera de `tmp/` o duplique reglas en otro `README`.  
  **Control:** `AGENTS.md` en raíz exige consultar este estándar antes de crear cualquier carpeta nueva.
- **Riesgo:** desalineación entre `.agents/AGENTS.md` y un futuro `AGENTS.md` en la raíz.  
  **Control:** dejar un único texto corto de reglas en el archivo raíz y convertir el específico de `.agents/` en un puntero mínimo (o mantener solo `.agents/rules/orquestador.md` como disparador `always_on` de Antigravity).
