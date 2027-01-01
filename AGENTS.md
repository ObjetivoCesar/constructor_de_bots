# Instrucciones del Proyecto — ALL (Fábrica de sistemas inteligentes)

Este archivo es el **punto de entrada único** para cualquier agente o herramienta (Antigravity, Codex, OpenCode u otros). No duplica las reglas completas; te dirige a la fuente oficial.

## Lectura obligatoria antes de actuar

1. Activa y sigue la skill oficial del Orquestador:
   - `.agents/skills/orquestador/SKILL.md`
2. Ejecuta el protocolo de inicio de sesión y lee los documentos obligatorios en:
   - `orquestador-bot/references/protocolo-inicio-sesion.md`
   - `orquestador-bot/references/` (`contrato.md`, `vision-fundacional.md`, `plan-maestro-hitos.md`, `metodo-trabajo-iterativo.md`, `bitacora.md`, `evolucion.md`, `productos.md`, `decisiones.md`, `pendientes.md`, `glosario.md`)
3. Respeta el estándar oficial de carpetas y ubicaciones:
   - `docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md`
4. Tras leer la memoria, sincroniza y consulta [Graphify](docs/operacion/GRAPHIFY.md). Actualiza el grafo tras cambios de código antes de cerrar la sesión.
5. Para altas y conocimiento de empresas, sigue [Grafos por empresa](docs/operacion/GRAFOS-EMPRESA.md). Mantén los datos comerciales fuera del grafo técnico.
5. Para altas y conocimiento de empresas, sigue [Grafos por empresa](docs/operacion/GRAFOS-EMPRESA.md). Mantén los datos comerciales fuera del grafo técnico.

## Reglas cortas inviolables

- Único producto activo: **ActivaQR — Contacto Digital** (no mezclar Business, Catálogo ni E-commerce).
- Trabaja por microobjetivos observables; **no** avances ni apruebes ADRs sin validación explícita de César.
- Etapa local aislada: prohibido conectar producción, WhatsApp, redes sociales, pagos o bases anteriores; nunca leer ni exponer `.env` reales.
- Registra automáticamente los cambios y hallazgos en las 5 capas de memoria de `orquestador-bot/`.
