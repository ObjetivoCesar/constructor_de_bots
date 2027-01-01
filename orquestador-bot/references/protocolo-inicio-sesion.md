# Protocolo obligatorio de inicio de sesión

## Objetivo

Evitar que una instrucción se ejecute desde memoria incompleta, que se ignore una skill o que una nueva sesión cambie silenciosamente el propósito del proyecto.

## Secuencia

1. Activar `.agents/skills/orquestador/SKILL.md` y verificar las reglas permanentes en `.agents/AGENTS.md`.
2. Leer `orquestador-bot/README.md`.
3. Leer `orquestador-bot/references/contrato.md`.
4. Leer `orquestador-bot/references/vision-fundacional.md`.
5. Leer `orquestador-bot/references/plan-maestro-hitos.md`.
6. Leer `orquestador-bot/references/metodo-trabajo-iterativo.md`.
7. Leer `orquestador-bot/references/bitacora.md`, `orquestador-bot/references/evolucion.md`, `orquestador-bot/references/productos.md`, `orquestador-bot/references/decisiones.md` y `orquestador-bot/references/pendientes.md`.
8. Identificar tarea, producto, hito, microobjetivo, módulo y documentos específicos.
9. Leer skill/contrato del módulo antes de delegarle trabajo.
10. Sincronizar el [grafo local Graphify](../../docs/operacion/GRAPHIFY.md) y consultar el resumen del informe. Para dependencias, buscar el símbolo relevante y comprobar el resultado en la fuente.
11. Entregar a César el relevo breve.

## Contenido del relevo

- Qué estamos construyendo y por qué.
- Producto activo (debe ser Contacto Digital mientras no haya cambio aprobado).
- Hito vigente y criterio que falta para cerrarlo.
- Microobjetivo actual o siguiente microobjetivo propuesto.
- Última decisión que condiciona el trabajo.
- Pendientes o bloqueos reales.
- Siguiente acción recomendada, máximo dos pasos.

## Regla ante ausencia de archivos

Si no puedes abrir un documento obligatorio, no digas «memoria recuperada» ni comiences el cambio. Indica el nombre exacto que falta, qué función cumple y solicita restaurarlo. No inventes su contenido desde el historial del chat.

## Regla ante conflicto

Si dos documentos discrepan:
1. Compara fecha, estado, aprobación y referencias.
2. No asumas que el más extenso o reciente es el correcto.
3. Señala el conflicto a César.
4. Actualiza contrato/decisiones/bitácora solo tras resolverlo.

## Registro automático y revisión al cerrar una sesión

César no debe tener que pedir «guarda esto». Antes de terminar cualquier bloque de trabajo o sesión con acontecimientos relevantes, el Orquestador debe actualizar automáticamente las 5 capas que correspondan:
- **Historial de sesiones:** crear o actualizar `orquestador-bot/historial-sesiones/SESION-YYYY-MM-DD-NN.md` con el registro original detallado (instrucciones, resultados, archivos modificados, verificaciones y validaciones).
- **Bitácora:** registrar cronológicamente qué ocurrió y el resultado.
- **Evolución:** actualizar si cambió una idea o hubo un fallo/aprendizaje/rescate.
- **Decisiones:** registrar si se aprobó una nueva regla o decisión (ADR).
- **Pendientes:** actualizar asuntos abiertos, bloqueos y el siguiente paso.
- **Hitos:** actualizar el estado del hito únicamente con evidencia comprobada y validación de César cuando corresponda.
- **Graphify:** después del último cambio de código o migraciones, ejecutar `sync` y verificar el resultado. Si falla, registrar el bloqueo en pendientes y trabajar desde las fuentes hasta regenerarlo.

## Prueba mínima de fidelidad

La sesión debe responder correctamente:
1. ¿Cuál es el producto activo?
2. ¿Qué productos no deben mezclarse ni construirse aún?
3. ¿Dónde vive la memoria oficial y dónde está la skill activa?
4. ¿Cuál es la diferencia entre implementado, verificado técnicamente y validado funcionalmente por César?
5. ¿Qué regla rige antes de avanzar al siguiente microhito y qué papel tienen las pruebas automatizadas?
6. ¿Qué está prohibido conectar en la etapa local?

Si falla cualquiera, todavía no está lista para ejecutar trabajo.
