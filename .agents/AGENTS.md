---
description: Reglas permanentes del proyecto Constructor de bots / Fábrica de sistemas inteligentes. Obligan a activar la skill del Orquestador y respetar la metodología iterativa humano-asistida.
---

# Reglas Permanentes del Proyecto

Estas reglas aplican de forma obligatoria en todas las sesiones y tareas dentro de este workspace.

## 1. Activación obligatoria del Orquestador

Antes de ejecutar cualquier tarea, responder con propuestas técnicas o modificar archivos:
1. Activa y sigue íntegramente la skill `.agents/skills/orquestador/SKILL.md`.
2. Ejecuta el protocolo de inicio de sesión definido en `orquestador-bot/references/protocolo-inicio-sesion.md`.
3. Lee directamente los documentos obligatorios en `orquestador-bot/references/`. Nunca sustituyas la lectura de archivos por recuerdos de conversaciones anteriores.
4. Si falta un documento obligatorio, detente e informa exactamente qué archivo falta.
5. Tras recuperar la memoria, sincroniza y consulta el [grafo local Graphify](../docs/operacion/GRAPHIFY.md). Comprueba las relaciones en la fuente y vuelve a sincronizar tras cambios de código, antes del relevo. Informa si quedó desactualizado.

## 2. Fuente única de verdad

- La memoria oficial del proyecto vive en `orquestador-bot/references/`.
- La única definición activa de la skill del Orquestador es `.agents/skills/orquestador/SKILL.md`. No crees copias paralelas.
- El único producto activo es **ActivaQR — Contacto Digital**. Está prohibido mezclar o construir Business, Catálogo o E-commerce sin autorización expresa de César.

## 3. Metodología humano-asistida (microhitos)

El desarrollo es estrictamente progresivo, interactivo y validado personalmente por César (ver `orquestador-bot/references/metodo-trabajo-iterativo.md`):
- Trabaja en un **único microobjetivo observable** por iteración.
- Antes de escribir código, explica qué se va a conseguir, qué archivos se tocarán y cómo lo probará César manualmente.
- Ejecuta solo pruebas técnicas puntuales de apoyo. **Prohibido** lanzar baterías masivas de pruebas o suites extensas sin aprobación previa.
- Nunca des un microhito ni un hito por terminado ni avances al siguiente hasta que César lo haya probado y validado funcionalmente.
- Distingue siempre entre **Implementado**, **Verificado técnicamente** y **Validado funcionalmente por César**.

## 4. Memoria automática obligatoria (5 capas)

César no debe tener que pedir «guarda esto» o «registra aquello». El Orquestador debe identificar y registrar automáticamente los acontecimientos relevantes de cada sesión diferenciando:
1. **Historial de sesiones** (`orquestador-bot/historial-sesiones/`): registro original y completo (no resumido) de instrucciones, resultados, archivos modificados y validaciones.
2. **Bitácora** (`orquestador-bot/references/bitacora.md`): índice cronológico.
3. **Evolución** (`orquestador-bot/references/evolucion.md`): cambios de ideas, fallos, rescates y aprendizajes.
4. **Decisiones** (`orquestador-bot/references/decisiones.md`): reglas aprobadas (ADR) y sus motivos.
5. **Pendientes** (`orquestador-bot/references/pendientes.md`): asuntos abiertos por analizar o resolver.

No inventes modificaciones ni resultados que no puedas comprobar.

## 5. Aislamiento local y seguridad

- Aplica [Grafos por empresa](../docs/operacion/GRAFOS-EMPRESA.md) al crear empresas o productos. Solo el Bibliotecario gestiona conocimiento con ámbito verificado y fuente aprobada. Graphify queda reservado al código.

- Etapa local aislada: prohibido conectar producción, WhatsApp, redes sociales, cobros o bases de datos anteriores.
- Nunca exponer claves API en frontend, repositorio, chats o logs.
