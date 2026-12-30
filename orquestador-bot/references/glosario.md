# Glosario — Índice de conceptos del proyecto ALL

Este documento fija **una sola definición en lenguaje claro** para cada término técnico o conceptual que usamos en el proyecto. Si una palabra se puede malinterpretar entre sesiones, se aclara aquí.

| Término | Significado simple en este proyecto |
|---|---|
| **ALL (la fábrica)** | El motor y metodología común que nos permite crear sistemas inteligentes para distintas empresas y productos, sin duplicar todo el código fuente. |
| **Empresa (tenant)** | Un negocio independiente (por ejemplo, ActivaQR, una barbería o un gimnasio) con su propia marca, logo, responsables, reglas y datos. Nunca ve datos de otra empresa. |
| **Plantilla de producto** | Un molde inicial reutilizable (por ejemplo, *asistente comercial*). No guarda datos reales de clientes; sirve para arrancar una nueva instancia limpia. |
| **Instancia de producto** | Un producto real creado desde una plantilla (por ejemplo, *ActivaQR — Contacto Digital*). Tiene su propio conocimiento, tono, reglas, conversaciones y expedientes. |
| **Conexión de entrada (`input_connection`)** | Una cuenta, número o canal específico (widget web local, una cuenta de Zernio, un número de WhatsApp) asignado **por configuración** — nunca por adivinanza de la IA — a una empresa y producto. |
| **Extracción con cita** | Cuando el sistema saca un dato de un mensaje (por ejemplo, un nombre o un teléfono), guarda **también la frase exacta** del mensaje de donde lo sacó. Así podemos comprobar que el dato salió del cliente y no fue inventado. |
| **Estado epistémico** | Etiqueta que indica qué tan seguro está un dato: *confirmado*, *dudoso/tentativo*, *corregido* o *no dicho*. Un dato dudoso **nunca** ejecuta acciones: primero se pregunta. |
| **Expediente** | La ficha ordenada y actualizada de un cliente para un **producto específico**. Un mismo contacto de empresa puede tener un expediente para Contacto Digital y otro distinto para Catálogo. |
| **Normalización** | Limpiar y unificar la forma en que llegan los datos (por ejemplo, convertir `0963410409` y `+593 96 341 0409` al mismo formato estándar) **antes** de guardarlos o procesarlos. |
| **Razonador de empresa** | Un clasificador ligero que solo conoce un resumen de la empresa y sus productos activos. Solo interviene si el origen de un mensaje no dice con certeza a qué producto va; si sigue siendo ambiguo, pide aclaración. |
| **Base de datos y tablas** | Una **base de datos** es como un archivador único. Las **tablas** son las carpetas separadas dentro de ese archivador (una carpeta para empresas, otra para contactos, otra para mensajes, etc.). Todos los registros llevan `company_id` y `product_id` obligatorios para no mezclarse. |
| **Autorización pre-configurada (regla de empresa)** | En un bot 24/7 no hay un humano aprobando cada consulta en vivo. Por eso, "permitir o prohibir" que un producto mencione o consulte a otro se define **de antemano en la configuración de la empresa** (por defecto: prohibido). |
| **Guarda determinística** | Un chequeo hecho por código normal (no por IA) antes de responder o guardar: por ejemplo, revisar que el mensaje traiga `company_id` y `product_id`, o que un precio no haya sido inventado. Si falla, se detiene y registra el error en los logs. |
| **Módulo de logs** | Un registro ordenado donde el sistema anota exactamente en qué paso ocurrió un fallo, qué faltó y cuándo pasó, para diagnosticar rápido sin revisar todo el código. |
| **Migración de BD** | Una instrucción SQL numerada (`001_...sql`, `002_...sql`) que agrega o ajusta la estructura de la base de datos **sin borrar** lo que ya está guardado. Nunca se confunde con el nombre de la tabla ni se edita después de aplicada. |
| **Identificador técnico (`id`) vs código legible (`code`)** | El `id` es el número interno único que usa la BD para no equivocarse nunca (aunque cambie el nombre comercial). El `code` (ej. `activaqr`, `contacto-digital`) es una etiqueta corta legible para humanos, URLs y carpetas. |
| **Columna de relación (clave foránea / FK)** | Una columna que conecta un registro con otro (por ejemplo, `company_id` y `product_id` en una conversación) para saber con certeza a qué empresa y producto pertenece cada fila. |
| **Tabla global vs tabla aislada** | Una **tabla global** guarda datos propios de toda la fábrica ALL (`company`, `product_template`, `schema_migration`). Una **tabla aislada** exige `company_id` (y `product_id` cuando es de un producto) para que los datos de un negocio jamás se mezclen con otro. |
| **Estándar de carpetas y `AGENTS.md` raíz** | `docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md` define dónde va cada tipo de archivo. El `AGENTS.md` en la raíz (propuesto) será un puntero corto para que Codex, OpenCode y Antigravity consulten las mismas reglas sin duplicarlas. |
| **Implementado / Verificado / Validado** | **Implementado:** el archivo existe. **Verificado técnicamente:** se revisó o probó puntualmente sin errores evidentes. **Validado funcionalmente por César:** César lo probó personalmente y confirmó que funciona como esperaba. |
| **LLM** | Modelo de lenguaje que redacta/interpreta texto. En ALL se llama desde el backend; nunca recibe las claves ni decide por sí solo qué datos puede consultar. |
| **STT (transcripción de voz)** | Servicio que convierte un audio en texto. En 4.1 lo hace Groq Whisper en memoria; el audio y la transcripción no se guardan todavía (Hito 6). |
| **Cascada de claves/proveedor** | Lista ordenada de credenciales o servicios autorizados que se prueban cuando el anterior falla por cuota o límite. Cada intento queda visible en la traza con un alias; nunca se registra la clave ni se oculta el fallo. |
- **Recuperación de una cita** · El servidor localiza y recupera las palabras originales de una respuesta presentada al cliente. La reparación se registra y no concede permisos.
