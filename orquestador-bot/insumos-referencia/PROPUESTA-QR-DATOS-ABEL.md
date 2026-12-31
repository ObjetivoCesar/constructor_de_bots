# ¿Quién atiende cuando alguien abre un QR?

> **Propuesta histórica de la sesión 56, corregida en la sesión 57.** Para el flujo de Contacto Digital consultar [Empresa, canal y seguimiento](EMPRESA-CANAL-SEGUIMIENTO-57.md). Descartar como punto de partida del ensayo la apertura web, las estadísticas para el titular y el paso al bot de la mecánica. El caso descrito por César empieza con una solicitud de vCard por el número de ActivaQR.

Propuesta para César y Abel · 31 de diciembre de 2026 · Sin aprobación de arquitectura ni de ejecución. Único caso activo, ActivaQR — Contacto Digital.

## Antes de formular la tarea

1. **Qué añadiría un arquitecto de datos.** Seguiría un QR de extremo a extremo y preguntaría quién puede afirmar cada hecho, quién puede rectificarlo y en nombre de quién habla el bot. Probaría el mismo teléfono en dos negocios, un QR reasignado y una URL reenviada. Resolvería primero si la mecánica solo recibe estadísticas o si además contrata atención en su nombre. Son permisos distintos.
2. **Material en bruto.** Dos QR de ensayo y el texto exacto que codifican, cadena de redirecciones, código de las rutas que generan y sirven la tarjeta y el archivo, migraciones, índices y políticas de acceso. Para cada acción, petición HTTP de prueba, fila antes y después y traza correlacionada. Usar réplicas sintéticas, sin cookies, claves, IP ni datos de visitantes. Un tablero agregado no permite reconstruir esa cadena.
3. **Métodos y herramientas.** Decodificar sin abrir con zbarimg, seguir solo rutas locales con curl y la pestaña Red, comparar en DBeaver con acceso de lectura. Hacer una matriz de autoridad por dato, dibujar la secuencia, validar el contrato con JSON Schema y reproducir duplicados, fallos y cruces con pytest y PostgreSQL en Docker Compose aislado.
4. **Prueba independiente.** Un conjunto de entradas con resultados esperados fijados antes del ensayo, las restricciones efectivas de la base con el rol de aplicación y la conciliación entre peticiones, filas y borradores. Un tercero debe poder repetirlo desde una base de prueba vacía. Un solo cruce entre negocios invalida el diseño aunque los totales cuadren.

## Encargo reformulado

Abel, demuestra con dos negocios ficticios de Contacto Digital si podemos atribuir una apertura a la tarjeta correcta, informar al titular de su actividad y, solo cuando exista una conversación autorizada, preparar una respuesta desde el negocio correcto. Mantén separados los tres sistemas del mismo VPS. Determina qué dato falta capturar antes de proponer una tabla o una migración.

## Qué sabemos

- La [guía de ActivaQR, secciones 5.8 y 5.9](../../CHATBOT-CONTACTO-DIGITAL-TODO.md) describe la página pública y un registro de descargas llamado `vcard_downloads_log` con filtro de 10 segundos por IP y slug. Es una referencia documental. Hay que comprobar qué URL llevan los impresos y dónde se escribe realmente. Dos usuarios de una misma red pueden coincidir en esa ventana.
- [La migración de ALL](../../db/migrations/20261226000002_observability_and_input_events.sql) permite `qr_scan` y evita duplicar eventos activos con igual empresa, producto, canal e identificador externo no nulo. [La entrada web revisada](../../apps/api/app/main.py) escribe `web_widget`. El índice no identifica personas ni garantiza una sola respuesta.
- [El alcance actual](../../apps/api/app/database.py) contiene empresa, producto y conexión. Si dos titulares comparten empresa y producto, esos dos campos por sí solos no separan sus visitas. Tampoco acreditan permiso para contestar por ellos. No se inspeccionaron el VPS, el CRM ni bases operativas.

## Alternativas y recomendación

| Alternativa | Cuándo tiene sentido | Coste o límite |
|---|---|---|
| CRM V2 concentra la actividad | Cuando el proceso pertenece a Objetivo, por ejemplo su propia agenda | Haría depender la analítica del SaaS del CRM interno y obligaría a separar visitantes de clientes de Objetivo |
| ALL conserva el historial maestro de QR | Si ALL controla la emisión, resolución y vigencia de cada QR | Si ActivaQR sigue sirviendo las tarjetas, habría que sincronizar dos versiones del titular y su vigencia |
| ActivaQR registra actividad y ALL coordina comunicaciones | Cuando ActivaQR resuelve las tarjetas y ALL atiende para varios negocios | Requiere acordar identificadores, autorizaciones y manejo de reintentos. Es la opción propuesta |

Para mostrar estadísticas basta con ActivaQR si ya controla la ruta. Evitar enviar cada visita a ALL. Si se confirma que otro componente resuelve los QR, capturar allí y acordar cómo entrega el hecho a ActivaQR. No crear una base por cada suscriptor por defecto.

| Dato | Autoridad propuesta | Qué necesita ALL |
|---|---|---|
| QR, tarjeta, titular, ubicación declarada y actividad | ActivaQR | Referencia al recurso y al evento si inicia una interacción |
| Conversación, conexión, trazas y estado de respuesta | ALL | Expediente del negocio que atiende y referencia externa mínima |
| Agenda y trabajos de Objetivo | CRM V2 | En una fase futura, consultar disponibilidad y solicitar una reserva mediante operaciones autorizadas |
| Cliente de la mecánica | Sistema de la mecánica si existe, o expediente aislado en ALL si contrata esa función | Identidad limitada a esa empresa. No convertir al visitante en contacto comercial de ActivaQR |

Conservar la base común del motor según ADR-015. Distinguir la cuenta suscriptora de ActivaQR de la empresa que conversa en ALL. Una tarjeta del taller puede mostrar actividad al taller sin habilitar un bot. Si el taller contrata atención, vincular explícitamente su cuenta a una empresa y conexión propias de ALL. Verificar el modelo de producto antes de activarla. No crear productos ni empresas reales en este ensayo.

## Cómo decidir el origen y el destino

1. El servidor que recibe la apertura resuelve la referencia pública, tarjeta, titular y versión de asignación. Si se necesita medir cada sede, emitir referencias distintas por soporte. Un enlace compartido conserva la referencia del soporte, sin demostrar presencia física. Si la URL impresa es idéntica a la pública, clasificar la visita como origen desconocido. No reconstruir escaneos históricos a partir de descargas.
2. Registrar por separado apertura de enlace, solicitud de archivo, inicio de chat e identificación. Una cámara que lee sin abrir no genera petición. Una previsualización puede producirla. No sumar estas señales como personas únicas. Distinguir datos declarados de identidad verificada y de autorización para seguimiento.
3. Si se abre el chat, el servidor valida una referencia temporal asociada a la sesión y a la asignación vigente. Resuelve cuenta, empresa que atiende, producto y conexión permitida desde configuración confiable. Si faltan, se contradicen o cambiaron, bloquear el relevo y dejar una traza. Conservar la atribución histórica original.
4. El remitente de la respuesta es la conexión autorizada del negocio. El destino es la sesión o hilo original vinculado a esa conexión. Un aviso al dueño tendría otro destinatario configurado y otro permiso. La base consultada, el texto del usuario y el modelo no eligen la ruta. En el ensayo solo se genera un borrador local.

Ejemplo de prueba con datos ficticios

| Acción | Resultado observable |
|---|---|
| Alguien abre el enlace de recepción del taller | El taller ve una apertura atribuida a esa referencia, sin nombre ni mensaje |
| Esa sesión pregunta por un turno | Si hay atención habilitada, queda un borrador del taller para esa sesión. No se reserva nada |
| La misma persona abre el QR del consultorio | El consultorio ve su propia apertura. No recibe el teléfono, conversación ni historial del taller |

## Plan de ejecución condicionado a validación

**Responsables.** Abel ejecuta y entrega evidencia. César decide el alcance y valida personalmente cada paso antes del siguiente. La propuesta actual solo documenta el plan.

### 1. Localizar el primer dato que falta

Abel compara dos QR sintéticos equivalentes a los formatos emitidos, una apertura directa de la ficha y una descarga. Revisar también si el impreso apunta directamente al archivo o si una caché evita la ruta de registro. Entregar una tabla de cuatro recorridos con URL codificada, ruta alcanzada, identificador estable, fila escrita, titular resoluble y dato imposible de inferir. Marcar como desconocido lo que requiera código no disponible.

**Criterio de parada.** Si ambos impresos resuelven al mismo enlace sin identificador diferenciador, cambiar primero la emisión para los soportes que requieran atribución. Evaluar si basta una redirección ya controlada o si hace falta reimprimir. Si la actividad ya existe con el detalle necesario, reutilizarla. César debe poder señalar la evidencia de cada conteo. Este es el único paso propuesto para iniciar.

### 2. Probar aislamiento y atribución después de validar el paso 1

Reproducir en local los límites de los contenedores del VPS con datos inventados. Simular CRM V2 sin conectarlo. Usar un contrato mínimo con emisor, identificador único de evento, tipo, fecha UTC del hecho, referencia de tarjeta, cuenta, versión de asignación y correlación. La conexión autenticada determina el emisor y el servidor contrasta las referencias. No aceptar empresa o destino elegidos por el navegador. Si dos emisores reutilizan IDs, incluir el emisor en el identificador externo normalizado.

| Ensayo aislado | Resultado exigido |
|---|---|
| Dos aperturas del taller y una del consultorio con IDs distintos. Reentregar una del taller tres veces | Dos y una respectivamente, cero contactos y cero borradores |
| Abrir la ficha directa y solicitar el archivo | Sin aumentar aperturas atribuidas a QR. Contabilizar la solicitud por separado según su política |
| Iniciar un chat habilitado del taller y reintentar el mismo evento | Un expediente de conversación y un borrador para el mismo hilo |
| Cambiar la cuenta en el navegador, omitir el alcance o intentar leer y escribir en el otro negocio | Ninguna fila ajena visible o modificada y ningún borrador cruzado. Verificar con el rol real de aplicación |
| Reasignar la tarjeta antes de procesar un evento retrasado | El histórico queda en el dueño original. No entregar al nuevo titular |
| Detener el simulador de ALL y reanudarlo | La ficha sigue funcionando y la actividad permanece en ActivaQR. Reanudar solo interacciones vigentes, sin duplicarlas |

### 3. Preparar la decisión sobre el mismo VPS

Solo después del ensayo, Abel entrega diagrama de contenedores y permisos, contrato de operaciones y plan de reversión. Mantener cada base en su red privada. Comunicar servicios mediante interfaces limitadas por negocio, sin credencial universal ni acceso SQL libre. Si hace falta entrega diferida, guardar el evento pendiente junto con el hecho original y deduplicar al recibirlo. Una caída de todo el VPS afectaría a los tres sistemas. Prever respaldos independientes fuera del servidor y ensayo de restauración aislado.

Para revertir una integración futura, desactivar la conexión por negocio, conservar la ruta original de tarjeta y suspender reintentos hasta conciliar pendientes. Acordar visibilidad, retención, borrado y permisos antes de captar identidades. Ningún paso concede acceso al VPS ni autoriza despliegue, mensajes, pagos o conexión a bases anteriores.

**Decisión solicitada al cierre del diagnóstico.** ¿Qué puede mostrar el titular con evidencia hoy y qué acción explícita habilitaría al bot para atender en su nombre? Resolver este punto antes de decidir cualquier cambio físico de base.
