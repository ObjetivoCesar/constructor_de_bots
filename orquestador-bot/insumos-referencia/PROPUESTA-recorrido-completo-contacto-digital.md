# Contacto Digital · Cómo comprobar que Alejandra recuerda y responde con fundamento

Propuesta de sesión 23 · 28/12/2026 · Pendiente de revisión de César. [Plan vigente](../references/plan-maestro-hitos.md) · [Circuito de referencia](5.6.1-ciclo-historiador.mmd) · [Primer contraste](5.6.1-H01-primer-contraste.md).

**Pregunta central.** Cuando escribes «Lo segundo» después de recargar, ¿podemos demostrar de qué pregunta partió Alejandra, dónde la recuperó y por qué terminó hablando de requisitos o precio?

**Entrega propuesta.** Un recorrido comercial completo en el widget local. César escribe los mensajes y evalúa la conversación. Astra prepara el recorrido y las comprobaciones técnicas. El resultado debe permitir señalar la primera diferencia entre lo ocurrido y lo esperado, incluso cuando la respuesta final parece acertada.

**Decisión pendiente.** Confirmar el alcance comercial y el traslado de la memoria local a esta entrega antes de actualizar el plan maestro o ejecutar cambios. El resto de destinos se identifica sin desarrollar especialistas adicionales. Esta revisión profundiza la propuesta de la sesión 23. Conserva el orden aprobado en la sesión 22 como antecedente.

## Cambio propuesto de hitos

| Tramo | Cambio |
|---|---|
| 0 a 4 | Mantener cierres. Reutilizar la infraestructura local, mapa, proveedores y widget. Conservar el laboratorio Jev para aislar incidencias. |
| 5 y parte de 6 | Reunir en una entrega integrada el trabajo abierto de 5.6.1 y la identidad local, conversación, ficha, Historiador y recuperación de 6. P01 sigue cerrado. H01 se verifica dentro del recorrido. |
| Resto de 6 | Mantener separados el CRM ampliado, gestión de oportunidades, compromisos, seguimiento programado e identificación por canales reales. |
| 7 | César conduce la validación funcional desde la primera entrega completa. Corregir por turno y estabilizar. La evaluación independiente pendiente conserva su lugar. |
| 8 | Extraer el procedimiento reutilizable de ALL después de validar el recorrido. |

Una vez aprobado el cambio, construir los bloques de corrido sin solicitar validación funcional entre piezas. Mantener visibles los avances, registrar problemas y detenerse ante cambios de alcance o decisiones de arquitectura que requieran a César. El cierre sigue siendo suyo.

## Punto de partida comprobado por lectura

| Fuente primaria | Observación | Riesgo que debe resolver la entrega |
|---|---|---|
| [Widget](../../apps/widget/app.js), remember y envío de texto | Conserva hasta seis intercambios con respuesta y rutas. Envía state.dialogue y recorta espacios con trim(). | Puede aparentar memoria sin consultar la base. Conservar el valor original antes de normalizar y validar aparte si está vacío. |
| [Contexto](../../apps/api/app/context.py) y [API](../../apps/api/app/main.py) | History admite seis intercambios. La API toma el historial de la petición y crea un identificador nuevo. | Separar identidad de conversación, turno y ejecución. El límite de una entrada al modelo no puede borrar mensajes del registro. |
| [Jev](../../apps/api/app/jev.py) | Su entrada de laboratorio recorta espacios y admite 2.400 caracteres de texto y 1.400 de informe. La API de texto admite 20.000. | Definir un adaptador explícito. Si algo no cabe, mostrar el límite y la parte afectada. Prohibir recortes silenciosos y conservar el original. |
| [Canal de eventos](../../apps/api/app/events.py) | La cola reside en memoria y puede descartar eventos antiguos al llenarse. | Recuperar desde PostgreSQL por orden de evento. Una desconexión no acredita que un paso fallara. |

Estas observaciones proceden de archivos locales. Queda pendiente observar las peticiones, filas y eventos en ejecución.

- En `apps/api/app/main.py`, `_record_pipeline` crea un identificador de conversación por ejecución y usa el historial recibido. Los endpoints publican la traza al volver del procesamiento. El canal de eventos ya existe.
- Las migraciones en `db/migrations/` definen empresa, producto, entradas, trazas, registros técnicos y evaluaciones. Una traza aislada no acredita que la respuesta se mostrara ni que el próximo turno la reciba.
- Reutilizar `apps/api/app/jev.py`, `context.py`, `knowledge.py`, `events.py`, `database.py`, `contracts.py` y el widget en `apps/widget/`. Revisar el uso de cada función antes de integrarla. Conservar las cuatro pestañas y la prueba aislada en `jev.html`.

## Recorrido propuesto y fuente editable

```mermaid
flowchart TD
 W[Widget · abrir o retomar conversación] --> U[Recibir mensaje original una vez]
 U --> B[Bibliotecario · registrar entrada y leer estado anterior]
 B -->|Error de lectura| E[Mostrar fallo y permitir reintento]
 B -->|Con datos o vacío confirmado| C[Preparar entrada por separado]
 C --> J[Jev · seis preguntas y alternativas]
 C --> R[Razonador]
 J --> R
 R -->|Pedido comercial| F[Comercial · consultar FAQ autorizadas]
 F --> D[Redactor Comercial]
 R -->|Saludo o ambigüedad| A[Atención directa]
 R -->|Otro destino de Contacto Digital| X[Identificar tarea y preparar borrador local]
 D --> V[Alejandra · respuesta única]
 A --> V
 X --> V
 V --> P[Registrar texto generado y entregar al widget]
 P -->|Sin confirmación| Q[Pendiente · consultar por ID y reconciliar sin duplicar]
 Q -->|Visualización confirmada| M
 P -->|Widget confirma que la mostró| M[Marcar mensaje mostrado]
 M --> H[Historiador · informe con citas y pendientes]
 H --> T[Bibliotecario · guardar versión y cambios de ficha autorizados]
 T --> K[Releer y comprobar cierre]
 K -->|Coincide| W
 K -->|Falta o difiere| E
```

Todos los nodos emiten eventos reales. Una rama omitida queda identificada con su motivo. Una incidencia de almacenamiento o ejecución conserva el último estado confirmado y permite reanudar sin repetir lo ya guardado. Mostrar no prueba que el cliente leyera.

## Qué debe demostrar un solo intercambio

| Frontera | Evidencia visible | Condición para continuar |
|---|---|---|
| Widget → API → registro | Texto previo al envío, cuerpo HTTP y texto releído en una transacción nueva | Mismos caracteres, autor y turno, incluidos saltos de línea. Reintentar el mismo envío conserva una sola entrada. |
| Registro → contexto | Identificador de conversación, último turno cerrado, citas con origen, ficha y horas | La pregunta coincide con la respuesta confirmada por el widget. Excluir borradores y el mensaje actual del antecedente. Un fallo de lectura se muestra como error. |
| Contexto → Jev y razonador | Contenido efectivo de cada solicitud ya preparada para envío, campos omitidos y alternativas devueltas | Comprobar ambas entradas por separado. El mensaje nuevo figura una vez. Las opciones de la pregunta conservan su orden. Ningún componente recibe la respuesta esperada del ensayo. |
| Razonador → Comercial | Necesidad elegida, fragmento citado, fuente y versión consultada | Se puede comparar la elección con las palabras mostradas. Si falta una referencia inequívoca, pedir aclaración. |
| Comercial → Redactor → widget | Fragmento autorizado, texto generado, texto visible e identificador confirmado | La paráfrasis respeta las palabras del cliente. Cada dato comercial se puede cotejar con la fuente. La respuesta confirmada se registra una sola vez. |
| Historiador → Bibliotecario → turno siguiente | Informe versionado, referencias a mensajes, cambios de ficha, filas releídas y contenido consumido después | El informe apunta a citas existentes. La siguiente ejecución acredita qué versión utilizó. Una escritura parcial queda pendiente y se reanuda sin duplicar la respuesta. |

**Regla de diagnóstico.** Cuando falte la evidencia de una frontera, marcar «sin comprobar». Si el mapa y la base discrepan, abrir ambos registros. El estado verde de un componente solo indica que completó su operación técnica. La corrección de su interpretación se evalúa aparte.

## Orden de construcción en una entrega

1. **Identidad y observación desde el principio.** El servidor vincula la sesión local a un contacto de prueba y a una conversación estable. Cada envío tiene un identificador de reintento, cada mensaje su identificador y cada ejecución su traza. Propagar estos vínculos a los eventos de inicio, resultado y error. Hacerlos visibles sin esperar el final de la petición. Reutilizar el canal de eventos y permitir recuperar los eventos perdidos al reconectar.
2. **Bibliotecario y almacenamiento.** Preparar migraciones reversibles con dbmate en PostgreSQL local aislado. Implementar primero el registro íntegro, la lectura del turno previo y la confirmación de visualización. Así se podrá construir el resto sobre datos reales del ensayo. No migrar conversaciones antiguas.
3. **Entrada y decisión.** Registrar el mensaje actual antes de invocar modelos. Leer solo antecedentes anteriores al turno en curso y la ficha pertinente. Distinguir conversación nueva, ficha ausente y fallo de lectura. Entregar a Jev y al razonador la selección con autores, citas, horas y zona, conservando el mensaje nuevo una sola vez. Mostrar por separado las alternativas de Jev y la interpretación final con su evidencia. Conservar necesidades simultáneas. Si falta evidencia, aclarar.
4. **Resolución y respuesta.** Comercial consulta la versión autorizada de las FAQ de Contacto Digital. Mostrar qué fragmentos sustentaron cada respuesta. El Redactor Comercial usa hechos y citas para parafrasear sin alterar el original. Alejandra muestra una sola respuesta. Para soporte, administración, seguimiento u oportunidad, proponer identificación y borrador local según el [protocolo](../references/protocolo-delegacion.md), sin afirmar una acción externa. La primera entrega propuesta cubre de extremo a extremo la atención comercial. Los demás flujos especializados quedan identificados como pendientes.
5. **Historiador completo después del Redactor.** Al confirmar la visualización, generar una versión del informe con asunto, pregunta literal en orden, autores, pendientes, correcciones y referencias a mensajes. Propuesta inicial para el ensayo local: reconstruir desde el intercambio íntegro disponible y verificar citas. Si excede la capacidad del modelo, indicar cobertura incompleta y recuperar fuentes pertinentes antes de continuar. Mantener abierta la comparación con la actualización incremental. Las propuestas de ficha se validan y escriben aparte. No convertir inferencias en datos confirmados.
6. **Cerrar el ciclo en el widget.** Releer lo guardado y comparar con el origen. Si falla el informe, conservar el intercambio y marcar la versión pendiente. Reintentar desde ese punto. Serializar turnos de la misma conversación para evitar que el segundo use memoria obsoleta. Al recargar, recuperar por identidad local y comprobar qué versión consumió el siguiente turno. Entregar el conjunto a César.

## Dónde queda cada dato

Nombres de tablas propuestos, sujetos a revisión de contratos. Aplican ADR-013 a ADR-019. El servidor obtiene empresa y producto de la conexión. Claves compuestas, seguridad por fila y transacciones con alcance verificado. Sin SQL generado por modelos.

| Almacenamiento local | Contenido y protección |
|---|---|
| `contact`, `contact_identity` | Identidad sintética a nivel empresa. El navegador conserva una referencia local opaca. El servidor valida que la conversación le pertenece. |
| `conversation`, `conversation_turn` | Contacto, producto, orden, estado, turno anterior y vínculo a traza. Un reintento reutiliza el turno. Repetir voluntariamente el mismo texto crea otro. |
| `conversation_message` | Autor, texto íntegro inmutable, secuencia, fechas de recepción, generación y visualización según corresponda. Identificador por mensaje. Una corrección enlaza al texto anterior. |
| `conversation_context`, `extracted_fact` | Versiones del informe, último turno cubierto, citas vinculadas a mensajes y etiquetas con evidencia. La transcripción permanece íntegra. |
| `product_dossier`, `correction_witness` | Ficha por contacto y producto, procedencia, estado de confirmación y cambios con valor anterior, nuevo, motivo y autorización. |
| `input_event`, `execution_trace`, `system_log`, `evaluation_event` | Reutilizar según sus contratos. Vincular a entradas y salidas inspeccionables por etapa. Separar registros de diagnóstico de información comercial. |

**Contratos que hay que completar antes de programar las escrituras.** El Bibliotecario ya describe crear conversación, añadir intervenciones, leer contexto y expediente, registrar hechos, corregir y trazar. La operación actual de añadir intervención lleva rol y texto, pero por sí sola no certifica visualización. Revisar y versionar las operaciones que falten para confirmar visualización, guardar y recuperar versiones del informe y consultar evidencia por etapa. Validar también la forma de las respuestas de lectura. Distinguir EMPTY de ERROR. Sin salida conjunta de ficha e informe aprobada.

## Lo que verá César

Ejemplo ilustrativo de inspección del segundo turno. Los identificadores abreviados sirven para explicar las relaciones.

    Conversación C7 · turno T2 · entrada «Lo segundo»
    ├─ Origen M2 · Alejandra · T1 · mostrada a las 10:01
    │  «¿Quieres conocer el precio o los requisitos?»
    ├─ Memoria recuperada V1 · cubre T1 · cita M2
    ├─ Jev · abrir solicitud enviada y seis resultados
    ├─ Razonador · abrir solicitud y elección devuelta
    ├─ Comercial · abrir fragmento de la FAQ seleccionada
    └─ Respuesta · comparar generado / mostrado / releído

Pulsar M2 abre la frase completa. Pulsar V1 permite contrastar lo seleccionado con el original. Seleccionar otra ejecución no cambia los datos de la primera. En el mapa real solo se pintan eventos recibidos o recuperados.

| Conversación | Mapa en vivo | Inspector del punto seleccionado |
|---|---|---|
| Mensajes originales, hora, nueva conversación y retomar | En curso, terminado, omitido, pendiente o error, con duración | Entrada efectiva, salida, fuente y versión, cambio guardado, lectura posterior y motivo observable |

Mostrar por separado **disponible**, **enviado**, **devuelto**, **guardado** y **recuperado**. Si falta confirmación, indicarlo. El inspector local presenta datos sintéticos y evidencias de la decisión. Excluir credenciales, instrucciones privadas y razonamiento interno. Permitir marcar un punto y anotar el resultado esperado junto al identificador de turno. Conservar la ejecución original al corregir.

## Prueba personal dirigida por César

**Control contra un falso acierto.** Conservar la referencia de sesión y conversación, vaciar el contexto temporal del navegador al recargar y verificar en DevTools → Red que el segundo envío carece de historial previo. Inspeccionar por separado en DBeaver con acceso local de solo lectura la respuesta almacenada y la versión del informe. Compararlas con la lectura del servidor y con el contenido enviado a cada modelo. Si el navegador aportó el antecedente o se reutilizó únicamente una caché, la recuperación desde PostgreSQL queda sin demostrar.

César escribe todos los mensajes. El sistema no recibe una respuesta esperada. Para obtener el contraste puede pedir en lenguaje natural que Alejandra ofrezca primero precio y luego requisitos. Cuenta el texto que efectivamente apareció. Si no ofreció ambas opciones, revisar esa respuesta antes de atribuir un fallo de memoria.

| Acción de César | Evidencia que debe poder observar |
|---|---|
| Iniciar conversación y provocar la pregunta con dos opciones | Mensaje literal, respuesta mostrada, informe con pregunta en orden y cierre confirmado. |
| Recargar y escribir «Lo segundo» | Mismo identificador de conversación, nuevo turno, pregunta previa realmente enviada, interpretación de requisitos si estaba en segundo lugar, FAQ 052 y respuesta correspondiente. |
| Abrir conversación nueva e invertir las opciones | Sin arrastre del diálogo anterior. Con precio en segundo lugar, «Lo segundo» apunta al precio. La ficha del mismo contacto puede seguir existiendo. |
| Corregir un dato ficticio y retomar | Permanecen ambos textos y el cambio justificado. La ficha y el turno siguiente usan el dato corregido. |

**Referencia independiente.** Usar el [texto autorizado v4](../../products/activaqr/contacto-digital/knowledge/ActivaQR_Expediente_y_FAQ_2026-12-26-v4.md) y registrar la versión efectivamente cargada. La FAQ 048 establece USD 35 anuales más IVA. La 052 indica los requisitos y aclara que la profesión es opcional. La 053 añade medios de pago y totales. Revisar el contenido citado además del número de FAQ. Si cambia la fuente, conservar la versión del ensayo original.

**Control de interpretación.** Comparar A y B manteniendo producto, ficha, modelo y configuración. Solo debe variar el orden de las opciones. Si en conversación libre Alejandra cambia también el contenido, el caso sigue siendo útil, pero no aísla el efecto del orden. Para aislarlo, César puede usar el laboratorio Jev con las dos preguntas exactas. Ese contraste por separado solo evalúa interpretación. Si la conversación está vacía y llega «Lo segundo», se espera una aclaración.

**Diagnóstico.** Si la pregunta se mostró bien y falta al releer, revisar registro e Historiador. Si se recuperó pero no llegó al modelo, revisar preparación de entrada. Si llegó bien y se eligió precio en lugar de requisitos, comparar Jev y razonador. Si la intención fue correcta, comparar FAQ, redacción y texto visible. Corregir el primer punto divergente y devolver ese caso a César.

**Registro de una incidencia.** Conservar conversación, turno, traza, etapa, observación de César, referencia esperada, salida obtenida y versión del componente. Tras corregir, enlazar la nueva ejecución y comprobar el escenario inverso. Separar los veredictos de memoria, interpretación, fidelidad comercial y validación personal. Una respuesta acertada por casualidad no cierra los cuatro.

Antes de entregar, Astra comprobaría únicamente integridad técnica de migraciones, contratos, aislamiento, reintentos y eventos sin conducir las conversaciones de prueba. César determina la aceptación funcional. Entorno local de prueba, sin producción, canales externos, pagos ni bases anteriores.
