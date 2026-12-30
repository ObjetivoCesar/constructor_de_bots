# Hipótesis arquitectónica — Motor común ALL multiempresa y multiproducto

- **Fecha:** 2026-12-25
- **Estado:** **HIPÓTESIS EN ESTUDIO — NO es una decisión aprobada ni modifica el Plan Maestro.**
- **Origen:** Aprendizajes de la auditoría de Gato (`orminorth`), reconocimiento inicial de `Proyecto predeterminado` (`Casa Pucará` — Zernio/webhooks) y directriz de César sobre múltiples *inputs* / APIs por producto.
- **Relacionados:** [AUDITORIA-GATO.md](../gato/AUDITORIA-GATO.md), [vision-fundacional.md](../../references/vision-fundacional.md), [productos.md](../../references/productos.md).

---

## 1. La idea central

Construir un **motor de inteligencia común bajo la marca ALL** que permita administrar múltiples **empresas** y múltiples **productos independientes**, sin duplicar todo el código fuente cada vez que se crea un producto nuevo.

Principios buscados:
1. **Un motor común (ALL):** orquestación, extracción con cita, manejo de expediente, memoria, trazabilidad/mapa dinámico, adaptador LLM, adaptadores de canales y guardas determinísticas.
2. **Cada empresa tiene su identidad:** nombre, marca, datos legales/fiscales, responsables y permisos propios.
3. **Cada producto tiene configuración y contexto propios:** propósito, tono, conocimiento/fuentes/videos, reglas de negocio, campos del expediente, plantillas y permisos.
4. **Aislamiento estricto y reglas pre-configuradas:** una empresa jamás puede consultar datos, conversaciones ni conocimiento de otra empresa. Dentro de una misma empresa, como el bot opera 24/7 en la nube, **no puede pedir permiso humano en vivo en cada consulta**: qué puede compartir o cruzar entre dos productos de la misma empresa debe quedar **definido de antemano en las reglas/configuración de la empresa** (por defecto: prohibido).
5. **Creación desde frontend («+ Nuevo producto»):** generar una nueva instancia lógica independiente a partir de plantillas y componentes comunes, no copiando repositorios enteros.
6. **Cero nombres de empresas o productos en el motor:** está prohibido escribir condicionales como `if product == 'barberos'` o nombres de clientes/marcas dentro del código común. Todo debe funcionar de forma dinámica leyendo configuración y base de datos.
7. **Glosario común:** todo término clave (*extracción con cita*, *normalización*, *expediente*, etc.) se define en lenguaje simple en [glosario.md](../../references/glosario.md) para evitar ambigüedades entre sesiones.

---

## 2. El problema real que resuelve el módulo de Inputs (multi-API por producto)

César identificó un problema operativo crítico:

> Si un mensaje entra por un WhatsApp general diciendo *"Señores, quiero comprarles un código QR"*, el sistema no puede saber si el cliente quiere **ActivaQR** o un QR de **Barberos**.

La solución planteada en esta hipótesis es **enrutar por conexión de entrada (`input_connection`)**, no por palabras clave del mensaje:
- Cada producto puede tener **uno o varios inputs** asociados de forma explícita.
- Ejemplos de inputs por producto:
  - Una cuenta de **Zernio** (ej. plan gratuito con 2 redes conectadas: Instagram + Facebook) vinculada a una campaña de **ActivaQR — Contacto Digital**.
  - Otra cuenta/API de **Zernio** distinta vinculada a **Barberos**.
  - Un número de **WhatsApp Cloud API oficial** o **WhatsApp Web (Evolution API)** específico para ese producto.
  - Un **widget web local** (el primer canal de prueba de la etapa local).
- Como el webhook/evento entra por una conexión registrada con `(company_id, product_id, input_connection_id)`, **el motor común carga el contexto correcto antes de que el LLM siquiera lea el mensaje**.

### Evidencia observada en `C:\Users\Cesar\Documents\Proyecto predeterminado` (solo lectura)
Reconocimiento puntual de `.env.example`, `src/social.mjs` (1–120) y `src/webhooks.mjs` (1–120) — **no** es una auditoría completa de ese proyecto:
- **Zernio REST API (`https://zernio.com/api/v1`):** soporta `listProfiles()`, `ensureProfile()`, `accounts(profileId)` y OAuth `connectUrl(platform, profileId)`. Documenta en `.env.example` que el plan gratis permite **2 cuentas conectadas**.
- **Webhooks robustos (`src/webhooks.mjs`):** persiste el evento crudo en BD (`webhook_events`) **antes** de responder HTTP `200`, y procesa de forma asíncrona deduplicando contra el sondeo periódico (`COMMENTS_INTERVAL_MS`, `DMS_INTERVAL_MS`).
- **Normalización de payloads:** extrae `platform` y `accountId` desde rutas anidadas (`comment`, `post`, `account`) y usa `pickText()` para evitar fallos cuando el texto llega en objetos anidados.
- **Límite actual de ese proyecto (por qué ALL debe ir más allá):** usa un solo `ZERNIO_API_KEY` y un solo `ZERNIO_PROFILE_NAME` en `.env` (single-tenant). En ALL, esas credenciales/identificadores deben vivir por **conexión de entrada asociada a un `product_id`** (con secretos referenciados de forma segura, nunca expuestos al frontend ni en logs).

---

## 3. Cómo funciona un mensaje de principio a fin (en lenguaje simple)

Imagina que un cliente escribe un mensaje. Esto es exactamente lo que ocurre paso a paso:

1. **Llega el mensaje:** entra por un canal (hoy será el **widget web local**; en el futuro podrá ser Instagram, Facebook o WhatsApp).
2. **Se limpia y se ordena (normalización):** el sistema recibe el mensaje y lo convierte a un formato estándar (por ejemplo, si el cliente escribió su celular como `0963410409` o `+593 96 341 0409`, ambos quedan iguales).
3. **Se identifica la empresa y el producto (por contrato, NO por IA):** el sistema mira por qué conexión entró el mensaje y qué dice el contrato/configuración de esa conexión. Si falta el `company_id` o el `product_id`, **se detiene y avisa en el módulo de logs**. *(Si una sola cuenta de la misma empresa promociona dos productos y el mensaje no trae metadata suficiente, se hace **una llamada específica al LLM — Razonador de Empresa —** para identificarlo o pedir aclaración. Preferimos gastar una llamada extra de API antes que equivocar el producto por ahorrarla.)*
4. **Se carga el contexto correcto:** el motor lee únicamente la configuración, el conocimiento, las prohibiciones de tono, los datos vigentes (ej. precios, promociones, horarios) y el expediente de **ese** producto para **ese** cliente.
5. **Se procesa y se valida:** la IA entiende la intención, extrae datos guardando la frase exacta de donde salieron (*extracción con cita*) y prepara la respuesta. Antes de enviarla, chequeos de código (*guardas determinísticas*) revisan que no haya cifras inventadas ni reglas rotas.
6. **Se guarda íntegro en filas separadas + tabla de etiquetas, se observa y se responde:** **jamás se borra ni se reemplaza una transcripción completa** (ahí están las palabras reales del cliente para cerrar ventas grandes). Lo que se evita es pegar *muchas* reuniones distintas en una sola celda de un lead. En su lugar se usan **dos capas enlazadas**:
   - **Una fila por reunión/conversación** con su **texto o transcripción completa íntegra** (en PostgreSQL un campo `TEXT` guarda reuniones de horas sin problema).
   - **Varias filas de etiquetas/temas** enlazadas a esa interacción (ej. `reingenieria_de_procesos`, `fidelizacion`, `crm`) con `canal`, `fecha/hora`, `company_id`, `product_id`, `contact_id` y frase origen.
   Así el futuro **Gato interno (v2)** podrá buscar en segundos *"¿quién habló de reingeniería de procesos en todos mis productos?"* y abrir la transcripción exacta de cada persona. Todo queda trazado en el **mapa dinámico** y la respuesta sale por **el mismo canal** donde escribió el cliente.

> **Cómo probaremos las conexiones reales (cuando llegue el momento):** nunca solo con cientos de pruebas automáticas. Cada conexión/webhook se validará con pruebas manuales junto a César (por ejemplo: *"César, envía un mensaje desde tu Instagram a tal cuenta y otro desde WhatsApp a tal número"*).

---

## 4. Separación explícita de responsabilidades

| Capa | Qué vive aquí | ¿Se duplica al crear un producto? |
|---|---|---|
| **Código común reutilizable** | Motor conversacional, adaptador LLM, extractor con cita, gestor de memoria/turnos, guarda de cifras, **módulo de logs**, sistema de eventos/trazas y adaptadores de canales. **Sin nombres de empresas ni productos en el código.** | **No.** Un solo código base. |
| **Configuración de empresa (`company`)** | Identidad legal/comercial, **logo y colores para personalizar el panel (branding)**, zona horaria, responsables, reglas de cruce entre sus productos (por defecto: ninguno) y canales autorizados. | **No**, si es un nuevo producto de la misma empresa. |
| **Configuración de producto (`product`)** | Nombre, objetivo, tono/contexto regional, **prohibiciones y ajustes rápidos de prompt editables desde el frontend** (ej. *"no usar la palabra API"*), datos cambiantes editables desde el frontend (promociones, horarios, especialidades — patrón probado por César en Titanus), conocimiento/FAQs/videos y campos del expediente. | **Sí** (expediente limpio por producto). |
| **Conexiones y rutas de entrada (`input_connections`)** | Definidas por **contrato/configuración**, no por el LLM: tipo de canal (`widget`, `zernio`, `whatsapp_cloud`, `evolution`, etc.), identificador de cuenta/número, referencia segura al secreto, webhook secret y mapeo explícito a `company_id` + `product_id`. | **Sí**, según las campañas/canales del producto. |
| **Datos independientes** | Contactos de empresa (`1 contacto → N expedientes`), conversaciones, turnos, hechos citados, borradores, correcciones humanas, archivos/audios, métricas y trazas. | **Sí**, estrictamente aislados por `company_id` + `product_id`. |
| **Extensiones específicas por producto** | Integraciones o acciones únicas de un producto (ej. cálculo especial, agenda externa, emisión de vCard). | **Solo cuando se justifique**; conectadas vía contrato de puertos/skills. |

---

## 5. Alternativas técnicas a estudiar (NO decididas aún)

| Alternativa | Descripción | Ventajas | Riesgos / desventajas | Cuándo conviene |
|---|---|---|---|---|
| **A. Base única con `company_id` + `product_id` (+ RLS en PostgreSQL)** | Todas las tablas comunes llevan `company_id` y `product_id` obligatorios; políticas **Row-Level Security** en PostgreSQL refuerzan el aislamiento. | Simple de operar en local y VPS; migraciones en un solo lugar; fácil agregar productos desde UI («+ Nuevo producto»); métricas consolidadas sencillas para ALL. | Un olvido de filtro sin RLS (o bug en contexto de sesión) podría filtrar datos entre empresas; requiere pruebas de aislamiento estrictas. | Recomendación inicial a evaluar cuando convivan muchos productos con estructura parecida. |
| **B. Esquema SQL por producto (`schema-per-product`)** | Un único PostgreSQL, pero cada producto tiene su propio schema (`p_activaqr_contacto`, `p_barberos_...`). | Aislamiento físico más visible en Adminer; respaldos/borrado por producto más simples. | Migraciones × N productos; complejidad al crecer a decenas de productos; más difícil consultar métricas transversales de ALL. | Si pocos productos tienen tablas muy distintas entre sí. |
| **C. Base de datos por empresa/producto (`db-per-tenant`)** | Un contenedor/BD independiente por cada empresa o producto. | Máximo aislamiento físico y cumplimiento si un cliente exige BD dedicada. | Alto costo operativo y de memoria; contradice parcialmente la simplicidad de un motor común con «+ Nuevo producto» instantáneo. | Solo para clientes enterprise dedicados (ej. un ERP tipo Horminor entregado a un tercero). |
| **D. Híbrido (A + opción C para clientes dedicados)** | Productos de las empresas de César corren en motor común (A con RLS); si un cliente externo exige instancia dedicada, se despliega el mismo código con su BD. | Equilibra agilidad multi-producto y aislamiento enterprise cuando se vende a terceros. | Requiere disciplina de configuración para no bifurcar el código. | Opción a evaluar a mediano plazo. |

---

## 6. ¿Qué tan reutilizable es el patrón de Gato (`orminorth`)?

**Conclusión honesta:**
- **SÍ es reutilizable conceptualmente:**
  - El ciclo `ingesta → normalización → extracción con cita literal → estados epistémicos → expediente de solo lectura → borrador versionado → confirmación humana → ejecución por skill`.
  - La tabla `cerebro_correcciones` (append-only) como retroalimentación de errores reales.
  - La guarda determinística de cifras antes de responder.
  - La separación entre cabecera de conversación, turnos append-only e idempotencia (`client_turn_id`, `idempotency_key`, `audio_sha256`).
- **NO es multiinquilino todavía:**
  - Gato está construido para **una sola empresa (HORMINOR)** con roles fijos (`SUPERADMIN`, `SECRETARIA`, etc.) y `CLAVES` / `PROMPT` hardcodeados para hormigón.
  - Para usarlo en ALL habría que **parametrizar por `product_id`** el esquema de claves del extractor, los prompts, el conocimiento, las reglas de validación y las conexiones de entrada — y añadir aislamiento obligatorio en BD (`company_id` + `product_id`).

---

## 7. Riesgos principales a vigilar

1. **Contaminación entre productos o empresas:** sin `company_id`/`product_id` obligatorio y verificado en cada consulta (y en los adaptadores de canal), un bug podría mezclar respuestas o leads.
2. **Sobre-ingeniería prematura:** intentar construir toda la fábrica multi-producto y conectar Zernio/WhatsApp **antes** de validar el primer producto (**ActivaQR — Contacto Digital**) en local con su widget y mapa dinámico real.
3. **Gestión de secretos multi-API:** guardar múltiples `ZERNIO_API_KEY` o tokens de Meta exige cifrado en reposo/gestor de secretos y prohibición estricta de devolverlos al frontend o a logs.
4. **Acoplamiento a un proveedor de canales:** los payloads de Zernio, Meta Cloud API y Evolution API difieren; el motor común solo debe ver un evento normalizado interno.
5. **Bifurcación de código por excepciones:** resolver particularidades de un producto metiendo `if product == 'barberos'` dentro del motor común rompe la fábrica.

---

## 8. Decisiones que todavía debemos tomar (pendientes)

1. **Stack del motor común ALL (recomendación técnica):** **Python + FastAPI + PostgreSQL** (tipado estricto con Pydantic, ecosistema fuerte para IA/audio/datos, buen rendimiento y consumo eficiente en Docker). *Pendiente de aprobación formal en ADR antes del Hito 2.*
2. **Estrategia de aislamiento de datos (recomendación técnica):** **una sola base de datos PostgreSQL** con tablas claras y bien nombradas (sin acoplar nombres a una empresa), donde **cada registro lleva `company_id` y `product_id` obligatorios**. Un chequeo determinístico verifica ambos IDs en cada operación; si faltan, **bloquea la operación y registra una alerta en el módulo de logs**. *(Más adelante, en PostgreSQL, se puede reforzar con Row-Level Security / RLS para doble candado.)*
3. **Contrato interno de evento de entrada (`NormalizedInboundEvent`):** formato estándar único que normaliza teléfonos, enlaces, texto y origen antes de llegar al motor común.
4. **Almacenamiento seguro de credenciales por conexión:** cómo se cifrarán/referenciarán en la etapa futura multi-API (recordando que en etapa local no se conectan canales reales).
5. **Configuración declarativa por producto (se descubre haciendo):** no se diseña en abstracto ahora. Se irá construyendo mediante una **entrevista guiada** al crear **ActivaQR — Contacto Digital**, y de ese proceso aprenderemos el guion para entrevistar a futuros productos.
6. **Herramienta de ajuste en vivo (frontend vs número de lista blanca):** el frontend futuro permitirá editar prohibiciones de prompt y datos dinámicos (promociones, horarios). Evaluar si además se habilita un número de lista blanca solo para pruebas/correcciones rápidas en etapa de QA.

> **Recordatorio de alcance vigente:** en la etapa local actual seguimos construyendo **únicamente ActivaQR — Contacto Digital** con widget web local, sin conectar WhatsApp, Zernio ni redes reales. Primero que funcione, observarlo en la base de datos y validarlo con César.
