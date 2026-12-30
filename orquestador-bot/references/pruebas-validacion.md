# Estrategia de pruebas y validación

## Objetivo

Ningún módulo, hito o producto se considera terminado solo porque un agente diga que lo terminó. La aceptación requiere pruebas reproducibles y evidencia vinculada a la versión probada.

## Capas de prueba

### 1. Pruebas unitarias

Comprueban funciones, validaciones, transformaciones y reglas deterministas aisladas.

### 2. Pruebas de contrato

Comprueban que cada módulo/API recibe y devuelve la estructura, estados y errores establecidos en su contrato.

### 3. Pruebas de integración

Comprueban la interacción real entre backend, base de datos, proveedor LLM y servicios locales.

### 4. Pruebas end-to-end

Comprueban desde el widget hasta la respuesta y la trazabilidad visible. Playwright es una opción recomendada si el frontend web lo permite.

### 5. Evaluación LLM

Utiliza conversaciones de referencia y criterios definidos para medir comprensión, uso de fuentes, extracción, redacción y manejo de incertidumbre. Promptfoo puede evaluarse como herramienta, pero la selección depende del stack y formato de evaluación.

### 6. Seguridad y aislamiento

Comprueba que no se expone la clave API, que el navegador no llama directamente al proveedor con secretos, que la base no apunta a producción y que los productos no pueden leer datos de otros productos.

## Conversaciones de referencia

Crear un conjunto versionado de casos con:
- Mensajes simples.
- Dos o más intenciones en un mismo mensaje.
- Correcciones y cambios de opinión.
- Omisión de un campo acompañada de una pregunta.
- Ambigüedad y baja confianza.
- Preguntas fuera del producto.
- Solicitud de asesoría humana.
- Preguntas que requieren fuente o video.
- Casos sin información autorizada.
- Errores del proveedor LLM y timeout.

Cada caso tendrá entrada, contexto inicial, comportamiento esperado, elementos prohibidos y criterio de evaluación. No exigir coincidencia literal de redacción si hay varias respuestas válidas; evaluar intención, hechos, política y resultado.

## Evidencia por resultado

Guardar:
- Identificador de caso y versión.
- Versión de código y configuración relevante.
- Modelo/proveedor utilizado.
- Resultado obtenido.
- Resultado esperado y evaluación.
- `trace_id` asociado.
- Fallos, causa confirmada o hipótesis.

## Evaluación independiente del código

El evaluador recibe el requerimiento original, el contrato del módulo y el cambio de código. Devuelve hallazgos priorizados y referencias a archivos/líneas. No corrige el código. El constructor responde a los hallazgos; QA vuelve a ejecutar los casos afectados y regresiones.

## Aprobación

Un evaluador automático o un segundo LLM no sustituyen las pruebas de ejecución. Las herramientas aportan evidencia; César acepta el comportamiento comercial dentro del alcance acordado.

## Criterios mínimos de cierre

- Pruebas relevantes pasan.
- No quedan defectos críticos abiertos.
- Se probó al menos un fallo esperado.
- El mapa coincide con la ejecución.
- Base y datos se comportan según contrato.
- Se documentan limitaciones conocidas.
- Bitácora y evolución quedan actualizadas.
- Sesión 45 · [Pruebas H6 e incidente de cita recortada](../historial-sesiones/SESION-2026-12-30-45.md). Se distinguen dobles de proveedores, PostgreSQL desechable, ensayo HTTP y validación personal pendiente.
