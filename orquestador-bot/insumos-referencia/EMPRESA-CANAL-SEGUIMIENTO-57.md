# Empresa, canal y seguimiento en ALL

> [Actualización de César y encargo para Abel, sesión 58](ABEL-ACTIVAQR-BIBLIOTECARIO-58.md). El historial de solicitudes de Contacto Digital tiene como destino ActivaQR. WhatsApp permanece temporalmente en CRM V2. El Bibliotecario se limita a su propia base. La consulta entre empresas es un caso interno futuro separado.

Sesión 57 · 31 de diciembre de 2026 · Aclaraciones de César y propuesta de diseño para revisión. Sin nueva ADR. Sustituye el supuesto de entrada web de la [propuesta inicial](PROPUESTA-QR-DATOS-ABEL.md).

## 1. Qué pertenece a la fábrica

ALL registra empresas independientes. Para incorporar una, primero identificar en nombre de quién se atiende. Después definir productos, conexiones propias, destinatarios, datos que puede usar, operaciones autorizadas, sistema que confirma cada resultado y reglas de seguimiento. Preguntar por separado dónde vive la información de cada operación. Compartir proveedor técnico o infraestructura no permite compartir clientelas.

| Papel | Ejemplo | Consecuencia |
|---|---|---|
| Empresa que atiende | ActivaQR en su número | Define el contexto de la conversación |
| Producto activo | Contacto Digital | Entregar la vCard solicitada |
| Titular de la tarjeta | Mecánica Pérez | Su referencia identifica el archivo solicitado |
| Solicitante | Juan | Interlocutor del canal de ActivaQR en ese intercambio |
| Empresa que contrata otro bot | Mecánica Pérez o consultorio de Juan | Alta independiente con sus productos, datos, conexiones y destinos |

Un titular puede ser cliente de ActivaQR sin ser empresa operadora de ALL. Cuando contrata su bot, conserva ambas relaciones. El código de tarjeta jamás concede acceso a la empresa del titular. La empresa tampoco cambia porque el solicitante tenga un negocio. Los datos de contexto del taller o consultorio no alimentan el historial comercial de ActivaQR.

El adaptador reconoce la conexión configurada y fija empresa y producto, o bloquea una entrada ambigua. El Bibliotecario comprueba el alcance y limita lecturas, escrituras y correcciones mediante contratos. El orquestador propone la acción y el sistema valida la ruta, el hilo, el destinatario y el permiso antes de cualquier efecto. Para un relevo humano se requiere ficha con evidencia, motivo, destino y próximo paso. El modelo no selecciona credenciales ni ejecuta SQL. ADR-013 a ADR-018.

## 2. Qué pertenece a Contacto Digital

Único producto activo. Las otras líneas conocidas de ActivaQR quedan fuera. En el recorrido que describe César, el QR lleva al número de ActivaQR. La persona envía `Contacto:<slug>` y el servicio intenta entregarle la vCard. No se presupone web, panel del titular, catálogo ni transferencia al bot del establecimiento. Google Contacts sirve como libreta auxiliar. No usarlo para contar solicitudes.

### Evidencia estática revisada

Informe aportado por César y copia local de CRM V2, archivo `app/api/webhooks/whatsapp/route.ts`, líneas aproximadas a esta fecha.

| Punto | Evidencia | Implicación |
|---|---|---|
| Identidad, 127–215 y 438 | Búsqueda por canal y alternativa de últimos nueve dígitos. Nombre de perfil con sustituto genérico | Un número es una cuenta observable. Evitar unificar personas o empresas por coincidencia parcial |
| Recepción, 398–432 | Reconoce el texto y comprueba el ID de mensaje | Un reintento técnico debe contar una sola vez. El comando también podría reenviarse o escribirse |
| Perfil, 496–517 | Reemplaza la última referencia y modifica origen y modo del bot si existe contacto | Probar si afecta un expediente previo de Objetivo. No afirmar que ocurrió en producción |
| Libreta, 669 y servicio de Google | Busca o intenta crear contacto | La llamada puede fallar o encontrar uno existente |
| Pase, 696–702 | Envía ID derivado del mensaje, referencia, teléfono, nombre y hora de procesamiento si se cumplen condiciones | Un pase a ALL representa solo parte de las solicitudes |
| Historial, 762–795 | Intenta insertar en interactions al final, con referencia, teléfono, estado y método. El objeto insertado no incluye el ID de Meta y usa hora de escritura | Es la primera fuente a evaluar. No garantiza cobertura, correlación exacta ni hora original |
| QR propio, 802 en adelante | Ruta distinta para #ACTIVA-VCF | Medir por separado |

En [ALL](../../apps/api/app/handoffs.py), el pase pendiente ya contiene datos personales. El canje vincula o crea el contacto de empresa y genera la atribución. El campo occurred_at se admite pero no aparece en la inserción revisada. Ni pase ni canje equivalen a una venta, a una persona nueva o a autorización de promoción.

El informe menciona Supabase y Vercel. César describe contenedores en un VPS. Son referencias de distinto nivel. Abel debe identificar qué versión, proceso y almacenamiento corresponden al despliegue vigente antes de plantear una mudanza. Sin concluir por nombres de proveedor o comentarios del código.

## 3. Qué puede aprender ActivaQR de su canal

Propuesta para análisis interno condicionado a finalidad, permisos, acceso y retención definidos. Separar el servicio solicitado, el análisis de recurrencia y el uso comercial. No construir un perfil transversal de personas para la fábrica. Para comparar tarjetas trabajar con agregados y, si se autoriza medir repetición, una clave limitada a ActivaQR. Evitar exponer recorridos individuales a titulares o inferir visitas médicas.

Ejemplo sintético en una ventana de 30 días, con tres mensajes distintos del mismo número y una retransmisión técnica del primero.

| Mensaje | Referencia | Solicitudes nuevas |
|---|---|---|
| M1 | Taller | 1 |
| M1 repetido | Taller | 0 |
| M2 | Café | 1 |
| M3 | Taller | 1 |

Resultado esperado para ActivaQR, tres solicitudes, una cuenta observada, dos referencias, una repetición en el taller y una cuenta presente en ambas referencias. Cero conversaciones creadas en el bot del taller por esos mensajes. Contar éxitos y fallos por separado. Para medir locales hace falta una referencia diferenciada por sede. Para comparar rendimiento se necesita una medida de exposición comparable. Sin ella solo se compara volumen de solicitudes. No inferir presencia física, compras ni frecuencia real de visitas.

## 4. Qué pertenece a los sistemas empresariales

| Petición | Responsabilidad de ALL | Confirmación válida |
|---|---|---|
| «Escríbeme el viernes» | Programar la comunicación dentro del expediente y verificar condiciones antes de enviarla | Estado de la tarea y resultado del canal |
| «Reserva una asesoría con César» | Solicitar la reserva al CRM V2 en el contexto de Objetivo | Identificador y estado confirmados por CRM V2 |
| «Avísale a César» tras la reserva | Usar el destino personal autorizado para Objetivo | Resultado separado del aviso. Si falla, reintentar solo el aviso |
| Recordatorio voluntario del visitante | Facilitar el archivo si procede | Una descarga no confirma que se guardó |

Si el CRM tarda en responder, mantener la solicitud pendiente y conciliar por referencia antes de repetirla. Si cancela una cita, detener los recordatorios vinculados. Mover una tarea de comunicación no debe mover una reserva. El ensayo S9 sirve para probar esa frontera.

Cuando la empresa carece de sistema, se puede ofrecer uno aparte según necesidad, incluida una base en su propio alojamiento. Una web por sí sola no garantiza una interfaz de escritura. En el ejemplo futuro de BarberosPlus, visitas, costes, nómina y fidelización se gestionan en su CRM. ALL puede ejecutar comunicaciones autorizadas. No se abre otro producto.

## 5. Única comprobación propuesta para Abel

En local aislado, preparar una ficha sintética previa de Objetivo con origen, modo de bot y cita conocidos. Reproducir los cuatro mensajes del ejemplo con el mismo número, sin WhatsApp, Google, bases existentes ni envíos. Añadir una solicitud de vCard fallida como caso separado. Comparar antes y después, identificador por mensaje, hora de recepción y procesamiento, estado del envío simulado, pase emitido y canje. Contrastar la ruta con y sin contacto previo.

Entregar una tabla conciliada y señalar toda correlación imposible. Deben conservarse el origen, la agenda y el modo del bot de Objetivo. Una solicitud fallida queda registrada sin sumar éxito. Si la prueba detecta contaminación o pérdida, localizar la primera escritura responsable antes de proponer cambios. No crear otra base por anticipado. César valida el resultado antes de avanzar.
