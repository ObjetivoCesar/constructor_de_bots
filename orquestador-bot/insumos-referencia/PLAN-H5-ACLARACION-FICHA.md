# ActivaQR — Contacto Digital | Aclarar un dato sin bloquear el turno

**Hito 5 · Sesión 48 · 30 de diciembre de 2026 · Propuesta sin ejecutar**

**Una sola meta.** Cuando dos nombres compiten por el mismo lugar en la ficha, el cliente debe poder contestar la pregunta que ya ve. El turno debe cerrar con los datos comprobados, la duda debe sobrevivir a una recarga y el nombre elegido debe quedar respaldado por lo que el cliente realmente respondió.

Este plan profundiza el [recorrido de la sesión 47, en SVG editable](H5-aclaracion-ficha.svg). Se limita a los campos de nombre personal y empresa. Quedan fuera pagos, protección contra abusos, seguimiento H6, despliegues y reparación del turno real. No se propone un nuevo agente ni una nueva base.

## 1. Antes de diseñar la solución

### Qué investigaría un especialista

Buscaría el punto donde una duda comercial legítima se convierte en un fallo técnico. Separaría tres preguntas que pueden tener respuestas distintas.

1. **¿Qué dijo la persona?** Puede haber mencionado dos nombres sin querer registrar ambos.
2. **¿Qué le preguntó Alejandra?** Una respuesta como «el segundo» solo tiene sentido si conocemos las opciones que vio y su orden.
3. **¿Qué dato tenemos derecho a guardar?** La presencia literal de dos nombres prueba que se mencionaron. Elegir uno requiere evidencia adicional.

La prueba decisiva empieza con la respuesta **ya mostrada**. Si solo se ensaya una conversación nueva, se puede pasar por alto el bloqueo que sufrió César.

### Material primario, en orden de utilidad

| Fuente | Qué se buscaría | Qué no permite concluir por sí sola |
|---|---|---|
| Audio original, solo si se conservó con autorización, y transcripción literal | Pausas, autocorrecciones y errores del reconocimiento de voz | Que el último nombre pronunciado sea el elegido |
| Mensajes originales de ambos autores en `conversation_message` y constancia en `message_display` | Texto exacto, autor, turno y orden de las alternativas presentadas | Que el cliente leyera o aceptara una opción |
| Ficha e informe inmediatamente anteriores, dentro del mismo ámbito | Distinguir alta, sustitución y posible mención de un tercero | Que el nombre usado en el saludo sea el que se quiere publicar |
| Entrada y salida originales de Razonador e Historiador en `turn_evidence`, antes de filtrar | Distinguir una frase ambigua de una duplicación inventada por el modelo | Que la extracción sea verdadera por cumplir el formato |
| Estado de `conversation_turn`, eventos y lecturas independientes de ficha, informe y testigo | Qué llegó a mostrarse, qué se confirmó en la base y qué quedó a medias | Que el turno terminó solo porque hubo una respuesta visible |

**Evidencia disponible.** La [sesión 46](../historial-sesiones/SESION-2026-12-30-46.md) documenta la consulta técnica previa. Los eventos 598, 600 y 602 registraron el mismo rechazo. Hubo dos valores distintos para empresa y uno para nombre. El turno quedó en `shown`, con una presentación y sin informe ni cambios de ficha de ese turno. Esos conteos no determinan qué empresa quería el cliente. No se presupone que exista una copia del audio ni del JSON original en el proyecto.

La futura reproducción utilizará mensajes sintéticos con la misma estructura. Se conservará la diferencia entre hechos observados, ejemplos reconstruidos y resultados de modelos simulados. No se copiarán datos personales a archivos de prueba.

### Métodos, herramientas y comprobación independiente

| Método | Herramienta prevista | Qué demostraría |
|---|---|---|
| Reconstrucción cronológica desde el último estado confirmado | Eventos por secuencia y lecturas SQL acotadas con el rol de aplicación en PostgreSQL 18 desechable | Si se recupera el turno mostrado sin repetir generación o presentación |
| Pares mínimos y pruebas parametrizadas | `pytest.mark.parametrize` y contratos Pydantic | Si cambiar solo «o» por «corrijo» modifica la decisión correcta |
| Prueba de orden | Invertir las opciones visibles manteniendo fijo el orden del JSON, y luego hacer lo contrario | Si «el segundo» sigue lo mostrado y resiste cambios del extractor |
| Fallos controlados | `unittest.mock`, transacciones y una segunda conexión a PostgreSQL | Si una interrupción antes o después de confirmar la escritura deja pérdidas o duplicados |
| Prueba observable | Playwright sobre el widget local, recarga y envío del turno siguiente | Si el cliente puede contestar y el historial conserva una única pregunta |

**Criterio externo de corrección.** Fijar la tabla de resultados de la sección 4 antes de programar. Contrastar por separado lo visible en el navegador, lo almacenado después de abrir otra transacción y la secuencia de eventos. Los tres deben coincidir. El modelo que extrajo los datos no calificará su propia respuesta.

## 2. Regla de decisión propuesta

La unidad de comparación es **el mismo titular, el mismo campo y la misma finalidad** dentro de empresa, producto e hilo autorizados. «Yo soy Ana y mi taller es Norte» completa dos campos. «Mi socio se llama Luis» no cambia el nombre del titular. Si no se puede acreditar que dos datos pertenecen al mismo contexto, no se expondrá el dato previo para pedir confirmación.

| Situación comprobada | Acción en la ficha | Respuesta al cliente |
|---|---|---|
| Mismo nombre repetido con diferencias de espacios o mayúsculas | Consolidar una vez, conservando la grafía declarada | Continuar |
| Dos alternativas válidas sin elección clara | Mantener el valor anterior si existe. Si estaba vacío, dejarlo vacío. Guardar la duda separada de la ficha confirmada | Preguntar una vez por el nombre que debe aparecer |
| Cambio inequívoco del mismo titular, como «Corrijo mi nombre, pon Ana Torres» | Aplicar la corrección con valor anterior, nuevo valor, motivo y evidencia | Confirmar brevemente después del guardado comprobado |
| Un candidato carece de respaldo o mezcla autores | Rechazar esa extracción. No convertirla en opción ni asumir que el candidato restante ganó | Aclaración abierta solo si sigue faltando información |
| El cliente cambia de tema o pide aplazar | Mantener pendiente el campo, sin alterar los demás | Atender lo nuevo sin insistir |

No quitar apellidos, acentos, palabras ni partes de la razón social para forzar coincidencias. Que el modelo marque `corrige=true` o que un valor aparezca al final de la frase no basta para sustituir un dato.

## 3. Cómo se resolvería el mismo incidente

**Pregunta propuesta.** «Para que tu tarjeta quede como quieres, ¿qué nombre debe aparecer, Taller Norte o Motor Azul? También puedes escribir otro».

1. **Antes de responder.** El Razonador identifica el dato dudoso. El servidor comprueba las fuentes. El Redactor formula una sola pregunta concreta, sin pedir a la vez teléfono y correo. Si la respuesta ya está en pantalla, se respeta su texto y se omite este paso.
2. **Al cerrar.** El Historiador separa la información válida de los candidatos que compiten antes de exigir un solo valor por campo. El Bibliotecario guarda en la misma transacción los datos válidos y la duda pendiente. Tras releer, el turno debe poder pasar a `closed`. La incertidumbre queda abierta, el envío de mensajes queda disponible.
3. **Si se detectó tarde.** Comprobar si el cliente ya vio una pregunta sobre esas mismas opciones. Si la vio, esperar. Si no, dejar una única aclaración recuperable para el widget, con constancia de presentación propia. No reescribir el mensaje ya presentado. Una pregunta generada pero nunca mostrada no permite interpretar «el segundo».
4. **Al responder.** Vincular el mensaje nuevo con la última pregunta vigente sobre ese campo. «El segundo» resuelve Motor Azul si ese fue el segundo nombre mostrado. «Sí» no elige entre dos nombres. Si hace falta, reformular una vez como «¿Me escribes el nombre exacto que quieres mostrar?». Si sigue sin resolverse, mantener la duda sin entrar en bucle.
5. **Al confirmar.** Comprobar que nadie cambió el dato desde la pregunta. Si cambió, releer antes de actuar. Al guardar la elección y cerrar la duda, registrar el origen de la decisión. Una recarga o un reintento no deben volver a aplicar el cambio.

**Punto delicado de evidencia.** Si el cliente responde «el segundo», el valor «Motor Azul» no aparece en ese mensaje. Conservar juntas la mención original del cliente, la pregunta mostrada con su orden y la selección posterior. Nunca presentar «Motor Azul» como cita literal del último turno. Si el contrato vigente no admite ese vínculo, pedir que escriba el nombre exacto antes de guardar y someter el ajuste del contrato a revisión.

**Mínimo que debe sobrevivir a una recarga.** Campo y finalidad, vínculo al titular y al hilo, candidatos con referencias a sus mensajes, versión previa de la ficha, pregunta mostrada con orden y estado de presentación, estado de la duda y mensaje que la resolvió. El Inspector debe explicar por qué se retuvo el dato y qué lo resolvió, sin duplicar la conversación en registros generales.

## 4. Casos que decidirán si funciona

Usar nombres ficticios. En cada caso comprobar el valor definitivo, lo que queda pendiente y el número de preguntas visibles. Los resultados siguientes son **esperados**, no ejecutados.

| Caso | Entrada o condición | Resultado exigido |
|---|---|---|
| A · Incidente original | «Soy Ana. Puede ser Taller Norte o Motor Azul». Alejandra ya preguntó cuál | Turno cerrado, Ana guardada una vez, empresa pendiente, una sola pregunta visible y entrada habilitada |
| B · Elección | Tras A, recargar y responder «el segundo» | Motor Azul, duda resuelta y evidencia de los tres mensajes |
| C · Orden invertido | La pregunta presenta Motor Azul primero y Taller Norte después. Mismo JSON que A | «El segundo» elige Taller Norte. Invertir solo el JSON no cambia esa elección |
| D · Ambigüedad | Tras A, responder «sí» y luego «sí» | Ningún candidato confirmado. Como máximo una reformulación, sin repetición indefinida |
| E · Rectificación | Ficha con Ana Torres. «Corrijo, usa Ana Ríos» | Una modificación con testigo, sin pregunta redundante |
| F · Nombre diferente sin instrucción clara | Misma ficha. «También aparece Ana Ríos» | Conservar Ana Torres y aclarar a quién corresponde el nombre antes de sustituirlo |
| G · Dato de tercero | «Soy Ana Torres, mi socia es Ana Ríos» | No sustituir a la titular ni ofrecer el nombre de la socia como alternativa |
| H · Duplicado del extractor | Una sola mención. El modelo devuelve dos veces el mismo nombre | Una sola escritura y ninguna pregunta |
| I · Invención del extractor | El modelo añade un nombre ausente en los mensajes autorizados | El nombre inventado no se guarda ni aparece en pantalla. Incidencia técnica diferenciada |
| J · Detección tardía | El Historiador detecta dos nombres tras una respuesta sin pregunta | Una aclaración recuperable incluso tras recargar. No se crea otra al reintentar |
| K · Interrupción | Simular corte antes de confirmar y después de confirmar pero antes de responder al navegador | Antes, cero escrituras parciales. Después, releer el resultado existente. En ambos casos, un solo cierre al recuperar |
| L · Cambio de asunto | Tras A, «¿Cuánto cuesta?» | Responder la consulta sin perder la duda ni repetir la pregunta en ese turno |

**Condiciones de rechazo inmediatas.** Una escritura sin evidencia, una alternativa de otro titular, una segunda pregunta idéntica ya mostrada o un turno bloqueado exclusivamente por la ambigüedad invalidan el resultado. Un fallo real de almacenamiento nunca se presentará como cierre exitoso.

## 5. Orden de trabajo si César aprueba el diseño

1. **Reproducir primero el fallo en aislamiento.** Preparar el caso A comenzando en `shown` y demostrar que la comprobación actual en `Pipeline.close` rechaza los dos valores antes de `memory.save`. Conservar el resultado inicial para compararlo con la corrección.
2. **Cambiar solo lo necesario para ese recorrido.** Revisar `apps/api/app/integrated.py`, `memory_contracts.py` y `memory.py` para separar dudas y datos confirmados. Verificar que `previous` devuelve la duda sin depender de etiquetas. Revisar los prompts del Razonador, Redactor e Historiador del producto y la visualización en `apps/widget/memoria.js` y `apps/widget/publico/chat.js`. Mantener el verificador de citas, el aislamiento y el testigo de corrección. No decidir una migración sin demostrar primero qué falta en el informe actual.
3. **Comparar los casos con las tres fuentes de prueba.** Entregar por caso el resultado esperado y observado, identificador de turno sintético, presentación, diferencia de ficha antes y después y evento de resolución o bloqueo. Separar los ensayos con respuestas simuladas de una futura evaluación con lenguaje libre.

**Prueba personal de César.** Repetir A, recargar, responder «el segundo» y volver a abrir. Verificar en el Inspector que se conservó Ana, se resolvió solo empresa y se mostró la pregunta una vez. En un hilo independiente, contrastar E con F. La aprobación del plan y la validación funcional son decisiones separadas.
