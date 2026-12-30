# Metodología de trabajo iterativo humano-asistido

Este documento define cómo se construye y valida cada avance del proyecto. Es obligatorio en todas las sesiones y complementa al contrato general y al plan maestro de hitos.

## 1. Principio rector

El desarrollo es **progresivo, interactivo y validado personalmente por César**.

- Cada sesión o iteración trabaja sobre **un único microobjetivo observable**, alineado con el hito vigente.
- Un hito general puede requerir varias sesiones o microhitos.
- Se prefiere completar y validar un avance pequeño antes que acumular funcionalidades grandes parcialmente probadas.
- Ningún microhito ni hito se cierra sin la prueba y aprobación explícita de César.

### Diseño visual obligatorio de cada sistema ALL

Antes de construir un sistema o cambiar su funcionamiento entre componentes, dibujar cómo funcionará y revisarlo con César. Mostrar entradas, decisiones y ramas, responsables, respuesta visible, qué se registra y cómo vuelve el contexto al siguiente turno. Distinguir lo existente de lo propuesto. Conservar una vista legible y su fuente editable enlazadas al plan. Si cambia el recorrido, actualizar el esquema y validar el cambio antes de implementarlo. Reutilizar el esquema vigente cuando el avance lo respete.

Registrar qué aprobó César. Aceptar el dibujo valida el diseño representado. La prueba funcional y la autorización de integraciones se registran por separado. El mapa en ejecución sigue reservado a eventos reales. [Ejemplo aceptado de Contacto Digital](../insumos-referencia/5.6.1-ciclo-historiador.png) y [fuente editable](../insumos-referencia/5.6.1-ciclo-historiador.mmd).

## 2. Procedimiento obligatorio de 9 pasos por microobjetivo

1. **Definir qué vamos a conseguir:** Antes de escribir código o tocar infraestructura, explicar en lenguaje claro el microobjetivo y qué comportamiento observable producirá.
2. **Declarar alcance técnico:** Indicar exactamente qué archivos o componentes se van a crear o modificar y qué no se tocará.
3. **Explicar cómo lo comprobará César:** Describir los pasos concretos para que César pruebe personalmente el resultado (por ejemplo: abrir el widget local, enviar un mensaje, abrir Adminer/herramienta visual de BD en Docker y verificar el registro).
4. **Implementar únicamente ese avance:** Construir solo lo necesario para el microobjetivo actual, sin adelantar módulos ni diseñar un frontend completo antes de tiempo.
5. **Ejecutar comprobaciones técnicas puntuales:** Correr únicamente las pruebas unitarias o verificaciones necesarias para evitar errores evidentes en ese avance.
6. **Poner el resultado a disposición de César:** Indicar claramente cómo acceder/ejecutar y qué observar.
7. **Esperar validación:** Detener el avance de nuevas funcionalidades hasta recibir la respuesta de César.
8. **Iterar si algo falla:** Si César detecta un problema o algo no coincide con lo esperado, diagnosticar e iterar sobre ese problema específico sin declarar terminado el trabajo.
9. **Registrar y cerrar:** Solo cuando César confirme que funciona, registrar el resultado en `bitacora.md` (y `evolucion.md` si aplica) y cerrar el microhito.

**Regla de bloqueo:** Prohibido avanzar al siguiente microhito sin la validación explícita de César.

## 3. Estados oficiales de un avance o microhito

Todo componente o microhito debe distinguir con exactitud su estado real:

- **Implementado:** El código o configuración existe en el repositorio local. Todavía no garantiza funcionamiento.
- **Verificado técnicamente:** Se ejecutaron comprobaciones técnicas puntuales (y regresión sobre comportamientos ya validados, cuando corresponda) sin errores evidentes. No sustituye la aceptación funcional.
- **Validado funcionalmente por César:** César probó personalmente el comportamiento en el entorno local (widget, mapa real, base de datos visual, etc.) y confirmó que cumple lo esperado.

## 4. Rol de la validación manual de César

La prueba manual de César es parte formal de los criterios de aceptación:
- Cuando el avance involucre datos persistentes, se facilitará una herramienta visual de administración de base de datos en local dentro de Docker (por ejemplo, Adminer o equivalente adecuado) para que César pueda inspeccionar tablas y registros directamente desde el navegador.
- Cuando el avance involucre conversación o trazabilidad, se facilitará el widget mínimo local y la vista real de eventos del backend correspondiente a ese microobjetivo.

## 5. Rol de las pruebas automatizadas

Las pruebas automatizadas tienen una función **de apoyo**, nunca de sustitución:
- Se permiten pruebas puntuales sobre el componente actual para detectar fallos evidentes.
- Se permiten pruebas de regresión sobre comportamientos que César **ya validó previamente**.
- **Prohibido** ejecutar grandes baterías de pruebas, suites extensas de Playwright o procesos largos sin necesidad concreta y aprobación expresa de César.
- Nunca se usará la cantidad de pruebas automatizadas superadas como argumento para declarar validado un comportamiento.
- Al reportar cualquier prueba técnica, se debe indicar siempre:
  1. Qué comprobó exactamente.
  2. El resultado obtenido.
  3. Qué quedó sin comprobar.

## 6. Mapa dinámico y frontend incremental

- El mapa dinámico de trazabilidad sigue siendo prioridad arquitectónica y debe mostrar acontecimientos reales del backend, nunca recorridos simulados.
- No se desarrollará un frontend completo de entrada. Se definirá primero el avance funcional mínimo que se necesita observar y se construirá la interfaz mínima que permita comprobarlo.
