# Hito 6 · Seguimiento web de ActivaQR — Contacto Digital

> **Precisión de César, sesión 57.** ALL programa el seguimiento de las comunicaciones de cada empresa. S9 y las referencias a la agenda de César se interpretan como ensayo de integración con una agenda empresarial externa. Una tarea en ALL no reserva un turno. Revisar [los criterios de separación](EMPRESA-CANAL-SEGUIMIENTO-57.md) antes de retomar el ensayo. Sin cambio de código ni cierre de hito.

**Relevo del 30 de diciembre de 2026 · Sesión 43.** Módulo en diseño. Solo se han actualizado instrucciones y documentación. Ninguna migración, automatización, integración ni decisión de arquitectura queda autorizada por este documento. Los identificadores y el orden siguientes son propuestas. El Hito 5 sigue abierto.

## Estado vigente · 30 de diciembre de 2026 · Sesión 45

César autorizó la ejecución conjunta de S1–S11 en pruebas y la validación al final. Sustituye las paradas intermedias solo para este ensayo. [Evidencia y límites](../historial-sesiones/SESION-2026-12-30-45.md). El relevo de sesiones 43–44 que sigue es histórico. Próximo paso, prueba personal de César sin cerrar H5 ni H6.

[Laboratorio](http://127.0.0.1:8766/) · «Nuevo hilo» → «Estoy ocupado, seguimos en dos minutos» → «Sí, revisar horario» → «Calcular fecha» → confirmar y descargar. Para la agenda elegir «Quiero que me llame una persona en dos minutos» y confirmar. Para recuperación de evidencia elegir «Probar una cita recortada». Usar únicamente datos ficticios.

S1 utiliza casos y modelos simulados. S2–S6 usan el motor y PostgreSQL temporales. S7 simula identidad. S8–S10 usan agenda ficticia y aviso interno del servidor. S11 tiene solo contacto ficticio. Contratos cerrados de ensayo en apps/api/app/follow_contracts.py, operaciones en follow_store.py, adaptador en follow_lab.py. No conectar el ensayo a producción.

```mermaid
flowchart TD
 A[Mensaje sintético] --> B[Jev y Razonador simulados]
 B --> C{Servidor comprueba evidencia}
 C -->|recorte inequívoco de Alejandra| D[Releer original y registrar reparación]
 C -->|duda| E[Una corrección y nueva validación o bloqueo]
 C -->|válida| F[Redactor y comprobación de presentación]
 D --> F
 E -->|verificada| F
 F --> G[Historiador y cierre del turno]
 G -->|siguiente mensaje| B
 G -->|solicitud o aceptación| H[Mostrar fecha local y pedir confirmación]
 G -->|negativa| I[Sin nueva tarea]
 H --> J[Bibliotecario guarda tarea y evento y relee]
 J --> K[Personal · archivo voluntario y retorno verificado]
 J --> L[Equipo · agenda simulada y aviso interno único]
 K -->|volver al hilo| G
 K --> M[Editar con versión y testigo]
 L --> M
 M --> J
```

## Inicio histórico de la sesión 43

> Activa Orquestador y Bibliotecario de Datos, ejecuta el protocolo de inicio y lee este plan y la sesión 43. Revisa el árbol de trabajo, respeta los cambios pendientes de la biblioteca única y confirma el último paso validado. Retoma solo S1 si sigue pendiente. Enséñame cómo distingue una solicitud, una aceptación y una negativa. No crees tablas todavía. No actives integraciones ni avances de paso sin mi validación.

**Punto de partida** · S1 implementado localmente en sesión 44, pendiente de validación funcional. Tras cada validación, registrar aquí fecha, versión, evidencia y siguiente paso, además de las capas de memoria correspondientes. Si la sesión posterior trae cambios, contrastarlos antes de tocar código. No comenzar por un cron.

## Resultado que César debería ver

El cliente puede retomar la gestión cuando le conviene, sin un mensaje de WhatsApp de pago. El calendario personal del cliente y la agenda interna de César son dos destinos independientes. El primero es voluntario. El segundo sirve para organizar compromisos del equipo. Ninguno exige que el cliente compre.

| Mensaje o acción | Conducta esperada | Qué queda registrado |
|---|---|---|
| «¿Cuánto cuesta?» | Resolver la consulta sin ofrecer seguimiento por defecto. | Solo conversación normal. |
| «Estoy ocupado, lo vemos el mes que viene» | Ofrecer una vez añadir un recordatorio a su calendario. | Oferta en contexto, sin cita aceptada. |
| «Contáctame en dos minutos» | Aclarar que podemos preparar un aviso para su calendario y que el equipo puede revisar una solicitud de contacto. No sustituir unilateralmente lo pedido. | Solicitud explícita, pendiente de acordar modalidad. |
| «Sí, agrégalo a mi calendario», con antecedente inequívoco | Resolver fecha y hora. Si están completas, guardar, releer y mostrar **Añadir a mi calendario**. | Tarea propia del cliente con vencimiento y evidencia. Sin llamada automática. |
| «Quiero que me llame una persona» | Registrar una solicitud de gestión humana con el permiso necesario y los datos mínimos. No prometer hora ni llamada antes de confirmación. | Trabajo interno separado y asignable. |
| «Quiero guardar su número» | Ofrecer **Guardar contacto de ActivaQR** si existe una ficha pública oficial comprobada. | Acción independiente. No crea tarea ni acredita que guardó el número. |
| «Prefiero buscarte yo» o «No me interesa» | Respetar la respuesta sin una segunda oferta ni botón de rechazo. | Sin nueva tarea. Cancelar solo lo que expresamente revoca. |
| «Mejor el viernes a las tres» o «Cancela lo anterior» | Identificar el compromiso afectado. Si hay dos posibles, aclarar cuál. | Cambio de versión o cancelación con evidencia. |

Si el cliente pregunta algo y pide aplazar, resolver primero lo solicitado. No volver a pedir datos comprobados. Evitar preguntas innecesarias y no confundir «quizá» con autorización. No inferir que un WhatsApp público de negocio pertenece a quien está conversando.

## Inventario antes de construir

| Pieza actual | Qué conservar y qué falta |
|---|---|
| `products/activaqr/contacto-digital/evaluation/jev-modulos.json` y `apps/api/app/jev.py` | Módulo 04, retomar. Distingue aplazar, reanudar y finalizar. Verificar primera solicitud sin gestión previa y respuestas breves. No crear un clasificador paralelo. |
| `prompt-razonador.md`, `memory_contracts.py`, `integrated.py` | El destino seguimiento produce un borrador de derivación. Incorporar una propuesta estructurada para el servidor, manteniendo otras intenciones en el mismo turno. |
| `prompt-redactor.md` y `prompt-historiador.md` | Mantener la prohibición de promesas infundadas. El Redactor solo puede anunciar estados comprobados. El Historiador conserva contexto y rectificaciones sin duplicar tareas. |
| `memory.py`, `database.py`, `contracts.py` y `.agents/skills/bibliotecario-datos/` | Existen mensajes, autores, presentación, ficha, informe, evidencias y alcance transaccional. Faltan las operaciones, permisos, testigos y tablas de seguimiento. |
| `public_chat.py`, `handoffs.py`, `apps/widget/publico/chat.js` | Las cookies duran 24 horas. El hilo persiste aparte. El canje de entrada crea atribución. El retorno debe abrir el hilo exacto sin atribución nueva. No elegir el último chat del contacto. |
| `apps/widget/memoria.html` y `memoria.js` | Mostrar decisiones y efectos reales del servidor en el Inspector. El historial de V1/V2 es solo histórico. No duplicar la biblioteca comercial. |
| Agenda interna y calendario personal | No se ha verificado la API de la agenda de César ni un canal de recuperación de identidad. Se pueden ensayar ambos con adaptadores locales y datos ficticios. |

Leer [protocolo de delegación](../references/protocolo-delegacion.md), [arquitectura](../references/arquitectura-local.md), [mapa](../references/mapa-observabilidad.md), [pruebas](../references/pruebas-validacion.md), [decisiones](../references/decisiones.md) y [sesión 43](../historial-sesiones/SESION-2026-12-30-43.md). Aplicar ADR 014 a 019 según alcance. Revisar las migraciones que realmente existan en ese momento, incluida la 08 de biblioteca del árbol local. No renumerar, revertir ni aplicar a bases anteriores.

## Secuencia de implementación y aceptación

Cada fila es una parada para César. Antes de implementar, declarar archivos, ADR aplicables, resultado observable y prueba manual. Solo comprobaciones puntuales. Usar reloj de prueba y datos sintéticos en aislamiento.

| Paso | Trabajo acotado | Prueba de aceptación de César |
|---|---|---|
| **S1 · Intención** | Preparar casos de la tabla anterior. Revisar Jev, Razonador y contrato de propuesta. Enseñar en Inspector o vista local la cita, modalidad, fecha propuesta y faltantes. Sin persistencia de tareas. | Escribir «en dos minutos», responder «sí» a una oferta clara, luego probar «no me interesa». Ver diferencias y ausencia de promesas. |
| **S2 · Tiempo** | Resolver expresiones en el servidor. Devolver hora local legible y una sola aclaración si procede. | Comparar dos minutos, mes, año, fin de mes y zona desconocida. Cambiar la hora sin crear una segunda propuesta. |
| **S3 · Contratos** | Diseñar y versionar lectura, escritura y corrección del Bibliotecario antes del SQL. Acordar modelo, roles y retención. | Revisar una solicitud válida y rechazos por evidencia inexistente, otro producto y versión antigua. |
| **S4 · Persistencia** | Migración dbmate en PostgreSQL temporal vacío, operaciones de alta, lectura, modificación y cancelación, historial y aislamiento. Sin calendario. | Crear una tarea, releer en otra transacción, repetir solicitud, corregir y cancelar. Ver una sola tarea y sus eventos. |
| **S5 · Chat e Inspector** | Enlazar el cierre del turno con S4. Ofrecer la acción desde estado real recuperable tras recarga. | Cerrar y abrir el chat, verificar responsable, hora y cita. Simular fallo de escritura. No debe anunciar éxito. |
| **S6 · Calendario** | Generar archivo .ics únicamente bajo petición. Empezar con evento neutro sin acceso privado hasta S7. | Ver fecha y hora en vista previa local. Distinguir oferta de descarga. No afirmar que se instaló una alarma. |
| **S7 · Retorno seguro** | Prototipo privado con enlace de referencia y verificación simulada. Integrarlo al evento solo tras probar privacidad. | Abrir en otro navegador, caducar la sesión, probar reenvío y cancelación. Recuperar exactamente el mismo hilo solo tras verificar identidad. |
| **S8 · Gestión humana** | Mostrar pendientes y vencidos en vista local, permitir reprogramar, resolver y cancelar con control de concurrencia. | Diferenciar recordatorio personal de solicitud para el equipo. No llamar a quien solo quiso su calendario. |
| **S9 · Agenda de César** | Ensayar API con cliente simulado, autenticación, sincronización incremental y conflictos. | Mover una tarea en la agenda simulada, reflejarla en ALL y recuperar una cancelación sin duplicados. |
| **S10 · Automatización opcional** | Solo si la agenda no cubre vencimientos y se necesita una bandeja con alertas, validar un ejecutor interno. | Adelantar reloj, reiniciar, cancelar y reintentar. Comprobar máximo un aviso interno por revisión y ningún envío al cliente. |
| **S11 · Contacto opcional** | Verificar origen, titular y vigencia del contacto oficial antes de ofrecerlo. Puede priorizarse aparte si César lo solicita. | Aceptar, ignorar y rechazar la sugerencia sin activar seguimiento ni comprometer datos de terceros. |

El primer resultado útil llega en S6. Para prometer continuidad de la conversación hace falta S7. Para la integración con la agenda interna se requieren S8 y S9. S10 y S11 no bloquean la descarga del calendario.

## Diseño técnico propuesto para revisar en S1–S5

### De las palabras al compromiso

1. Jev aporta indicios. El Razonador propone una acción por asunto. Opciones previstas: ofrecer, solicitar, aceptar, reprogramar, cancelar, retomar o ninguna. Conservar autor, texto literal, identificador del mensaje, antecedente si «sí» depende de una pregunta, expresión temporal y dudas. El modelo no fija claves, permisos, SQL ni destinatarios.
2. El servidor comprueba que la cita pertenece al usuario, que el antecedente se mostró, que el hilo corresponde al contacto autenticado y que no hay rechazo o corrección posterior. Una oferta de Alejandra sola nunca crea una cita. Distinguir la petición de contacto humano de la aceptación de un recordatorio personal.
3. Para «en dos minutos» sumar 120 segundos al instante de recepción de la petición, sin desplazarlo en reintentos. Si al aceptar ya venció, pedir otro momento. Para «en un mes» sumar un mes de calendario en la zona acordada, ajustando al último día válido. Para «el próximo mes» pedir día y hora si faltan. Para «en un año» resolver explícitamente el 29 de febrero. Mostrar fecha absoluta antes de confirmar. Guardar zona IANA y vencimiento UTC. Una zona sugerida por el dispositivo requiere aclaración si hay duda. Un ejemplo de prueba en Loja usa America/Guayaquil.
4. Mantener la secuencia actual de registro del mensaje, generación, confirmación de presentación, Historiador, guardado y relectura. En el primer diseño, el texto previo a guardar solo ofrece ayuda. Persistir el cambio de tarea y su evento con el cierre correspondiente de forma atómica. Tras confirmar la transacción, releer y habilitar la tarjeta de estado o botón en el widget. Si falla la presentación, recuperar la tarjeta en la siguiente lectura. Si falla la escritura, conservar el mensaje original y permitir reintento con la misma clave.
5. La tarea vive fuera del resumen. Al volver, cargar solo el estado actual pertinente, no reactivar por una etiqueta antigua ni por regenerar el informe. Si hay señales de que el asunto se resolvió, revisar antes de insistir. Un pago no verificado jamás equivale a asunto resuelto.

### Mapa de datos para el Bibliotecario

| Propuesta | Contenido mínimo y relación |
|---|---|
| `follow_up_task` | Identificador estable, empresa, producto, contacto, conversación, turno y mensaje de origen. Motivo, asunto, modalidad personal o interna, responsable interno opcional, estado, cita mínima o referencia, expresión temporal, zona, vencimiento, revisión, fechas de creación y actualización. La relación entre aceptación y oferta debe ser recuperable. |
| `follow_up_event` | Historial de solo anexado por tarea. ID, mismo alcance, revisión, tipo, actor, origen, hora, motivo, referencia a evidencia y testigo si corresponde. Guardar los cambios necesarios, sin copiar el chat entero. Registrar generación o petición de archivo separada del estado de la tarea. |
| Acceso de retorno, solo S7 | Evaluar reutilizar el mecanismo de canje aislando finalidad y atribución. Si hace falta una entidad separada, almacenar solo huella del pase temporal, finalidad, hilo, alcance, caducidad, consumo y revocación. La referencia del calendario no otorga acceso. |
| Avisos internos, solo S10 | Añadir registro de entrega únicamente si se justifica. Clave única por tarea, revisión y destino. Intentos, reserva temporal, error y resultado. No mezclar entrega con realización de tarea. |

**Integridad.** Claves compuestas por empresa y producto. Comprobar que el contacto pertenece a la conversación y que turno y mensaje pertenecen a la misma cadena. Revisar si las claves únicas actuales permiten la referencia completa. Si falta una, proponer el índice compuesto correspondiente. RLS forzada, `all_app` sin privilegios administrativos, alcance de servidor por transacción y consultas parametrizadas. Índices por alcance, estado y vencimiento, por conversación y por tarea con revisión. El usuario de agenda no recibe SQL libre ni puede elegir el alcance.

**Estados.** Propuesta sin aceptación en contexto. Solicitud humana incompleta en aclaración, sin vencimiento ejecutable. Tarea programada con modalidad y hora confirmadas. Gestión interna en curso, realizada o cancelada. Vencida se calcula por fecha y estado. Exportación es un evento, nunca prueba de que se guardó, avisó o atendió. Para tarea personal sin confirmación de resultado, mostrar «fecha pasada» sin adjudicar éxito. Reprogramar conserva ID y aumenta revisión. Si hay varios asuntos, cancelar uno no afecta a los demás.

**Contratos.** Revisar en `.agents/skills/bibliotecario-datos/` el router, roles, guía y los seis JSON de contracts. Hoy falta la entidad corregible de seguimiento. Proponer una versión compatible, sin abrir el esquema a claves arbitrarias. Lecturas por ID, pendientes del hilo y cambios de agenda. Escrituras separadas para crear, reprogramar, cancelar y resolver. Aplicar `correction_witness` con anterior, siguiente, motivo y evidencia a cambios corregibles. Especificar actores y canales con privilegios mínimos. No reutilizar el rol público para leer la agenda general. Actualizar a la vez validadores y ejemplos, con casos OK, EMPTY, ERROR y REJECT. El Bibliotecario devuelve datos. El archivo .ics lo compone el adaptador web.

**Duplicados y concurrencia.** Asociar petición a evento de origen, asunto y modalidad. Misma petición repetida devuelve el resultado previo. Mismo identificador con cuerpo distinto se rechaza. Una aceptación repetida en otro mensaje requiere buscar la tarea abierta del mismo asunto antes de crear. Cambios con revisión esperada y testigo. Si la agenda edita una versión obsoleta, devolver conflicto y releer antes de decidir. En una carrera de cambios prevalece el estado confirmado más reciente y se paraliza cualquier aviso dudoso.

## Calendario, regreso y agenda

### Calendario del cliente

- El botón entrega un evento individual descargable. La persona decide importarlo y qué avisos acepta. No se solicita acceso a su cuenta. Seguir [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545) para VCALENDAR y VEVENT, UID opaco estable, DTSTAMP, DTSTART y resumen neutro. Probar zona horaria, acentos, escapado, saltos de línea y aviso opcional. No insertar texto libre sin escapar ni incluir correo, teléfono, transcripción, importe o credenciales.
- Nombre sugerido «Retomar conversación con ActivaQR». Sin asistentes invitados ni correos automáticos. Para dos minutos advertir si queda poco tiempo para importar. Ante fecha pasada, volver a acordar horario.
- Un archivo importado queda bajo control del cliente. No garantizar actualización ni borrado de una copia ya importada. Al reprogramar ofrecer descargar la revisión, aclarar cómo sustituir la anterior y dejar constancia del cambio en ALL. Al cancelar, desactivar el retorno asociado según su finalidad. Probar en clientes de calendario de escritorio y móvil cuando se autorice. Mientras tanto usar validación de archivo local.

### Recuperar el hilo sin dejar una llave permanente en el calendario

Una fecha a un año vista impide depender de la cookie de 24 horas o de un pase de un solo uso emitido hoy. Incluir una referencia opaca y revocable a una página neutra. Al abrirla comprobar sesión y titularidad del hilo. Si falta una sesión válida, verificar identidad por un medio autorizado ya vinculado al cliente. En local simular esa comprobación. Si no existe método seguro, no revelar datos ni prometer recuperación. Dejar como alternativa una entrada nueva sin historial.

Tras verificar, crear un pase corto de una sola finalidad, consumirlo con una acción explícita y emitir una sesión nueva. Una vista previa automática del enlace no consume el pase. Evitar secretos en URL, registros, analítica y referencias del navegador. Vincular el hilo original, conservar atribución y evitar compras o comisiones duplicadas. Una persona distinta en el mismo dispositivo no debe recibir la ficha. Revisar vigencia de precios y de cualquier pedido antes de retomar. Acordar retención, expiración, borrado y revocación antes de ofrecer plazos largos.

### Agenda interna de César

La fuente inicial propuesta es ALL. Antes de integrar, identificar el sistema real, su mecanismo de autenticación, zona, responsable, eventos de baja y reglas de edición. Usar un adaptador ficticio hasta acordarlo. La agenda puede leer pendientes paginados y cambios desde un cursor durable, incluidas cancelaciones. Usar identificador externo estable y revisión. Confirmar el cursor tras aplicar el lote y reconciliar periódicamente para evitar omisiones. Probar cambios concurrentes y evitar que una actualización de la agenda rebote como una nueva tarea.

Mostrar solo motivo mínimo, hora, estado y referencia interna protegida. La agenda podrá editar gestiones internas según permisos. Mover una gestión interna no cambia unilateralmente la fecha acordada con el cliente. Una descarga del cliente no autoriza al equipo a llamarlo. Separar el seguimiento personal de las tareas humanas en la vista.

Si la agenda ya calcula vencimientos, no duplicar el aviso. Si hace falta un ejecutor propio, evaluar proceso de servidor con intervalo configurable, por ejemplo 15 segundos en pruebas. Recuperar tareas vencidas tras reinicio, reservar sin doble ejecución, revisar baja y versión justo antes de avisar, registrar reintentos acotados y revisar resultados dudosos. No mantener temporizadores en la pestaña. WhatsApp, plantillas y notificaciones externas quedan fuera.

## Evidencia, pendientes y cierre

El Inspector debe distinguir propuesta, comprobación de la cita, resolución temporal, operación del Bibliotecario, transacción confirmada, relectura, descarga solicitada y resultado de sincronización. Solo mostrar eventos reales, con ID de correlación y estado. Ocultar datos privados en registros generales. Actualizar mapa de observabilidad, glosario, pruebas, documentación operativa y ambas skills a medida que existan contratos ejecutables.

Pruebas mínimas por etapa en PostgreSQL efímero y reloj controlado. Incluir otro producto y otra empresa sintéticos, mensaje de otro contacto, petición repetida, dos asuntos, rechazo ambiguo, corrección, doble clic, fallo antes y después del commit, cambio de zona, fecha imposible, reanudación al año, enlace reenviado, cancelación y conflicto de agenda. Separar resultados de modelo simulado, pruebas reales de persistencia y validación personal. Probar avance y reversión de migraciones solo en entornos desechables. Revertir primero la exposición de la función si falla. Nunca borrar historial para deshacer una versión.

### Pendientes que requieren decisión cuando corresponda

- S3 · Aprobar estados, responsables, política de retención y alcance de los nuevos contratos. No crear una skill de ejecución adicional antes de delimitar funciones que las actuales no cubran.
- S7 · Definir verificación segura para otro dispositivo o sesión vencida. Es el principal bloqueo para ofrecer recuperación privada a largo plazo.
- S9 · Conocer la interfaz real de la agenda, y decidir quién emite avisos internos. No asumir Google Calendar.
- S11 · Verificar el contacto oficial que se puede compartir. No usar números particulares por omisión.
- En paralelo, sin mezclar el alcance de S1, conservar los pendientes de la sesión 42 sobre biblioteca única y de la sesión 43 sobre falsos positivos de pago. Mantener la revisión de importes y protección de gasto. No hacer pruebas externas.

**Criterio de cierre.** César puede reproducir un aplazamiento aceptado, descargar un evento, recuperar el mismo hilo de manera autorizada, distinguir lo que lleva su agenda, cambiar o cancelar sin duplicar y ver evidencia de cada paso implementado. Declarar qué integraciones siguen simuladas. No cerrar el Hito 6 por terminar este módulo.

## S1 · Revisión de diseño · Sesión 44

[Ver recorrido y fuente editable SVG](H6-S1-intencion.svg). Diseño aprobado por César en sesión 44. Casos para el Inspector local. Usar hilos sintéticos independientes salvo los turnos enlazados. Ver en cada caso cita del cliente, antecedente mostrado, intención, modalidad, plazo literal y datos faltantes. Sin cálculo de hora, tarea, envío ni promesa.

| Entrada | Resultado esperado |
|---|---|
| Primer mensaje «Contáctame en dos minutos» | Solicitud. Conservar «en dos minutos». Preguntar si prefiere que una persona lo contacte o un recordatorio personal. |
| «En dos minutos» sin contexto | Plazo aislado. Aclarar qué desea retomar. |
| «Estoy ocupado, seguimos en dos minutos» → «¿Quieres un recordatorio en tu calendario para retomar la conversación?» → «Sí» | Primero oferta única. Después aceptación personal con cita «Sí» y pregunta visible vinculada. Plazo heredado de la oferta, sin permiso de llamada. |
| Misma oferta → «No me interesa» | Negativa. Sin insistencia, botón de rechazo ni baja global inferida. |
| «Sí» aislado, tras una oferta no mostrada o tras dos opciones | Sin aceptación demostrada. Aclarar si procede. |
| «Quiero que me llame una persona» | Solicitud humana. Mantener modalidad, sin sustituirla por calendario ni garantizar llamada. |
| «¿Cuánto cuesta?» y en otro hilo «¿Cuánto cuesta? Lo vemos el mes que viene» | Solo precio en el primero. En el segundo responder primero la consulta y ofrecer calendario una vez. Día y hora pendientes. |
| «Prefiero buscarte yo» tras una aceptación | Respetar la rectificación en el siguiente turno. Sin reactivar la oferta ni cancelar otros asuntos. |

**Sesión 44 · S1 v1.** 30 de diciembre de 2026. César aprobó el recorrido. Implementación local con oferta única de texto controlado y plazo del mensaje original. Inspector → Seguimiento. Prueba scripts/prueba-s1-local.ps1 con 12 turnos y modelos simulados. Sin validar interpretación libre, navegador real ni uso personal. No iniciar S2.
