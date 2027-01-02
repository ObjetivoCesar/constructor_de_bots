# Registro de decisiones de arquitectura (ADR)

Usa una decisión por entrada. Conserva las decisiones reemplazadas; cambia su estado a «Reemplazada» y enlaza la nueva.

Estados: Propuesta / Aprobada / Rechazada / Reemplazada.

## ADR-001 — Construir un producto a la vez
- Estado: Aprobada por la instrucción de César.
- Decisión: iniciar únicamente ActivaQR — Contacto Digital. Los otros productos se incorporarán después como expedientes independientes.
- Motivo: evitar mezclar información, reglas y procesos; aprender de cada construcción.
- Consecuencia: cada producto tendrá configuración, conocimiento y datos aislados.

## ADR-002 — Primera etapa completamente local
- Estado: Aprobada por la instrucción de César.
- Decisión: desarrollar y probar en local, con Docker y base de datos nueva.
- Motivo: mantener control y no afectar producción.
- Restricción: sin escritura ni conexiones a servicios productivos en esta etapa.

## ADR-003 — Widget local como primer canal de prueba
- Estado: Aprobada.
- Decisión: los mensajes de prueba entran por un widget web local.
- Motivo: probar conversación y observar backend antes de conectar canales comerciales.

## ADR-004 — Mapa basado en ejecución real
- Estado: Aprobada.
- Decisión: el visualizador se alimenta de eventos emitidos por el backend y persistidos para consulta histórica.
- Motivo: permitir que César supervise y diagnostique cada conversación.
- Restricción: no simular pasos ni mostrar chain-of-thought.

## ADR-005 — PostgreSQL como base local recomendada
- Estado: **Reemplazada por ADR-014** (2026-12-26).
- Decisión propuesta: utilizar PostgreSQL en Docker, con base/usuario/volumen nuevos.
- Motivo: base relacional adecuada para clientes, conversaciones, estados y registros; facilita crecimiento y transacciones.
- Verificación requerida: compatibilidad del stack real y necesidades del producto antes de crear migraciones definitivas.

## ADR-006 — Proveedor LLM intercambiable
- Estado: Aprobada como principio; proveedor/modelo pendiente.
- Decisión: llamar al modelo desde backend mediante un adaptador interno y leer credenciales de `.env`.
- Motivo: evitar dependencia rígida de un proveedor y proteger la clave.

## ADR-007 — Instrumentación desde etapas tempranas
- Estado: Aprobada como principio.
- Decisión: definir eventos y trazabilidad antes de ampliar el razonamiento. SSE es la opción inicial recomendada para transmitir eventos al mapa.
- Motivo: el mapa debe representar qué ejecutó realmente el backend.

## ADR-008 — Única fuente de skill y reglas permanentes en `.agents/`
- Estado: Aprobada por la instrucción de César.
- Decisión: ubicar la skill activa en `.agents/skills/orquestador/SKILL.md`, las reglas permanentes en `.agents/AGENTS.md` (con carga `always_on` en `.agents/rules/orquestador.md`), y convertir `orquestador-bot/SKILL.md` en un indicador sin reglas duplicadas.
- Motivo: asegurar que Antigravity descubra y cargue automáticamente la skill y las reglas del proyecto en cada sesión, evitando versiones paralelas contradictorias.

## ADR-009 — Metodología iterativa humano-asistida y validación manual de César
- Estado: Aprobada por la instrucción de César.
- Decisión: trabajar por microobjetivos observables de 9 pasos (`metodo-trabajo-iterativo.md`), distinguiendo formalmente *Implementado*, *Verificado técnicamente* y *Validado funcionalmente por César*. Prohibir avanzar de microhito sin validación explícita de César y limitar las pruebas automatizadas a apoyo puntual y regresión. Incluir herramienta visual local de BD (ej. Adminer) en Docker cuando corresponda.
- Motivo: garantizar que cada avance funcione realmente cuando César lo usa, evitar acumulación de código sin validar y evitar baterías masivas de pruebas que oculten fallos funcionales.

## ADR-010 — Marca ALL y alcance multiempresa / multiproducto
- Estado: Aprobada como dirección por César (2026-12-25); diseño técnico de nomenclatura y carpetas pendiente.
- Decisión: la fábrica/CRM opera bajo la marca **ALL** y deberá soportar productos de distintas empresas de César (no solo ActivaQR, también barberías, gimnasios, etc.). Se prohíbe acoplar la nomenclatura general de base de datos o carpetas a una sola empresa o producto.
- Motivo: evitar inconsistencias técnicas y visuales al incorporar nuevas empresas y mantener el proyecto ordenado a largo plazo.

## ADR-011 — Memoria automática obligatoria en 5 capas
- Estado: Aprobada por la instrucción de César (2026-12-25).
- Decisión: el Orquestador identifica y registra automáticamente los acontecimientos relevantes en 5 capas diferenciadas sin esperar que César diga «guarda esto»:
  1. Historial de sesiones (`orquestador-bot/historial-sesiones/`) — registro original y completo, no resumido.
  2. Bitácora (`orquestador-bot/references/bitacora.md`) — índice cronológico.
  3. Evolución (`orquestador-bot/references/evolucion.md`) — cambios de ideas, fallos, rescates y aprendizajes.
  4. Decisiones (`orquestador-bot/references/decisiones.md`) — reglas/ADR aprobadas y sus motivos.
  5. Pendientes (`orquestador-bot/references/pendientes.md`) — asuntos abiertos.
- Motivo: asegurar que la memoria del proyecto viva en el repositorio y no dependa de César ni de un chat específico.

## ADR-012 — Horminor (`orminorth`) como referencia de ingeniería; bot antiguo de CRM V2 descartado
- Estado: Aprobada por la instrucción de César (2026-12-25).
- Decisión: no analizar ni reutilizar el flujo del bot antiguo de `CRM V2` por considerarse deficiente y superado. Usar **Horminor (`orminorth`)** como referencia técnica profesional (arquitectura, migraciones, aislamiento de entornos, observabilidad/Centinela, memoria `.agents/`, candados). El conocimiento/Q&A de ActivaQR se construirá desde cero; los archivos RAG encontrados (`activaqr_rag_inputs.md`, `230 preguntas`, `rag_inputs`) solo podrán consultarse como insumo referencial sin mezclar Business ni Catálogo.
- Motivo: elevar el estándar desde el diseño inicial y evitar arrastrar vicios de prototipos anteriores.

## ADR-013 — Un contacto de empresa con expedientes independientes por producto y contexto completo de comentarios
- Estado: Aprobada por la instrucción explícita de César (2026-12-25).
- Decisión:
  1. Un mismo usuario (`platform_user_id`) comparte una sola identidad de **contacto a nivel empresa**, pero mantiene **expedientes independientes por cada producto** por el que consulta (`1 contacto → N expedientes de producto`), sin mezclar datos, reglas ni conocimiento.
  2. Cuando se integren canales de comentarios sobre publicaciones, el adaptador deberá intentar incluir el **texto/caption del post** y el **hilo completo de respuestas anidadas** (sub-comentarios) bajo el comentario raíz, para evitar pérdida de contexto o hilos sin respuesta.
- Motivo: soportar la estrategia comercial de posicionar un producto de entrada mientras el mismo cliente descubre otros productos de la empresa, y evitar el fallo de hilos perdidos ya experimentado previamente con Make.com.
- Nota de alcance: esta decisión **no** aprueba aún la arquitectura física definitiva de ALL ni adelanta la conexión de canales reales en la etapa local.

## ADR-014 — Stack tecnológico base de ALL
- Estado: Aprobada por César (2026-12-26). Reemplaza a ADR-005.
- Decisión: adoptar como base técnica local **Python + FastAPI + Pydantic + PostgreSQL 18 + Docker local aislado + Adminer con usuario de solo lectura**.
- Motivo: encaja con las necesidades reales de ALL (validación estricta de JSON del LLM, async nativo, base relacional nueva con soporte extendido e inspección visual segura sin riesgo de alterar tablas manualmente).
- Separado de este ADR (pendiente de decisiones específicas): herramienta de migraciones SQL (comparar Flyway, `dbmate`, Alembic), reglas de diseño de BD (`deleted_at`, `text + CHECK`, `lock_timeout`) y widget/mapa dinámico SSE (Hito 3).
- Nota de alcance: aprobar este ADR **no** autoriza todavía instalaciones ni inicio de Hito 2.

## ADR-015 — Aislamiento real multiempresa y multiproducto (4 barreras)
- Estado: Aprobada por César (2026-12-26).
- Decisión: una sola base PostgreSQL con 4 barreras obligatorias de aislamiento (transparentes para el usuario final/frontend):
  1. `company_id` y `product_id` nacen en la **conexión de entrada** (por configuración), nunca del texto del chat ni del LLM.
  2. Toda lectura/escritura pasa por el **bibliotecario de datos** (sin SQL libre); si falta `company_id`/`product_id`, se bloquea y se registra en el módulo de logs.
  3. Doble candado en PostgreSQL desde Hito 2: **claves compuestas** en relaciones y **Row Level Security (RLS)** usando un usuario de app sin privilegios de superusuario (Adminer en solo lectura).
  4. Cruce de datos entre productos de una misma empresa **prohibido por defecto** (pre-configurado en reglas de empresa).
- Motivo: evitar que un olvido de un programador o agente mezcle datos entre negocios o productos, sin complicar la edición futura de prompts/ofertas/reglas desde el frontend (que solo escribe en tablas ya protegidas).
- Alcance actual: **solo bot público**; cero nombres de empresas en el motor.

## ADR-016 — Nomenclatura de tablas y contactos a nivel de empresa
- Estado: Aprobada por César (2026-12-26).
- Decisión:
  1. Usar **tablas comunes cortas** en inglés técnico (`snake_case`, singular), **prohibiendo** tablas por empresa (`activaqr_clientes`, `barberos_clientes`, etc.).
  2. Separar **identificador técnico (`id`)** de **código legible (`code`)** cuando aplique (`activaqr`, `contacto-digital`).
  3. **Contactos a nivel de empresa** (`contact`, `contact_identity`) con **expedientes independientes por producto** (`product_dossier`), alineado con `ADR-013`.
  4. Clasificación en 3 alcances:
     - **Globales:** `company`, `product_template` *(+ historial de la herramienta de migraciones que se elija)*.
     - **Por empresa (`company_id`):** `product_instance`, `contact`, `contact_identity`.
     - **Por empresa + producto (`company_id` + `product_id`):** `input_connection`, `input_event`, `product_dossier`, `conversation`, `conversation_turn`, `extracted_fact`, `knowledge_entry`, `media_asset`, `product_rule`, `execution_trace`, `system_log`.
- Motivo: escalar a múltiples empresas/productos sin duplicar tablas ni migraciones, y conservar una identidad limpia de contacto por empresa sin mezclar datos entre productos ni entre empresas.
- Nota: en Hito 2 solo se crearán las tablas necesarias para cada microobjetivo.

## ADR-017 — Estándar oficial de carpetas y `AGENTS.md` raíz
- Estado: Aprobada por César (2026-12-26).
- Decisión: adoptar `docs/standards/ESTANDAR-ORGANIZACION-PROYECTO.md` como mapa único del proyecto (`apps/api`, `apps/widget`, `db/migrations`, `db/seeds`, `config/product-templates`, `products/<company_code>/<product_code>`, `assets/all`, `assets/companies/<company_code>`, `orquestador-bot`, `tmp`, `data`), y crear un `AGENTS.md` breve en la raíz como puntero común hacia `.agents/skills/orquestador/SKILL.md`, `orquestador-bot/references/` y el estándar.
- Motivo: evitar duplicar código por empresa, mantener la raíz ordenada y ofrecer una fuente única sin duplicar reglas completas entre Antigravity, Codex, OpenCode y otros agentes.
- Pendiente de comprobación práctica: validar en una sesión nueva de **OpenCode** y el lunes (con créditos) en **Codex** qué archivo cargan automáticamente al arrancar, y ajustar el puntero si alguno requiere una ruta distinta.

## ADR-018 — Reglas del bot público, escalamiento comercial y gobierno de BD
- Estado: Aprobada por César (2026-12-26).
- Decisión:
  1. **Puertas separadas lectura/escritura y cero SQL libre** desde el LLM (todo acceso a BD pasa por contratos cerrados).
  2. **Vacíos y preguntas fuera de alcance en lenguaje humano (`EVO-015` / `EVO-017`):** la BD devuelve `vacio: true` + `nota`; el LLM **nunca** responde `"0 datos"`, `"N/A"` ni un *"no"* seco ante servicios que la empresa sí podría hacer (ej. web para consultorios). Ofrece consultar con el responsable humano y genera una alerta interna del lead (en producción futura cuando se conecten canales reales).
  3. **Calidad sobre ahorro de llamadas LLM:** se permiten múltiples llamadas especializadas (orquestador, razonador, redactor, resumen) antes que errar producto, intención o respuesta.
  4. **Sesiones cortas pero recurrentes:** registrar y comparar `last_interaction_at` para retomar con contexto humano cuando el cliente vuelve días o semanas después.
  5. **Videos y `[VALIDAR]` / `[PILOTO]` bloqueados:** ningún video se envía hasta estar transcrito/validado y enlazado (ej. Bunny.net); ningún dato `[VALIDAR]`/`[PILOTO]` se promete automáticamente.
  6. **Correcciones con testigo y bandeja de revisión:** toda corrección registra `motivo` obligatorio y valor previo; las correcciones de diseño/proyecto no se aprueban apresuradamente en vivo sino que se acumulan como pendientes para revisarlas con calma en el arranque de nuevas sesiones en Antigravity.
  7. **Una sola versión canónica por contrato** y los **3 Filtros de Hefesto** al proponer tablas nuevas.
- Motivo: evitar respuestas rígidas o alucinaciones, no perder oportunidades comerciales fuera del alcance inmediato del producto, y mantener rigor técnico en los cambios sin prisas.

## ADR-019 — `dbmate` como herramienta inicial de migraciones SQL
- Estado: Aprobada por César (2026-12-26).
- Decisión: usar `dbmate` (en Docker bajo perfil `tools`) con archivos SQL puros y numerados en `db/migrations/`.
- Motivo: ligero, sin acoplar las migraciones a Java (Flyway) ni a un ORM (Alembic) antes de construir el backend; como el contenido es SQL estándar, es sencillo migrar a otra herramienta más adelante si hiciera falta.
- Nota: complementa `ADR-014` (donde quedó pendiente elegir herramienta de migraciones).

## ADR-020 — Proveedores iniciales de texto/audio y alcance multimodal de 4.1
- Estado: Aprobada por César (2026-12-26, instrucción *«todo de una»* tras la propuesta de 4.1).
- Decisión:
  1. **Texto principal:** DeepSeek (`deepseek-flash`), por costo/calidad. **Pruebas y respaldo:** Gemini (`gemini-3.5-flash-lite`), porque César ya dispone de varias claves para pruebas.
  2. El adaptador usa el formato compatible con OpenAI para ambos proveedores. La cascada de 4.1 se limita a **claves Gemini autorizadas**, ante errores reintentables (`408`, `429` y `5xx`); no hay todavía cascada cruzada DeepSeek ↔ Gemini. Cada intento se registra con un alias (`gemini_key_1`, etc.), nunca con la clave, y un fallo seguido de éxito no se oculta.
  3. **Audio:** Groq Whisper (`whisper-large-v3-turbo`) transcribe en memoria; la transcripción alimenta al LLM. El audio y la transcripción no se persisten (Hito 6). `whisper-large-v3` queda como alternativa si la precisión de `turbo` no basta.
  4. **4.1 incluye texto + audio, respuesta real, errores y timeouts** en un solo recorrido vertical observable. OCR/imágenes queda fuera y se evaluará en un microobjetivo posterior. No se adelantan Hito 5 ni Hito 6.
- Motivo: aprovechar las credenciales ya disponibles, mantener un único punto de sustitución de proveedor y convertir el audio en una entrada de primera clase del widget sin inflar el alcance con OCR o memoria.
- Consecuencia: Gemini y Groq quedaron verificados técnicamente con llamadas reales. DeepSeek queda implementado y pendiente de verificación porque la variable `DEEPSEEK_API_KEY` llegó vacía al contenedor; no se afirma que esté probado. La verificación de DeepSeek queda **diferida por `ADR-021`** y no bloquea el cierre del Hito 4.

## ADR-021 — Cierre del Hito 4 con DeepSeek diferido y paso al Hito 5
- Estado: Aprobada por César (2026-12-26, instrucción: *«Por el momento dejemos sin deepseek cierra y voy a otro chat a continuar con 5.1»*).
- Decisión:
  1. **Cerrar el Hito 4** con la evidencia de 4.1: texto y audio en el widget, respuesta real de Gemini, transcripción real de Groq, mapa/timeline real y errores/timeouts visibles. César ya había validado 4.1 con *«Perfecto esta probado»*.
  2. **Diferir DeepSeek** sin cancelarlo: el adaptador queda implementado, pero no verificado y fuera del proveedor activo. No se afirma que DeepSeek funcione. Se retomará cuando César configure `DEEPSEEK_API_KEY` y lo solicite.
  3. **No ejecutar el Microobjetivo 4.2 propuesto.** El siguiente paso autorizado es **Hito 5 / Microobjetivo 5.1**, que deberá definirse y aprobarse antes de programar en el nuevo chat.
- Motivo: no bloquear el avance del producto por una credencial pendiente; la aceptación del Hito 4 quedó satisfecha con un proveedor real, trazabilidad y fallos honestos.
- Consecuencia: `ADR-020` conserva DeepSeek como proveedor principal futuro, pero su estado operativo queda **diferido**; el proveedor activo de texto es Gemini y el de audio es Groq. OCR, persistencia de conversaciones (Hito 6), canales reales y producción siguen fuera.

> Seguimiento documental del 26 de diciembre de 2026 (sesión 11, sin ADR nuevo). Continúan vigentes ADR-002, ADR-009 y ADR-018. Las respuestas técnicas de Abel no constituyen aprobación de la FAQ 053, de 5.4 ni de una integración.

### Aprobación comercial de FAQ 053 — sesión 11, sin cambio de arquitectura
Tras recibir la propuesta con texto y vigencia, César respondió «si opción A y puedes cerrar y comenzar el siguiente». Desde el 26 de diciembre de 2026 se autoriza para Contacto Digital la respuesta de 053 v2 reproducida en la sesión 11. No incluye instrucciones de pago, enlaces, tarjetas ni habilitación de operaciones. La solicitud de cierre precede a la implementación y queda sujeta a la prueba funcional de ADR-009.

### Aclaración comercial de César, 5.5 — 26 de diciembre de 2026
Es posible empezar con lo básico y completar después. La profesión se mantiene recomendada y opcional, de acuerdo con la ficha de 5.3. El correo incluye vCard, QR para imprimir, enlace y clave privada de edición. No pedir la clave por chat. César describe PayPhone y PayPal como inmediatos y distingue la transferencia, que requiere comprobación. Eso no acredita ninguna operación individual. Sin autorización para conectar sistemas ni cambio de ADR.

### Precisión comercial de César sobre la entrega, sesión 11
La referencia anterior a un QR se sustituye por **dos códigos listos para imprimir**. Uno abre WhatsApp y permite que el bot entregue el contacto al enviar el mensaje. El segundo descarga directamente la vCard. Se mantienen la vCard, el enlace de edición y la clave privada. La petición de crear una FAQ de transferencia permite explicar la revisión, sin acreditar la recepción de fondos. Sin nuevo ADR.
- Seguimiento de alcance, sesión 11. César cierra 5.5 y elige 5.6 para otro chat. No se aprueba una arquitectura de memoria ni se modifica ningún ADR.

- Sesión 12, apertura de 5.6. Sigue pendiente acordar el contexto temporal de la ficha. Sin nueva decisión ni cambio de ADR.

- Sesión 12, criterio comercial planteado por César para consultas de precio de Contacto Digital. Beneficio, precio, beneficio y acción. Tratar con educación los mensajes equivocados y reconocer oportunidades para César según ADR-018. Pendiente validar las rutas y la redacción. Sin nuevo ADR ni adopción de perfiles de temperamento.

- Sesión 12. César precisa que debe existir una llamada previa a la biblioteca. Propone provisionalmente recibir tanto oportunidades de otros servicios como ofertas de proveedores. Mantener los motivos separados y sin envíos en local. Ningún ADR nuevo ni cierre.

- Sesión 12, precisión de alcance de César. Considerar ambos interlocutores al volver a interpretar el mensaje. Derivación a futuros productos diferida expresamente. Siguen vigentes ADR-001 y ADR-013. Sin aprobación de arquitectura, persistencia o avisos.

- Sesión 12. César exige como regla de trabajo una ficha o contrato mínimo antes de cualquier delegación y que la instrucción conste en la skill. Campos, mecanismo de constancia, excepciones de interpretación y política de aviso siguen propuestos. No se aprueba un ADR ni se habilitan envíos.

- Sesión 12. «procede» autorizó implementar 5.6.1 localmente. Seis intercambios es un límite provisional de prueba. Sin ADR nuevo, aprobación de persistencia, validación funcional o cierre.

- Sesión 12. César indicó «Las pruebas yo». Reservar para él las pruebas conversacionales de esta iteración. Sin nuevo ADR ni validación de la corrección.

- Sesión 12. César sugiere evaluar DeepSeek. No se modificó ADR-021 ni el proveedor activo. Se mantiene la evaluación conversacional por César.

- Sesión 12. Por instrucción expresa de César se retoma DeepSeek conforme al supuesto de ADR-021. Texto local configurado con deepseek-flash, verificación real pendiente. César priorizó el cambio simultáneo del prompt. Sin aprobación de nuevo ADR.

- Sesión 12. Se observa respuesta real de DeepSeek en pruebas de César. No implica aceptación de 5.6.1 ni paso al redactor.

- Sesión 12. César detiene la implementación hasta aclarar el esquema. Sin aprobación de nuevo contrato, arquitectura o cambio de proveedor.

- Sesión 12. César precisó que el router etiqueta cada entrada usando historial disponible y mensaje. El flujo siguiente se encarga de comunicar. Sin aprobación de taxonomía, proveedor o persistencia nueva.

- Cierre de sesión 12 por César. No supone validación de 5.6.1 ni aprobación de las diez rutas, Jev o un ADR.
- Sesión 13, constancia sin nuevo ADR. Las cinco salidas de César son un borrador. Se mantiene la pausa, sin selección técnica de Jev ni validación de 5.6.1.
- Sesión 13. César encarga crear RC, RA y RT y probarlos con él. RC usa LLM. Sin aprobación de ADR, integración, cierre o nueva numeración.
- Sesión 13. Por indicación de César se retoma únicamente la discusión del router. Sin decisión sobre identificación de producto ni cambios del catálogo.
- Sesión 13. Investigación y comprobación de acceso solicitadas por César. Sin aprobación de Jev, del ADN como contenido público o de nuevos productos.
- Sesión 13. César prioriza documentar la estructura y definir la evaluación de Jev antes de probar. Sin aprobación de nuevo ADR, contrato definitivo, proveedor permanente o cierre.
- Sesión 13. César define para el diseño de Jev dos preguntas, flujo y producto. Entrada con informe del Historiador y mensaje nuevo. La extracción de necesidades se realiza dentro del flujo. Sin ADR nuevo, aprobación del límite exacto ni validación funcional.
- Sesión 13. La ampliación de preguntas, cambios de nombres, tarifa de consulta y posibles descuentos son propuestas. Sin aprobación de ADR, precios, automatización de invitaciones o entrega de vCard.
- Sesión 13. César solicita usar el logotipo y azul de ALL en el widget. Sin aprobación de nuevos flujos, tarifas, persistencia ni cierre de hito.
- Sesión 13. César autoriza laboratorio y pruebas de Jev con 26 preguntas y 7 prioritarias. Objetivo mínimo 90 % en flujo y cero problemas enviados a ventas. Excluir preguntas solo con aprobación de César, sin perder historial. Ventas se analizarán con datos reales autorizados en otra etapa. Sin adopción definitiva ni cierre.
- Sesión 13. César plantea Directo para la consulta de TikTok y pide orientación. Sin nueva regla general ni modificación de calificaciones.
- Sesión 13. César pide documentar la propuesta para otro chat. Sin aprobación de reglas nuevas, ajustes de preguntas, umbrales ni validación de 5.6.1.
- Sesión 14. Continúa la revisión de expectativas sin nuevo ADR ni aprobación de cambios.
- Sesión 14. Sin aprobación de cambio de modelo, instrucciones ni política. Se mantiene la referencia.
- Sesión 14. César pidió probar ADN limpio con ejemplos opcionales y medir costo. Autorización experimental, sin ADR ni cambio de política.
- Sesión 14. Caso hospital en discusión. Sin aprobación de reglas, umbral, tarifa ni derivación.
- Sesión 14. César orienta la revisión a mejorar las preguntas existentes sin añadir otra. Sin aprobación de cambio de significado ni derivación automática.
- Sesión 14. César indica trabajar pregunta por pregunta empezando por Comercial y reiniciar historial en el widget. Redacción aún propuesta. Sin nuevo ADR.
- Sesión 15. César conserva la revisión personal de cada texto y pide preservar la ronda. Sin nuevo ADR ni aprobación del borrador.
- Sesión 15. César quiere atender personalmente las oportunidades grandes. Criterio de negocio expresado, sin ADR ni mecanismo aprobado.
- Sesión 15. César autorizó implementar la variante Comercial de Flujo con ADN y desactivar las otras 25. Sin nuevo ADR ni validación funcional.
- Sesión 15. César acepta las cuatro salidas de Flujo en estos ejemplos y solicita diseñar la segunda pregunta. Sin aprobación de variante ni ADR.
- Sesión 15. César autoriza integrar y activar Oportunidades como segunda prueba con Flujo. Sin nuevo ADR ni derivación real.
- Sesión 15. César confirma oportunidad comercial en Zamora y autoriza incorporar posicionamiento y desarrollo a medida como conocimiento empresarial. Sin conexión de clientes ni nuevo ADR.
- Sesión 15. César pide aprovechar las correcciones en pruebas futuras. Sin ADR nuevo ni validación funcional.
- Sesión 15. César pide solo propuestas en esta iteración. Sin eliminación de preguntas ni nuevo ADR.
- Sesión 16. Encargo explícito de César para después de terminar las preguntas: realizar ingeniería inversa y construir la skill generadora de preguntas Jev de ALL. Por ahora solo redacción de Soporte. Sin nuevo ADR ni validación de plantilla.
- Sesión 16. Criterio de César para el diseño de Soporte: comprobar antecedentes y etiquetas pertinentes ante la misma consulta de uso. Sin aprobación de las cinco redacciones ni nuevo ADR.
- Sesión 16. César solicita separar en el diseño Soporte de servicios y Soporte de ventas. La negociación de precio especial para la clínica le corresponde. Sin nuevo ADR ni derivación real.
- Sesión 16. César da por concluido el microhito de diseño y solicita implementación y prueba en laboratorio. Sin nuevo ADR ni cierre del Hito 5.
- Sesión 16. César pide elegir dos opciones y explicar el motivo. Cómputo de un acierto por coincidencia con cualquiera sujeto a validación, sin ADR.
- Sesión 16. César solicita una revisión por prueba con principal, secundaria y errores, y comenzar sin contaminación de la ronda previa. Sin ADR ni cierre del Hito 5.
- Sesión 16. César propone avanzar sin esperar perfección. Cierre acotado de P01, sin declarar validada la integración ni aprobar ADR.
- Sesión 17 · Aclaración expresa de César, sin nuevo ADR. Comercial es prioridad de negocio. Se mantiene el orden del plan y la validación personal de cada microobjetivo. El cierre documental y el aplazamiento de la skill se conservan. No se autorizaron flujos completos, integración operativa ni pruebas en vivo.
- Sesión 18. César confirma las seis preguntas con mejora continua y pide organizar seis flujos de trabajo empezando por Comercial en el widget. Sin nuevo ADR ni aprobación de seis motores independientes.
- Sesión 19. César pide revisar el esquema antes de construir y considerar dos opciones, historial, ficha y ambas fechas en la interpretación. Sin ADR ni decisión sobre cómo seleccionar el par.
- Sesión 20. César prioriza revisar la relación del Historiador con el resto del sistema antes de empezar Comercial. Sin aprobación de arquitectura.
- Sesión 21 · Instrucción de César. Diseño visual y revisión previa obligatorios al diseñar sistemas ALL según [metodología](metodo-trabajo-iterativo.md). Aceptado el [circuito general de Contacto Digital](../insumos-referencia/5.6.1-ciclo-historiador.png). El próximo chat se dedica solo al Historiador. Sin ADR ni aprobación de un método de resumen.
- Sesión 22 · César aprueba el [orden de trabajo de seis pasos](plan-maestro-hitos.md). Primero definir la información de inicio en el laboratorio. Completar el Historiador después del Redactor Comercial. Persistencia en Hito 6. Sin nuevo ADR ni validación de campos o código.
- Sesión 24 · César responde «Si de acuerdo» y «ahora si comienza» al alcance integrado y su diagrama. Una unidad de validación de 5.6.1 con memoria local adelantada de 6 y seis bloques internos. Añade inspección visual por mensaje, tablas, prompts y etiquetas. Sustituye el reparto de sesión 22 para esta entrega. ADR-009 sigue rigiendo el cierre personal. Sin nueva ADR.
- Sesión 24 · César autoriza ajustar el criterio de inicio, continuidad y reanudación del Redactor. Se mantienen las responsabilidades actuales y el flujo. Sin cambio de ADR.
- Sesión 24 · César indica comenzar por la biblioteca del producto y revisar su uso antes de redactar la instrucción del razonador. Prioridad de trabajo. Sin aprobación de ADR ni del flujo de ejecución.
- Sesión 24 · César pide probar personalmente las dos bibliotecas desde conversaciones reales del widget. Sustituye la propuesta de ocho llamadas automáticas. Sin aprobación de versión ganadora ni ADR.
- Sesión 24 · Regla comercial de César. Separar cada intención aun con destino común, responder por partes con uno o dos emojis naturales por mensaje y mostrar escritura. Ante intención próxima a contratación, resolver las dudas y proponer un siguiente paso concreto sin presión. Respetar pausa y contexto sensible. Sin cierre de hito ni nueva ADR.
- Sesión 24 · César fija para Contacto Digital la preparación guiada por chat y el pago al final. Conservar borrador local si se interrumpe. No enviar a ActivaQR sin pago verificado, aunque la guía admita crear pendientes. No autoriza conexiones de producción ni seguimiento automático.
- Sesión 26 · Criterio de ensayo solicitado por César, sin nuevo ADR. Mostrar escritura por burbuja y aclarar precio antes de pedir datos. La entrega inmediata por chat además del correo queda como propuesta pendiente de respaldo operativo.
- Sesión 26 · Rectificación expresa de César que sustituye la interpretación anterior. «Lo recibirás por correo y en este MISMO CHAT» cubre vCard, QR imprimibles, enlace y clave de edición e instructivo. Cierre contextual en el prompt, sin paso determinista. Implementación de entrega pendiente, sin ADR ni conexión externa.
- Sesión 26 · César define «tu Contacto Digital» para el público. No mencionar el formato técnico aun si aparece en el mensaje. Explicar edición cuando sea pertinente. Dar valor al alojamiento, mantenimiento y QR estable al comparar con hacerlo por cuenta propia. Cierre contextual con entrega íntegra en ambos canales, sin destacar edición por defecto. Sin nuevo ADR.
- Sesión 26 · César pide comunicar el precio entre beneficios que ayuden a evitar oportunidades perdidas y explicar la revisión de transferencia antes de entregar. Sin aprobación de tarifas nuevas, conexiones ni ADR.
- Sesión 26 · Prioridad de César antes de continuar 6, 7 y 8. Confirmar resumen, elegir entre PayPhone, transferencia y PayPal, verificar, crear en ActivaQR y entregar por ambos canales. Sin simulador. Sin autorización de tarifas, ADR ni ejecución de la prueba pausada.
- Sesión 26 · César acepta el flujo y aporta datos de transferencia para Banco de Loja. Mantenerlos fuera de mensajes y repositorio. Sin autorización de cobro o conexión y sin nuevo ADR.
- Sesión 26 · César solicita implementar el pedido. Se mantiene el alcance local sin habilitar pasarelas, cobro, facturación o entrega real. Sin ADR nuevo.
- Sesión 26 · Aclaración de Abel sobre PayPhone en modo Prueba con dominio compartido `https://activaqr.com`; no hay staging. Se conserva el bloqueo de cobros/emisión y se exige confirmación adicional local antes de probar. No constituye verificación del despliegue, autorización de prueba externa ni nuevo ADR. PayPal sandbox sigue sin confirmar.
- Sesión 26 · Entrega técnica posterior de Abel: configuración `ACTIVAQR_BASE_URL`, `ACTIVAQR_ADMIN_KEY`, `ACTIVAQR_EXTERNAL_KEY`; PayPhone create con datos confirmados del cliente; status por `order_id`; pago por enlace. Se adaptó el laboratorio sin conexión externa. Las claves expuestas en el chat no se almacenaron ni usaron y requieren rotación. Sin nuevo ADR, autorización de prueba ni validación funcional.
- Sesión 26 · César confirma rotación de claves y autoriza solo PayPhone de prueba en activaqr.com al pulsar él el botón. Excepción de sintaxis puntual ya agotada. Siguen bloqueados PayPal, emisión y envío de correo. Sin ADR ni cierre.

- Sesión 26 · EVO-073 · Se conserva la autorización exclusiva de César para PayPhone de prueba por clic propio. Consultar la intención existente al retomar y acreditar solo por estado validado del servidor. Sin nuevas aprobaciones de ADR ni cierre de hitos.

### Aclaración de alcance de ADR-010 · Sesión 31 · 2026-12-30
César pide prever una presentación propia para cada empresa de la fábrica ALL, incluido el loader. Para ActivaQR se prioriza el loader-v01 aportado. La apariencia del chat tipo WhatsApp con efectos de imágenes y botones sigue en propuesta. Sin nuevo ADR ni cambio de canal.

### Criterio de alta indicado por César · Sesión 32
Cada empresa requiere un loader creado con su logo y un diseño de chatbot con su propia identidad. Presentar ambos al cliente para revisar y ajustar su marca. Separar el widget público del laboratorio de escritorio. Ver [lista de alta](../../docs/standards/ALTA-EMPRESA-WIDGET.md). Sin aprobación de un nuevo ADR.

### Instrucción operativa de César · Sesión 34
El widget público es la entrada principal. Conservar un solo recorrido conversacional integrado sin modificar las respuestas de Alejandra. César ejecutará todas las pruebas en local antes de publicar. El despliegue al VPS queda pendiente de su validación. Sin nuevo ADR.

### Aclaración comercial de César · Sesión 38 · 2026-12-30
ActivaQR — Contacto Digital es un único producto para múltiples sectores. Incluye supermercados, spas, barberías y lubricadoras, entre otros. Salud fue el piloto. La estructura futura de la biblioteca queda por definir. Sin nuevo ADR.

### Instrucción comercial de César · Sesión 40 · 2026-12-30
César pide actualizar `prompts-por-nicho.md` para salir a trabajar los nichos con mayor probabilidad comercial de ActivaQR — Contacto Digital, priorizando la captación de asociados que ganan cashback. Se toma como base la síntesis de Astra Comercial del 22–23 de diciembre de 2026 y el piloto de Loja. No se aprueban condiciones comerciales nuevas (porcentajes de asociado, reparto o retiro del cashback, descuentos de distribuidor ni promociones) ni se modifica el bot, otros productos o canales. `preguntas-publicas.md` sigue siendo la única autoridad del producto. Sin nuevo ADR.

### Instrucción de César · Sesión 42 · 2026-12-30
Una sola biblioteca comercial de Contacto Digital para necesidades, razonamiento y aprendizajes verificados. Conservar originales para auditoría. Investigación de asociados separada del bot. Sin aprobación de ADR, condiciones nuevas ni autorización de despliegue.

### Encargo de César · Sesión 43 · Seguimiento web
Preparar el plan y las skills para otro chat. Evitar costes de WhatsApp, ofrecer calendario solo ante interés en retomar, respetar negativas y considerar guardar el contacto oficial por separado. [Plan de seguimiento web](../insumos-referencia/PLAN-H6-SEGUIMIENTO-WEB.md). Sin ADR nuevo. Modelo, permisos e integración pendientes de validación.

### Sesión 44 · 30 de diciembre de 2026 · Aprobación de diseño S1
César respondió «Aprobado» a la solicitud de implementar el [recorrido S1](../insumos-referencia/H6-S1-intencion.svg) en laboratorio. Solo diseño e implementación de intención. Sin ADR nuevo, aprobación funcional ni autorización de S2.

### Sesión 45 · Excepción operativa de César
Autorizó construir S1–S11 de seguimiento en un bloque, ejecutar comprobaciones técnicas y desplegar en pruebas aisladas con validación personal conjunta al final. No autoriza producción, canales ni cierre funcional. Sin ADR nuevo.
- Sesión 46 · Excepción puntual de César para diagnóstico de solo lectura del VPS y del turno reportado. No habilita operaciones posteriores, despliegue ni cambios de datos. Sin ADR.

### Sesión 49 · Dirección de César sobre comprobante de transferencia y vista previa iPhone
- **Extras incluidos en \$35:** redes sociales, Google Maps, menú/catálogo, descripción, productos/servicios y etiquetas forman parte de Contacto Digital (\$35); ALL los captura y envía al puente `orders/bot-create` para que ActivaQR construya la vCard/tarjeta y envíe el correo.
- **Vista previa independiente:** construida en código HTML/CSS (`apps/widget/publico/vcard-preview.js` y `vcard-preview.css`), estilo iPhone limpio, nunca con API de imágenes IA.
- **Transferencias (actualiza intención de sesión 24/26, pendiente de integración con Abel):** PayPhone y PayPal se confirman por webhook; en transferencia, el cliente sube el comprobante y **ALL lo reenvía al software de ActivaQR** para que **Abel** ejecute el análisis OCR (pagador, fecha, monto), emita/ajuste estado y permita seguimiento de verificación posterior (10/20 min). ALL no simula OCR ni acredita pagos por cuenta propia. Sin despliegue automático (César despliega).

## Sesión 50 · 2026-12-30 · Revisión previa al VPS
- Nota de verificación, sin nueva ADR. El envío de extras y el circuito de comprobantes definidos en la sesión 49 siguen pendientes de integración. César conserva el despliegue manual.

## Sesión 51 · 2026-12-30 · Ficha de Contacto Digital
- Alcance indicado por César. Corrección de la ficha previa por conversación. La edición de una tarjeta emitida y el reenvío de la vCard quedan para soporte posterior. Sin ADR nueva ni aprobación de hito.

## Sesión 52 · 2026-12-30 · Diagnóstico del despliegue
- Sin cambio de ADR. César continúa a cargo del despliegue manual.

## Sesión 53 · 2026-12-30 · Revisión de conversación
- Sin cambio de permisos ni ADR. Se evaluó la posibilidad de escrituras de prueba.

## Sesión 54 · 2026-12-30 · Prueba real con datos ficticios
- Sin nueva ADR ni permisos ampliados. Prueba puntual con datos ficticios y consulta de conteos HTTP.

## Sesión 55 · 2026-12-31 · Correo y PayPal
- César indicó preguntar si se quiere mostrar el correo para recibir mensajes. Sin aprobación de otro hito ni activación de cobros.

## Sesión 56 · 2026-12-31 · Actividad QR y autoridad de datos
- Sin nueva ADR. Se mantiene ADR-015 para ALL. La autoridad de cada sistema y el vínculo entre cuenta suscriptora y empresa que atiende quedan en propuesta.

## Sesión 57 · 2026-12-31 · Empresa, canal y seguimiento
- Aclaración de alcance de César, sin nueva ADR. Contacto Digital entrega la vCard. Cada empresa atiende por sus conexiones y mantiene su clientela separada. El seguimiento de ALL programa comunicaciones. La agenda operativa pertenece al sistema empresarial. S9 sigue como simulación.

## Sesión 58 · 2026-12-31 · Interpretación verificable y datos de ActivaQR
- Dirección indicada por César. Historial de solicitudes de Contacto Digital en ActivaQR y conexión de WhatsApp temporal en CRM V2. Integraciones futuras por empresa en ALL. Bibliotecario limitado al acceso local. Sin nueva ADR, migración ni autorización para cruzar empresas.
- Cierre 58. Se precisó la aplicación de la visión en la skill oficial sin aprobar ADR ni cerrar hitos.

## Sesión 59 · 2026-12-31 · Fuente única y correo público
- Dirección indicada por César, sin ADR nuevo. ActivaQR será el único registro persistente de conversaciones y fichas; ALL escribe y consume mediante sus APIs. El correo del cliente debe quedar registrado como público, sin una elección de ocultarlo. Falta recibir contratos completos, UUID/connection_id y documentos antes de implementar. No autoriza despliegue, cobros ni emisión.
- Revisión del contrato b0ae09a: documentación completa recuperada, pero la implementación de ficha sigue bloqueada hasta acordar representación de campos, semántica H5, reserva de card_reference/slug e idempotencia. El mapeo no cambia ADR ni autoriza llamadas externas.
- Nueva dirección de César, sin ADR nuevo: eliminar la ficha separada y actualizar la fila del cliente durante la conversación. Inspección read-only del VPS/MySQL autorizada puntualmente y ejecutada sin leer .env ni datos personales. Propuesta pendiente de confirmación: registraya_cd_contacts ampliada como fila única del cliente; registraya_vcard_registros solo para tarjeta emitida. No autoriza escrituras, despliegue ni cobros.
- Precisión de César: ampliar significa agregar columnas nuevas, no reutilizar columnas existentes ni usar metadata/profile_json. La propuesta queda como migración aditiva documentada; Abel valida compatibilidad antes de aplicarla. No se continúa auditoría del código de ActivaQR.
- H1 ejecutado sin ADR nuevo: commit 2e2d9ef, conversación/contacto/mensajes, transferencia sintética con confirmación administrativa simulada, bot-create por contact_id, Vcard e idempotencia verificados. No hubo dinero real. Pendiente limpieza de Abel y validación funcional de César antes de cerrar H1 o avanzar a H2.
- Sesión 59 · H1 quedó validado funcionalmente por César al indicar «Vamos al hito 2» y aportar la captura de la vCard. H2 se ejecutó después con runId H2-2E2D9EF-001: idempotencia, conflictos, mostrado, paginación y recarga simulada verificados técnicamente. No se invocó el bot ni se modificaron prompts/apps. H2 queda pendiente de validación funcional de César; no se avanza a H3. Sin ADR nuevo. Limpieza conjunta de datos sintéticos pendiente con Abel.
- Sesión 59 · César validó H2 con «listo avancemos a los siguientes hitos». H3 se inicia solo con transferencia sintética: orden H3 por 4025 centavos USD, repetición idempotente y estado pendiente de confirmación administrativa. PayPal/PayPhone quedan fuera hasta sandbox/autorización. No se avanza a H4 ni se cierra H3 sin verificación y validación. Sin ADR nuevo.
- Sesión 59 · H3.1 transferencia quedó verificada tras confirmación administrativa de Abel. H3.2 PayPal se detiene porque las credenciales configuradas autentican contra live, no sandbox. H3.3 PayPhone queda bloqueado porque ActivaQR no encuentra la transacción de prueba al confirmar. No se repiten pagos ni se avanza a H4. Se mantiene la regla de no emisión sin pago verificado y no se modifican prompts/apps. Sin ADR nuevo.
- Sesión 59 · César asignó a Abel el arreglo de PayPhone y pidió continuar con transferencias y PayPal. Se preparó la orden de transferencia para revisar la carga del comprobante, sin subir imagen ni emitir. La entrega de vCard/correo/QR requiere un correo de prueba real. PayPal sigue bloqueado por credenciales live. No se modifican prompts/apps ni configuración de ActivaQR. Sin ADR nuevo.
- Sesión 59 · La subida del comprobante no verifica automáticamente la transferencia. Tras confirmación administrativa simulada, se probó bot-create con send_email:true al correo de prueba autorizado: vCard y QR se crearon y respondieron 200, pero email_delivery.success:false. El log muestra fetch failed con causa ERR_SSL_WRONG_VERSION_NUMBER. No se repite la emisión ni se envía WhatsApp. H3 sigue abierto; se preparó informe completo para Abel. Sin ADR nuevo.
- Sesión 59 · Abel desbloqueó H3 con commit 0f8a94a. PayPhone quedó verificado con orden nueva y PayPal en sandbox con vCard/QR y send_email:false. Transferencia ya estaba verificada; el arreglo del correo se reporta con resend-email, sin revalidación independiente. H3 queda verificado técnicamente, pendiente de validación de César. No se avanza a H4. Sin ADR nuevo.
- Sesión 59 · César confirmó H3 y autorizó avanzar con todos los hitos. H4 y H5 quedaron verificados técnicamente; H6 quedó implementado con un adaptador único en apps/api/app/activaqr_adapter.py, usado por public_chat.py y checkout.py. H4-H6 quedan pendientes de validación de César. No se modificaron prompts, widget, BD ni despliegue. Sin ADR nuevo.
- Sesión 59 · Abel confirmó limpieza de H3–H6 y cierre técnico. Aclaró que los extras no forman parte de payments/chat/create: se eliminó su envío desde public_chat y create_payment; los extras permanecen únicamente en bot-create. H4-H6 siguen pendientes de validación de César. No queda acción técnica pendiente para Abel. Sin ADR nuevo.
- Sesión 59 · Revisión de última conversación: la fuente de verdad del pago es ActivaQR, consultada por API, no por lectura directa de MySQL desde ALL. El chat debe filtrar por proveedor y validar importe/moneda/transacción; la BD local solo puede ser caché/auditoría. Se detectó que la conversación/ficha sigue solo en PostgreSQL de ALL y que el verified global puede mezclar métodos. Sin cambios de código.

## Sesión 60 · 2026-12-31 · Diagnóstico de integración
- Sin ADR nuevo ni cambio de las decisiones vigentes. Se confirma que H1/H2 probaron APIs mediante scripts, pero la persistencia remota no quedó integrada en el chat público; H6 no sustituye esa integración. El arreglo se divide en dos microobjetivos para revisar y validar por separado: primero persistencia idempotente de conversación/contacto y después verificación por proveedor con emisión. El diagnóstico no autoriza despliegue, cobros, emisión ni escrituras externas.
- César confirmó el diseño y el orden: comienza el Microobjetivo 1 de persistencia remota. Para el Microobjetivo 2 precisó que el botón debe permanecer disponible tras una respuesta negativa, conservar su estado tras recargar y permitir nuevos clics de comprobación con el mismo pedido/método, sin crear otro pago ni emitir hasta verificar. Sin ADR nuevo.
- Microobjetivo 1 implementado sin cambio de ADR: persistencia por API en `/open`, `/send` y `/advance`, claves idempotentes, relectura de verificación y errores recuperables. Activación condicionada a configuración por entorno; no se autoriza despliegue ni escrituras reales en esta iteración. Queda pendiente la validación funcional de César.
- Respuesta de Abel registrada sin ADR nuevo: `BIBLIOTECARIO_API_KEY` es la credencial válida; `EXTERNAL_API_KEY` quedó invalidada para Bibliotecario. ALL usa solo la clave dedicada y mantiene la asociación de identidad apagada hasta que ActivaQR despliegue `1209b8c`. Los conflictos de identidad no se fusionan automáticamente. No se leyeron/copiaron secretos ni se accedió al VPS de ActivaQR.
- Despliegue autorizado por César: local y VPS con persistencia activada, clave presente y asociación de identidad en `0`. Se corrigió `.env.vps.vps` a `.env.vps`. Commit `8e5e585`. Smoke real sintético en ámbito de pruebas y `/api/chat/open` local verificados; VPS saludable y con configuración correcta. No se ejecutaron cobros/emisión ni se creó conversación productiva sintética. Pendiente validación personal, limpieza de prueba y deploy `1209b8c`.

## Sesión 61 · 2027-01-01 · Grafos técnicos y empresariales
César encargó incorporar Graphify en cada cambio técnico y crear conocimiento independiente por empresa desde el alta. Aplicación local de ADR-014 a ADR-017 y ADR-019. Sin ADR nuevo ni cierre de hitos. La publicación versionada por responsable y la raíz derivada son elecciones de implementación pendientes de validación. [Evidencia](../historial-sesiones/SESION-2027-01-01-61.md).

- Sesión 62 · Dirección de César para pruebas de pago: descartar el `/reset` local; pedir a Abel que implemente el reset real de pruebas en ActivaQR, exclusivamente para el contacto/número de César mientras estabilizamos el flujo. ALL no guardará estado de reinicio local; solo reenviará `/reset` y abrirá hilo nuevo cuando ActivaQR confirme. Sin ADR nuevo ni autorización de despliegue.
- Sesión 62 · Abel confirmó reset mínimo en ActivaQR (`d5a0e2a`, sin desplegar): solo borra continuidad e historial del contacto permitido; conserva perfil, identidades, pagos, tarjetas y solicitudes. Se acepta como alcance de prueba acotado. El Constructor implementa solo el puente `/reset` y queda pendiente de autorización para commit/despliegue tras verificar la API real con `dry_run:true`.
- Sesión 62 · Verificado en producción el reset mínimo de ActivaQR (`d5a0e2a` desplegado; solo César permitido): `dry_run:true` desde el contenedor del Constructor devuelve `200 ok:true code:dry_run` con los contadores esperados sin borrar nada; contacto sintético no permitido devuelve `403 test_reset_not_allowed`. El contrato real coincide con el puente local. Pendiente decisión de César sobre commit+despliegue del Constructor; no se ejecutó el reset real.
- Sesión 62 · César autorizó y se desplegó el puente `/reset` en el Constructor (`88ef92d`); la prueba real creó la conversación nueva `1be939f4-98de-4fe6-98f3-c6857cae2b90` (15:13:24) y confirmó el reset mínimo. El turno 12 quedó `shown` por `EVIDENCIA_INVALIDA` del historiador: se decide por separado (pendiente de autorización) (A) ampliar marcadores de rectificación explícitos y evitar que una resolución con cita de turno anterior bloquee el cierre, y (B) definir e implementar la regla de entrevista proactiva que guíe al pago cuando la ficha tenga foto, nombre/empresa, teléfono, correo y una o dos redes. No se implementó aún ni se cambió ADR.

- Sesión 62 · Criterio provisional de ensayo, sin ADR nuevo. Una red basta para orientar al pago tras resumir y confirmar. El indicador de entrevista no autoriza cobrar ni emitir.
- Sesión 62 · Diseño local pendiente de validación, sin ADR. Cambiar método junto al comprobador. Con enlace existente se guarda la solicitud sin alterar el cobro.
- Sesión 62 · Sin ADR nuevo. Ensayo con el contrato de Abel bf3f8c3. Solo sustituir el enlace al comprobar la invalidación interna y los datos del pedido.
- Sesión 62 · Excepción de César limitada a lectura de logs, último hilo y pedido en el VPS de ALL. Sin cambios funcionales ni ADR. Revisión de comprobante y retorno entre navegadores siguen como propuestas.
- Sesión 62 · César mantiene la entrega en el chat web y pausa cambios de reapertura y descarga hasta probar de nuevo. Sin ADR nuevo.
- Sesión 62 · César pide guardar como definitiva la imagen confirmada como logo en ActivaQR. Comprobantes privados separados. Sin aprobación de ADR ni despliegue.
- Cierre 62 · César reserva la revisión de OCR para el equipo de Abel. Sin autorización adicional de producción ni cambio de hito.

- 2027-01-02 · [Sesión 63](../historial-sesiones/SESION-2027-01-02-63.md) · Alcance pedido por César limitado al análisis. Sin ADR, cambios funcionales ni avance de hito.
- Sesión 63 · La exploración de dos públicos no modifica oferta ni alcance. Sin nuevo ADR.
- Sesión 63 · César acotó el ensayo a construcción alternativa de Contacto Digital sin tocar la línea vigente. Sin aprobación de integración, plantilla ni ADR.
- Sesión 63 · La ampliación del formulario se limita a la versión alternativa local. Sin ADR.
- Sesión 63 · César solicitó aplicar la alternativa desde Vista previa. Integración local únicamente. No se aprobó ADR ni despliegue.
- Sesión 63 · César se reserva el despliegue manual. La tarea de ALL termina en la conexión y verificación local. Sin nuevo ADR.
