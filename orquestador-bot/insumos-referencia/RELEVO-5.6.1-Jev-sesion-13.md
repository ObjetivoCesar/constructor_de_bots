# Relevo para el próximo chat · 5.6.1 · Jev

27 de diciembre de 2026 · Sesión 13 · Propuesta para revisión de César

## Instrucción para retomar

Astra, activa Orquestador y recupera la memoria oficial. Lee este relevo. Mantén abierto el Hito 5 de ActivaQR — Contacto Digital. Retomemos solo la decisión que sigue a Jev. Explícame los cuatro casos y la diferencia entre la predicción y la siguiente acción. Antes de programar, revisemos las expectativas propuestas. No recalifiques mis ejemplos ni desactives preguntas. Conserva la referencia original.

## Qué se comprobó

Laboratorio local en http://127.0.0.1:8000/widget/jev.html. Los cuatro mensajes manuales tienen informe previo vacío, Jev 1.14.0, preguntas 56977be26f21 y política lab-1. Siguen sin calificación manual a la fecha de revisión. Las expectativas siguientes no se han escrito en los KPI. Los ejemplos de respuesta son propuestas para Alejandra, no texto generado por Jev.

| Caso | Lectura guardada | Evaluación propuesta | Siguiente acción propuesta |
|---|---|---|---|
| TikTok, pregunta cómo funciona «lo suyo» | Soporte 39 % de confianza. Probabilidades Soporte 51 %, Comercial 46 %, Directo 3 %. Problema no. | César espera Directo. Falta el referente y no consta uso ni compra. | «¡Buenas noches! ¿Qué mostraban en el video que viste?» |
| Restaurante, menú con videos y órdenes en computador | Comercial 81 %, Catálogo 98 %. | Conservar ambos. Finalidad indeterminada es razonable porque no dice de quién es el restaurante. | Separar el menú de las capacidades por verificar. «¿Cómo reciben hoy los pedidos en el restaurante?» |
| Archivo de un médico, quiere uno propio y pregunta precio | Comercial 79 %. Business 24 % de confianza, con probabilidades Business 37 %, indeterminado 33 % y Digital 27 %. Agenda consulta 58 %. | Comercial, producto indeterminado y agenda ninguna. Digital es una hipótesis. El archivo no prueba que sea una vCard, ni una vitrina. | «¿El archivo te permitía guardar los datos del médico en los contactos del teléfono?» Conservar pendiente el precio. |
| Felicitación por el software | Directo 100 %. La pregunta específica detectó halago con 79 % de confianza. lab-1 mostró «revisar solicitud». | Conservar Directo, producto indeterminado y finalidad no aplica. El defecto está en la tarea genérica. | «¡Muchas gracias por tus palabras! Que tengas un excelente día.» Cerrar sin RAG ni venta. |

El ADN documenta pedidos estructurados por WhatsApp para Business + Catálogo. No garantiza videos ni recepción de órdenes en computador. Mantener estas líneas solo como categorías de evaluación. No activar otros productos.

## Propuesta de trabajo en orden

1. **Primera iteración, solo decisión local.** Comparar lab-1 con una política candidata en paralelo sobre las respuestas guardadas. Mostrar predicción original, acción sugerida y motivo. Conservar el historial, los límites de contacto y la prioridad de problemas reales. Si la consulta solo remite a un contenido desconocido y no hay objetivo identificable, proponer aclarar el asunto en Directo. Si hay intención comercial clara y falta producto, aclararlo dentro de Comercial. Si es Directo por halago sin otra gestión, proponer agradecer y cerrar. Mantener las demás rutas. No esconder decisiones que fallen.
2. **Límite de esta iteración.** No suponer que «problema = no» descarta ayuda operativa ni que poca confianza implica Directo. En TikTok, incidencia dice funcionamiento y etapa dice explorar. Si las respuestas actuales no bastan para reconocer una referencia ausente, presentar el conflicto para revisión humana. No detectar por palabras como TikTok o médico. Para el producto comparar la distancia entre las dos primeras alternativas con los aciertos y errores de desarrollo antes de proponer un umbral. No fijarlo con estos cuatro casos.
3. **Después, por separado, revisar la pregunta Agenda.** En desarrollo 28, 34 y 36, consultar precios produjo «consulta» en lugar de «ninguna». En 36 ocurrió con 92 % de confianza. Propuesta de criterio para consulta: «Pregunta explícitamente por el costo, duración, disponibilidad o condiciones de una cita, llamada o asesoría con la empresa». Para ninguna: «Precio de un producto, precio sin referente de cita o mención de un profesional sin pedir atención de agenda». Contrastar con una consulta auténtica sobre cuánto cuesta una reunión. Mantener la predicción original y versionar cualquier cambio de instrucciones.
4. **Solo si la evidencia lo justifica**, considerar una pregunta adicional sobre suficiencia del contexto. Las 26 actuales siguen activas. No hay aprobación para añadir una pregunta 27.

## Medición y límites

- Referencia histórica de flujo: desarrollo 37/47, reserva 19/20, conjunto 56/67. Cero problemas enviados a ventas en 7 incidencias. No mezclar con las cuatro conversaciones manuales. Si se modifican criterios a partir de la reserva, preparar una nueva reserva independiente.
- Distinguir acierto del flujo original, acierto de la acción final, aclaraciones necesarias o innecesarias y problemas enviados a ventas. Comparar correcciones y regresiones sobre los mismos casos. Mantener la meta de César de 90 % de flujo y cero problemas en ventas. Estos cuatro casos permiten formular hipótesis, no decidir la aprobación. Medir utilidad en ventanas de 20 a 40 conversaciones. Las ventas se analizarán con datos reales solo cuando se autorice.
- Fuentes: apps/api/app/jev.py (decide), apps/widget/jev.js (presentación y métricas), products/activaqr/contacto-digital/evaluation/questions.json y cases.json, orquestador-bot/insumos-referencia/A01-ADN-ActivaQR-2026-12-27.md y orquestador-bot/references/plan-maestro-hitos.md. No usar el evaluador provisional tmp/jev56.py.
- Sin acceso a archivos de secretos, producción, canales ni bases anteriores. Esta revisión no cambia el sistema, no envía mensajes y no valida 5.6.1.
