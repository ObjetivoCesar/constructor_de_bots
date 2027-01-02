# Registro de evolución de ideas

- EVO-074 · Sesión 27. Incrustar payment_url mostró el sitio completo en vez de solo PayPhone. La captura también muestra un identificador ya utilizado, de causa sin determinar. Para Hito 6 se separan informe y originales y se coteja la versión y el ID de respuesta con la memoria del turno siguiente. Pendiente de validación personal.

- EVO-075 · Sesión 49 (H5 Aclaración de ficha). Reproducido el bloqueo base de la sesión 46 (`ValueError: Campo de ficha duplicado` en `shown`). Resuelto sin migraciones guardando `dudas` en `conversation_context.report` (`jsonb`) y la confirmación append-only de aclaraciones tardías en `turn_evidence` (`aclaracion_mostrada`). Se preserva la cita literal (`"el segundo"`) en `product_dossier.quote` y el vínculo de 3 mensajes en `duda.resolucion`. Hallazgo corregido: `_value_in_authorized` debe normalizar solo espacios/mayúsculas para no rechazar duplicados del Caso H como invenciones. Hallazgo operativo: `all_local_api` corre una imagen previa mientras `apps/widget` y `evaluation` están bind-mounted `:ro`. Verificado en PG 18 desechable y Playwright aislado; pendiente prueba real y validación de César.

- EVO-076 · Sesión 49 (Auditoría adversarial de H5). El Árbitro independiente **VETÓ** la implementación (`AD-01`–`AD-19`) antes de conectar el CRM. Aprendizaje clave: las pruebas con mocks que inyectan `resoluciones` desde fuera y omiten `history_input` crean un **falso verde** total (no detectaron que el Historiador real nunca recibe `informe_previo.dudas` bajo 180 KB, ni la inversión en `titular_ambiguo`, ni la carrera `t_o3`, ni los prefijos en `_find_pos`, ni la sobrescritura por `evidencia_cambio` débil). Tampoco es válido dejar `quote="el segundo"` en `product_dossier` sin contrato explícito hacia el CRM. Estado: **corregido en `EVO-077`; pendiente re-auditoría**.

- EVO-077 · Sesión 49 (Correcciones `AD-01`–`AD-18` + `v_crm_product_dossier` + skill `bibliotecario-datos`). Se añadió migración `20261230000010_h5_dossier_evidence.sql` (`finalidad`, `titular`, `origen_resolucion`, `doubt_id`, `evidence_chain`, `CHECK` posicional y vista oficial `v_crm_product_dossier` con `security_invoker=true` + `quote_warning`). Corregidos `history_input` (`dudas_pendientes` siempre), orden en `titular_ambiguo`, límites de palabra/spans/oración interrogativa en `question_order`, rectificación léxica determinista, invalidación de pregunta vieja ante concurrencia (`t_o3`), bloqueo paso 2/3 (`AD-08`), `"duda_id":"null"`/`strict=True`, Caso I sin fallback `user_text`, SSE post-`COMMIT`, `Pipeline.close()` resiliente, prompts unificados e intercalado cronológico en ambos widgets. Skill `bibliotecario-datos` actualizada para conexión CRM (`SKILL.md`, roles 01/02, `GUIA-USO-Y-EJEMPLOS.md` §4, `errores.md` `BD-010`/`BD-011`). Verificado técnicamente en PG 18 desechable y Playwright en `memoria.html` + `publico/chat.html`. Pendiente re-auditoría adversarial, `all_local_api`/`000010` y DeepSeek real.

- EVO-078 · Sesión 49 (Puente seguro de fotos/logos + vista previa HTML/CSS sin IA). En vez de usar API de generación de imágenes (cara, lenta y propensa a deformar teléfonos/correos), la vista previa tipo Google Contacts se renderiza en HTML/CSS puro desde `snapshot().ficha` (`textContent`, $0, instantánea, exacta). Subida de fotos protegida en backend (`photo_bridge.py`: magic bytes, máx. 2 MB, HMAC `photo_token`, gate `ACTIVAQR_UPLOAD_ENABLED=0`) con compresión Canvas en navegador (WebP q80 máx. 1200×1200) y testigo al reemplazar `foto_url`. Propuesta pendiente de César (contradice regla sesión 24/26): emitir Contacto Digital inmediatamente al subir comprobante de transferencia con revisión a los 10/20 min.

- EVO-079 · Sesión 49 (Componente independiente iPhone + 11 campos del plan \$35 + comprobante hacia ActivaQR). Extraída la vista previa a `vcard-preview.js` / `vcard-preview.css` (estilo iOS Contacts, reusable, sin dependencias ni IA). Añadidos `bio`, `productos_servicios`, `etiquetas`, `google_business`, `instagram`, `facebook`, `linkedin`, `tiktok`, `youtube`, `x`, `menu_digital` a `FIELD_KEY`, `FIELD_LABELS`, `PREVIEW_KEYS` y `prompt-historiador.md`. Registrada dirección de César: OCR/auditoría del comprobante de transferencia vive en ActivaQR (Abel); ALL reenvía el comprobante y agenda seguimiento de 10/20 min. Regresión H5 (13/13) y Playwright OK. Sin commit ni despliegue.

Este documento conserva la historia de las ideas importantes. Añade iteraciones; no borres intentos fallidos. Si el registro crece, se podrá dividir por producto conservando los identificadores.

## Estados

- Idea: planteamiento original.
- Hipótesis: explicación o propuesta pendiente de comprobar.
- En diseño: requerimientos en elaboración.
- Implementada: existe en código.
- Verificada: prueba técnica reproducible.
- Validada: acepta César el comportamiento funcional.
- Rescatada: una parte de una propuesta anterior se conserva.
- Descartada: se deja de utilizar, con motivo documentado.

## Plantilla de una evolución

### EVO-XXX — Título
- Producto:
- Módulo:
- Origen y fecha:
- Idea original (sin reinterpretar):
- Problema/objetivo:
- Hipótesis:
- Requerimientos derivados:
- Iteraciones (ID/fecha/implementación):
- Resultado observado y evidencia:
- Fallo:
- Causa confirmada:
- Hipótesis de causa aún abiertas:
- Qué se rescata:
- Qué se descarta y por qué:
- Nueva decisión/experimento:
- Aprendizaje específico del producto:
- Candidato a la fábrica:
- Validación y evidencia:
- Estado actual:

## Registros iniciales

### EVO-001 — Comprensión de mensajes con múltiples intenciones
- Producto: ActivaQR — Contacto Digital.
- Módulo: razonamiento y extracción.
- Origen: ejemplo compartido por César en la conversación de antecedentes.
- Idea original: el usuario puede omitir un dato y formular una pregunta en el mismo mensaje; el sistema debe comprender ambas partes.
- Problema observado reportado: ante «omitir, ¿luego puedo editar?», un prototipo repitió la solicitud de foto y no registró la omisión.
- Diagnóstico reportado en la conversación: la lógica reconocía omisiones mediante expresiones específicas y podía reemplazar la respuesta generada por el modelo.
- Qué se rescata: ficha progresiva, campos pendientes y registro de datos.
- Qué se descarta: obligar a responder mediante un orden rígido de preguntas y depender de coincidencias literales para comprender.
- Nueva dirección: interpretación LLM de múltiples intenciones, actualización estructurada de la ficha y respuesta a la duda en el mismo turno; validaciones de datos y permisos siguen controladas por código.
- Causa técnica: reportada en la conversación anterior, pendiente de confirmar mediante inspección del código actual.
- Aprendizaje para la fábrica: incluir casos de mensajes combinados en el contrato y suite de regresión.
- Estado: lección de diseño; no es prueba de que una implementación nueva ya exista.

### EVO-002 — Mapa de ejecución verificable
- Producto: fábrica / primer producto Contacto Digital.
- Módulo: observabilidad y widget.
- Origen: aclaración de César sobre el mapa dinámico.
- Idea original: poder observar el desarrollo y entender lo que ocurre en cada mensaje.
- Decisión: el mapa debe alimentarse de eventos reales del backend, registrar trazas y permitir inspección de entrada, salida, fuentes, persistencia, duración y errores.
- Qué se descarta: visualización decorativa que simula pasos desde el frontend.
- Candidato a la fábrica: sí; cada producto debe poder usar la misma capacidad de observabilidad con sus propias trazas.
- Estado: especificación; pendiente de implementación y validación.

### EVO-003 — Activación confiable de la skill del Orquestador en Antigravity
- Producto: fábrica / gobierno del proyecto.
- Módulo: entorno Antigravity y memoria.
- Origen y fecha: prueba inicial de arranque (2026-12-25).
- Problema observado: `orquestador-bot/SKILL.md` no aparecía cargada automáticamente en la lista `<skills>` de Antigravity.
- Causa confirmada: la skill estaba fuera de las rutas oficiales de descubrimiento de Antigravity (`.agents/skills/<name>/SKILL.md`), y `docs/rules.md` indica que un `AGENTS.md` dentro de `.agents/` solo aplica por jerarquía a `.agents/`.
- Qué se rescata: mantener toda la documentación de gobierno en `orquestador-bot/references/`.
- Qué se descarta: depender de una segunda copia paralela de la skill o suponer que el IDE carga archivos arbitrarios.
- Nueva decisión: ADR-008 — mover la skill única a `.agents/skills/orquestador/SKILL.md`, reglas permanentes a `.agents/AGENTS.md` + regla `always_on` en `.agents/rules/orquestador.md`, y convertir `orquestador-bot/SKILL.md` en indicador.
- Estado: implementado en disco; pendiente de validar en el arranque de una sesión nueva.

### EVO-004 — Metodología iterativa humano-asistida
- Producto: fábrica / metodología de trabajo.
- Módulo: proceso de construcción y QA.
- Origen y fecha: instrucción de César (2026-12-25).
- Idea original: evitar grandes bloques de código y baterías masivas de pruebas automáticas que no garanticen funcionamiento real al usarlo César.
- Qué se rescata: pruebas automatizadas como apoyo puntual y regresión de comportamientos ya validados.
- Qué se descarta: avanzar de hito o dar por validado un componente basándose únicamente en cantidad de pruebas automatizadas.
- Nueva decisión: ADR-009 — `metodo-trabajo-iterativo.md` con 9 pasos por microobjetivo observable y distinción *Implementado* / *Verificado técnicamente* / *Validado funcionalmente por César*.
- Estado: aprobada y documentada; pendiente de ejercitar en el primer microhito de construcción.

### EVO-005 — Marca ALL, alcance multiempresa, nomenclatura y orden de carpetas
- Producto: fábrica ALL (afecta a todos los productos futuros).
- Módulo: arquitectura de datos y estructura del repositorio.
- Origen y fecha: encargo de César al entregar el logo de ALL (2026-12-25).
- Problema detectado: usar nombres de tablas o carpetas ligados a ActivaQR (ej. `activaqr_clientes`) causará inconsistencia al incorporar otras empresas (barberías, gimnasios, etc.), y sin una convención de carpetas el proyecto se desordenará.
- Qué se descarta: acoplar la nomenclatura base de la fábrica a una sola empresa o crear carpetas sueltas sin convención previa (ej. `public/logos` ad hoc).
- Nueva decisión: ADR-010 (dirección aprobada); análisis técnico de nombres de BD/tablas, convención de carpetas y ubicación definitiva del logo pendientes.
- Estado: en diseño / pendiente de análisis.

### EVO-006 — Sistema automático de memoria en 5 capas
- Producto: fábrica / gobierno del proyecto.
- Módulo: memoria y trazabilidad de sesiones.
- Origen y fecha: auditoría de memoria solicitada por César (2026-12-25).
- Problema observado: no existía `orquestador-bot/historial-sesiones/` para conservar el registro completo (no resumido) de cada sesión, y el guardado dependía de que César pidiera expresamente registrar algo; en el bloque anterior faltó actualizar `vision-fundacional.md`, `evolucion.md` y `decisiones.md`.
- Qué se rescata: la separación previa en `bitacora.md`, `evolucion.md`, `decisiones.md` y `pendientes.md`.
- Nueva decisión: ADR-011 — crear `orquestador-bot/historial-sesiones/` y obligar en `.agents/skills/orquestador/SKILL.md` y `.agents/AGENTS.md` el registro automático en las 5 capas sin esperar instrucción explícita de César.
- Estado: implementado en documentación; pendiente de comprobar continuidad en la próxima sesión.

### EVO-007 — Descarte del flujo bot CRM V2 y adopción de Horminor (`orminorth`) como referencia de ingeniería
- Producto: fábrica ALL / ActivaQR — Contacto Digital.
- Módulo: estrategia de auditoría (Hito 1).
- Origen y fecha: aclaración de César durante Microobjetivo 1.1 (2026-12-25).
- Cambio de dirección: se descarta auditar el flujo antiguo del bot de `CRM V2` ("fútbol en el recreo"). En cambio, **Horminor (`orminorth`)** se incorpora como referencia profesional clave (FastAPI + Postgres + Redis + 51 migraciones + 19 módulos + 11 skills en `.agents/` + compose local/VPS).
- Qué se rescata de CRM V2 / CRM-GrupoEmpresarialReyes: únicamente la ubicación de insumos RAG/Q&A de ActivaQR (`activaqr_rag_inputs.md`, `230 preguntas`, `rag_inputs`) como posible consulta futura — cuidando que `activaqr_rag_inputs.md` mezcla Contacto Digital, Business y Catálogo.
- Decisión: ADR-012.
- Estado: aprobada por César; inventario completado (pendiente validación de cierre de Microobjetivo 1.1).

### EVO-008 — Mecanismos rescatables del agente conversacional Gato (`orminorth`)
- Producto: fábrica ALL (aplicable a Contacto Digital y futuros productos).
- Módulo: arquitectura conversacional, voz, extracción y memoria.
- Origen y fecha: Microobjetivo 1.2 (2026-12-25).
- Hallazgo clave: Gato convive con dos capas — un planificador legado por keywords (`orquestador.py`) y una arquitectura moderna de alta ingeniería (`razonador.py` + `expediente.py` + `voz/` + `cerebro/extractor.py` + `cerebro/hechos.py` + `skills/contrato.py` + migraciones `074/085/087/098`).
- Qué se rescata como principios para ALL (sin copiar código ni dominio):
  1. **Cita obligatoria y evidencia alineada** (`HechoCitado`, `Evidencia`, `start_ms/end_ms` en voz) antes de aceptar un dato.
  2. **Estados epistémicos explícitos:** `EXTRAIDO`, `TENTATIVO`, `NO_DIJO`, `INAUDIBLE_NO_ENTENDI`, `BAJA_CONFIANZA_STT`, `CORREGIDO_EN_AUDIO`, `CORREGIDO_POR_HUMANO` — `TENTATIVO` nunca dispara acciones.
  3. **Expediente estructurado de solo lectura** (`expediente.py`) inyectado al razonador para no volver a preguntar datos ya resueltos.
  4. **Separación de memoria:** cabecera de conversación (`cerrada_en`, una abierta por actor), turnos append-only con idempotencia (`client_turn_id`), borradores versionados (`borrador_padre_id`, `lock_version`) y puente N:M turno↔borrador.
  5. **Aprendizaje por correcciones humanas** (`cerebro_correcciones` append-only → `v_cerebro_vocabulario`) que retroalimenta al extractor.
  6. **Guarda determinística de cifras** (`guardas.py`): el LLM no puede inventar números que no estén en fichas o dictados del usuario.
  7. **Patrón de skill `PREPARA → AUTORIZA → EJECUTA`** vía puertos desacoplados (`skills/contrato.py`).
  8. **Debounce por canal** (14 s Redis/memoria) para mensajes fragmentados y **degradación honesta** en STT sin credenciales.
- Qué se descarta: el planificador legado por palabras clave (`orquestador.py`) y cualquier regla o tabla propia de hormigonera.
- Estado: documentado desde código real (no ejecutado); pendiente de validación de César.

### EVO-009 — Hipótesis de motor común ALL multiempresa/multiproducto y enrutamiento por Inputs (multi-API)
- Producto: fábrica ALL (aplicable a todos los productos futuros).
- Módulo: arquitectura base y módulo de Inputs/canales.
- Origen y fecha: reflexión de César tras auditar Gato y referenciar `Proyecto predeterminado` (2026-12-25).
- Idea original: no duplicar todo el código para cada producto; tener un motor común ALL donde cada empresa y producto aporte su identidad, configuración, conocimiento, reglas, datos aislados y **múltiples conexiones de entrada (`input_connections`)** (Zernio, WhatsApp Cloud API, Evolution API, widget local).
- Problema que resuelve: desambiguar mensajes genéricos ("quiero comprar un código QR") mediante la **conexión/campaña de entrada** asociada explícitamente al `product_id`, sin depender de adivinar por palabras clave.
- Referencia observada: `Proyecto predeterminado` (`src/social.mjs`, `src/webhooks.mjs`, `.env.example`) ya implementa Zernio REST + webhooks persistidos antes de HTTP 200 + normalización de payloads anidados, aunque hoy es single-tenant.
- Alternativas documentadas (no decididas): BD única con `company_id` + `product_id` + RLS; schema por producto; BD por tenant; o enfoque híbrido.
- Documento completo: `orquestador-bot/auditorias/ALL/HIPOTESIS-ARQUITECTURA-MULTIEMPRESA-MULTIPRODUCTO.md`.
- Estado: **Hipótesis en diseño** (no es ADR ni modifica el plan maestro).

### EVO-010 — Refinamiento tras auditar `Proyecto predeterminado`: 4 piezas, jerarquía de origen y Razonador de Empresa
- Producto: fábrica ALL (multiempresa / multiproducto).
- Módulo: arquitectura de enrutamiento de Inputs e identidad.
- Origen y fecha: Microobjetivo 1.3 (2026-12-25), análisis de César sobre *Casa Pucará* vs *Aroma de Montaña* en la misma cuenta.
- Hallazgo empírico: en `Proyecto predeterminado`, compartir cuenta entre dos productos obligó a meter regex y `LIKE %post_id%` en 3 archivos distintos (`comments.mjs`, `chat.mjs`, `identity.mjs`), y el webhook (`processCommentWebhook`) olvidó llamar a `resolvePostProperty()`.
- Qué se rescata como aprendizaje:
  - Webhooks durables (HMAC falla cerrada, persistir antes de HTTP `200`, cola con recuperación/reintentos).
  - Deduplicación global por `external_id` y frenos anti-eco/anti-bucle.
  - Identidad entre canales (`lead_identities` por `platform` + `platform_user_id`, nunca fusionar por nombre).
  - Respuesta garantizada por la misma conexión (`accountId`) que recibió el mensaje.
- Nueva idea en estudio (no aprobada):
  - Separar **Empresa / Tenant**, **Plantilla de producto**, **Instancia de producto** y **Conexión de entrada**.
  - Jerarquía **`Proveedor → Canal → Conexión → Origen → Producto`**.
  - **Razonador de Empresa** ligero cuando el origen no identifica el producto de forma inequívoca (ej. *ActivaQR Contacto Digital* vs *ActivaQR Catálogo* en una misma cuenta): primero resuelve por origen; si es ambiguo, clasifica con contexto breve de la empresa o pide aclaración sin mezclar productos.
- Estado: **En estudio** (esperando completar auditorías de skill de BD de Horminor y RAG de ActivaQR antes de sintetizar y aprobar).

### EVO-011 — Hilos anidados de comentarios, contexto de post y 1 contacto → N expedientes de producto
- Producto: fábrica ALL (diseño de Inputs y CRM).
- Módulo: adaptadores de comentarios e identidad/CRM.
- Origen y fecha: respuestas de César tras Microobjetivo 1.3 (2026-12-25).
- Lección histórica reportada (Make.com): al responder un comentario principal de un post, cuando la persona volvía a contestar debajo de esa respuesta, el sistema perdía el hilo y dejaba de responder.
- Requisito derivado: todo evento de comentario en ALL debe intentar recuperar el **texto/caption del post** (para entender el tema) y el **hilo completo de respuestas anidadas** bajo el comentario raíz.
- Requisito comercial confirmado: un mismo contacto a nivel **empresa** puede abrir **expedientes independientes por producto** (`1 contact → N expedientes`), apoyando la estrategia de posicionar un producto de entrada (*Contacto Digital*) y permitir que el mismo cliente descubra otros (*Catálogo \$200*, etc.) sin mezclar datos.
- Decisión: `ADR-013`.
- Estado: aprobado como requisito de diseño antes de programar.

### EVO-012 — Glosario común, permisos 24/7 pre-configurados, logs determinísticos y reglas editables desde frontend
- Producto: fábrica ALL (gobierno y diseño base).
- Módulo: memoria conceptual, configuración, observabilidad y seguridad.
- Origen y fecha: revisión directa de César sobre `HIPOTESIS-ARQUITECTURA-MULTIEMPRESA-MULTIPRODUCTO.md` (2026-12-25).
- Cambios y aprendizajes clave:
  1. **Glosario (`references/glosario.md`):** fija una sola definición en lenguaje claro por término (evita ambigüedad como *"extracción con cita"*).
  2. **Documentación sin jerga:** se reemplazó el diagrama Mermaid del Punto 3 por una lista clara de 6 pasos.
  3. **Permisos en bots 24/7:** no pueden depender de aprobación humana en vivo; el cruce entre productos de una misma empresa se pre-configura en el contrato/reglas (por defecto: prohibido).
  4. **Patrón Titanus (datos dinámicos y prohibiciones en frontend):** promociones, horarios y prohibiciones de prompt (ej. *"no usar la palabra API"*) deben editarse desde BD/frontend sin tocar código ni Antigravity.
  5. **Branding por empresa:** subir logo para colorear el panel según la identidad de la empresa (alcance futuro).
  6. **Cero nombres de empresas en el motor + módulo de logs:** chequeo determinístico de `company_id` y `product_id` en cada operación; si faltan, bloquea y alerta en logs.
  7. **Entrevista declarativa:** el esquema de cada producto se descubre entrevistando a César al construir *Contacto Digital*, sin sobre-diseñar ahora.
- Recomendación técnica (pendiente de ADR): **Python + FastAPI + una sola BD PostgreSQL** con `company_id`/`product_id` obligatorios y refuerzo futuro con RLS.
- Estado: registrado en hipótesis y glosario; pendiente de formalizar en ADR cuando se apruebe la arquitectura.

### EVO-013 — Calidad sobre ahorro de llamadas LLM y modelo doble: transcripción íntegra + etiquetas (corrección de César)
- Producto: fábrica ALL (diseño de razonamiento y base de datos).
- Módulo: enrutamiento de empresa y persistencia de interacciones/etiquetas.
- Origen y fecha: cierre de `SESION-2026-12-25-02` (2026-12-25).
- Aprendizaje 1 (API LLM): es preferible invertir **una llamada extra al LLM** (ej. paso dedicado de identificación cuando llega un mensaje sin metadata clara) antes que ahorrarse 1–2 llamadas y cometer un error de producto o intención.
- Aprendizaje 2 (BD — corrección explícita de César): **nunca borrar ni resumir en lugar del texto original** una transcripción de reunión o conversación (perder ese detalle cuesta ventas grandes). El modelo correcto tiene **dos capas enlazadas**:
  1. **Interacción / Transcripción íntegra:** una fila por cada reunión o conversación (PostgreSQL `TEXT` soporta transcripciones largas sin problema; no se concatenan 20 reuniones en una celda del lead).
  2. **Etiquetas / Temas extraídos:** varias filas enlazadas a esa interacción (`reingenieria_de_procesos`, `fidelizacion`, `crm`, etc.) con `company_id`, `product_id`, `contact_id`, `canal`, `fecha` y frase origen.
- Uso futuro: **Gato v2 (interno de César)** podrá consultar transversalmente quién habló de un tema en todos los productos y acceder tanto a sus números como a las transcripciones completas.
- Uso directo: insumo clave para el **Microobjetivo 1.4** (auditoría de la skill de bases de datos de Horminor).
- Estado: corregido y documentado en `HIPOTESIS-...md` y `SESION-2026-12-25-02.md`.

### EVO-014 — Separación lectura/escritura sin SQL libre y brecha de Horminor frente a `EVO-013`
- Producto: fábrica ALL (diseño de acceso a datos y migraciones).
- Módulo: acceso a BD, permisos, auditoría y migraciones.
- Origen y fecha: Microobjetivo 1.4 (2026-12-25).
- Hallazgo: en `orminorth`, `bibliotecario-datos` (solo lectura) y `custodio-bd-horminor` (escritura/corrección) operan con contratos JSON Schema cerrados, cero SQL libre del LLM, `vacio: true` con nota (nunca rellenar con `0`), `vigencia_hash` en precios, whitelist para `BOT_PUBLICO`, correcciones con testigo (`motivo` obligatorio) y migraciones `0NN_*.sql` inmutables.
- Qué se rescata para ALL: toda la arquitectura de puertas separadas, contratos cerrados, honestidad ante vacíos, testigo de corrección, whitelist pública y migraciones numeradas.
- Qué se descarta: nombres y reglas propias de hormigonera (`CEMENTO`, `PENDING_JULIO_APPROVAL`, `concrete_recipes`) y el desfase de versiones visto en `ficha_dato.json` (`1.3.0` vs `1.2.0` vs `1.1.0`).
- Qué falta agregar en ALL (no cubierto por Horminor): aislamiento `company_id` + `product_id` obligatorio y la doble capa de `EVO-013` (una fila por transcripción íntegra + filas separadas de etiquetas con cita literal).
- Evidencia: `orquestador-bot/auditorias/horminor-bd/AUDITORIA-SKILLS-BD.md` y `SESION-2026-12-25-03.md`.
- Estado: documentado desde archivos reales (sin ejecutar código); pendiente de validación de César.

### EVO-015 — Respuesta humana ante vacíos, sesiones recurrentes por fecha y aportes de Hefesto DBA
- Producto: fábrica ALL / ActivaQR — Contacto Digital.
- Módulo: redacción/LLM, memoria temporal y gobierno de base de datos.
- Origen y fecha: respuesta de César en Microobjetivo 1.4 (2026-12-25).
- Precisiones de César:
  1. **Frontera bibliotecario vs LLM ante vacíos:** el bibliotecario solo devuelve `vacio: true`; la skill del LLM que atiende al cliente debe traducirlo a un mensaje humano (ej. ofrecer consultar con atención al cliente), prohibido responder `"0 datos"` o `"N/A"`.
  2. **Alcance actual:** solo **bot público** (atender clientes por empresa/producto). El bot interno de Horminor queda como referencia futura.
  3. **Hipótesis de conversación:** sesiones cortas (lead caliente de reel → video si pide explicación → cierre), pero **recurrentes en el tiempo**. Clave comparar la **fecha del último chat** con la nueva para retomar con naturalidad (*"hace casi 15 días no conversábamos..."*).
- Aportes nuevos de **Hefesto (`hefesto-tecnologia` / `arquitecto-datos` / `hefesto-builder`)**:
  - Protocolo de los **3 Filtros** (Existencia, Columna vs JSONB, Molde canónico) mediante solicitud tipada sin que el LLM escriba DDL.
  - Enums como `text + CHECK`, eliminación lógica (`deleted_at`), índices únicos parciales, `lock_timeout='3s'`, auditoría `ops.ddl_audit` con `EVENT TRIGGER` y campo `legal_basis` para PII (LOPDP-EC).
  - Se descarta para la etapa local la complejidad de dualidad MariaDB→PG y firmas SSH FIDO2.
- Evidencia: `orquestador-bot/auditorias/horminor-bd/AUDITORIA-SKILLS-BD.md` (Secciones 6 y 7), `FALLOS-E-INFORME-ABEL.md` (`F-08`–`F-10`).
- Estado: documentado; pendiente de validación de César.

### EVO-016 — Sustitución de RAGs mezclados por Expediente único + 110 FAQ de Contacto Digital
- Producto: ActivaQR — Contacto Digital.
- Módulo: conocimiento, videos y reglas comerciales.
- Origen y fecha: Microobjetivo 1.5 (2026-12-26), `ActivaQR_Expediente_y_FAQ_2026-12-26.md`.
- Qué se descarta: usar `230 preguntas`, `rag_inputs` o `activaqr_rag_inputs.md` como base activa (mezclan productos y arrastran afirmaciones viejas/superadas).
- Qué se adopta como fuente principal de referencia: `ActivaQR_Expediente_y_FAQ_2026-12-26.md`, que separa estrictamente: Parte I (historia interna, no pública), Parte II (operación), Parte III (**110 FAQ solo Contacto Digital**), Parte IV (`[VALIDAR]`, `[PILOTO]` y tabla de videos: 3 existentes en Bunny.net con `403` + 8 propuestos `CD-V01`–`CD-V08`).
- Precisiones comerciales clave del expediente: USD 35/año + IVA, **sin pausa de 1 hora tras escaneo**, cashback 5 % (USD 1,75 base), escala mensual de vendedores (pendiente resolver límites 30/100), compra anticipada desde 5 sin caducidad antes de activación.
- Evidencia: `orquestador-bot/auditorias/activaqr-rag/AUDITORIA-INSUMOS-RAG-Y-EXPEDIENTE.md` y `SESION-2026-12-26-01.md`.
- Estado: verificado técnicamente en archivo; pendiente validación de César (y cierre de los ítems `[VALIDAR]` antes de uso comercial).

### EVO-017 — Escalamiento comercial honesto y bandeja de correcciones pendientes al abrir sesión
- Producto: fábrica ALL / ActivaQR — Contacto Digital.
- Módulo: razonamiento comercial y gobierno de cambios en Antigravity.
- Origen y fecha: cierre de Hito 1 / aprobación de `ADR-018` (2026-12-26).
- Aprendizaje 1 (no perder ventas fuera del alcance): si un cliente pregunta por un servicio que el bot no tiene en su catálogo activo pero la empresa podría realizar (ej. *"¿hacen páginas web para consultorios odontológicos?"*), el bot **no** debe responder un *"no"* seco ni inventar. Responde amablemente que lo consultará con el responsable humano (ej. César) y genera una notificación interna con el resumen del lead (al conectar canales reales).
- Aprendizaje 2 (correcciones sin prisas): en desarrollo/gobierno dentro de Antigravity, las correcciones pendientes no se deben aprobar apresuradamente en medio de otra tarea; se registran como pendientes y el Orquestador las muestra al iniciar cada nueva sesión para revisarlas con calma.
- Evidencia: `ADR-018` en `decisiones.md` y `SESION-2026-12-26-01.md`.
- Estado: aprobado como regla en `ADR-018`.

### EVO-018 — Contratos ejecutables + Árbitro Adversarial (`bibliotecario-datos` v0.1.0)
- Producto: fábrica ALL (aplicable a Contacto Digital y futuros productos).
- Módulo: puerta de acceso a BD (`bibliotecario-datos`) y endurecimiento previo a FastAPI.
- Origen y fecha: Microobjetivo 3.1 (2026-12-26), pedido de César de profundizar desde fuentes *raw* antes de escribir código.
- Qué cambió respecto a la propuesta inicial:
  1. **Skill ≠ runtime:** los Markdown no bloquean nada en ejecución; se crearon 6 contratos JSON Schema Draft 2020-12 compartidos entre gobernanza y futura validación ejecutable en FastAPI.
  2. **Frontera `trusted_scope` vs `intent`:** `company_id`, `product_id`, `actor_role` e `input_connection_id` quedan sellados fuera de `params`/`payload` (inyectados solo por servidor/adaptador).
  3. **Valor real del Árbitro Adversarial independiente (3 rondas):** detectó fallos que el primer validador de 47 checks no veía (`allOf` sin cierre por intent, escalamiento de `BOT_PUBLICO` / `WIDGET_LOCAL`, `correction_witness` aplicable a tablas append-only, `fact_value` sin tipo, `PENDING_APPROVAL` huérfano, `readable` vs `writable` field keys y `FormatChecker` sin checker `date-time`). Todo cerrado en `r3` (68/68 checks + `APROBADO`).
  4. **Auditoría *raw* de PG18 local antes de escribir `apps/api/`:** salieron 4 deudas reales (`BD-001`..`BD-004`: falta `app.product_id` en RLS, cast en `company_id::text`, permisos amplios de `all_app` incluyendo `DELETE`, índice único no parcial) + `BD-006` (`escalation_alert` fuera de `ADR-016`).
- Qué se descarta: `PENDING_APPROVAL` sin entidad/SLA (`approval_request` se diseñará cuando se necesite) y validar contratos solo por lectura humana.
- Evidencia: `SESION-2026-12-26-04.md`, `.agents/skills/bibliotecario-datos/errores.md` y `tmp/check_bibliotecario_contracts.py`.
- Estado: **Validado funcionalmente por César (cerrado, 2026-12-26)** — aún pendiente de ejecución real contra PG18/FastAPI en Microobjetivo 3.2.

### EVO-019 — Separación analítica (`input_event` vs `execution_trace` vs contexto macro), compromisos y OTel-compatible sin sobre-ingeniería
- Producto: fábrica ALL (aplicable a Contacto Digital y futuros productos).
- Módulo: observabilidad, analítica de entrada y diseño flexible en local (Hito 3).
- Origen y fecha: revisión de César al iniciar Microobjetivo 3.2 (2026-12-26), adjuntando diagrama de arquitectura de `OTel Collector`.
- Idea original: mantener flexibilidad de seguridad en local, registrar más variables (día, geo, campañas, contexto como crisis/elecciones) para análisis futuro, no olvidar compromisos, y aprovechar OpenTelemetry para un mapa visual con nodos, logs y semáforo.
- Análisis crítico (no complaciente):
  1. **Seguridad local vs estructura:** posponer `BD-003` (revocar `DELETE` a `all_app` en local) y `BD-006` (`escalation_alert`) hasta que correspondan; **mantener** `BD-001` (RLS `app.company_id` + `app.product_id`), `BD-002` (cast `::uuid`) y `BD-004` (`WHERE deleted_at IS NULL`) en tablas nuevas porque no frenan el desarrollo local y evitan reescribir consultas luego.
  2. **No inflar `execution_trace`:** separar `input_event` (1 fila por mensaje con `received_at`, `client_timezone`, canal/origen/UTM/campaña, geo aproximada nullable sin IP cruda, dispositivo, `is_test`, `extra_meta jsonb`), `execution_trace` (1 fila por nodo técnico) y futuro `external_context_event` (crisis, elecciones, feriados por rango de fechas, cruzable vía `JOIN` sin repetirlo en cada mensaje).
  3. **No duplicar columnas de calendario:** de `received_at` + `client_timezone` se calculan día, hora, mes y trimestre en SQL.
  4. **Compromisos:** el LLM extrae candidato con cita; el backend determinístico valida fecha y reglas. Viven en Hito 6, no en `execution_trace`.
  5. **OpenTelemetry sin sobre-ingeniería:** no montar hoy `OTel Collector` + 3 bases de datos (Time Series / Trace / Column Store); usar campos OTel-compatibles (`trace_id`, `span_id`, `parent_span_id`, `status`, `attributes jsonb`) en PG18 + visor propio SSE con semáforo.
- Evidencia: `SESION-2026-12-26-05.md`.
- Estado: **Validado funcionalmente por César (cerrado, 2026-12-26)** — tablas `input_event`, `execution_trace` y `system_log` creadas y verificadas en PG18 + DBeaver; `external_context_event`, `OTel Collector` y compromisos quedan para etapas futuras.

### EVO-020 — Primer runtime FastAPI: contratos ejecutables, RLS por transacción y evidencia real
- Producto: fábrica ALL / ActivaQR — Contacto Digital.
- Módulo: backend local, puerta de datos y observabilidad (Hito 3).
- Origen y fecha: Microobjetivo 3.3 (2026-12-26).
- Idea original: llevar los contratos `bibliotecario-datos` v0.1.0 y las tablas de 3.2 a una ejecución real mínima, sin esperar al widget ni al LLM, para comprobar que una entrada local queda registrada y aislada antes de construir más lógica.
- Qué se implementó:
  1. API FastAPI en `apps/api/` con `POST /api/v1/local/messages`, `GET /api/v1/local/traces/{trace_id}` y `GET /health`; servicio Docker local en `127.0.0.1:8000`.
  2. Carga de los seis JSON Schema canónicos desde `.agents/skills/bibliotecario-datos/contracts` (montaje de solo lectura en Docker), con referencias resueltas, `Draft202012Validator`, `FormatChecker` y validación real de fechas RFC3339.
  3. Resolución de empresa/producto desde configuración del servidor y transacción `all_app` con `set_config(..., true)` equivalente a `SET LOCAL`; el mensaje no puede elegir el alcance.
  4. Escritura real de `input_event`, `execution_trace` y `system_log`, con resúmenes seguros y `is_test=true`; consulta de evidencia con `AND input_event.deleted_at IS NULL`.
  5. Validación de `write_request` y `write_response` para trazas/logs. R3-01: `witness_id: null` se conserva en escrituras sin corrección. R3-02: sin consulta de contexto/expediente todavía.
- Fallos encontrados y corregidos durante el avance:
  - `parents[3]` no existe en la ruta del contenedor: se reemplazó por búsqueda del ancestro con `.agents/`.
  - Carga de recursos `referencing`: se corrigió con `DRAFT202012.create_resource`.
  - `persisted_record_id` de traza apuntaba a `event_id`: se corrigió al `id` real de `execution_trace`.
  - `system_log.occurred_at` usaba el inicio de transacción (`now()`): se corrigió para persistir explícitamente `trace_meta.emitted_at`/`logged_at`.
  - El contexto de build incluía `.env`/`tmp`: se agregó `.dockerignore`.
  - Errores de comillas/codificación en las llamadas de prueba de PowerShell/curl: eran del cliente; se documentó `ConvertTo-Json` + bytes UTF-8.
- Evidencia técnica:
  - `VALID_REQUEST_OK`, `EXTRA_FIELD_REJECTED_OK`, `INVALID_DATE_REJECTED_OK`.
  - HTTP `201`, tres filas por traza y `CROSS_PRODUCT_RLS_OK` (`0` filas para `demo-barber/agenda-demo`).
  - Primera traza: `6b30e8c1-2417-43b9-b26a-6cef4d7e4b3b`; `GET /api/v1/local/traces/{trace_id}` devuelve entrada, traza y log reales.
  - Revisión independiente sin bloqueantes; nueva traza `f99cd8c6-329c-4d74-a7ec-1b325fc70a42` con `occurred_at` coherente.
  - `BD-009`: `execution_trace` sigue siendo modificable/borrable dentro del alcance en PG local; registrado como deuda pre-VPS junto a `BD-003`.
- Qué queda fuera: idempotencia persistente/reintentos, trazas `failed` ante caídas de BD, widget/SSE (3.4), LLM (Hito 4), canales reales y lectura de contexto/expediente.
- Evidencia documental: `SESION-2026-12-26-06.md` y `docs/operacion/ENTORNO-LOCAL.md`.
- Estado: **Implementado y Verificado técnicamente (2026-12-26); pendiente de validación funcional de César**. 3.4 no iniciado.

### EVO-021 — Widget local con SSE: el mapa semáforo se pinta desde filas reales, no desde el frontend
- Producto: fábrica ALL / ActivaQR — Contacto Digital.
- Módulo: widget local, SSE y mapa de observabilidad (Hito 3, Microobjetivo 3.4).
- Origen y fecha: instrucción de César de avanzar (*"efectivamente avancemos"*) tras aclarar que quería probar escribiendo en un widget y no mediante Swagger (2026-12-26).
- Idea original: cerrar la brecha entre el motor FastAPI de 3.3 y la experiencia de prueba de César: escribir un mensaje, recibir confirmación real del backend, ver el recorrido de las tres tablas en tiempo real y poder reabrir ejecuciones anteriores.
- Qué se implementó:
  1. Página estática local `apps/widget/` (HTML/CSS/JS sin dependencias externas) servida en `/widget/`; `GET /` redirige allí. Montada por Dockerfile y volumen de solo lectura en `compose.yaml`.
  2. `GET /api/v1/local/traces?limit=20` lista ejecuciones recientes con `LEFT JOIN LATERAL` para no duplicar si en el futuro hay varias filas por traza; `GET /api/v1/local/traces/{trace_id}` conserva la consulta de evidencia.
  3. `GET /api/v1/local/events/stream` SSE con `EventBroker` en memoria (`apps/api/app/events.py`), keep-alive cada 15 s y **publicación solo después del COMMIT**: el `POST` relee la traza desde PostgreSQL y emite exactamente esa evidencia; el navegador no simula pasos.
  4. Widget: formulario con confirmación `HTTP 201` e IDs completos copiables; mapa semáforo de `input_event`, `execution_trace` y `system_log` calculado desde las filas reales; detalle por nodo; línea de tiempo con horas reales; historial para abrir ejecuciones anteriores; aviso explícito de que el texto del mensaje no se persiste todavía (Hito 6) y que aún no hay respuesta conversacional con LLM (Hito 4).
- Decisiones de diseño y límites:
  - El texto del mensaje se muestra solo en la pestaña como vista local de la confirmación; no se agrega como columna ni se guarda en esta etapa.
  - Si falta una fila de evidencia, el nodo se muestra como fallido ("Sin fila"), nunca verde; estados `failed`, `pending`, `running`, etc. se derivan de `execution_trace.status`/`system_log.log_level`.
  - El `EventBroker` es en memoria y de un solo proceso (suficiente para local); si se escala a varios workers/VPS habrá que cambiar a un bus compartido (pendiente pre-VPS).
- Hallazgos corregidos durante la iteración:
  - Carrera entre SSE y la consulta REST de detalle al enviar sin historial previo: el `POST` ahora comprueba si el SSE ya cargó la traza antes de mostrar un error de carga.
  - Aviso flotante redundante al enviar desde la misma pestaña: se retiró el toast de SSE para no tapar la línea de tiempo; la confirmación ya vive en la tarjeta de recibo.
  - `py_compile`/`node --check` y revisión en navegador (escritorio 1440 px y móvil 390 px) sin errores de consola ni desbordamiento horizontal.
- Verificaciones técnicas puntuales (apoyo, no sustituyen validación de César):
  - `GET /` → `307 /widget/`; HTML, CSS y JS → `200`.
  - `GET /api/v1/local/traces?limit=5` → `200`; trazabilidad existente y nueva listadas; traza inexistente → `404`.
  - `POST /api/v1/local/messages` → `201`; SSE recibió `trace_recorded` con el mismo `trace_id` y las 3 filas; `GET` posterior confirmó coincidencia de IDs; texto en blanco → `422`.
  - Prueba de navegador: recibos visibles con IDs, tres nodos `state-ok` y conectores activos, tres eventos en timeline, detalle de cada nodo, reapertura de una ejecución anterior y 0 errores de consola.
  - Traza de la última verificación: `47560e47-4ad3-47e9-80b8-2a1107bab532` (`input_event_id`: `afff75d8-a295-42fd-8c23-20523ae5eb23`; `execution_trace.event_id`: `425503f3-e239-4c63-b0c0-872200271e41`; `system_log_id`: `fbbc49aa-fec9-48fe-a8d8-5ebf42ca0c79`).
  - **Sin comprobar:** validación funcional manual de César, caída real de PostgreSQL durante un envío, comportamiento con múltiples workers y canales/LLM (fuera de alcance).
- Evidencia documental: `SESION-2026-12-26-07.md`, `docs/operacion/ENTORNO-LOCAL.md` y `orquestador-bot/references/mapa-observabilidad.md`.
- Estado: **Validado funcionalmente por César y cerrado (2026-12-26)**. César ejecutó la consulta en DBeaver, confirmó las 3 filas y respondió *"SI todo ok validado"*. Se cierran 3.3 y 3.4 en el alcance de recepción/comprobante/ubicación; el texto no persistido (Hito 6) y la respuesta LLM (Hito 4) quedan fuera.
- Aclaración posterior de César (misma sesión):
  - Aunque la prueba salió, César indicó *"humanamente aún no se que pasa"*. La interfaz enseñaba el mecanismo antes que el resultado humano. Se iteró el mismo 3.4, sin avanzar a Hito 4/Hito 6 ni marcar validación.
  - El widget ahora empieza con *"Escribe un mensaje y comprueba que llegó"*, explica "Qué va a pasar, en simple", confirma *"Tu mensaje llegó correctamente"*, separa recepción de respuesta del bot, y muestra *"Dónde quedó en la base all_local"*: una sola base, tres tablas (`input_event`, `execution_trace`, `system_log`) y el mismo `trace_id`.
  - Se agregó **Copiar consulta para DBeaver** para que César vea las 3 filas sin redactar SQL. La consulta incluye `AND deleted_at IS NULL` para `input_event` y usa el `trace_id` real de la operación. Los IDs técnicos quedan plegados para reducir ruido.
  - Verificación: consulta ejecutada en PG local devolvió 3 filas para `a238dabd-0952-431e-b367-795014d660c7`; navegador escritorio/móvil con 0 errores de consola y sin desbordamiento horizontal. Detalle en `SESION-2026-12-26-07.md` §7.
  - Aprendizaje para la fábrica: un mapa técnicamente correcto no equivale a una prueba entendible; cada pantalla de observabilidad necesita primero una explicación humana del resultado y una ruta concreta para comprobarlo en los datos.
  - Cierre: César confirmó *"SI todo ok validado"*. Se cierran 3.3 y 3.4; Hito 3 queda cubierto en su recorrido mínimo local. El siguiente punto es Hito 4 / Microobjetivo 4.1, empezando por proveedor/modelo LLM y su prueba observable en el widget. Errores/timeouts/ramas se ejercitarán con nodos reales en Hito 4 y Hito 7.

### EVO-022 — Primer recorrido multimodal real: texto/audio → STT/LLM → respuesta y etapas verificables
- Producto: ActivaQR — Contacto Digital.
- Módulo: adaptadores LLM/STT, widget y observabilidad (Hito 4, Microobjetivo 4.1).
- Origen y fecha: instrucción de César de hacerlo *«todo de una»* tras proponer texto y audio por separado (2026-12-26). Se mantiene **un solo microobjetivo observable** con dos modos de entrada, no dos hitos adelantados.
- Organización de proveedores (`ADR-020`): DeepSeek (`deepseek-flash`) como principal de texto; Gemini (`gemini-3.5-flash-lite`) para pruebas y respaldo; Groq (`whisper-large-v3-turbo`) para audio. OCR/imágenes se difiere a un microobjetivo posterior. DeepSeek queda implementado pero no verificado porque `DEEPSEEK_API_KEY` llegó vacía al contenedor.
- Qué se implementó:
  1. `apps/api/app/llm.py`: adaptador compatible con OpenAI para DeepSeek/Gemini, prompt técnico `4.1.0`, respuesta solo en memoria, timeout y errores saneados. Cascada solo entre claves Gemini autorizadas ante `408`/`429`/`5xx`; cada intento conserva alias (`gemini_key_1`, etc.), nunca la clave. Un fallo seguido de éxito no se oculta.
  2. `apps/api/app/stt.py`: Groq Whisper con audio en memoria, validación de formato/tamaño y errores `STT_*`; no se escribe audio en disco ni en PostgreSQL.
  3. `apps/api/app/main.py`: `POST /api/v1/local/messages` y `POST /api/v1/local/audio-messages`. La entrada se persiste primero; STT/LLM se ejecutan fuera de la transacción; luego se persisten sus etapas y un log final. La respuesta HTTP es `201 accepted` aunque el LLM falle, con `llm_status: failed` y `reply_text: null`; nunca se inventa una respuesta.
  4. `apps/widget/`: modos texto/audio, grabación con `MediaRecorder` o subida de archivo, transcripción y respuesta visibles solo en la pestaña, mapa dinámico con una etapa por fila real de `execution_trace`, timeline y consulta DBeaver actualizada. Sin audio/transcripción/texto persistido (Hito 6).
  5. Sin migración nueva: se reutilizan las columnas `provider`, `model`, `prompt_version`, `tokens_in`, `tokens_out`, `error_code`, `error_message` y `attributes` de `execution_trace`. Sin cambios en contratos `bibliotecario-datos` v0.1.0.
- Evidencia técnica:
  - `py_compile`, `node --check`, `docker compose config --quiet` y pruebas de adaptadores con mocks (`ADAPTER_CHECKS_OK`): éxito Gemini, cascada 429→segunda clave, DeepSeek, timeout, clave faltante, Groq y timeout STT.
  - Texto real con Gemini: `trace_id = cd327881-4151-478e-8bd7-dfb3554f7084`, respuesta *«Conexión LLM verificada»*.
  - Audio real con Groq + Gemini: `trace_id = 3ae6b8ce-c043-47e1-9b4c-bbca7826543f`, transcripción *«Hola, esta es una prueba de audio para el Wichat local.»* y respuesta real. La palabra *Wichat* es una imprecisión normal de STT, no un fallo del flujo.
  - Error de red real/controlado: `trace_id = 7e61892a-7659-4708-9cd2-fbbef88192e4`, `LLM_NETWORK_ERROR`, `reply_text: null`, traza `failed` y log `ERROR`.
  - Timeout real con `LLM_TIMEOUT_SECONDS=0.5`: `trace_id = 58b787af-2099-43ee-81ff-bafc366eb97c`, `LLM_TIMEOUT`, `duration_ms = 728`, traza `failed` y log `ERROR`.
  - Navegador con proveedores reales (escritorio 1280 px): texto y audio completaron, 4/5 etapas reales, 0 errores de consola y 0 peticiones fallidas. Móvil 390 px: sin desbordamiento horizontal; la única petición abortada fue el SSE anterior a la recarga controlada.
- Aprendizajes:
  - La cascada debe ser visible: si se rota una clave, el mapa muestra el intento fallido y el exitoso; no se reemplaza el fallo por una animación de éxito.
  - El audio encaja mejor como otro modo del mismo recorrido vertical que como un proyecto separado, pero OCR sigue fuera para no inflar el microobjetivo.
  - Los nombres de variables importan: `DEEPSEEK_API_KEY` estaba vacía aunque César creía haber dejado todas las APIs. El diagnóstico se hizo sin mostrar valores; solo se comprobó presencia/longitud de variables.
- Qué queda fuera: DeepSeek real (pendiente de clave), cierre formal del Hito 4, OCR, reintentos automáticos adicionales, persistencia de conversaciones/audio (Hito 6), conocimiento de ActivaQR (Hito 5), canales reales y producción.
- Evidencia documental: `SESION-2026-12-26-08.md`, `ADR-020`, `docs/operacion/ENTORNO-LOCAL.md`.
- Estado: **Validado funcionalmente por César y cerrado (2026-12-26)** — César confirmó *"Perfecto esta probado"*. Se cierra 4.1 en el alcance de texto/audio/STT/LLM/errores/timeouts. Posteriormente, por instrucción de César (*"Por el momento dejemos sin deepseek cierra"*), el **Hito 4 queda cerrado con DeepSeek diferido** (`ADR-021` / `EVO-023`) y el proyecto avanza al Hito 5.

### EVO-023 — Cierre del Hito 4 sin bloquearse por DeepSeek y paso al conocimiento autorizado
- Producto: ActivaQR — Contacto Digital.
- Módulo: gobierno de avance y proveedores (Hito 4 → Hito 5).
- Origen y fecha: instrucción de César de dejar DeepSeek por el momento, cerrar y continuar 5.1 en otro chat (2026-12-26).
- Cambio de secuencia: se había propuesto 4.2 para verificar DeepSeek como proveedor principal y luego cerrar el Hito 4. César decidió **no esperar**: se cierra el Hito 4 con Gemini/Groq y se difiere DeepSeek.
- Qué se rescata: el adaptador DeepSeek queda implementado y la configuración preparada; no se borra ni se descarta. Se retoma cuando César lo solicite.
- Qué se descarta como bloqueo: exigir la verificación de todos los proveedores antes de avanzar. La aceptación del Hito 4 se cumple con un recorrido real, evidencia y fallos honestos; la deuda de DeepSeek queda explícita, no oculta.
- Decisión: `ADR-021`.
- Aprendizaje para la fábrica: un proveedor alternativo sin credencial no debe frenar un hito si el alcance funcional está validado; la salvedad debe quedar registrada para no confundir "implementado" con "verificado" y para retomarla antes de producción.
- Estado: **Aprobado por César (2026-12-26). Hito 4 cerrado; Hito 5 / 5.1 pendiente de definición y aprobación en el nuevo chat.**

### EVO-024 — Primera respuesta grounded: fuente identificable y negativa honesta
- Producto: ActivaQR — Contacto Digital.
- Módulo: conocimiento autorizado, redacción y observabilidad (Hito 5, Microobjetivo 5.1).
- Origen y fecha: instrucción de César de iniciar 5.1 usando `ActivaQR_Expediente_y_FAQ_2026-12-26.md` (2026-12-26).
- Propuesta: cargar una fotografía local del expediente bajo `products/activaqr/contacto-digital/knowledge/`, usando únicamente Parte III (110 FAQ). El backend selecciona por significado una FAQ o declara ausencia de fuente; solo entonces Gemini redacta con ese texto autorizado. La fuente visible y `source_refs` nacen de la entrada cargada, no de una cita inventada por el LLM.
- Comportamiento de seguridad: una FAQ marcada `[VALIDAR]`/`[PILOTO]` no se usa para prometer el dato pendiente; se ofrece confirmación humana. Si no hay fuente, no se llama al redactor para inventar una respuesta factual. La etapa real `knowledge.consulted` distingue `succeeded`, `waiting_human` y `skipped`; los fallos técnicos siguen siendo `failed`.
- Límites: sin tablas nuevas ni `knowledge_entry`, sin videos, sin OCR, sin extracción de ficha, sin persistencia de texto/audio/transcripción/respuesta (Hito 6) y sin canales reales. No cambia `ADR-020`/`ADR-021` ni activa DeepSeek.
- Ajuste solicitado por César al aprobar (2026-12-26): ver el recorrido como **pipeline de pasos clicables**, con el resultado real de cada componente, para identificar dónde falló la ejecución. Criterio del Orquestador: el widget es el panel de observación y diagnóstico del hito, pero no un laboratorio de prompts; pulir prompts exige casos de prueba fijos, versionado y comparación (Hito 7 o microobjetivo posterior). En 5.1 no existen aún componentes separados llamados orquestador o razonador: el pipeline mostrará solo las etapas reales `input.*`, `knowledge.consulted` (resultado estructurado de selección/fuente), `llm.completion` y `system_log`; no se fabricarán nodos (`ADR-004`).
- Implementación (2026-12-26): `apps/api/app/knowledge.py` carga exactamente 110 FAQ y excluye notas internas de la respuesta pública; `apps/api/app/llm.py` incorpora llamada genérica con prompt especializado; `main.py` persiste la etapa real y devuelve estado/fuente al widget. `source_refs` incluye documento, versión, Parte III, FAQ, sección y SHA-256 de la fotografía (`93703bf045385e07672f6d35368fa92aaed48e6f45118a606681ea40321f67cf`). En casos `[VALIDAR]`/`[PILOTO]` el log usa `VALIDATION_PENDING_ITEM_BLOCKED`; sin fuente no se llama al redactor.
- Verificaciones técnicas: `py_compile`, `node --check`, `HITO5_KNOWLEDGE_CHECKS_OK`, `ADAPTER_CHECKS_OK` y Compose válido. Navegador escritorio/móvil: 0 errores de consola, 0 peticiones fallidas y `scrollWidth = 390` en 390 px. Evidencia real: texto FAQ 048 `0a21d2f7-2937-45b7-bec3-a596c2215faf`; bloqueado `10c803ce-a208-45db-ab60-7d75ffeec44d`; sin fuente `246f7b12-e06a-4817-956b-e6578b698fad`; audio Groq + FAQ 048 `e8a91cf5-2e0a-405b-a990-df0c3db0705a`. Pendiente de comprobar por César: validación funcional personal.
- Evidencia documental: `SESION-2026-12-26-09.md` §8-10 (lectura completa del expediente, criterio de pipeline, archivos, pruebas manuales, evidencia y validación de César).
- Validación y aprendizaje: César validó 5.1 (*"si eso era la prueba la valido"*) y precisó que el sistema responde a lo que encuentra en la fuente, pero no a lo que exige razonamiento adicional. Se acepta ese límite como frontera de 5.1: recuperación/respuesta grounded y observación real ya validadas; razonamiento multi-intención, combinación de información y ambigüedad quedan para microobjetivos posteriores del Hito 5. No se inicia ninguno automáticamente.
- Estado: **Validado funcionalmente por César y cerrado (2026-12-26). Hito 5 continúa; siguiente microobjetivo por definir/aprobar.**

### EVO-025 — Razonador mínimo para dos intenciones con fuentes independientes
- Producto: ActivaQR — Contacto Digital.
- Módulo: razonamiento acotado y observabilidad (Hito 5, Microobjetivo 5.2).
- Origen y fecha: instrucción de César de continuar Hito 5 tras señalar que 5.1 no cubre lo que implica razonamiento adicional (2026-12-26).
- Propuesta: un razonador mínimo separa como máximo dos intenciones de un mismo mensaje y valida una FAQ por intención. La respuesta atiende ambas partes con sus fuentes; si una está bloqueada o sin fuente, se responde la parte autorizada y se declara honestamente la otra. No se presenta como razonamiento general.
- Observabilidad: etapa real `reasoning.completed` con resumen estructurado (intenciones, FAQ propuestas, resultado por intención y fuentes validadas), sin chain-of-thought; luego `knowledge.consulted` y `llm.completion` reales.
- Límites: sin extracción/actualización de ficha, más de dos intenciones, razonamiento abierto fuera del catálogo, memoria, videos, OCR, canales reales, producción ni tablas nuevas.
- Aclaración arquitectónica: 5.1 no usa embeddings; un selector LLM recibe el catálogo textual de preguntas y devuelve un ID o `null`, y otro llamado redacta. El `no_match` de una pregunta con dos temas es esperado porque el prompt de 5.1 rechaza consultas mixtas. Para 5.2, empresa/producto ya vienen resueltos por la conexión de entrada (`ADR-015`), no por un clasificador LLM; el primer llamado será el razonador de intención (máximo dos intenciones/FAQ candidatas), luego validación determinística de fuentes y finalmente redacción. El orquestador será código de `main.py`; no se construye un orquestador multi-empresa/multicanal.
- Decisión de proveedor: César aprueba Gemini para 5.2. Se evalúa TypeSafe/Jev como candidato para módulos de clasificación/enrutamiento/validación, no como redactor ni STT. Queda pendiente comparar calidad, latencia, costo, confianza, privacidad y madurez antes de cualquier ADR; la meta es optimizar sin degradar calidad.
- Implementación: `ReasoningIntent`/`ReasoningResult`, parser estricto de planes JSON, `reason_and_consult`, `generate_reasoned_answer`, etapa `reasoning.completed` con salida estructurada y `knowledge.consulted` por intención. El widget muestra múltiples fuentes/intenciones y estados parciales. Sin migración ni tablas nuevas.
- Evidencia técnica: dos intenciones `e601211b-5924-447a-a4bc-4c7ba9f798b0`; parcial `[VALIDAR]` `0bf86b4f-9341-4e51-bb52-502bf113e873`; una intención `6ffd8a6e-1037-41e4-a7aa-9dd79bb3fe3d`; sin fuente `f698b3f8-872d-4c9f-b683-4b6c79302c3e`; audio `4823174c-e406-4b17-97da-98e13395813c`; cascada real de razonador `9ccc810e-b76b-4764-8e9d-4b8b41c7e862`. Checks: `HITO5_REASONING_CHECKS_OK`, `HITO5_KNOWLEDGE_CHECKS_OK`, `ADAPTER_CHECKS_OK`, navegador escritorio/móvil sin errores ni desbordamiento.
- Reorganización visual pedida por César antes de validar 5.2: la ventana del widget se dividió en 4 pestañas de toda la ventana (`Probar`, `Respuesta`, `Pipeline`, `Línea de tiempo`); al enviar se abre `Respuesta`, donde se lee primero el texto de la respuesta, luego las tarjetas de fuentes/intenciones y después la explicación y la ayuda DBeaver. En el detalle de etapa (`Razonamiento de la consulta` / `Respuesta del LLM`) las intenciones y fuentes van arriba de ids, tokens y fechas. Historial y línea de tiempo abren `Pipeline`. Se mantuvo la honestidad: trazas antiguas sin comprobante en memoria muestran el aviso de que texto/mensaje no se guardan (Hito 6) y el intento fallido del LLM se conserva visible. Sin cambios de backend, BD, prompts ni contratos; solo `apps/widget/` y `tmp/browser_hito5_tabs.mjs`.
- Evidencia de la reorganización: navegador escritorio/móvil con 0 errores de consola y 0 peticiones fallidas; `scrollWidth = 390` en 390 px; pestañas en 2×2 en móvil; dos intenciones `e5ce8157-802c-4437-a917-7f6b6550147b`; parcial `0003ec94-1add-4295-b4ff-1390ebf78c27`; historial `169f868a-4aa0-4087-a25b-39d6b968cfe8`.
- Validación: César revisó el widget reorganizado y confirmó *«cerrado el 5.2, continuemos»* (2026-12-26).
- Estado: **Validado funcionalmente por César y cerrado (2026-12-26). Hito 5 continúa; 5.3 propuesto, sin código hasta aprobación.**


### EVO-026 — Extracción de ficha con evidencia literal en el mismo mensaje
- Producto: ActivaQR — Contacto Digital.
- Módulo: extracción de ficha, widget y observabilidad (Hito 5, Microobjetivo 5.3).
- Origen y fecha: aprobación de César de 5.3 (2026-12-26) con tres condiciones: mostrar la ficha en el widget, usar como referencia el esquema/reglas de `CHATBOT-CONTACTO-DIGITAL-TODO.md` y listar preguntas para Abel.
- Guía de integración: 884 líneas, dic-2026, plan `digital`; campos mínimos (`tipo_perfil`, nombres+apellidos o `nombre_negocio`, WhatsApp, email), recomendados/opcionales (profesión, empresa, bio, productos/servicios, dirección, etiquetas, web, Google Business, redes, foto), reglas de formato y precio base USD 35 + IVA 15%. Endpoints reales: `orders/bot-create` canónico (header `x-admin-key`), auxiliares `upload`, `generate-tags`, `send-vcard`, `validate-seller`, `external/vcard`, `external/registros`; trampas: legacy `/api/webhook/chatbot-register` con `plan="contacto"`, `/api/bridge/register-lead` apagado, cambios sin commitear en `vcard/register` (BOM/finales de línea), `action:"existing"` omite `edit_code`, `slug` único, `foto_url` pública, `send_email` solo con `pagado`. Se usa solo como referencia interna de esquema/formato; no enriquece la FAQ autorizada ni se invoca desde local.
- Discrepancias registradas (no resueltas): FAQ 052 incluye «qué haces» y la guía deja `profesion` opcional (implementado como recomendado); FAQ 053 mantiene métodos/procedimientos `[VALIDAR]` y el bot pide confirmación humana, mientras la guía detalla transferencia/PayPal USD 40.25 (`4025`) y PayPhone USD 42.50 (`4250`, comisión 5.6%).
- Implementación:
  1. Llamada LLM separada `dossier_extractor` (`DOSSIER_PROMPT_VERSION = "5.3.0-dossier"`) para no alterar el parser/regresión de 5.2 (`PROMPT_VERSION = "5.2.0"`).
  2. Catálogo de 21 campos con grupo mínimo/recomendado/opcional y `required_for`; estados `presente`/`omitido`/`pendiente`. El backend exige evidencia literal normalizada (sin acentos/mayúsculas) y valida que el valor propuesto se derive de la evidencia; una omisión exige señal explícita («no tengo», «omitir», «sin», etc.). Los rechazos quedan `pendiente` y se cuentan en `evidence_rejected_count`.
  3. Normalización de WhatsApp ecuatoriano a `+593 ...`, email con `@`/dominio, URLs con `https://`, usuario social a URL de perfil y etiquetas separadas por comas; formatos dudosos quedan `revisar`.
  4. Resumen con conteos, perfil, claves requeridas, faltantes y `minimum_status` (`completo`/`incompleto`); resultados `extracted`/`empty`/`failed`.
  5. `main.py`: campos `dossier_*` en la respuesta en memoria; etapa real `dossier.extracted` por intento en `execution_trace` con solo nombre/etiqueta/grupo/requerido/estado/formato y conteos. Los valores y la evidencia literal nunca se guardan en PostgreSQL. Fallo de extracción: la respuesta sigue siendo `201` y el log es `WARNING`/`INTERNAL_ERROR` con mensaje específico (el contrato solo permite `gate_error_code` en WARNING+; no se modificó el contrato).
  6. Widget: tarjeta «Ficha detectada en este mensaje» en `Respuesta` (después de fuentes e intenciones) con valores y evidencia solo en pantalla; vista guardada tras recargar sin valores («SIN VALORES GUARDADOS»); nodo `Extracción de ficha` en Pipeline y Línea de tiempo.
- Aprendizajes:
  - La extracción estructurada necesita verificación determinística de evidencia literal; el LLM propone y el backend acepta o degrada a `pendiente`.
  - Un fallo en una etapa paralela de extracción no debe tumbar la respuesta principal; la extracción es un enriquecimiento observable, no un bloqueo.
  - Las reglas del contrato de logs condicionan el código: en `WARNING+` solo se admiten códigos de `gate_error_code`; el detalle específico va en el mensaje.
  - El prompt de `tipo_perfil` necesitó ejemplos explícitos («mi negocio», «persona particular»); sin ellos el modelo omitía el perfil aunque el mensaje lo dijera.
- Límites: sin migración/tablas nuevas, sin persistencia de valores/evidencia, sin memoria entre mensajes (Hito 6), sin pedido/pago/correo/WhatsApp, sin canales reales y sin usar la guía como conocimiento público. DeepSeek sigue diferido; Gemini es el proveedor activo.
- Evidencia técnica:
  - Checks: `HITO5_DOSSIER_CHECKS_OK`, `HITO5_REASONING_CHECKS_OK`, `HITO5_KNOWLEDGE_CHECKS_OK`, `ADAPTER_CHECKS_OK`, `PY_COMPILE_OK`, `NODE_CHECK_OK`, `COMPOSE_CONFIG_OK`.
  - API real: negocio completo `b437c359-833d-4290-8ebe-6b520775975c` (4 presentes, 1 omitido, 16 pendientes, mínimo completo); persona `5e2429e6-2e9e-4959-9ecc-59ebef72b34e` (6 presentes, 1 omitido, Instagram normalizado); vacío `d1066c9f-4abd-4f0e-8887-34311c7ab092` (21 pendientes, respuesta parcial). Sin valores/evidencia en `GET /api/v1/local/traces/{id}`.
  - Navegador: `01148795-ab6a-466c-8318-3aeb34e08589` (negocio en vivo), `921214a2-973b-46b6-a839-d650eb69904f` (sin datos), `fe6d3f22-dcd0-4a92-b9fc-554745e30dc1` (primera pasada); 0 errores de consola, móvil 390 px sin desbordamiento; vista guardada con 0 valores/evidencia visibles.
- Preguntas para Abel: `docs/operacion/PREGUNTAS-ABEL-CONTACTO-DIGITAL.md` (20 preguntas priorizadas; borrador no enviado).
- Evidencia documental: `SESION-2026-12-26-10.md` §13, `docs/operacion/ENTORNO-LOCAL.md`, `docs/operacion/PREGUNTAS-ABEL-CONTACTO-DIGITAL.md`, capturas `tmp/hito5_dossier_*.png`.
- Estado previo: **Implementado y verificado técnicamente (2026-12-26); pendiente de validación funcional de César.**
- Validación funcional (2026-12-26): César revisó el resultado y confirmó *«está excelente el 5,3 … avancemos al siguiente»*. Se cierra 5.3 con las evidencias de §13. La mejora de métodos de pago detectada en la revisión pasa a `EVO-027`; no se reabre este microobjetivo.
- Estado: **Validado funcionalmente por César y cerrado (2026-12-26).**

### EVO-027 — Una respuesta bloqueada también debe ser útil, no repetir la etiqueta
- Producto: ActivaQR — Contacto Digital.
- Módulo: conocimiento autorizado, redacción de incertidumbre y calidad de respuesta (Hito 5, Microobjetivo 5.4 propuesto).
- Origen y fecha: revisión funcional de César tras validar 5.3 (2026-12-26). Al preguntar «¿Qué métodos de pago aceptan?», el widget recuperó FAQ 053 y respondió «La consulta sobre métodos de pago requiere confirmación humana». César pidió que el siguiente microobjetivo incluyera esta corrección y evaluara si ampliar el RAG o la pregunta.
- Diagnóstico:
  1. **Recuperación:** no hay evidencia de fallo; la FAQ 053 sí fue seleccionada. El selector semántico y la trazabilidad funcionaron.
  2. **Conocimiento:** la FAQ 053 tiene respuesta prudente y `[VALIDAR]` para métodos aceptados (PayPhone, transferencia u otros), tarjetas, procedimientos y monedas. El `waiting_human` es correcto mientras no exista condición aprobada (`ADR-018`).
  3. **Redacción:** el prompt de `generate_reasoned_answer` (`knowledge.py`, líneas 848-856) ordena «menciona su etiqueta y que requieren confirmación humana». Esa instrucción produce una respuesta técnica y repetitiva. La mejora segura es explicar qué falta y ofrecer revisión humana, sin mencionar etiquetas/estados internos.
  4. **Fuente pública:** la guía `CHATBOT-CONTACTO-DIGITAL-TODO.md` menciona transferencia/PayPal USD 40.25 (`4025`) y PayPhone USD 42.50 (`4250`), pero es referencia interna de integración. No se puede promover a respuesta pública sin aprobación explícita y actualización/versionado de la fuente autorizada.
- Decisión de diseño propuesta (no aprobada aún): separar «ampliar conocimiento» de «mejorar redacción». Si César aprueba métodos/condiciones/totales, actualizar o versionar FAQ 053 con procedencia y fecha; si no, mantener el bloqueo y cambiar solo la redacción del escalamiento. No cambiar embeddings ni arquitectura RAG sin evidencia de fallo de recuperación.
- Ejemplo de respuesta segura para el caso aún no autorizado: «Todavía no tengo confirmados los métodos de pago habilitados. Para no darte información incorrecta, una persona del equipo debe confirmarte las opciones vigentes y el total antes de pagar.»
- Límites: sin desbloquear FAQ 053 por cuenta propia, sin inventar métodos/precios/comisiones/enlaces, sin cambios de proveedor, migraciones, contratos, persistencia, canales, pedidos/pagos/correos ni Hito 6.
- Evidencia: reporte de César en `SESION-2026-12-26-10.md` §14; FAQ 053 líneas 399-403; prompt `knowledge.py` líneas 848-856. No se ejecutó una nueva prueba en vivo en este bloque.
- Prompt de arranque: `tmp/PROMPT-INICIO-5.4.md`.
- Estado: **5.4 propuesto; pendiente de aprobación explícita de César en el nuevo chat. Sin código.**
- Ampliación documental (SESION-2026-12-26-11.md). Abel identifica el catálogo 2026-12-v1 y el commit 0c8c6cf. Su respuesta 4 respalda los importes de la guía y deja explícitamente a César la aprobación del texto. Distinguir en futuras revisiones lo programado, lo desplegado y lo autorizado al cliente. Sigue pendiente A/B.
- César aprobó A. Se conserva el expediente original y solo cambia la entrada 053 de las 110 interpretadas en v2. El razonador recibe el alcance autorizado para distinguir los métodos concretos de opciones no documentadas. Ocho casos reales de API local pasaron sin cambiar la arquitectura de recuperación. Estado de 5.4 implementado y verificado, pendiente de prueba personal. Sesión 11.
- Cierre de EVO-027. César probó el resultado y validó 5.4 el 26 de diciembre de 2026.

### EVO-028 — Empezar con lo básico y editar después
- Hito 5, Contacto Digital, 26 de diciembre de 2026. César aclaró que se puede completar la ficha posteriormente. Se corrigió la exigencia implícita de profesión en 052 sin volver a programar el extractor que ya la consideraba recomendada. 038 y 055 explican el uso privado del enlace y la clave.
- Aprendizaje de 5.5. Explicar cómo se entrega el contacto no permite confirmar si un pago llegó. Tras la clasificación incorrecta de una consulta individual como 055 se ajustó el razonador. Evidencia y límites en SESION-2026-12-26-11.md. Pendiente de validación personal.
- Iteración de EVO-028. César probó sin problema las dos primeras consultas, aclaró los dos QR y reportó «Sin FAQ» en la transferencia. El razonador anterior exigía null para todo pago individual. La 111 separa el procedimiento que se puede explicar de la acreditación que requiere al equipo. Se conserva waiting_human, con texto público específico. La 055 describe ambos QR y la 057 reserva formatos y servicios físicos. Se detectó además comisión mal atribuida en una respuesta de 053 y se reforzó su redacción.
- Cierre de EVO-028 y 5.5 por instrucción expresa de César el 26 de diciembre de 2026. El contexto y las ambigüedades pasan al próximo chat (5.6).

### EVO-029 — Corregir un campo sin perder los demás (propuesta, sesión 12)
- El extractor actual evalúa un mensaje. Un campo ausente en el turno nuevo puede estar ya informado. Se propone distinguir la mención de otra dirección de una instrucción para sustituir la anterior y resolver «el segundo» con las opciones de la pregunta activa.

- EVO-029, giro de prioridad por indicación de César. Evaluar primero aperturas independientes. Casos 26, 36 y 37 convergen en 048 pese a objetos distintos. El 10 pierde el PDF al reformular. 12 de 26 coincidencias requieren corregir la ruta según revisión propuesta. Separar destinatario, necesidad y acción antes de seleccionar fuentes. La ficha temporal continúa sin acuerdo.

- EVO-029. Las 37 respuestas corresponden al flujo que siempre entrega el catálogo. No califican un intérprete previo inexistente. Astra 21 y 22 distinguen destinatario, necesidad y origen. En el ensayo inicial se perdió la oportunidad PDF. Al priorizar el proceso externo se recuperó, pero en una imprenta la paráfrasis invirtió los actores. Se ensaya conservar evidencia literal. Para ingeniería inversa separar alcance e identificación del producto, interpretación común y configuración temporal del responsable por ruta.

- EVO-029, segundo turno. Conservar citas literales evita reformulaciones erróneas pero una respuesta breve depende de la pregunta real de Alejandra. Propuesta para la fábrica: separar interpretación por turno, información que falta, redacción y destino de la acción. Una ruta previa no determina el próximo turno.

- EVO-029. La misma evidencia que resuelve una respuesta breve permite a César retomar un problema en palabras del cliente antes de proponer un trato. Distinguir lenguaje libre de eventos inequívocos y separar interpretación, ficha y control de envío. Evitar dar por confirmado el impacto sugerido por Alejandra.

- EVO-029. La ruta correcta puede llevar a una FAQ imprecisa. Ante «Cotizaciones» el contexto distingue automatizar de guardar contacto. Se agregó confirmación de uso para orientar el selector y se limitó 048 a su contenido tras detectar entrega sin fuente. Evidencias en sesión 12.

- EVO-029. El entusiasmo y el origen declarado aportan contexto sin constituir una petición. Se agrega la ruta social. Un mensaje con solicitud conserva la ruta de negocio. Evitar fijar temperamento por un saludo.

- EVO-029. Las seis rutas no bastan si se invierten comprador y prestador o se presupone que toda dirección pertenece a una ficha. El contexto del producto identifica el canal, pero no acredita destinatario, compromiso ni operación. Separar estos criterios del estilo de respuesta.

- EVO-029. La identidad y los límites del negocio deben estar disponibles al interpretar antes de consultar FAQ. Separar identidad de Alejandra, alcance específico, instrucciones de decisión, ejemplos de contraste y contrato de salida. La ruta de atención directa evita forzar toda gestión en producto, proveedor o tercero. Hipótesis pendiente de prueba con DeepSeek.

- EVO-029. Una respuesta de respaldo por salida estructurada inválida no demuestra incomprensión del lenguaje. Distinguir transporte, validación del plan y calidad comercial.

- EVO-029. El diagrama hacía pasar todas las rutas por el redactor. El código combina preguntas generadas y textos fijos en la decisión. Se propone distinguir motivo, siguiente acción y forma de comunicación. Recuperar EVO-025 al evaluar Jev.

- EVO-029. «Resolver solo» se refiere al flujo posterior. La clasificación termina al elegir la ruta. Separar la aclaración para decidir destino de la pregunta para completar una oportunidad ya identificada. Criterio propuesto para la fábrica: abrir una rama si cambia el trabajo necesario, las fuentes, permisos o responsable.

- EVO-029 continúa abierta. El relevo distingue la etiqueta por mensaje, el estado del proceso y las oportunidades abiertas como conceptos a discutir.

### EVO-030 — Cinco salidas por gestión solicitada (propuesta, sesión 13)

César replantea las diez rutas tentativas para separar el trabajo de cada área. Se conserva la lectura contextual por turno. Comercial identifica el producto. Dos flujos pueden compartir redactor y una salida breve puede cubrir saludo o aclaración de destino. Pendiente acordar límites con ejemplos.
- EVO-030. Cada salida tiene flujo propio. El flujo determina la gestión y el redactor formula la respuesta. Se recuperan las reglas de redacción comercial de una y varias intenciones. RA sirve a dos flujos con tareas distintas.
- EVO-030. RC v1 presupone Contacto Digital. Falta el descubrimiento comercial de empresa. Se propone distinguir área conocida de producto desconocido, sin duplicar rutas.
- EVO-030. Separar confianza de ruta y producto. El conjunto anterior está concentrado en comercial. Se añaden controles independientes de contexto, soporte y seguimiento.
- EVO-030. Dos Choice permiten observar por separado la ambigüedad de área y producto. La vista debe conservar cada distribución y la confianza propia. La empresa llega identificada y el producto local no debe sesgar el experimento.
- EVO-030. El informe previo debe preservar lo necesario para interpretar referencias sin perpetuar el tema anterior. Separar dos necesidades de una misma área de dos rutas. Limitar las respuestas sociales sin bloquear nuevas consultas.
- EVO-030. El destinatario, sentido de la oferta y solicitud de decisión humana distinguen invitación, cita, compra y proveedor. La evaluación paralela exige instrucciones independientes. La pertinencia de una respuesta se decide después.
- EVO-030. Vincular el catálogo de preguntas con la salida de Jev permite preparar una ficha de interpretación temporal. Separar necesidades del negocio de tareas de fidelización propias y medir el costo marginal de las preguntas.
- EVO-030. El límite de contacto evitó perder una baja en el caso 63 aunque falló el flujo. Problema no cambió tareas al acertar soporte de base. Medir por separado acierto, contribución en política y resultado comercial. No retirar por falta de cambios en una muestra pequeña.
- EVO-030. Distinguir qué área debe atender de qué pregunta conviene hacer. En el caso TikTok la aclaración indicada por el sistema no implica que haya elegido Directo. Diferenciar confianza y probabilidades en la lectura del panel.
- EVO-030. Una predicción correcta puede conducir a una tarea genérica (halago). El archivo de un profesional no acredita Business. Tres errores previos de agenda ante precio refuerzan la necesidad de revisar la pregunta independientemente de la decisión.
- EVO-030 · Sesión 14. En lab-1 Agenda se usa en Administración. Corregir Agenda por sí sola no cambia la tarea Comercial del archivo del médico.
- Sesión 14. EVO-030. Los ejemplos de evaluación y correcciones locales no se envían como demostraciones. Encaje carece de definiciones concretas en sus alternativas.
- Sesión 14. EVO-030. El contexto añade 1491 tokens por mensaje. Cambian 30 de 104 opciones pero ningún flujo entre pares. Más confianza puede acompañar inferencias sin confirmar.
- Sesión 14. EVO-030. La dimensión de una institución puede justificar revisión aunque la cantidad de unidades siga abierta y nadie pida hablar con una persona.
- Sesión 14. EVO-030. Una referencia errónea afecta la medición. Las correcciones no se convierten automáticamente en instrucciones. Distinguir propósito de la consulta, producto e intervención interna.
- Sesión 14. EVO-030. Separar la evaluación de Flujo comercial de la identificación del producto. Reinicio visible por corte de eventos sin alterar la referencia histórica.
- Sesión 15. Propuesta para distinguir la dificultad que motiva una compra de la ayuda para operar un servicio vigente. Sin medir.
- Sesión 15. La escala de la empresa puede ameritar revisión de César aunque se pida una sola unidad. La confianza de Flujo mide otra cosa.
- Sesión 15. El original reconoció la intención implícita del taller. Conservar como comparación, sin atribuirlo al borrador.
- Sesión 15. La variante P01 se superpone al original sin cambiar la referencia. El costo entre 26 preguntas sin ADN y una con ADN no aísla el efecto del contexto.
- Sesión 15. Jev distingue confianza de probabilidad por alternativa. Revisar si confunde disponibilidad del servicio con intención de compra en letreros y adhesivos.
- Sesión 15. Retirada la hipótesis de cuatro Comerciales. Directo puede coexistir con una oportunidad por explorar. Distinguir impresión y posible utilidad del contacto digital.
- Sesión 15. El destinatario de la compra distingue contratación institucional y uso individual. El objetivo implícito del restaurante permite explorar sin dar por contratado un servicio.
- Sesión 15. El hospital y el médico se distinguen. Posible confusión entre problema operativo propio y soporte de ActivaQR en Zamora. Resultado exploratorio.
- Sesión 15. La condición de cliente no basta para Soporte. Identificar quién consulta, quién sufre el problema y quién decide. Un intermediario puede revelar una necesidad institucional.
- Sesión 15. Distinguir criterios de negocio consensuados en ADN de ejemplos recientes compatibles enviados en cada prueba. Repetir un ejemplo conocido no mide generalización.
- Sesión 15. César propone probar primero una pregunta por módulo y ampliar la instrucción antes de añadir preguntas. Reservar extracción de ficha a otros razonadores.
- Sesión 16. César propone un inicio común y ponderar la historia por tiempo y continuidad. Distinguir la necesidad de ayuda del diagnóstico técnico evita enumerar causas en Jev. Falta validar con cambios de tema y reanudaciones.
- Sesión 16. Para la futura skill, incluir en cada pregunta una ambigüedad propia y contrastar el mismo mensaje en contextos distintos. Una consulta general sin antecedente de compra se atiende como información comercial.
- Sesión 16. El vendedor puede requerir soporte y revelar a la vez una oportunidad estratégica. Distinguir una consulta de procedimiento de una solicitud de excepción comercial.
- Sesión 16. La acción conjunta acertó en la clínica con distinta confianza por pregunta. Revisar si la cotización vía vendedor debe marcar también Comercial. Los criterios antiguos no son etiquetas válidas para medir las nuevas preguntas.
- Sesión 16. Distinguir respuesta principal y segunda aceptable del resultado único de Jev. Consulta de descuento frente a autorización de excepción requiere criterio humano.
- Sesión 16. Separar criterio por módulo, destino final y tono de la respuesta. La opción No aplica solo descarta un módulo.
- Sesión 16. La decisión esperada y los errores de clasificación son señales diferentes. Solo se reutilizan como negativos los errores explícitos compatibles de la nueva ronda.
- Sesión 16. Distinguir el destino de la consulta del motivo específico que eligió cada módulo.
- Sesión 16. Separar el cierre del laboratorio de la calibración continua. El destino puede coincidir aunque haya etiquetas negativas contradictorias en módulos sin participación.
- EVO-031 · Sesión 17. Hipótesis metodológica para revisar. Mantener el mensaje y variar un antecedente revela qué evidencia decide. Distinguir un límite mal explicado, un dato ausente y dos decisiones que pueden coexistir antes de ampliar el cuestionario.
- EVO-032 · Sesión 17. Extraer criterios de los errores históricos sin repetir la secuencia de ensayos. Investigar casos y excepciones antes de proponer módulos. La ausencia de conversaciones no descarta una compra fuera del chat. Zamora tiene corrección textual, sin repetición equivalente localizada.
- EVO-033 · Cierre de sesión 17. César quiere aprender del recorrido Comercial antes de sistematizar la fábrica. La cantidad de preguntas de Jev no fija la cantidad de flujos.
- EVO-034 · Rectificación. Astra convirtió una prioridad empresarial en una instrucción de avance y ubicó anticipadamente la recuperación de expedientes en 5.6.1. Verificar alcance, dependencia y validación antes de redactar cada relevo. Usar Comercial para seleccionar casos compatibles con el microobjetivo abierto.
- EVO-035 · Sesión 18. Decir «integrar Jev» sin precisar dónde oculta el trabajo ya realizado. Distinguir el laboratorio conectado al backend local del uso automático de su clasificación en el chat. La instrucción temporal ya existe y su efecto en la conversación completa sigue sin validar.
- EVO-036 · Las cinco acciones del diagrama anterior pueden ocurrir dentro de los flujos. Separar la selección del flujo de la resolución y de la única respuesta visible.
- EVO-037 · Separar la elección de Jev de las alternativas que recibe el LLM y de la segunda respuesta aceptable en revisión humana. El tiempo pesa junto al tema y las referencias.
- EVO-038 · Para revisar continuidad hay que mostrar cómo el informe elaborado al cierre y el siguiente mensaje vuelven por separado a la interpretación.
- EVO-039 · El antecedente Make de César permite separar la actualización por turno de la plantilla del negocio. Gato y Proyecto predeterminado muestran por qué verificar qué se entrega realmente al siguiente turno y distinguir borrador de respuesta visible. Comparar actualización y reconstrucción antes de elegir.
- EVO-040 · H01, propuesta. Un resumen temático idéntico admite dos lecturas de «Lo segundo». Conservar la pregunta literal en orden permite distinguirlas. Con un único intercambio no se puede elegir entre actualización y reconstrucción.
- EVO-041 · H01. César recuerda EVO-013. Distinguir el registro íntegro de la selección para el siguiente turno y la ejecución al cierre de la consulta al inicio. Para parafrasear, mantener la cita original vinculada al turno. Resultado conjunto con propuestas de ficha en discusión.
- EVO-042 · Sesión 22. Separar orden de diseño y orden de ejecución. Primero comprobar qué antecedente está disponible. Evaluar la interpretación después. El laboratorio actual agrupa ficha, etiquetas e informe y advierte que el historial no se envía automáticamente.
- EVO-043 · Sesión 23. El contraste estático permite revisar campos, pero no acredita la recuperación entre turnos. César pide planificar una entrega integrada para probar personalmente. La API crea una conversación por ejecución y anuncia la traza al terminar. Se propone identidad estable, confirmación de visualización y eventos por etapa. Sin aprobación del nuevo reparto de hitos.
- EVO-044 · Sesión 23. Un acierto de «Lo segundo» puede provenir del historial reenviado por el navegador. Para comprobar memoria local, comparar el envío sin historial, la lectura independiente de PostgreSQL y las entradas efectivas de Jev y razonador. Distinguir selección de referencia y fidelidad comercial. En v4 la 048 da el precio base, la 052 los requisitos y la 053 los medios y totales. Propuesta sin ejecución.
- EVO-045 · Sesión 24. El contrato admite el original pero la recepción actual registra solo metadatos. La lectura de contexto v0.1.0 restringe las entidades devueltas. Verificar ambos contratos y separar evidencia del mensaje nuevo de la cita anterior que resuelve la referencia. Hallazgo estático, pendiente de ejecución.
- EVO-046 · Sesión 24. La serialización con FOR UPDATE requería privilegios sobre una tabla inmutable. Se corrigió con bloqueo transaccional por conversación sin ampliar permisos. Separar mensajes, confirmación de pantalla y versiones permite investigar fallos de entrega sin alterar el original. Las comprobaciones revertidas verifican relaciones internas. El uso de memoria entre peticiones queda para la prueba personal.
- EVO-047 · Sesión 24. Una cita literal puede ser auténtica y no acreditar el campo atribuido. Verificar por separado procedencia de turno y sentido del dato. El control de T4 evitó reutilizar una cita de T2 pero en T2 se había aceptado un establecimiento como profesión. La continuidad del saludo se investiga en la entrada y salida del Redactor.
- EVO-048 · Sesión 24. Distinguir llamada al modelo, validación de su salida y escritura. La validación del Historiador rechazó la cita de T4 antes del Bibliotecario. El Redactor puede usar la última apertura y las fechas ya disponibles para modular la cortesía sin otra llamada.
- EVO-049 · Sesión 24. La FAQ 013 describe en su respuesta el recorrido observado aunque el título pregunta cómo guardar el contacto. Hipótesis: recuperar también por contenido antes de decidir puede mejorar cobertura. Medir por separado recuperación, elección y fidelidad de la respuesta.
- EVO-050 · Una oportunidad de uso orienta preguntas sin acreditar capacidades ni hechos del contacto. Extraer una vez y reutilizar referencias requiere revalidar vigencia. Un informe producido junto con la respuesta es provisional hasta cotejar el mensaje mostrado. Comparar latencia visible además del número de llamadas.
- EVO-051 · Sector, modalidad de trabajo y necesidad comercial son dimensiones independientes. Reutilizar conocimiento por referencia de conversación, foco y versión. Evitar confundir cargar una ficha una vez con que un modelo conserve su contenido entre llamadas.
- EVO-052 · Adaptar técnicas a la evidencia y al momento. Una pausa expresa admite conservar la respuesta inicial. Una técnica de cierre no acredita otra oferta ni un beneficio automático.
- EVO-053 · La comparación de guiones no permite evaluar el flujo real. César necesita escribir desde el chat habitual, alternar versiones y ver la biblioteca efectivamente enviada. Aislar también la ficha de prueba evita arrastre.
- EVO-054 · Dos fuentes correctas no acreditan que el razonador separe las peticiones. Verificar cada intención con su cita. La cobertura de señales observables por mensaje no es probabilidad de compra. Harían falta desenlaces verificados y calibración para estimarla.
- EVO-055 · Resolver una pregunta de perfil actualiza un dato de contratación, aunque el cliente añada otras dudas. Separar dato recibido, resumen aprobado, pago verificado, creación y entrega. Un plazo desconocido no invalida las condiciones de entrega documentadas.
- EVO-056 · El siguiente paso puede ser un bloque breve de faltantes tras una elección. Separar confirmación de ficha, pago, autorización de emisión y contacto posterior. No prometer canales sin integración.
- EVO-057 · Un error observado en V2 puede ocurrir en validadores comunes. Aceptar alias ortográfico explícito, separar citas históricas de propuestas actuales y revalidar salidas guardadas ante entradas idénticas antes de repetir la inferencia.
- EVO-058 · El alias de la clave señales no cubre variantes ortográficas en sus valores. Evento 461 confirma el segundo límite. Conservar valores originales, normalizar únicamente equivalencias explícitas y comprobar que un valor ajeno siga rechazado. Corrección pendiente.
- EVO-059 · Sesión 26. El plan de avance necesita precio y entrega aunque Comercial recupere solo requisitos. Separar el tiempo real del Redactor del ritmo de presentación de cada burbuja. EVO-058 implementado y comprobado con salida 461, sin retomar el turno.
- EVO-060 · Corrige EVO-059. El valor de confianza está en recibir todo el paquete por ambos canales. Comercial elige las fuentes según contexto y el Redactor decide el momento de la promesa. Se descarta imponer fuentes por código.
- EVO-061 · Una opción real de edición puede sugerir trabajo extra al comprador. Separar requisitos de posibilidades posteriores. Usar el caso observado sin atribuir al cliente el negocio de su colega. Propuesta sin aplicar.
- EVO-062 · Aplicada EVO-061 por autorización de César. Separar formato técnico de nombre comercial y preparación de edición. Reutilizar FAQ 006 y 038, retirar la tarea posterior en 052 y mantener el cierre sin enumerar credenciales. El QR conserva su destino actualizado para futuros escaneos. Las copias ya guardadas son independientes.
- EVO-063 · Separar la pausa real del cambio de franja. Redactor recibe hora comparable y minutos, elige el saludo. Situar el primer precio entre dos beneficios pertinentes sin repetirlos ni atribuir pérdidas. Comprobante y acreditación son hechos distintos.
- EVO-064 · Al comparar antecedentes, un espacio puede representar un salto de línea. Recuperar el tramo exacto de un solo mensaje, conservando viñetas, cifras, orden y original bruto. Comprobado en 795.
- EVO-065 · V1 df2f43ff T3 confirma que puede recuperarse una inferencia válida conservando el fallo original. Separar recuperación técnica de calidad comercial.
- EVO-066 · César descarta el simulador. Diferenciar crear cobro, verificar acreditación, emitir y entregar. El aviso de PayPhone no sustituye la confirmación. Un QR devuelto no acredita dos entregables QR.
- EVO-067 · Guía 3.0 sustituye supuestos de EVO-066. ActivaQR reporta dos QR y edición recuperable, verificación propia y consulta de estado desde ALL. La selección animada no acredita pago.
- EVO-068 · Separar versión confirmada, elección de pago, verificación y entrega recuperable. La URL pública de archivos no acredita privacidad para recibos bancarios. La guía local permite retirar la dependencia de un enlace externo para el chat.
- EVO-070 · Sesión 26. Abel aclara que el modo Prueba de PayPhone no implica un entorno aislado: no hay staging y el dominio público `https://activaqr.com` también aloja las pruebas. El panel conserva `Url de respuesta /registro` porque cada `/pagar/payphone/<token>` envía su propio `responseUrl`. `NEXT_PUBLIC_SITE_URL=https://activaqr.com` evita enlaces con `www`. Distinguir modo de credenciales, aislamiento de datos y autorización para probar: el token de prueba no demuestra por sí solo que las órdenes no toquen operación real.
- EVO-070 · La compuerta local ya estaba preparada para ese escenario: `ALL_PAYPHONE_TEST_ORIGIN=https://activaqr.com`, `ALL_PAYPHONE_TEST_KEY` y `ALL_PAYPHONE_SHARED_TEST_CONFIRMED=1`. La confirmación adicional evita que una clave active por accidente el dominio compartido. El adaptador limita la prueba a crear intención y consultar estado; la URL debe ser HTTPS, host exacto, token de ruta sin query/fragmento, sin redirecciones ni proxy. La emisión sigue bloqueada.
- EVO-070 · Comprobación sin red del 29 de diciembre: `PAYPHONE_SHARED_TEST_CHECKS_OK`; rechazo sin confirmación, con `www`, ruta adicional, HTTP, query, dominio ajeno y emisión; contrato POST con `order_id` y consulta de estado. Compilación Python y sintaxis JS correctas. El contenedor actual no tenía cargadas las variables nuevas de Compose; no se recreó. Falta confirmar despliegue, separación de órdenes, iframe/CSP/retorno, credenciales privadas, PayPal sandbox y autorización de César. No hay validación funcional ni cobro real.
- EVO-071 · Sesión 26. La entrega posterior de Abel corrige los supuestos de configuración: `ACTIVAQR_BASE_URL`, `ACTIVAQR_ADMIN_KEY` y `ACTIVAQR_EXTERNAL_KEY`; no existe `ALL_PAYPHONE_TEST_KEY`. PayPhone create recibe `order_id`, `email`, `whatsapp` y `name`. Status recibe solo `order_id` y su ejemplo no incluye moneda por pago; ALL conserva validación de proveedor, importe, transacción única y moneda si viene informada. El pago se presenta como enlace; iframe queda opcional y no probado. Adaptados checkout, widget, Compose, `.env.example`, guía y pruebas simuladas.
- EVO-071 · Seguridad: el mensaje incluyó dos claves reales en texto claro. No se copiaron al repo ni se usaron. Se consideran expuestas y requieren rotación antes de cualquier conexión. El modo Prueba de PayPhone no convierte una clave administrativa de amplio alcance en una credencial segura por sí sola; la compuerta local sigue exigiendo confirmación adicional y una prueba externa expresa.
- EVO-071 · Verificación sin red del contrato actualizado: creación con cuatro campos, status con `order_id`, respuesta verificada sin moneda aceptada según contrato reportado, moneda EUR y transacción vacía rechazadas, URL validada y emisión bloqueada (`PAYPHONE_SHARED_TEST_CHECKS_OK`). Documentos citados por Abel siguen fuera del workspace. PayPal sandbox, despliegue, separación de órdenes y prueba real pendientes.
- EVO-072 · Docker rechazaba notas con flechas como asignaciones. Verificar la sintaxis sin imprimir secretos y recrear el servicio para cargar cambios. Diferenciar disponibilidad local de aceptación remota. Incrustación primero y enlace de respaldo.

- EVO-073 · Pedido y pago retoma la intención por status. Solo para PayPhone en el origen compartido, normalizar el alias HTTPS exacto www.activaqr.com a activaqr.com conservando la ruta validada. Evitar repetir ficha o creación, consultar sin desmontar el formulario y permitir abrir el mismo enlace aparte. Si falta la URL, esperar y consultar. En prueba, acabar en el chat sin emitir.
- EVO-075 · Sesión 27 · V1 8b3565e6 T5–T6. Recordatorio de pago de las 16:30 anotado en informe, canal pendiente. Sin tarea programada ni ejecutor en el sistema local. T2 y T4 muestran precios contradictorios de 35 y 60 más IVA. Solo diagnóstico, sin envíos ni ADR. Distinguir borrador, tarea autorizada y entrega comprobada.

- EVO-076 · Sesión 28. César interrumpe el plan de recordatorios y comunica una decisión con Abel: el proceso inicia en WhatsApp y, tras el QR/vCard/video, un botón CTA lleva al widget web. Hallazgo: en WhatsApp Cloud API un botón interactivo cta_url admite máximo 20 caracteres; el texto largo va en el cuerpo. El bloqueo no es el botón sino publicar el widget en HTTPS accesible desde el teléfono, aislar datos y no incluir PII en la URL. Sin implementación ni ADR.
- EVO-077 · Sesión 28. El puente WhatsApp → widget evoluciona de medición por UTM a atribución económica verificable: código de consultorio + teléfono de quien escribió. El dato viaja de CRM V2 al backend de ALL; el navegador solo recibe un token opaco de un solo uso. El iframe se recomienda en un subdominio del mismo sitio. Cashback y comisión quedan separados y CRM V2 conserva su cálculo; un clic no genera conversión.

- EVO-078 · Sesión 29. Deploy aislado en VPS (`constructor-bots`, red y volumen propios, PG18 sin puerto público, API en `127.0.0.1:8015`, Caddy HTTPS `activaqr-chat.178.238.238.158.sslip.io`) y Deploy Key SSH única (`github-constructor-bots`). Aprendizajes operativos: blindar `.gitignore` contra `vps-entrada*/`/`*.zip` antes de `git init`; sanear `.env.example` (GitHub Push Protection bloqueó claves reales); usar `-T` y `</dev/null` en `docker compose run` dentro de scripts SSH; guardar `.env.vps` sin BOM UTF-8 en PowerShell 5.1; y verificar rutas reales dentro de la imagen (`/app/knowledge`, no `/knowledge`).
- EVO-079 · Sesión 29. Atribución exacta «solo al tocar el botón» (analogía de carrito): al escanear `Contacto:<slug>`, CRM V2 crea únicamente un boleto `handoff` (todavía sin lead ni atribución); solo `GET /h/{token}` crea `contact` + `attribution` de forma atómica y de un solo uso. Factor pepa: `display_name` de WhatsApp viaja en el JSON (nunca en la URL) y se clasifica como `usable` o `no_usable` (descarta emojis/apodos/fallbacks). Google Contacts (`createContact`) queda asíncrono y no bloquea el botón. Verificado en vivo vía HTTPS (`e24dd02`) y conectado en CRM V2 producción (`fcb4bfa` en Vercel); pendiente prueba real con QR impreso y limpieza de vista pública del widget.

- Sesión 31 · Propuesta visual. Reservar el desenfoque para abrir una acción y el visto verde para el resultado confirmado. Mantener el chat legible y estable durante envío y carga de fotos.

- Sesión 31 · Se conserva la apertura de marca. El chat oscuro inicial da paso a una propuesta familiar tipo WhatsApp, con gestos comunes y apariencia por empresa.

- Sesión 32 · La personalización se incorpora al alta de empresa. Se separa la experiencia de visitantes del escritorio de inspección. Se corrigió la hora fuera de burbujas largas en pantalla móvil.

- Sesión 33 · La sesión de entrada y la identidad local son distintas. Reutilizar el arranque local sin adaptación podría duplicar el contacto. Mantener un motor compartido y separar la vista del cliente del Inspector.

- Sesión 34 · Retirado el recorrido corto. Se comparte el avance del turno y su relectura con el laboratorio. El contacto del canje se reutiliza y el visitante directo obtiene sesión propia. El Inspector local puede observar el chat en modo de lectura.

- Sesión 35 · La actualización parcial de la API dejó Settings desactualizado. Mantener juntos el adaptador y su configuración de código al renovar el contenedor.

- Sesión 36 · La respuesta guardada conservaba tres párrafos. El widget los mostraba juntos. El redactor agregó un importe ausente en las fuentes, aun con la FAQ correcta disponible en el índice.

- Sesión 37 · Compartir el motor integrado no garantiza que se haya elegido la misma biblioteca. El adaptador público crea conversaciones sin versión. Las instrucciones del redactor coinciden.

- Sesión 38 · Salud y consultorios fue un escenario de prueba. Las dos fichas sectoriales existentes no abarcan el público de Contacto Digital. Se propone una base común y ejemplos por actividad para revisar en la próxima sesión.

- Sesión 39 · Ampliar sectores.json por sí solo no cambia el material recibido. El selector fija S1 y filtra cuatro temas. La selección de FAQ requiere revisión independiente.

- Sesión 39 · El alcance original incluía múltiples nichos. El piloto de salud quedó predeterminado en la investigación. Se propone comparar por necesidad y modalidad con referencias comunes a las FAQ.

- Sesión 39 · Una oportunidad por nicho y criterios de decisión breves. Separar interés de compra de exploración. Diferenciar entrega repetida del mismo contacto, conversación legítima y coste acumulado de mensajes e IA.

- EVO-080 · Sesión 40. La prioridad de nichos para captar asociados sale de las afinidades hipotéticas de Astra Comercial (22–23 dic) y del piloto de Loja, no de conversión medida. Cada bloque separa el hábito de quien guarda el contacto de la oportunidad de asociado y admite que un mismo local sea cliente y asociado. El cashback se mantiene como concepto nuevo: solo se citan las FAQ 070–075, 079–080 y 084; comisiones de vendedor (086–096) y compra anticipada (101–105) no se fusionan con él. Las condiciones nuevas de Astra quedan como dudas para César y el reparto de Loja sigue pendiente de campo.

- Sesión 42 · El sector deja de ser una selección fija. Las FAQ recuperadas y la acción orientan la guía. Se distingue la ficha persistida del pedido del laboratorio y de la solicitud enviada al servicio de Abel. Se corrigió la lectura de empresa para el pago.

- 2026-12-30 · Sesión 43 · Reconocer la intención de retomar no programa una acción. Distinguir tarea interna, aviso y entrega. Verificar por separado las rutas pública y de laboratorio, que aplican diferentes controles de pago.

- 2026-12-30 · Sesión 43 · Separar conservación del hilo, credencial web temporal y ventana de WhatsApp. Generar el pase al vencimiento y conservar la atribución original.

- Sesión 43 · Calendario voluntario en lugar de enviar recordatorios por WhatsApp. Agenda interna separada. Descargar un evento no confirma importación ni permiso de contacto. Verificar identidad al volver.
- EVO-081 · Sesión 44 · La pregunta de Jev 04 presupone una gestión previa. Probar también la primera solicitud y contrastar el mismo «sí» con y sin oferta mostrada para evaluar la interpretación sin inyectar el destino.
- EVO-082 · Sesión 44 · Un «sí» puede omitir el plazo. Recuperarlo de la propuesta anterior comprobada en el mismo hilo y cotejar la pregunta mostrada evita depender de que el modelo repita el dato. Verificado con modelos simulados.
- EVO-083 · Sesión 45 · Separar el cierre del turno de la confirmación explícita posterior. En el ensayo se guardan tarea y evento juntos. El enlace del calendario identifica la revisión y se revoca al cambiarla.
- EVO-084 · Sesión 45 · Una IA que reconstruye frases largas puede eliminar un tramo. Señalar el mensaje existente permite recuperar el texto original. En compatibilidad con citas recortadas, solo recuperar contexto inequívoco de la respuesta mostrada. Probar con omisiones sintéticas y verificar también el rechazo.
- EVO-085 · Sesión 46 · Dos valores literales de empresa en un mensaje pueden reflejar una duda legítima. La respuesta ya pedía aclaración, pero la restricción de unicidad bloqueó el cierre antes de poder recibirla.
- EVO-086 · Sesión 47 · César propone preguntar ante alternativas incompatibles. Vincular la respuesta a la pregunta ya presentada y distinguir una rectificación explícita de una duda.
- EVO-087 · Sesión 48 · Para justificar «el segundo» se propone vincular mención original, orden visible y respuesta. Invertir únicamente el orden de extracción no debe cambiar la selección.

## Sesión 50 · 2026-12-30 · Revisión previa al VPS
- La prueba con Instagram de la sesión 49 no cubría X. Fact acepta x y write_request la rechaza. Probar cada clave en captura, escritura y entrega por separado.

## Sesión 51 · 2026-12-30 · Ficha de Contacto Digital
- Probar la ficha completa reveló un límite de 20 referencias para 21 campos. La vista previa ahora permite contrastar el valor de cada red y distinguir el comprobante de una foto pública antes de transmitirla.

## Sesión 52 · 2026-12-30 · Diagnóstico del despliegue
- El 100 % de SCP no confirma el chmod posterior. ConnectTimeout no limita la espera de una sesión establecida.

## Sesión 53 · 2026-12-30 · Revisión de conversación
- Distinguir correo de entrega y correo público. Conciliar método conversado, opción de pago y retorno al chat. El saludo al reabrir cambia de hora.

## Sesión 54 · 2026-12-30 · Prueba real con datos ficticios
- Una respuesta puede confirmar un cambio inexistente. Hay que contrastar promesas de privacidad con ficha persistida y capacidades reales de foto y pago.

## Sesión 55 · 2026-12-31 · Correo y PayPal
- La dirección de entrega puede publicarse si el titular lo elige. Cambiar la dirección exige una elección nueva. Comprobar el entorno en el módulo real de PayPal antes de probar.

## Sesión 56 · 2026-12-31 · Actividad QR y autoridad de datos
- EVO-088 · Una descarga documentada y una categoría de entrada no demuestran un escaneo identificado. Se propone separar titular del QR, empresa autorizada para atender y destinatario del hilo.

## Sesión 57 · 2026-12-31 · Empresa, canal y seguimiento
- EVO-089 · El titular de la tarjeta identifica el recurso. La conexión de ActivaQR determina quién atiende. Separar la solicitud histórica del último dato de perfil, y la tarea de comunicación de la reserva empresarial.

## Sesión 58 · 2026-12-31 · Interpretación verificable y datos de ActivaQR
- EVO-090 · Hacer visible la interpretación antes de confiar en la respuesta. Una compra en cada empresa, dos compras en una y una solicitud de vCard son tres casos diferentes. Cada Bibliotecario se limita a su base. Separar conexión provisional, destino del historial y autoridad de la operación.
- EVO-091 · Al registrar una idea que guía trabajo posterior, enlazarla desde la skill activa indicando cuándo consultarla y qué acción debe orientar.
- EVO-092 · Sesión 59. El reporte de Abel materializa el Bibliotecario externo propuesto en la sesión 58, pero añade conversaciones, ficha y correo público a MySQL. Antes de integrar hay que fijar un escritor por dato: ALL ya posee esas estructuras localmente y dos circuitos de pago. Un endpoint disponible no demuestra compatibilidad ni autoriza producción. Primero matriz de autoridad/idempotencia y contratos completos; después adaptador aislado.
- EVO-093 · Sesión 59. César resolvió dos ambigüedades del reporte: ActivaQR será el único registro persistente de conversaciones y fichas, con ALL escribiendo y consumiendo por API; el correo del cliente se registrará siempre como público. Desaparece la necesidad de decidir publicarlo u ocultarlo. Se solicitó a Abel completar contratos y entregar UUID/documentos antes de implementar.
- EVO-094 · Sesión 59. El contrato b0ae09a confirma los endpoints, pero no basta para integrar la ficha: `dossiers` solo contiene metadatos H5 y no los campos de Contacto Digital; `titular` y `finalidad` tienen semántica distinta en ALL y ActivaQR. Antes de programar hay que acordar representación de campos, reserva de card_reference/slug e idempotencia de PUT. Un contrato publicado no elimina la necesidad de contrastar significado y recuperación.
- EVO-095 · Sesión 59. César simplificó la arquitectura: eliminar la ficha separada y guardar cada dato extraído en la fila del cliente. La inspección read-only de activaqr_prod confirmó que registraya_vcard_registros ya contiene los campos de la tarjeta emitida, pero no debe recibir borradores; registraya_cd_contacts es la candidata para ampliarse como perfil único del cliente. La base sí soporta la idea, pero falta una API de actualización parcial y que bot-create lea esa fila. Los mensajes conservan la evidencia; se evita duplicar ficha/testigos.
- EVO-096 · Sesión 59. César precisó que ampliar significa ADD COLUMN, no reutilizar columnas existentes ni ocultar datos en metadata/profile_json. La migración será aditiva, con nombres de columnas nuevos y documentados. La prueba de compatibilidad del backend corresponde a Abel antes de aplicar; ALL no investigará su código interno ni ejecutará DDL.
- EVO-097 · Sesión 59. El corte vertical H1 demostró que la fila única del cliente funciona: PATCH parcial, relectura, pago verificado, bot-create por contact_id, Vcard e idempotencia, sin fichas. El pago fue una simulación administrativa sin dinero. Cloudflare bloquea la firma por defecto de urllib; un User-Agent identificable permite el acceso público. La prueba técnica no sustituye la validación de César ni la limpieza de datos sintéticos.
- EVO-098 · Sesión 59. Los fallos de H2 eran del arnés, no del contrato: dependencia de datos de H1 ya limpiados, conteo de turnos sin distinguir created/repeated, clave fija de mensaje ya marcado como mostrado y suposición de que state mutable generaba conflicto. El conflicto de turno se comprueba con metadata. Tras corregir el script y usar una clave de assistant única por ejecución, H2 quedó verificado técnicamente: idempotencia, 409, mostrado, paginación y recarga sin duplicados. No se invocó el bot ni se modificaron prompts/apps. Pendiente validación funcional de César y limpieza de datos sintéticos.
- EVO-099 · Sesión 59. César validó H2 y autorizó avanzar. En H3.1, el estado de pagos no expone amount_cents: el importe se comprueba en chat/create (4025 USD centavos) y verified en payments/status. Exigir el importe en status fue otro falso fallo del arnés. La orden H1 consultada ahora devuelve verified:false, sin causa confirmada; no se reutiliza. Se creó una orden H3 pendiente de confirmación de Abel. H3 no se cierra ni se avanza a H4 sin verificación y validación; PayPal/PayPhone requieren preparación y autorización separadas.
- EVO-100 · Sesión 59. Abel confirmó la transferencia H3.1 y la limpieza de H1/H2. H3.1 quedó verificado técnicamente. En PayPal, las credenciales configuradas autentican contra live y no contra sandbox: se detiene la prueba sin crear órdenes. En PayPhone, la Cajita mostró TEST y procesó la transacción 95404909, pero ActivaQR no pudo confirmarla porque PayPhone la reportó inexistente; una reconfirmación controlada no cambió el resultado. Coinciden token/store de servidor y navegador, sin revelar valores. No se repite el pago ni se avanza a H4. Se requiere corrección de Abel en ambos proveedores.
- EVO-101 · Sesión 59. César asignó a Abel el arreglo de PayPhone y pidió continuar con transferencias y PayPal. Se preparó una orden de transferencia para revisar la carga del comprobante, sin subir imagen ni emitir. Para comprobar la entrega real de vCard/correo/QR hace falta un correo de prueba; no se usa una dirección inventada. PayPal sigue bloqueado porque las credenciales actuales son live. No se modifica ActivaQR ni se fuerza el flujo.
- EVO-102 · Sesión 59. La subida de un comprobante sintético no verifica automáticamente la transferencia: la página muestra «Comprobante enviado» y el estado permanece verified:false. Tras confirmación administrativa simulada, bot-create creó vCard y ambos QR (200), pero email_delivery.success:false. El log muestra fetch failed con causa ERR_SSL_WRONG_VERSION_NUMBER. SMTP_PORT=465 y SMTP_SECURE=true son coherentes con TLS implícito; no se atribuye el fallo al puerto. No se repite la emisión a ciegas. César pidió un informe completo para Abel; no se avanza a H4 ni se cierra H3.
- EVO-103 · Sesión 59. Abel desbloqueó H3 con commit 0f8a94a. PayPhone quedó verificado con una orden nueva (95406617) y PayPal en el sandbox dedicado (verified:true, vCard/QR con send_email:false). Transferencia ya estaba verificada; el arreglo del correo se reporta con resend-email, pero ALL no lo revalidó. H3 queda verificado técnicamente, pendiente de validación de César. No se avanza a H4. Limpieza del nuevo runId H3-0F8A94A-001 pendiente con Abel.
- EVO-104 · Sesión 59. César confirmó H3 y pidió avanzar con todos los hitos antes de que Abel se retire. H3 queda validado funcionalmente y cerrado, con limpieza pendiente. Se priorizan las pruebas que dependen de ActivaQR (H4 emisión/entrega y H5 historial) y se deja H6 acotado a archivos/contratos para no improvisar cambios en ALL sin validación.
- EVO-105 · Sesión 59. H4 y H5 quedaron verificados técnicamente sin reintentar correo. H6 se implementó con un adaptador único para pagos/emisión/Bibliotecario, conservando la compuerta de cobros del laboratorio y las pruebas existentes. La regresión de ficha/pago pasó; otra prueba de biblioteca se detiene antes de pagos por una afirmación de ficha ajena. H4-H6 quedan pendientes de validación de César. La limpieza de datos sintéticos y el correo/OCR quedan del lado de Abel, sin bloquear el flujo de ALL.
- EVO-106 · Sesión 59. Abel confirmó limpieza de H3–H6 y cierre técnico. Aclaró que los extras no forman parte de payments/chat/create: se eliminó su envío desde public_chat y create_payment; los extras permanecen únicamente en bot-create, donde ActivaQR los usa. H4-H6 siguen pendientes de validación de César. No queda ninguna acción técnica pendiente para Abel.
- EVO-107 · Sesión 59. La revisión de la última conversación mostró dos problemas de flujo: la conversación/ficha sigue solo en PostgreSQL de ALL (registraya_cd_* vacío) y el chat público consulta el pago sin filtrar por proveedor. Con PayPhone verified y transferencia pending para el mismo order_id, el booleano global puede anunciar un pago que no corresponde al método elegido. La fuente de verdad es ActivaQR por API; la BD local solo puede ser caché/auditoría. Además, no hay vCard enlazada: el flujo debe emitir tras verificar el proveedor correcto. Sin cambios de código.
- EVO-108 · Sesión 60. La causa de los `registraya_cd_*` vacíos no es un fallo del contrato ni de MySQL: H1/H2 se ejecutaron con scripts directos y H6 solo unificó el transporte/adaptador; el chat público nunca invoca operaciones remotas de conversación/contacto/turnos/mensajes y Compose no configura la clave/ámbito del Bibliotecario. En pago, el adaptador sí admite `provider`, pero el chat no lo usa: confía en `verified` global y no llama a `bot-create`. Aprendizaje: un contrato probado por arnés no equivale a un recorrido de producto integrado; las pruebas deben atravesar el chat real y verificar la fila remota y el método elegido. Diseño propuesto por separado: primero persistencia idempotente, luego botón «Ya pagué» → validación por proveedor/importe/moneda/transacción → emisión idempotente y entrega en chat. Sin ADR nuevo.
- EVO-109 · Sesión 60. César confirmó el orden y precisó que el botón debe conservarse tras una respuesta negativa para reintentar con el mismo pedido/método. Se implementó el Microobjetivo 1 sin tabla de correlación: claves externas estables permiten recuperar conversación/contacto/turnos/mensajes por API y reintentar sin duplicar. Los turnos se crean con contenido estable y su estado se actualiza por PATCH; el asistente se marca mostrado solo tras confirmación del widget. `/open` verifica relectura completa. La persistencia queda apagada por defecto y exige clave/ámbito/conexión; si falla, 503 recuperable en vez de éxito local falso. Verificado con dobles (`ACTIVAQR_PERSISTENCE_OK`, `PUBLIC_CHAT_PERSISTENCE_OK`, `H6_ADAPTER_OK`) y PostgreSQL 18 desechable con RLS (`PERSISTENCE_DB_OK`), no contra ActivaQR real. Pendiente prueba funcional de César y activación por entorno.
- EVO-110 · Sesión 60. Abel confirmó que la credencial válida es `BIBLIOTECARIO_API_KEY` y que `EXTERNAL_API_KEY` quedó invalidada; ALL eliminó ese respaldo para no fallar con una clave vieja. La misma clave sirve para prueba/producción, pero pagos/bot-create usan otra. Para no romper la API actual, la asociación de WhatsApp al contacto quedó detrás de `ACTIVAQR_IDENTITY_LINK_ENABLED=0` hasta que ActivaQR despliegue `1209b8c`; al activarla se envía identidad E.164 y un `identity_conflict` se maneja sin fusionar. Aprendizaje: una mejora de contrato anunciada no debe consumirse hasta confirmar su despliegue.
- EVO-111 · Sesión 60. El despliegue destapó un fallo operativo simple: el archivo se llamaba `.env.vps.vps` y el script exige `.env.vps`; renombrarlo permitió desplegar. Local y VPS quedaron healthy con persistencia activa, clave presente y asociación de identidad apagada. Una prueba sintética real contra el ámbito de pruebas confirmó escritura/relectura de conversación, turno y mensajes. La verificación se hizo sin imprimir secretos ni ejecutar pagos; los datos sintéticos quedan para limpieza de Abel. La prueba local también reveló migraciones pendientes, ya aplicadas. Lección: antes de depurar código de integración, verificar nombres de archivos de entorno y versión de esquema local.

## Sesión 61 · 2027-01-01 · Grafos técnicos y empresariales
EVO-112 · César preguntó si Graphify podía mezclar empresas. Separamos dependencias de código y conocimiento comercial. El primer análisis omitió SQL y una consulta amplia confundió dos funciones. Se añadió tree-sitter-sql y se verificaron rutas exactas. La proyección de empresa y producto evita duplicar el alta. Un hecho empresarial se publica por producto para evitar herencia accidental. [Evidencia](../historial-sesiones/SESION-2027-01-01-61.md).

## Sesión 62 · 2027-01-01 · Botón de pago y aviso de fotos
EVO-113 · El aviso de foto temporal aparece antes de elegir el uso de la imagen. Puede confundirse con un rechazo del comprobante. [Diagnóstico](../historial-sesiones/SESION-2027-01-01-62.md)

EVO-114 · Una verificación global no identifica el método pagado. Se conserva el pedido en servidor y se comprueba su fila antes de entregar. Para validar la experiencia se separó una demo sin cobro. [Sesión 62](../historial-sesiones/SESION-2027-01-01-62.md).

EVO-115 · Archivo adjunto, lectura OCR y pago verificado son hechos distintos. El informe H3 registró un comprobante sintético pendiente hasta confirmación administrativa.

EVO-116 · Reconocer al visitante por WhatsApp y recuperar el historial del mismo canje son operaciones distintas. La salud al arranque tampoco confirma la generación de respuestas.

EVO-117 · El hilo de continuidad pertenece al contacto y producto; la recomendación de cada turno conserva su atribución. El ensayo aislado recuperó el pedido pendiente y permitió corregir la ficha sin mezclar otro número, pero no reproduce el 503 con modelos reales. La continuidad no sustituye ese diagnóstico ni la validación personal.

EVO-118 · Las referencias a «PostgreSQL de ALL» eran históricas y no acreditan propiedad de una base separada. César precisa que las bases son de ActivaQR; el destino de cada migración debe confirmarse con su administrador. Las cookies y handoffs de 24 horas caducan el acceso, no el historial. La continuidad necesita correspondencia persistente por contacto verificado y producto, sin expiración inventada ni pérdida del origen de cada turno.

EVO-119 · Persistir evidencia no equivale a poder observarla: el VPS escribe turn_evidence y execution_trace, pero el Inspector solo se monta en local. La solución no es activar el laboratorio en producción ni crear otro log, sino extraer de forma privada y reproducible la evidencia existente. El modo seguro debe bastar para localizar etapa/error; el detalle completo queda separado por privacidad. Un rol de solo lectura con BYPASSRLS exige SQL fijo, ámbito explícito y ninguna exposición pública.

EVO-120 · Los UUID externos de ActivaQR (`ACTIVAQR_COMPANY_ID`/`ACTIVAQR_PRODUCT_ID`) no son las claves locales de las tablas del Constructor: el ámbito local se resuelve por códigos activos (`activaqr`/`contacto-digital`) y sus UUID pueden cambiar al reconstruir la base. Una consulta con el ámbito equivocado devuelve 0 filas y puede hacer creer que no hay evidencia. El 503 de las 11:19 sí estaba en `turn_evidence`: razonador, `ValueError · Referencia anterior sin respaldo`, `ANTECEDENTE_INVALIDO`, deepseek-flash. Un protocolo de diagnóstico debe fijar ámbito, ventana, solo lectura, salida segura y qué hacer ante 0 filas antes de improvisar consultas.

EVO-121 · Un encargo entre dos softwares debe decir desde la primera línea qué software, qué repositorio y qué base de datos ejecutan la tarea. Pedir a ActivaQR la tabla `whatsapp_continuity` exige situarla en su repositorio (`Contacto-QR-main`) y su MySQL (`activaqr_prod`); mezclar migraciones locales del Constructor o exigir cambios de API confunde al receptor. El encargo se limita a la tabla, su migración reversible y su verificación por `information_schema`, sin autorizar producción.

EVO-122 · Un mismo contacto tenía dos conversaciones el 2027-01-01: una a las 10:28 con transferencia pendiente sin entregar y otra nueva a las 11:18 tras volver a escanear el mismo número. La ausencia de continuidad desplegada explicó el hilo nuevo, y el razonador citó un antecedente sin respaldo en ese primer turno → `ANTECEDENTE_INVALIDO` → 503. Desplegar la continuidad evita ese escenario, pero no sustituye corregir el contrato/validador para primeros turnos sin informe previo. Además, ActivaQR creó su propia tabla `whatsapp_continuity` en MySQL `activaqr_prod`; el Constructor aún usa su tabla local PostgreSQL y no la remota.

EVO-123 · Un encargo LLM→LLM con contrato exacto, protocolo de verificación previa y estados obligatorios produce respuestas verificables: ActivaQR confirmó nombres reales de columnas y claves únicas (`(company_id, product_id, external_ref)` en contactos) antes de programar, implementó `GET`/`POST /api/bibliotecario/v1/whatsapp-continuity` en el commit `d43a247`, probó 16 casos con datos sintéticos limpios y declaró con honestidad que aún no está desplegado (VPS en `bf71c78`, ruta 404). `LISTO` significa implementado y probado localmente, no desplegado.

EVO-124 · El Constructor ya consume la API de continuidad de ActivaQR de forma defendida: al abrir con persistencia activa resuelve la conversación canónica remota antes de decidir el hilo local; si la consulta remota falla usa el espejo local y, si no hay espejo, devuelve 503 en lugar de abrir un hilo nuevo a ciegas. El espejo local requiere `UPDATE` (migración 14) para corregirse cuando la autoridad remota difiere. El registro remoto se hace en la sincronización posterior a la apertura, después de crear la conversación remota, porque ActivaQR exige que la conversación exista; nunca se llama MySQL desde el Constructor.

- EVO-125 · Sesión 62. Un `/reset` solo local no sirve para probar el flujo real: deja intactos los pendientes en ActivaQR y oculta el problema en la copia local. El reinicio de pruebas debe ejecutarse en la autoridad (ActivaQR), con flag apagado por defecto y lista permitida limitada al contacto de César; ALL solo reenvía el comando y abre un hilo nuevo cuando ActivaQR confirma. El reinicio local quedó descartado y revertido. El borrado físico o limpieza de prueba en ActivaQR requiere esa operación administrativa autorizada; ActivaQR no expone hoy borrado de continuidad ni historial.
- EVO-126 · Sesión 62. El reset mínimo de pruebas puede separar limpieza de historial (continuidad, conversaciones, turnos, mensajes) de identidad, ficha, pagos y tarjetas: así se repite el flujo de conversación y pago sin destruir datos sensibles ni referencias de emisión. El Constructor debe tratar `/reset` como comando de control: llamar a ActivaQR y, solo con éxito, crear un hilo local nuevo y actualizar el espejo; si ActivaQR rechaza, no debe crear nada. El pago pendiente anterior sigue en ActivaQR por diseño, pero el hilo nuevo usa otro `order_id` local.
- EVO-127 · Sesión 62. Probar el contrato real de un endpoint nuevo de ActivaQR con `dry_run:true` desde la configuración real del Constructor confirma el formato de respuesta y el candado (403) sin borrar datos ni tocar variables de entorno; así el puente del Constructor se valida en su forma antes de pedir autorización de despliegue. La prueba real del reset completo debe hacerse después, con autorización de César y en el chat real.
- EVO-128 · Sesión 62. La validación determinista de rectificaciones puede producir falsos negativos con lenguaje natural claro («está mal escrito», «ponle»), dejando una duda pendiente pese a que el redactor ya confirmó el cambio. Como el redactor responde antes de que el historiador valide y guarde, la respuesta visible y la ficha pueden divergir; conviene ampliar los marcadores explícitos con pruebas de no falsos positivos y evitar que una resolución con cita de turno anterior bloquee el cierre en lugar de tratarla como no resuelta.
- EVO-129 · Sesión 62. El cierre del turno queda colgado (`shown`) cuando el historiador repite el mismo rechazo de evidencia tres veces; el mensaje se muestra pero no se guardan ficha ni etiquetas. Para una entrevista proactiva, cuando la ficha ya reúne foto, nombre/empresa, teléfono, correo y una o dos redes, el bot debe dejar de pedir opcionales y guiar con el resumen al pago (factura, método y botón «Pagar»), sin esperar a que el cliente lo pida.

- Sesión 62 · Una cita anterior identificable se omite sin perder datos actuales. Al redactar antes del guardado, combinar la ficha previa con los aportes del último mensaje para evitar pedirlos de nuevo.
- Sesión 62 · Elegir no debe crear el enlace. Separar selección, confirmación y solicitud posterior evita interpretar un pago sin verificar como un pedido cancelado.
- Sesión 62 · El contrato de cambio directo sustituye la solicitud manual. Persistir destino y versión antes de llamar permite recuperar una respuesta perdida sin otra intención de cobro.
- Sesión 62 · HTTP 200 de cambio también cubre rechazos. La causa de negocio no llega al contexto siguiente y una duda de ficha desplazó el soporte. El retorno depende del navegador y de su sesión.
- Sesión 62 · Un turno de IA genera varias llamadas. Separar turnos del widget, mensajes de servicio entregados y plantillas de Meta. La muestra de 14 turnos incluye seis respuestas de IA rechazadas por validación.
- Sesión 62 · La opción de solo vista previa obedecía a subida desactivada. El nombre anterior ya estaba en el mensaje recibido del turno 1. Separar memoria previa, texto entrante y almacenamiento de la pestaña.
- Cierre 62 · La prueba simulada acredita el recorrido local del logo. Queda por validar la configuración efectiva del VPS y la foto real tras el despliegue.

- 2027-01-02 · [Sesión 63](../historial-sesiones/SESION-2027-01-02-63.md) · EVO-130 · La elección sigue visible al pasar del detalle al resumen. Hipótesis para la vCard y recurso editorial para redes. Conservar la identidad aunque cambie la escala.
- Sesión 63 · EVO-131 · Hipótesis de César. La experiencia del consumidor puede servir de demostración al futuro comprador sin interrumpir el pedido.
- Sesión 63 · EVO-132 · Reutilizar la ficha entre superficies web y verificar datos en la vCard. La apariencia nativa depende de la agenda. Se recomienda conservar el ADN.
- Sesión 63 · EVO-133 · Mostrar campos de las redes elegidas y corregir por sección sin repetir la entrevista.
- Sesión 63 · EVO-134 · Identidad centrada, filas alineadas a la izquierda con iconos y edición directa. Diferenciar confirmación de la ficha del chat de persistencia en ActivaQR.
- Sesión 63 · EVO-135 · Emitir «Corrijo» en cada dato editado para que el verificador encuentre el marcador junto a la corrección. Comprobar de nuevo tras recargar.
