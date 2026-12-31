# Para Abel · Separar el historial de ActivaQR del transporte de WhatsApp

31 de diciembre de 2026 · Encargo de diseño para revisión de César. Alcance actual exclusivo de Contacto Digital. [Fuente literal](../historial-sesiones/SESION-2026-12-31-58.md) y [diagnóstico anterior](EMPRESA-CANAL-SEGUIMIENTO-57.md).

## Qué debe quedar separado

**Decisión de rumbo de César.** ActivaQR conservará en su base el historial de solicitudes de vCards de su canal. CRM V2 mantiene temporalmente la conexión de WhatsApp. Trasladar el número, trasladar el historial y cambiar dónde se registran las nuevas solicitudes son tres operaciones independientes.

| Responsabilidad | Transición | Destino previsto |
|---|---|---|
| Recibir y enviar por WhatsApp | CRM V2, conservando la conexión actual | Módulo de integraciones de ALL cuando exista y se valide |
| Registrar y consultar solicitudes de tarjetas | Hoy hay evidencia en el código de CRM V2 | ActivaQR, con una autoridad de escritura definida para cada periodo |
| Gestionar la tarjeta y las reglas del servicio | ActivaQR | ActivaQR |
| Coordinar conversaciones y seguimientos | ALL en su alcance actual | ALL por empresa y producto |
| Gestionar la operación de Objetivo | CRM V2 | CRM unificado definido en Astra Comercial |

César y Abel priorizan la unificación de los CRM como trabajo interno de Astra Comercial. Unificar procesos y sistemas de gestión no autoriza fusionar clientelas. Evitar construir de nuevo en el CRM las conexiones de WhatsApp, Instagram, Facebook y TikTok previstas por empresa en ALL. El CRM podrá solicitar comunicaciones y conocer su resultado. César reporta Supabase y Vercel para el CRM antiguo. El VPS propio es el destino previsto, con alojamiento web y transición por resolver por Abel. No se presupone que los tres sistemas ya compartan servidor.

## Primer encargo verificable

Abel, entrega un ejemplo reproducible en local que muestre cómo una solicitud de vCard queda registrada en ActivaQR sin crear ni modificar la ficha comercial de Objetivo, manteniendo simulado el transporte actual. Acompáñalo con el mapa de campos y las operaciones permitidas del Bibliotecario. Si falta información del esquema de ActivaQR, marca el campo pendiente y evita inventar nombres físicos.

**Por qué importa el orden.** En CRM V2, `app/api/webhooks/whatsapp/route.ts` busca y puede crear contactos y canales en las líneas 127–215. La detección específica de `Contacto:<slug>` aparece cerca de la 398. Más tarde cambia origen, modo del bot y última tarjeta. Desviar solo la última escritura de `interactions` dejaría efectos previos en Objetivo.

**Diseño a ensayar.** Validar la entrada y reconocer antes de las escrituras comerciales la combinación de conexión receptora autorizada y comando. El texto por sí solo no selecciona empresa. Distinguir una solicitud inválida de una conversación ordinaria. Conservar controles técnicos de recepción, reintentos y deduplicación. Inventariar qué persistencia técnica del CRM sigue siendo necesaria y qué efectos laterales hay en Google Contacts y en el pase a ALL. No desconectar el CRM ni duplicar envíos.

## Instrucción específica para el Bibliotecario de ActivaQR

Tu responsabilidad termina en la base de ActivaQR. Conoce su estructura completa. Expón únicamente las operaciones aprobadas. Conocer una tabla no concede permiso para entregarla. No conversas con otros bibliotecarios, no decides qué es una compra, no llamas a WhatsApp, no gestionas cobros y no decides cuándo suspender servicios.

1. **Inventario interno versionado.** Por esquema, tabla, vista y campo, indicar significado, tipo, nulabilidad, clave, relaciones, restricciones, índices, estados, fechas y zona horaria, sensibilidad, sistema responsable y permisos. Señalar campos ambiguos y tablas sin operación pública. Contrastar con las migraciones y detectar cambios que invaliden el mapa.
2. **Traducción entre petición y datos.** Para cada operación autorizada documentar nombre estable, versión, definición del negocio recibida del responsable, parámetros, campos físicos que utiliza, filtros, resultado mínimo, permisos, errores y ejemplo. Una tabla puede cambiar de nombre sin alterar el significado pactado con ALL.
3. **Acceso cerrado.** El servidor acredita solicitante, empresa, producto y propósito permitido. Rechazar alcance ausente o incompatible. Mantener credenciales dentro del servicio. Separar lectura, alta y corrección auditada. Nunca ejecutar SQL generado por el modelo. Un contrato desconocido o incompleto se rechaza explicando qué falta.
4. **Respuesta comprobable.** Distinguir éxito, vacío, denegación y fallo. Devolver versión, referencia de trazabilidad, periodo efectivo si aplica y campos permitidos. Nunca convertir una fuente inaccesible en cero resultados. No devolver filas completas por defecto.

El servicio de ActivaQR recibe la petición de ALL o del puente temporal, aplica sus reglas y solicita la operación local al Bibliotecario. Los nombres siguientes son propuestas para acordar, sin endpoints desplegados.

| Operación | Entrada indispensable | Resultado comprobable |
|---|---|---|
| Registrar solicitud | Conexión, proveedor, ID de mensaje, referencia de tarjeta, remitente limitado al servicio y hora disponible | ID de solicitud y marca de nueva o repetida. Mismo ID con contenido incompatible produce conflicto |
| Registrar resultado | ID de solicitud, ID de intento, estado, fecha y evidencia disponible | Estado del intento sin crear otra solicitud. Separar aceptación del envío y entrega confirmada |
| Consultar historial | Ámbito autorizado, periodo, filtros, nivel de detalle y paginación | Solicitudes y resultados diferenciados, cobertura e incidencias |

## Cómo trasladar el historial sin perderlo

Propuesta para una etapa posterior autorizada. No implica tocar bases reales ahora.

- Seleccionar las interacciones entrantes de `qr_vcard_scan` del canal correspondiente. Clasificar `qr_vcard_trigger` por separado. Examinar resultados salientes vinculables. Incluir los casos con `discovery_lead_id` y sin contacto. No copiar la libreta completa, los chats generales, las fichas de Objetivo, los registros crudos ni los datos de otros negocios.
- Conservar procedencia, ID original de fila, referencia, fecha disponible y su significado, resultado y método. No reconstruir el historial desde el último valor de `researchData.activaqr`. Si falta ID del proveedor, usar el identificador estable de fila para repetir la importación sin duplicarla. Esto no demuestra que dos filas antiguas correspondan a mensajes distintos. Separar las ambiguas.
- Acordar corte y recuperación de los eventos recibidos durante la copia. Conciliar por día, referencia y estado. Cada fila seleccionada debe quedar importada, clasificada como duplicada con evidencia o pendiente con motivo. Repetir el proceso debe añadir cero filas antiguas. No reenviar tarjetas, crear contactos en Google ni reactivar pases durante la importación.
- Antes del cambio de escritor, comprobar recuperación ante caída de ActivaQR, reintento con el mismo ID y vuelta a la ruta anterior sin dos escritores simultáneos. Conservar el origen sin borrar hasta validar cobertura, respaldo y política de conservación.

**Ensayo de aceptación.** Con un contacto previo de Objetivo, emitir M1 taller, M1 repetido, M2 café y M3 taller. Deben observarse tres solicitudes y dos referencias. Una M4 fallida suma una solicitud sin sumar un envío exitoso. Repetir con remitente desconocido. La ficha, el origen, el modo del bot y la agenda de Objetivo quedan intactos y no nace un contacto comercial de Objetivo. Una conversación ordinaria de Objetivo conserva su ruta. Adjuntar evidencias antes y después para que César pueda comprobarlo.

## Dos asuntos independientes para soporte

**Cambio de foto.** El hallazgo en CRM V2 modifica una ficha del CRM. La guía de ActivaQR documenta edición con código y foto, pero falta demostrar una operación de soporte autorizada. Abel debe identificar si existe o proponerla. Verificar titularidad y permiso, validar la imagen, cambiar solo la foto, obtener la tarjeta actualizada y comprobar la foto en la vCard regenerada. Una solicitud ajena debe dejar la tarjeta intacta. No prometer cambios en archivos ya guardados en teléfonos.

**Impago.** En el tramo estudiado, `botMode = paused` y la marca temporal de atención humana afectan a la IA del CRM. No prueban una suspensión comercial. Si se adopta, ActivaQR deberá definir qué suspende, estado de pago que lo justifica, excepciones, reactivación y auditoría. Mantener esta regla fuera del CRM y del Bibliotecario. Ninguna suspensión está autorizada aquí.

## Astra Comercial · Cómo mostrarle a César lo que entendió Dona

Ejemplo futuro de asistente privado, fuera del bot público y del ensayo actual. Las consultas entre empresas siguen cerradas por defecto. Haría falta autorización de ambas para el propósito, periodo, claves comparables y detalle. Una persona con acceso a dos sistemas no necesariamente tiene permiso para combinarlos.

> Dona, dame revisando en los últimos seis meses qué clientes se han repetido entre activa QR y Barberos Plus. Quiero saber cuáles tengo en común.

**Interpretación visible propuesta.** «Voy a contar compradores con al menos una compra válida en cada empresa durante el mismo periodo. Una sola compra en cada una basta. Excluiré solicitudes de vCard, consultas y operaciones anuladas. Primero mostraré el total y los casos dudosos. Para mostrar nombres comprobaré el permiso de detalle».

Mostrar fechas exactas, zona horaria y criterio de compra de cada sistema antes de ejecutar. Si se pidiera el 31 de diciembre de 2026, seis meses completos anteriores serían junio a noviembre. Incluir diciembre cambia la población. Resolver la ambigüedad si afecta el resultado. Definir quién compra en cada sistema, por ejemplo el negocio que contrata el software frente al consumidor atendido por ese negocio.

**Caso que detecta una mala interpretación.** Ana pidió una vCard y pagó en B. Luis hizo una compra válida en A y otra en B. Eva compró dos veces en A y ninguna en B. Con identidad comprobada y el mismo periodo, el único resultado correcto es Luis. Si la fuente B falla, el resultado es incompleto. Si dos compradores comparten un teléfono, la coincidencia queda pendiente.

Dona presenta la interpretación. Un servicio interno autorizado coordina ambas peticiones, compara solo claves permitidas y conserva separados los casos inciertos. Cada Bibliotecario consulta únicamente su base y nunca decide el cruce. La segunda consulta solicita solo los detalles autorizados de las coincidencias. Mostrar a César qué definición aplicó cada fuente, fecha de corte, conteos, exclusiones, ambigüedades y referencias de evidencia. Conservar petición original, interpretación, corrección y caso de prueba. Este es el aprendizaje reutilizable para Astra Comercial.
