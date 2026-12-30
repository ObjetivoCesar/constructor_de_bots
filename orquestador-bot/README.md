# Orquestador — Fábrica de sistemas inteligentes

Esta carpeta contiene la memoria de dirección, las reglas y el método de construcción del proyecto. No es el código de la aplicación.

## Regla principal

Antes de ejecutar una tarea, el agente debe activar la skill oficial en `.agents/skills/orquestador/SKILL.md`, respetar las reglas permanentes en `.agents/AGENTS.md` y completar `references/protocolo-inicio-sesion.md`. Si no puede leer los documentos, debe detener la tarea afectada y pedir que se restablezca el acceso. No debe improvisar desde recuerdos del chat.

El trabajo se realiza bajo la metodología humano-asistida definida en `references/metodo-trabajo-iterativo.md`: un microobjetivo observable por iteración, validado personalmente por César.

## Qué estamos construyendo

Una fábrica que permita incorporar productos empresariales independientes y construirlos uno por uno. El producto activo inicial es **ActivaQR — Contacto Digital**. Business, Catálogo y E-commerce no forman parte del alcance de construcción actual.

## Estructura

- `.agents/skills/orquestador/SKILL.md`: skill activa y única fuente oficial del Orquestador.
- `.agents/AGENTS.md`: reglas permanentes del workspace que obligan a activar el Orquestador y seguir la metodología.
- `SKILL.md`: documento indicador que apunta a `.agents/skills/orquestador/SKILL.md` (no editar reglas aquí).
- `QUE_ES_Y_QUE_ESPERAMOS.md`: explicación humana de su propósito.
- `references/vision-fundacional.md`: intención original de César, ordenada desde sus comentarios y transcripciones.
- `references/contrato.md`: decisiones y límites vigentes.
- `references/plan-maestro-hitos.md`: secuencia, dependencias y criterios de cierre.
- `references/metodo-trabajo-iterativo.md`: procedimiento de 9 pasos por microobjetivo, validación manual de César y rol de apoyo de las pruebas automatizadas.
- `historial-sesiones/`: registro original y completo de cada sesión (no resumido), distinto de bitácora, evolución, decisiones y pendientes.
- `references/bitacora.md`: índice cronológico.
- `references/evolucion.md`: linaje de ideas, implementaciones, fallos, rescates y aprendizajes.
- `references/productos.md`: catálogo de productos y aislamiento.
- `references/decisiones.md`: decisiones arquitectónicas y su estado.
- `references/decisiones-de-trabajo.md`: límites de autoridad y reglas operativas.
- `references/pendientes.md`: preguntas y decisiones abiertas.
- `references/arquitectura-local.md`: límites del entorno local, Docker, base nueva y API.
- `references/mapa-observabilidad.md`: especificación del widget, trazas y mapa dinámico.
- `references/pruebas-validacion.md`: método y evidencia de calidad.
- `references/plantillas.md`: formatos de registro.
- `references/fuentes-y-procedencia.md`: origen y autoridad de la información.
- `references/protocolo-inicio-sesion.md`: relevo obligatorio de cada sesión.
- `templates/local-dev/`: plantillas de entorno local; no contienen secretos ni código de aplicación.

## Primer uso

1. Descomprime el paquete y reemplaza la carpeta anterior `orquestador-bot`.
2. Verifica que el IDE o agente pueda activar `SKILL.md`. Si requiere registrar la skill en una ubicación especial, usa el mecanismo oficial del entorno; no supongas que la carpeta por sí sola la activa.
3. Abre una sesión nueva y pega el contenido de `references/INICIO_SESION.md` (si el entorno no activa automáticamente la skill).
4. Comprueba que el agente identifique correctamente la visión, el único producto activo, el hito y los límites locales.
5. No empieces la programación hasta cerrar el Hito 0 y realizar el inventario técnico del Hito 1.

## Entorno local: importante

La carpeta `templates/local-dev/compose.yaml` es una plantilla de PostgreSQL local aislado. No es todavía la configuración definitiva de toda la aplicación. Primero se debe inspeccionar el repositorio y comprobar compatibilidad; luego se copia a la raíz si se aprueba. La plantilla `.env.example` nunca contiene una clave real.

No conectes producción, WhatsApp ni servicios comerciales en esta primera etapa. El único acceso externo previsto es la llamada saliente del backend al proveedor LLM seleccionado, usando una clave guardada localmente en `.env`.
