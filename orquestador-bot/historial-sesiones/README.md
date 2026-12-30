# Historial de sesiones

Esta carpeta conserva el **registro original y completo** de cada sesión de trabajo relevante (instrucciones recibidas, diagnósticos, resultados, archivos creados/modificados, validaciones y pendientes). **No es un resumen ejecutivo.**

## Diferencia entre las 5 capas de memoria del proyecto

| Capa | Ubicación | Qué conserva |
|---|---|---|
| **1. Historial de sesiones** | `orquestador-bot/historial-sesiones/SESION-YYYY-MM-DD-NN.md` | Registro original de lo conversado, instrucciones, resultados, archivos modificados y validaciones. |
| **2. Bitácora** | `orquestador-bot/references/bitacora.md` | Índice cronológico de qué ocurrió y cuál fue el resultado. |
| **3. Evolución** | `orquestador-bot/references/evolucion.md` | Cómo cambiaron las ideas, qué falló, qué se rescató y qué se aprendió. |
| **4. Decisiones** | `orquestador-bot/references/decisiones.md` | Reglas y decisiones de arquitectura aprobadas (ADR) y sus motivos. |
| **5. Pendientes** | `orquestador-bot/references/pendientes.md` | Asuntos que todavía deben analizarse, resolverse o validarse. |

## Regla de nomenclatura y archivo

- Formato: `SESION-YYYY-MM-DD-NN.md` (por ejemplo: `SESION-2026-12-25-01.md`).
- El Orquestador **debe actualizar o crear el archivo de sesión de forma automática** cuando ocurran acontecimientos relevantes o al cerrar un bloque de trabajo. César no debe tener que pedir «guarda esto».
- No inventar acciones, archivos ni resultados que no se hayan comprobado en el repositorio o en la sesión real.
- Mantener la distinción entre: **Implementado**, **Verificado técnicamente** y **Validado funcionalmente por César**.
