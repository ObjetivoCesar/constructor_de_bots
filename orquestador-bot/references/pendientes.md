# Pendientes y decisiones abiertas

- [ ] Sesión 27 · Revisar en el Inspector el Seguimiento de un turno y su recuperación al siguiente. Prioridad sobre sesión 26. Cobro pausado. Al retomarlo, mostrar solo la Cajita sin menú ni WhatsApp y revisar el aviso de ClientTransactionId existente antes de reintentar. La sesión 26 documenta rotación confirmada y prueba por clic, posteriores a la lista antigua.

- [ ] Sesión 26 · Continuación de PayPhone. Código y documentación local conciliados con el reporte de Abel; quedan pendientes rotación de las claves expuestas, confirmación del despliegue, credenciales nuevas por canal seguro, separación de datos, PayPal sandbox y autorización de César para la prueba externa. Ver [guía](../../docs/operacion/GUIA-PRUEBAS-PAYPHONE-ALL.md) y detalle al final de este archivo.

- [ ] Sesión 26 · César comprueba ritmo y precio en el widget y retoma V2 ecc0b3b9 T1 (461 corregido técnicamente), 442 y 434. Investigar 152 y profesión en T2. Mantener V1 y V2. Validar el cierre contextual con entrega por ambos canales. La promesa está en el prompt. Queda implementar y comprobar en su etapa la recepción y entrega privada del paquete completo por el mismo chat. [Relevo anterior](../insumos-referencia/RELEVO-sesion-25.md).

- [ ] **Sesión 24 · Disponible para César**. [Widget integrado](http://127.0.0.1:8000/widget/memoria.html). Conversaciones personales, recarga sin historial, contraste de orden, correcciones y comprobación de etiquetas, evidencias y ficha. Si hay un fallo, conservar la ejecución y revisar la primera divergencia. H01, 5 y 6 abiertos.

- [x] Sesión 23 · Propuesta integrada aprobada en sesión 24. Los pendientes anteriores de H01 se revisan dentro de la entrega.

- [x] Sesión 22 · César aprueba el [orden de seis pasos](plan-maestro-hitos.md). Queda para el paso 5 evaluar una salida conjunta con posibles datos de ficha. Respetar EVO-013 y las operaciones separadas del Bibliotecario en Hito 6.

- [ ] Sesión 22 · [Primer contraste H01](../insumos-referencia/5.6.1-H01-primer-contraste.md). Revisar qué sobra o falta y si basta la pregunta literal para preservar el orden. Esperar a César antes del siguiente caso.

- [ ] **Prioridad vigente · sesión 22.** [H01 · Información al iniciar el turno](../insumos-referencia/RELEVO-H01-laboratorio-sesion-22.md). Idea y esquema con César, código acotado tras revisión y prueba personal en laboratorio. Sustituye arranques anteriores.

No asumir respuestas a estos puntos. El Orquestador debe actualizar su estado cuando exista evidencia o una decisión de César.

## Encargos históricos de análisis previo a construcción
- [ ] **Nomenclatura de base de datos y tablas bajo marca ALL (multi-empresa / multi-producto):** Analizar y proponer a César una convención de nombres agnóstica (por ejemplo en inglés técnico o bajo el paraguas **ALL**) que evite acoplar tablas a una sola empresa o producto (no usar `activaqr_clientes`, `ad_*`, etc.), contemplando que la fábrica alojará múltiples empresas de César (ActivaQR, barberías, gimnasios, etc.).
- [ ] **Convención oficial de carpetas del proyecto (multi-empresa / multi-producto):** Diseñar y proponer una estructura estándar de directorios para código, documentación, configuración, assets globales de la marca **ALL** y assets/espacios aislados por empresa y producto, para incorporarla a las reglas de la skill antes de crear carpetas como `public/logos`.
- [x] Logo oficial ALL archivado en assets/all/all.jpg y aplicado al widget en sesión 13.
- [ ] **Verificar carga automática en sesión nueva (cierre Hito 0):** Comprobar al abrir una conversación nueva desde cero que Antigravity carga automáticamente `.agents/rules/orquestador.md` (→ `.agents/AGENTS.md`) y reconoce `.agents/skills/orquestador/SKILL.md`, además de recuperar las 5 capas de memoria.

## Antes de programar
- [x] Confirmar que la sesión nueva activa y lee la skill/documentación (comprobado en `SESION-2026-12-25-02.md`).
- [ ] **Validar Microobjetivo 1.1 (César):** Revisar y aprobar el inventario completo de fuentes y repositorios (incluyendo `orminorth` y los hallazgos RAG de ActivaQR) en `SESION-2026-12-25-02.md`.
- [x] **Incorporar o indicar ruta de Horminor:** Confirmada por César (`C:\Users\Cesar\Documents\GRUPO EMPRESARIAL REYES\PROYECTOS\Julio Villavicencio\orminorth`) e inventariada en solo lectura.
- [x] **Definir qué hacer con el bot de CRM V2:** Descartado por César (`ADR-012`). No se auditará su flujo antiguo.
- [ ] **Validar Microobjetivo 1.2 (César):** Revisar y aprobar el mapa real del agente Gato (`SESION-2026-12-25-02.md` y `EVO-008`).
- [ ] **Microobjetivos siguientes (sin iniciar hasta validación):** Auditar la skill de bases de datos (`bibliotecario-datos` / `custodio-bd-horminor`) y revisar los insumos RAG de ActivaQR como microobjetivos separados.
- [ ] Revisar `ESTANDAR_CREACION_SKILLS_v7.0` solo cuando corresponda diseñar skills de la fábrica ALL.
- [x] **Siguiente conversación — Microobjetivo 1.4:** Auditadas `bibliotecario-datos` y contratos de `custodio-bd-horminor` en `orminorth`, más `hefesto-tecnologia` (`arquitecto-datos` / `hefesto-builder`), contrastadas con `EVO-013`. Archivado en `orquestador-bot/auditorias/horminor-bd/AUDITORIA-SKILLS-BD.md`.
- [x] **Validar Microobjetivo 1.4 (César):** Aprobado y cerrado por César (2026-12-25).
- [x] **Copiar `230 preguntas` al proyecto (insumo sin editar):** Copiado a `orquestador-bot/insumos-referencia/230 preguntas` para auditarlo en el siguiente chat.
- [ ] **Investigar documentación oficial de Zernio / Meta (antes de conectar canales reales):**
  - Precios y cuotas vigentes (César reporta 10.000 mensajes salientes y \$1 / 10.000 extra; ventana gratuita de 7 días en WhatsApp de campañas — verificar vigencia).
  - Si Zernio entrega `referral` / `ad_id` / `campaign_id` en campañas pagadas (Click-to-DM).
  - Si Zernio expone el texto/caption del post y el árbol de respuestas anidadas (sub-comentarios) en comentarios.
- [ ] **Secuencia de fuentes pendientes antes de aprobar arquitectura ALL:**
  - [x] 3) Auditar skill de bases de datos de Horminor (`bibliotecario-datos` / `custodio-bd-horminor`) + Hefesto (`hefesto-tecnologia`) — **cerrado por César**.
  - [x] 4) **Microobjetivo 1.5:** Auditados insumos RAG / preguntas de ActivaQR y leído completo `ActivaQR_Expediente_y_FAQ_2026-12-26.md` — **cerrado por César**.
  - [x] 5) **Síntesis ALL y cierre de Hito 1:** `ADR-014`, `ADR-015`, `ADR-016`, `ADR-017` y `ADR-018` **aprobadas** por César (2026-12-26). **Hito 1 cerrado.**
- [x] **Validar Microobjetivo 2.1 (César):** Entorno local Docker (`compose.yaml` con PostgreSQL `18.7` + Adminer solo lectura en `127.0.0.1:8088` + `.env.example` + `.gitignore`) **cerrado por César** (2026-12-26, captura de `permission denied for schema public` en `SESION-2026-12-26-03.md`).
- [x] **Validar Microobjetivo 2.2 (César):** `dbmate` (`ADR-019`) + tablas `company` y `product_instance` + RLS + seed sintético **cerrado por César** (2026-12-26, captura de `product_instance` en Adminer, `SESION-2026-12-26-03.md`).
- [x] **Validar Microobjetivo 2.3 y cierre de Hito 2 (César):** Rol `all_app` (`NOBYPASSRLS`), [ENTORNO-LOCAL.md](file:///c:/Users/Cesar/Documents/GRUPO%20EMPRESARIAL%20REYES/PROYECTOS/CRM%20OBJETIVO/Constructor%20de%20bots/docs/operacion/ENTORNO-LOCAL.md), [PLAN-MUDANZA-VPS.md](file:///c:/Users/Cesar/Documents/GRUPO%20EMPRESARIAL%20REYES/PROYECTOS/CRM%20OBJETIVO/Constructor%20de%20bots/docs/operacion/PLAN-MUDANZA-VPS.md), respaldo `tmp/backup_all_local.sql` y reinicio Docker **cerrados por César** (2026-12-26, captura de `company` en Adminer, `SESION-2026-12-26-03.md`). **Hito 2 cerrado.**
- [x] **Validar Microobjetivo 3.1 (César):** `bibliotecario-datos` `v0.1.0` + `GUIA-USO-Y-EJEMPLOS.md` **cerrados por César** (2026-12-26, `68/68` checks + 3 ejemplos JSON validados + Árbitro Adversarial `APROBADO` en r3, `11.236` chars < `15.000`).
- [x] **Validar Microobjetivo 3.2 (César):** migración `db/migrations/20261226000002_observability_and_input_events.sql` (`input_event`, `execution_trace`, `system_log`, RLS por ambos IDs, cast `::uuid`, índice parcial `deleted_at`, `CHECK`s y `system_log` append-only) + instalación/conexión de **DBeaver Community (`26.3.1`)** y atajos en [ENTORNO-LOCAL.md](file:///c:/Users/Cesar/Documents/GRUPO%20EMPRESARIAL%20REYES/PROYECTOS/CRM%20OBJETIVO/Constructor%20de%20bots/docs/operacion/ENTORNO-LOCAL.md) / `SKILL.md` §12 **cerrados por César** (2026-12-26, captura DBeaver, `SESION-2026-12-26-05.md`). `BD-003` diferido a `PLAN-MUDANZA-VPS.md`; `BD-006` diferido a migración CRM.
- [x] **Validar Microobjetivo 3.3 (César):** esqueleto FastAPI en `apps/api/` + servicio `api` (`127.0.0.1:8000`) **implementado y verificado técnicamente**, y validado a través del widget de 3.4. Incluye validación `jsonschema` v0.1.0, `set_config(..., true)` equivalente a `SET LOCAL`, consulta `input_event` con `AND deleted_at IS NULL`, `POST /api/v1/local/messages`, `GET /api/v1/local/traces/{trace_id}` y filas reales en las 3 tablas. Primera traza de prueba: `6b30e8c1-2417-43b9-b26a-6cef4d7e4b3b`. Traza posterior a revisión independiente: `f99cd8c6-329c-4d74-a7ec-1b325fc70a42`. R3-01 evaluado sin cambio; R3-02 diferido hasta leer contexto/expediente. Revisión independiente sin bloqueantes; `BD-009` (append-only real de `execution_trace`) diferido pre-VPS. Evidencia: `SESION-2026-12-26-06.md`. César aclaró que Swagger no es la forma en que quiere probar (espera widget); autorizó avanzar a 3.4 el 2026-12-26. **Validado funcionalmente por César y cerrado el 2026-12-26** mediante la prueba real del widget de 3.4 (envío, confirmación, mapa, historial y consulta en DBeaver).
- [x] **Validar Microobjetivo 3.4 (César):** widget local en `http://127.0.0.1:8000/widget/` (la raíz redirige) + mapa semáforo + timeline SSE + historial de ejecuciones anteriores + inspección por nodo. **Implementado y verificado técnicamente**, con **prueba funcional de César**: ejecutó la consulta del widget en DBeaver y obtuvo las 3 filas correctas con `trace_id = 4d9b5380-574c-4739-9c17-a2df69d57804`; se verificó coincidencia exacta en PostgreSQL. Preguntó por qué no encontraba los textos: se le explicó que el texto viaja y se muestra en la pestaña pero **no se guarda** (Hito 6) y que no hay respuesta automática (Hito 4). César confirmó el 2026-12-26: *"SI todo ok validado"*. **Microobjetivo 3.4 validado funcionalmente y cerrado**. Queda fuera del cierre: guardado del texto (Hito 6) y respuesta conversacional con LLM (Hito 4). Evidencia: `SESION-2026-12-26-07.md` §7-9.
- [x] **Validar Microobjetivo 4.1 (César):** recorrido vertical con texto y audio en `http://127.0.0.1:8000/widget/`: respuesta real de Gemini, transcripción real de Groq, mapa/timeline con etapas reales y errores/timeouts en rojo. **Validado funcionalmente por César y cerrado el 2026-12-26** (*"Perfecto esta probado"*). Incluye `apps/api/app/llm.py` (DeepSeek principal, Gemini pruebas/cascada), `apps/api/app/stt.py` (Groq), endpoints `POST /api/v1/local/messages` y `POST /api/v1/local/audio-messages`, y widget con texto/grabación/subida de audio. Evidencia real: texto `cd327881-4151-478e-8bd7-dfb3554f7084`; audio `3ae6b8ce-c043-47e1-9b4c-bbca7826543f`; timeout `58b787af-2099-43ee-81ff-bafc366eb97c`. DeepSeek queda pendiente de verificación porque `DEEPSEEK_API_KEY` llegó vacía al contenedor; no se afirma que esté probado. El texto/audio/transcripción no se guardan (Hito 6) y no hay conocimiento de producto (Hito 5). Evidencia: `SESION-2026-12-26-08.md`, `EVO-022`, `ADR-020`.
- [ ] **DeepSeek (diferido por César, no bloquea):** adaptador implementado pero no verificado; `DEEPSEEK_API_KEY` llegó vacía. El Hito 4 se cerró con Gemini/Groq (`ADR-021`). Retomar solo cuando César lo solicite; no afirmar que DeepSeek está probado.
- [x] **Validar Hito 5 / Microobjetivo 5.1 (César; implementado, verificado y cerrado):** primera respuesta basada en conocimiento autorizado de Contacto Digital. Fuente principal: `ActivaQR_Expediente_y_FAQ_2026-12-26.md` (110 FAQ solo Contacto Digital) copiada a `products/activaqr/contacto-digital/knowledge/`. El widget responde con fuente visible y etapa real `knowledge.consulted` con `source_refs`; los casos `[VALIDAR]`/`[PILOTO]` quedan `waiting_human`; sin fuente queda `skipped` y se ofrece revisión humana sin inventar. Pipeline clicable con etapas reales únicamente (`input.*`, STT si aplica, `knowledge.consulted`, `llm.completion`, `system_log`); sin nodos ficticios de orquestador/razonador (`ADR-004`) y sin taller de prompts. Sin tablas nuevas, Hito 6, videos, OCR, extracción de ficha, canales reales ni producción. Evidencia: texto `0a21d2f7-2937-45b7-bec3-a596c2215faf`; bloqueado `10c803ce-a208-45db-ab60-7d75ffeec44d`; sin fuente `246f7b12-e06a-4817-956b-e6578b698fad`; audio `e8a91cf5-2e0a-405b-a990-df0c3db0705a`. **Validado funcionalmente por César y cerrado el 2026-12-26.** César precisó el límite: responde a lo que encuentra en la fuente; lo que exige razonamiento adicional queda para microobjetivos posteriores del Hito 5. Evidencia: `SESION-2026-12-26-09.md` §10.
- [x] **Validar Hito 5 / Microobjetivo 5.2 (César; implementado, verificado y cerrado):** razonamiento mínimo de dos intenciones con Gemini y fuentes autorizadas. Una pregunta con precio + requisitos responde ambas partes (FAQ 048/052) y muestra `reasoning.completed` con intenciones/FAQ/resultado/fuentes. Una parte `[VALIDAR]`/`[PILOTO]` o sin fuente se declara honestamente (`partial`/`blocked`/`no_match`) y ofrece confirmación humana cuando aplica; no se inventa. Pipeline real: `input.*` → `reasoning.completed` → `knowledge.consulted` por intención → `llm.completion` → `system_log`; sin ficha, memoria, más de dos intenciones, tablas nuevas, canales reales ni producción. Evidencia: dos intenciones `e601211b-5924-447a-a4bc-4c7ba9f798b0`; parcial `[VALIDAR]` `0bf86b4f-9341-4e51-bb52-502bf113e873`; una intención `6ffd8a6e-1037-41e4-a7aa-9dd79bb3fe3d`; sin fuente `f698b3f8-872d-4c9f-b683-4b6c79302c3e`; audio `4823174c-e406-4b17-97da-98e13395813c`. Detalle: `SESION-2026-12-26-10.md` §9. **Reorganización del widget verificada (2026-12-26, §10):** 4 pestañas (`Probar`, `Respuesta`, `Pipeline`, `Línea de tiempo`), auto-cambio a `Respuesta` tras enviar, texto de respuesta y fuentes primero en `Respuesta`, intenciones/fuentes arriba en el detalle de etapa, navegador escritorio/móvil con 0 errores y sin desbordamiento; evidencia nueva `e5ce8157-802c-4437-a917-7f6b6550147b` (dos intenciones) y `0003ec94-1add-4295-b4ff-1390ebf78c27` (parcial). **Validado funcionalmente por César y cerrado el 2026-12-26** (*«cerrado el 5.2, continuemos»*). Evidencia: `SESION-2026-12-26-10.md` §11.

- [x] **Validar Hito 5 / Microobjetivo 5.3 (César; implementado, verificado y cerrado):** extracción de ficha en el mismo mensaje, aprobada con tres condiciones (mostrar la ficha en el widget, usar `CHATBOT-CONTACTO-DIGITAL-TODO.md` como esquema/formato y listar preguntas para Abel). Llamada LLM separada (`dossier_extractor`, prompt `5.3.0-dossier`) con catálogo de 21 campos, evidencia literal verificada por backend, omisiones explícitas, normalización de WhatsApp/email/redes/URL/etiquetas y resumen `extracted`/`empty`/`failed`. El widget muestra la tarjeta en `Respuesta` (valores/evidencia solo en pantalla) y `Pipeline` muestra `dossier.extracted` sin valores ni evidencia; la traza guardada se ve sin valores. Sin migración, contratos nuevos, pedido, cobro, correo, WhatsApp ni memoria entre mensajes. Evidencia: API `b437c359-833d-4290-8ebe-6b520775975c` (negocio completo), `5e2429e6-2e9e-4959-9ecc-59ebef72b34e` (persona), `d1066c9f-4abd-4f0e-8887-34311c7ab092` (vacío); navegador `01148795-ab6a-466c-8318-3aeb34e08589` y `921214a2-973b-46b6-a839-d650eb69904f`; móvil 390 sin desbordamiento. Detalle: `SESION-2026-12-26-10.md` §13 y `EVO-026`. **Validado funcionalmente por César y cerrado el 2026-12-26** (*«está excelente el 5,3 … avancemos al siguiente»*, §14). Las mejoras detectadas pasan a 5.4; no se reabre 5.3.
- [x] **5.4 validado funcionalmente por César y cerrado.** FAQ 053, opción A, vigente desde el 26 de diciembre de 2026. Ver sesión 11.
- [ ] **Evaluar TypeSafe Jev para otros módulos (posterior a 5.2; no bloquea):** candidato para clasificación/enrutamiento empresa-producto, intención/urgencia, validación de respuestas grounded y, más adelante, `Box` en imágenes. No reemplaza redacción ni STT. Antes de adoptarlo: comparar contra la base Gemini en un conjunto fijo de casos (calidad, latencia, costo, calibración de confianza y fallos), revisar privacidad/retención/early access y aprobar una ADR; clave solo en backend/`.env`. Objetivo: optimizar manteniendo o mejorando calidad, nunca degradarla. Fuentes: `https://typesafe.ai/`, documentación y `SESION-2026-12-26-10.md` §7-8.
- [ ] **OCR/imágenes (posterior a 4.1):** evaluar DeepSeek y Gemini con imágenes reales de César cuando se apruebe un microobjetivo específico; no implementado ni activado en 4.1.
- [ ] **Ubicar logo oficial de ALL en `assets/all/`.**
- [ ] **Bandeja de correcciones pendientes (revisar al abrir sesiones en Antigravity):**
  - **FAQ 053 resuelta.** 5.4 cerrado por validación de César.
  - **FAQ 052 resuelta en 5.5.** Profesión recomendada y opcional.
- [ ] **Verificar autocarga de `AGENTS.md` raíz en herramientas externas:**
  - [x] **OpenCode (prueba con huella) — APROBADA 2026-12-26 (openCode):** se abrió sesión nueva y se pegó la huella; OpenCode cargó automáticamente `AGENTS.md` raíz → activó la skill Orquestador → leyó los archivos reales (`decisiones.md`, `productos.md`, `pendientes.md`, `bitacora.md`, etc.) y respondió **ActivaQR — Contacto Digital**, **`ADR-018`** y la prohibición de producción/canales reales/leer `.env`. Registrado en `SESION-2026-12-26-02.md`. (Verificado técnicamente; pendiente confirmación formal de César si la requiere.)
  - [ ] **Codex (lunes, cuando se renueven créditos):** consultar qué archivo/carpeta lee siempre al iniciar y enlazarlo hacia `AGENTS.md` raíz o al protocolo si usa una ruta propia.
- [ ] **Resolver ítems `[VALIDAR]` y `[PILOTO]` de `ActivaQR_Expediente_y_FAQ_2026-12-26.md` (Parte IV, §13):**
  - Límites exactos de ventas **30 y 100** en escala mensual de vendedores (y si es tramo o retroactivo).
  - Contenido/audio real de los 3 videos Bunny.net (`cambio.mp4`, `comparacion.mp4`, `escalabilidad.mp4`, hoy `403`).
  - Condiciones de retiro/canje/vigencia de cashback, garantía de 7 días, factura, métodos de pago y edición de saludo/video.
- [ ] **Formalizar recomendación técnica en ADR (antes de Hito 2):** aprobar **Python + FastAPI + PostgreSQL único** (`company_id` + `product_id` obligatorios + chequeo determinístico al **módulo de logs** + refuerzo RLS futuro).
- [ ] **Evaluar mecanismo de edición/QA en vivo (futuro):** frontend de empresa para prohibiciones de prompt y datos cambiantes (patrón Titanus) vs número de lista blanca solo para QA rápido.
- [ ] **Comunicación a Abel (Horminor):** entregar `orquestador-bot/auditorias/gato/FALLOS-E-INFORME-ABEL.md` (`F-01` a `F-10`, incluye desfases de versión y roles de skills BD) cuando César lo considere oportuno.
- [ ] Confirmar si `Constructor de bots` alojará el código nuevo desde cero y definir stack definitivo tras revisar `orminorth` (ej. Python/FastAPI vs TypeScript/Next.js).
- [ ] Curar o redactar desde cero el conocimiento/Q&A exclusivo de **Contacto Digital** (los insumos encontrados `activaqr_rag_inputs.md` mezclan 3 productos; `230 preguntas` y `rag_inputs` no han sido leídos aún).
- [ ] Confirmar framework, lenguaje, ORM, gestor de paquetes y estrategia de pruebas.
- [ ] Confirmar PostgreSQL/versión compatible antes de ejecutar Compose y crear migraciones.
- [x] Elegir proveedor/modelo LLM tras comparar calidad, precio, latencia, privacidad y límites. Resuelto en `ADR-020`/`ADR-021`: Gemini activo para texto, Groq para audio y DeepSeek diferido sin verificación.
- [ ] Acordar estructura del contrato de eventos/trazas.
- [ ] Definir datos de prueba y reglas de minimización/retención.

## Del producto Contacto Digital
- [x] **Precio y métodos de pago.** Opción A aprobada por César desde el 26 de diciembre de 2026. FAQ 053 v2. Ver sesión 11.
- [x] **5.5 cerrado por César.** Fuente v4, dos QR y revisión de transferencia con FAQ 111. Sesión 11, EVO-028.
- [ ] **5.6 abierto, sesión 12.** Acordar si la ficha y la aclaración duran solo en la pestaña hasta reiniciar, recargar o cerrar. Razonamiento contextual y ambigüedades. Delimitar un caso observable y acordar el alcance temporal de la ficha antes de programar. Relevo en tmp/PROMPT-INICIO-5.6.md.
- [ ] **Esquema de ficha (referencia de guía, 5.3):** implementado el catálogo de 21 campos (mínimos `tipo_perfil`, nombres+apellidos o `nombre_negocio`, WhatsApp, email; recomendados/opcionales profesión, empresa, bio, productos/servicios, dirección, etiquetas, web, Google Business, redes, foto). `slug`/`template_id` quedan fuera de 5.3. Confirmar con Abel el contrato versionado de `bot-create` y reglas de validación.
- [x] **Inventario de preguntas.** v4 contiene 111 FAQ, 80 autónomas y 31 para revisión humana. Sigue pendiente validar variantes ambiguas y uso contextual de videos.
- [ ] **Inventariar videos, URLs, transcripciones y objetivo/contexto de uso:** 3 videos referenciados hoy dan `403` (ver `[VALIDAR]`/`[PILOTO]`); no se usan en respuestas.
- [x] **Límites de 5.4.** Tarjeta y Bitcoin derivan a revisión. Procedimientos, enlaces y otras monedas siguen sin autorizar.
- [ ] **Consentimiento y edición.** Se puede explicar el enlace y la clave privada. Siguen pendientes tratamiento de datos, bajas, reenvío, límites y condiciones de edición. No prometer gratuidad ilimitada.
- [x] **Recibidas las 20 respuestas de Abel** por medio de César (26 de diciembre). Consultar [cuestionario y respuesta original](../../docs/operacion/PREGUNTAS-ABEL-CONTACTO-DIGITAL.md). César eligió A para 5.4.
- [ ] **Integración futura, fuera de 5.4.** Confirmar despliegue y versión documental, entorno aislado y limpieza, buzón y contenido, permisos y rotación, campañas, protección de archivos y responsable de pruebas. Resolver el manejo de edit_code antes de persistir datos, pues permite modificar el perfil y no vuelve en reintentos.

## Arquitectura posterior
- [ ] **Respaldos y recuperación ante desastres en producción (coordinar con Abel):** separar **código en GitHub privado** (nunca subir dumps de BD ni `.env`) de **respaldos diarios cifrados de PostgreSQL** (`pg_dump`) en almacenamiento **externo inmutable** fuera del servidor principal (no únicamente en la misma cuenta de cPanel), con plan de restauración en servidor limpio + rotación de claves.
- [ ] Definir modelo de identidad y deduplicación de personas si se incorporan canales.
- [ ] Definir seguimiento/agendamiento y reglas de autorización.
- [ ] Definir aislamiento de varios productos a nivel de esquema/datos.
- [ ] Diseñar la futura UI «+ Nuevo producto» tras aprender del primer producto.

## Fuera de alcance por ahora
- Conexión real con WhatsApp/redes.
- Escritura en producción o ejecución de cobros.
- Construcción de Business, Catálogo y E-commerce.
- Despliegue público/VPS.
- **Cruces transversales entre todos los productos (Gato v2 interno):** pertenecen al **CRM interno de la empresa de César**, no a la fase actual de la fábrica de bots ALL. Se mantiene anotado en `EVO-013` para retomarlo en su momento.
- [ ] **Integración futura fuera de 5.5.** Distinguir comprobación de transferencia de confirmación inmediata de PayPhone/PayPal. Definir evidencia de pago efectivo antes de autorizar entrega. No confiar en la sola afirmación del cliente.

## Revisión de 5.6 — sesión 12
- [ ] Prioridad actual por indicación de César. Revisar tmp/ActivaQR-5.6.html, especialmente 1, 10, 26, 36 y 37. Acordar criterio de ruta antes de modificar el razonador y el redactor. La prueba de ficha queda diferida.

- [ ] Actualización de sesión 12. Sustituye la revisión de puntuaciones como prueba de 5.6. Revisar con César el prompt y las rutas del ensayo aislado. Acordar qué evidencia identifica el producto en el canal antes de integrar. Pendiente evaluación en widget. Sin nuevas autorizaciones de persistencia.

### Segundo turno y derivación futura · sesión 12
- [ ] 5.6.1. Probar la misma respuesta breve ante dos preguntas distintas de Alejandra. Presentar antecedentes por autor, preservar la petición literal y distinguir continuación, corrección y cambio de tema. Acordar límite temporal y cuándo proponer el primer aviso sin duplicarlo. Sin persistencia.
- [ ] Hito 6. Al definir el Historiador, recuperar mensajes del usuario y las respuestas efectivamente emitidas por Alejandra, diferenciados del resumen y de las hipótesis internas.
- [ ] Futuro multiproducto, diferido por César. Cuando existan productos autorizados, reevaluar «otro servicio» tras aclaraciones como «cotizaciones» o «software para atención al cliente». Si hay encaje confirmado, evaluar el relevo al flujo correspondiente con contexto mínimo, origen y expedientes separados (ADR-013). Evitar avisos duplicados y mantener alternativa humana si falta destino. Sin activar productos ni integraciones hoy.

- [ ] 5.6.1, sesión 12. Revisar con César protocolo-delegacion.md y los límites para omitir interpretación. Cuando se construya el módulo, incorporar la instrucción al prompt operativo y probar cita contextual, corrección y bloqueo de duplicados. Dejar la entrega real fuera de la etapa local.

- [ ] 5.6.1 disponible para César en http://127.0.0.1:8000/widget/. Validar aclaración, continuación y cambio de ruta. La prueba técnica de dos «Cotizaciones» quedó ejecutada (sesión 12). Falta acordar ventana definitiva y validar personalmente. No avanzar hasta confirmación.

- [ ] 5.6.1. César probará personalmente la ruta social y los mensajes que combinan saludo y consulta. Sin cierre.
- [ ] Redacción comercial del Hito 5. Caso de tarjetas personales y YouTube de César. Responder primero, explorar problema y consecuencias sin atribuírselas, presentar solución y cerrar con una acción pertinente. Ejemplo basado en 035 y 039: «Sí, puedes imprimirlo en tus tarjetas. Si cambias de número, actualizas la ficha y el mismo QR sigue funcionando. ¿Quieres que preparemos el tuyo?». Distinguir el QR de datos impresos que sí quedarían obsoletos. Evitar prometer cinco minutos, edición ilimitada o garantías sin fuente. Adaptar calidez y extensión al mensaje.

- [ ] 5.6.1 sigue abierto. Revisar dirección de la oferta, seguimiento de compromisos no verificados y referente de ubicación. Distinguir comentarios sobre la atención. Propuesta de comparación controlada entre modelos con idénticas condiciones, separada del cambio del prompt. Ver sesión 12.

- [ ] 5.6.1-context.6 y DeepSeek configurados. César comprobará en el widget la primera respuesta real y las rutas ante invitación, proforma, dirección y crítica. No comparar causalmente el modelo con Gemini sin aislar el prompt.

- [ ] Diagnosticar CONTEXT_INVALID por códigos seguros sin conservar texto. Evaluar tomar la entrada original del servidor para una sola necesidad y mantener evidencia literal al separar necesidades. Caso embajada. Pruebas de César.

- [ ] 5.6.1 en pausa. Resolver quién formula aclaraciones y preguntas de descubrimiento, tratamiento de mensajes mixtos y cierre social sin CTA. Conservar copia editada por César. Jev sigue como candidato por evaluar.

- [ ] 5.6.1 en pausa. Aclarada la separación entre router y comunicación. Revisar conjunto de rutas, motivos, prioridad, mensajes mixtos y controles de silencio. La persistencia del diálogo continúa en Hito 6.

- [ ] 5.6.1, sesión 13. Revisar el borrador de cinco salidas de César. Delimitar Seguimiento y Administración, saludo y aclaración directa, mensajes mixtos, proveedores y coincidencia entre producto claro y oportunidad. Las diez rutas de sesión 12 quedan como antecedente. Diagnóstico de CONTEXT_INVALID y evaluación de Jev diferidos. Implementación en pausa.
- [ ] Sesión 13. Revisar RC-01 con César, luego casos RA y RT. Separar revisión de muestras de ejecución real con LLM. Acordar alcance de 5.6 sin adelantar Hito 6.
- [ ] Prioridad de sesión 13. RC-01 en pausa. Discutir flujo principal con producto opcional. Contrastar nombres y criterios con el ADN que aportará César antes de redactar el descubrimiento.
- [ ] Jev. Disponibilizar una credencial segura al proceso sin leer archivos de secretos. Verificar modelos y control 47 antes del lote. Revisar las etiquetas propuestas, especialmente proveedores (32).
- [ ] Prioridad al retomar 5.6.1. Revisar con César las dos preguntas del plan, el destino de ofertas entrantes y la vista Solo Jev antes de implementar o probar. El borrador español y el evaluador provisional deben alinearse. Sin avance a redactores.
- [ ] 5.6.1. Dos preguntas definidas. Pendiente revisar borrador 2, informe manual en Solo Jev y máximo propuesto de tres respuestas directas por asunto. Siguen pendientes proveedores, asuntos de áreas distintas y validación. Sin implementación ni pruebas todavía.
- [ ] 5.6.1, sesión 13. Discutir matriz 15 + 6, especialmente invitaciones, proveedores, contacto dirigido, doble gestión y límites del catálogo. Confirmar reglas de QR y pausa humana antes de diseñar bypass. Precio de consulta y descuento pendientes fuera de Jev.
- [ ] RECORDATORIO para César al retomar el Redactor Comercial (RC), antes de habilitar instrucciones de transferencia. Configurar por canal privado los datos bancarios autorizados para cobro. No incluirlos aquí, en el chat ni en prompts. Consulta de USD 25 y descuento siguen en discusión.
- [ ] Prioridad vigente 5.6.1. Sustituye pendientes de acceso y arranque de Jev. César revisará el laboratorio, etiquetas iniciales, falla 63 y precisión de finalidad comercial. Mantener 26 activas. Si se ajustan criterios con resultados de reserva preparar un nuevo grupo independiente. Sin conectar producción.
- [ ] Caso TikTok de sesión 13. Acordar si una referencia a contenido externo sin asunto identificable debe ir a Directo. Conservar predicción original y separar los ejemplos de desarrollo de la reserva.
- [ ] PRÓXIMO CHAT · 5.6.1. Leer [relevo de sesión 13](../insumos-referencia/RELEVO-5.6.1-Jev-sesion-13.md). Revisar primero predicción y acción en TikTok, restaurante, archivo del médico y halago. Agenda se evaluará por separado. Mantener referencias y 26 preguntas activas.
- [ ] 5.6.1 · Sesión 14. Relevo leído. Pendiente confirmar con César las cuatro expectativas y tratar como revisión humana la ambigüedad de TikTok si faltan señales. Sin programar.
- Sesión 14. Revisar con César si conviene probar criterios de producto con ejemplos contrastados antes de cambiar lab-1.
- Sesión 14. Revisar con César la comparación de ADN, en particular TikTok, producto del médico y cobertura parcial del restaurante. Sin adopción.
- Sesión 14. Revisar con César cómo calificar la siguiente acción comercial del caso hospital sin alterar la etiqueta humano.
- Sesión 14. Revisar redacción propuesta de Flujo y Producto y criterio de revisión por César dentro de las opciones existentes.
- Sesión 14. Prioridad del próximo chat 5.6.1-P01. Revisar solo Flujo comercial con el texto de César. No repetir el reinicio. Esperar validación antes de Producto.
- Sesión 15. 5.6.1-P01 abierto. Acordar con César la instrucción y la alternativa Comercial antes de experimentar con ADN constante. Sin avanzar a Producto.
- Sesión 15. Contrastar compra ordinaria, necesidad implícita, hospital y dueño de cadena. La asignación personal sigue sin implementar.
- Sesión 15. Confirmar variante de Flujo para comparar con el taller sin reiniciar historial.
- Sesión 15. Supera la espera de autorización de P01. Falta prueba personal de César con solo Flujo y ADN, revisar confianza y costo. No avanzar.
- Sesión 15. Acordar con César el límite Comercial/Directo en solicitudes de servicios sin oferta confirmada. Sin validación global.
- Sesión 15. Revisar borrador de Oportunidades, en particular si letreros y adhesivos los explora el bot o los revisa César. Solo Flujo activa.
- Sesión 15. Sustituye la espera de activación. César probará ambas preguntas y revisará opciones, confianza y costo. Hito 5 abierto.
- Sesión 15. Contrastar con César la clasificación del laboratorio de Zamora antes de modificar instrucciones.
- Sesión 15. Probar Zamora con la revisión 413e12787237 y corregir borradores, incluida Atención directa. Sin activar preguntas adicionales ni cerrar Hito 5.
- Sesión 15. Versión base dd4d5c14c933. Revisar un turno nuevo y comprobar Revisiones usadas con un mensaje diferente. Evaluar costo y clasificación sin reiniciar ronda.
- Sesión 15. Revisar Soporte, Seguimiento y Administración y el uso de Atención directa como salida de la pregunta principal.
- [ ] Sesión 16. Revisar Soporte_Servicios y el peso cronológico del historial con César. Faltan fecha y hora automáticas para comparar turnos. Al terminar las preguntas, realizar ingeniería inversa de versiones, correcciones, casos y costos y construir la skill generadora de preguntas para Jev de la fábrica ALL. [Encargo original](../historial-sesiones/SESION-2026-12-28-16.md).
- Sesión 16. Revisar las cinco redacciones con César y contrastar la misma frase del QR con compra acreditada y en una conversación inicial. Solo propuesta documental.
- Sesión 16. Revisar únicamente 03B con César. Mantener fuera del clasificador las escalas de comisión divergentes entre expediente v4 y A01 hasta conciliarlas.
- Sesión 16. Revisar turno f528d671 de la clínica con César, clasificación comercial y baja confianza estratégica. Probar contrastes de contexto. Sigue pendiente la ingeniería inversa de la skill de preguntas.
- Sesión 16. Validar editor doble con la prueba del doctor, sin asignar calificación en nombre de César. Hito 5 abierto.
- Sesión 16. Valorar revisión del destino final y observaciones de respuesta fuera de las preguntas de Jev. Evitar repetición de la misma alternativa en el selector.
- Sesión 16. César probará la ronda lab-rutas-2 y revisará el efecto de los contraejemplos. El editor por pregunta anterior se sustituye por una revisión global.
- Sesión 16. Comprobar con César la terminología unificada de los resultados de ronda 2.
- Sesión 16. Siguiente encargo tras P01: ingeniería inversa y skill generadora de preguntas Jev de ALL. Revisar la distinción entre módulo no aplicable y error antes de generalizar contraejemplos. Calibración y validación de 5.6.1 pendientes. [Relevo](../insumos-referencia/RELEVO-5.6.1-P01-cierre-sesion-16.md).
- [ ] Sesión 17. Revisar con César la [propuesta de estructura y contraste de 03A](../historial-sesiones/SESION-2026-12-28-17.md) antes de implementar la skill. Sin cambio de ronda, preguntas, ADR ni hito.
- [ ] Sesión 17, segunda revisión. Sustituye la prioridad anterior de revisar primero 03A. Revisar con César el pipeline de entrevista, ADN, arbitraje y premisa antes de diseñar la skill. Sin evaluación operativa ni costos en esta fase.
- [ ] Hito 6 · Identidad y expedientes persistentes. Abel advierte que una compra en visita o llamada puede carecer de historial de chat. César propone recuperar la ficha por teléfono mediante el Bibliotecario dentro de la empresa correspondiente. Contemplar coincidencia dudosa y datos faltantes. Pendiente de diseño y validación.
- [ ] **Antecedente de sesión 17, retomado en H01.** Retomar 5.6.1, sin avanzar de microhito. Propuesta para revisión humana en el [relevo corregido de sesión 17](../insumos-referencia/RELEVO-sesion-17-flujo-comercial.md). Contrastar una misma respuesta breve con dos antecedentes comerciales distintos. No hay integración aprobada. Comercial es prioridad de negocio. Las revisiones de la skill quedan diferidas hasta retomar la fábrica.
  - Precisión de sesión 18. Queda por decidir el uso automático de Jev entre el Historiador y Alejandra en el chat habitual. Conservar el laboratorio implementado y la instrucción de continuidad existente. Sin reabrir P01.
- [ ] Sesión 18, aplazado durante H01. Revisar con César el [primer turno Comercial](../insumos-referencia/5.6.1-comercial-widget.mmd) en 5.6.1. Primer avance propuesto en widget hasta destino y tarea. Después, por avances validados, resolver, responder, registrar y resumir. Mantener recuperación por teléfono para Hito 6.
- [ ] Sesión 19. Revisar el esquema antes del widget y precisar si las dos opciones son por pregunta o dos destinos globales. P01 se conserva cerrado.
- [x] Sesión 20. César aceptó el [circuito del Historiador](../insumos-referencia/5.6.1-ciclo-historiador.png) en sesión 21. Sigue pendiente el criterio de dos opciones de sesión 19.

- [ ] Sesión 24 · 4e1cda77 T4 pendiente tras visualización. Conservar ejecución, revisar atribución de profesión desde T2 y cita cruzada en Historiador. Observación de cortesías del Redactor. César pide revisión sin otros cambios por ahora.
- [ ] Sesión 24 · Cortesías del Redactor ajustadas, por verificar personalmente en nuevos turnos. Sigue pendiente aparte la atribución de profesión y el cierre del T4 original.
- [ ] Sesión 24 · Revisar recuperación previa en paralelo con Jev y búsqueda adicional por necesidad sin cobertura. Sin cambio de arquitectura aprobado.
- [ ] Sesión 24 · Revisar con César el diseño de selección comercial sin llamada fija y borrador de informe conjunto con cierre separado. Conservar EVO-013 y comprobación de pantalla.
- [ ] Sesión 24 · Revisar biblioteca inicial, salud y cambio a restaurante. Posteriormente acordar selección y reglas de uso. Las experiencias esperan fuentes anonimizadas. El Redactor con informe provisional sigue en diseño.
- [ ] Sesión 24 · César revisa V2 salud. Comparación real con proveedor externo requiere autorización específica sobre las entradas. V1 intacta.
- [ ] Sesión 24 · Comparación manual en el chat de salud. El ensayo automático previo queda desplazado. Esperar los mensajes y observaciones de César.
- [ ] Sesión 24 · César comprobará intenciones, mensajes, emojis, escritura y CTA en nuevos turnos. Revisar utilidad de las cuatro señales sin confundir con porcentaje de cierre.
- [ ] Revisar con César el borrador local de pedido, identificación del perfil y confirmación del resumen. Diferenciar FAQ 051 piloto y 054 pendiente del contenido autorizado en 055. Sin conexión real ni promesas de aviso.
- [ ] Revisar el diseño del pedido en chat con César. Faltan persistencia específica del pedido, control de versiones y bloqueo determinista, audio integrado y verificación autorizada futura del contrato de Abel.
- [ ] Sesión 25 · César retoma los chats 043d1368 y 784ab12e en V2. Conservar V1 y V2 para negociación. Preferencia inicial por V1 sin decisión definitiva.
- [ ] Sesión 26 · Cambios de prompt autorizados e implementados. César comprueba en V1 y V2 el contexto del colega, precio, preparación sin tareas, edición, QR estable y coherencia de entrega frente al simulador (615 y 723). Trasladar criterio de lenguaje a la página pública cuando se autorice trabajar en ella.
- [ ] Sesión 26 · Validar reencuentros, sánduche y pagos en el widget. Conciliar FAQ 053, guía y cobro real con César y Abel antes de cotizar plataformas. Revisar factura y recargos. Dejar envío externo para integración autorizada y separada con buzón de prueba.
- [x] Sesión 26 · César confirmó recuperación de V1 df2f43ff T3, evento 795. Relectura 817.
- [ ] Revisar en 807 el plazo y la repetición de precio. Propuestas sin aprobar sobre recuperación automática, integración de audio, idiomas y ensayo integral aislado.
- [ ] Prioridad de César. [Cobro y entrega](../insumos-referencia/5.6.1-pedido-en-chat.md). Contrato de inicio y verificación, importes, datos oficiales, comprobante y recuperación de activos. Prueba directa pausada, no usar simulador.
- [ ] César revisa Pagos en el widget. Vincular a versión confirmada, integrar contratos 3.0 cuando se levante la pausa, conciliar importes, proteger comprobantes y crear instructivo. Pendientes previos sobre segundo QR, método de consulta y recuperación de edición resueltos documentalmente, sin verificar despliegue.
- [ ] Validación personal de Pedido y pago e instructivo. Falta vía privada de comprobantes, flujo de cancelación, contrato fiscal para bot-create y adjunto en correo. Activación y comprobaciones reales siguen en pausa.
- [ ] Prueba PayPhone pendiente. Abel reporta que no hay staging: origen `https://activaqr.com`, panel en Prueba, token/store de prueba en el despliegue y `NEXT_PUBLIC_SITE_URL=https://activaqr.com`; falta confirmar que las órdenes quedan aisladas y que el despliegue realmente usa esas credenciales. Rotar las claves expuestas y recibir las nuevas por canal seguro con alcance/rotación confirmados; si tienen privilegios productivos amplios, no configurarlas. Confirmar iframe/CSP y retorno, PayPal sandbox por separado y obtener autorización expresa de César antes de ejecutar. Compuerta local y reporte: [GUIA-PRUEBAS-PAYPHONE-ALL.md](../../docs/operacion/GUIA-PRUEBAS-PAYPHONE-ALL.md). La guía que Abel ubica en `docs/ALL-GUIA-INTEGRACION-CONTACTO-DIGITAL.md` no existe en este workspace; solicitar el archivo o su ubicación para conciliarla.
- [ ] EVO-072 actualiza EVO-071. Rotación confirmada por César y acceso local de prueba habilitado. César debe abrir la Cajita desde el pedido confirmado y validar su carga y retorno. No iniciar operaciones en su nombre. Sin PayPal, emisión ni correo.

- [ ] EVO-073 sustituye la comprobación de EVO-072. César ya inició la prueba. Retomar el mismo pedido V1 con el widget actualizado, validar Cajita, retorno y confirmación. Pedir a Abel verificar el origen sin www en la generación de enlaces y el retorno interno. No duplicar la intención. PayPal, emisión y correo desactivados.
- [ ] Sesión 27 · V1 8b3565e6 T5–T6. Recordatorio de pago de las 16:30 anotado en informe, canal pendiente. Sin tarea programada ni ejecutor en el sistema local. T2 y T4 muestran precios contradictorios de 35 y 60 más IVA. Solo diagnóstico, sin envíos ni ADR. Revisar confirmaciones y precio. Propuesta por validar de programación persistente con prueba en el widget.

- [ ] Sesión 28 · Puente WhatsApp ActivaQR → widget web ALL. César y Abel deciden iniciar el proceso en WhatsApp y añadir un mensaje con botón CTA hacia el widget web. Confirmar con Abel proveedor (Cloud API/BSP/Evolution) y soporte de `cta_url`; definir dominio/subdominio HTTPS público aislado; crear vista pública limpia, redirección de atribución sin PII y aviso de consentimiento; aprobar excepción/ADR para piloto con números de prueba. Plan en tmp/PLAN-CTA-WHATSAPP-A-WIDGET.md. Sin implementación.
- [ ] Sesión 28 · Plan de recordatorios y reuniones en pausa. tmp/PLAN-RECORDATORIOS-REUNIONES-v1.md recibió arbitraje VETADO en ronda 1 con 5 bloqueantes; no implementar hasta corregir y obtener aprobación.
- [ ] Sesión 28 · Atribución cashback/comisiones en el puente WhatsApp → widget. Confirmar con Abel/César: destinatario del CTA, beneficiarios, contrato real de CRM V2 (endpoint, auth, event_id y pago verificado), dominio/TLS, ventana de atribución/deduplicación y aviso de privacidad. Diseño propuesto en tmp/PLAN-ATRIBUCION-CASHBACK-WHATSAPP-WIDGET.md: backend a backend y token de un solo uso; nunca PII en URL. Sin implementación.

- [ ] Sesión 29 · Validar con QR impreso real (`Contacto:<slug>`) el flujo completo desplegado (`constructor_de_bots` `e24dd02` + CRM V2 `fcb4bfa` en Vercel): comprobar que llega el botón «Para mi empresa», que antes del clic solo existe `handoff`, y que al tocar el botón se crea `attribution` con `client_code` y `display_name_tentative` (sin teléfono en URL).
- [ ] Sesión 29 · Limpiar las 2 filas sintéticas `test_smoke_a`/`test_smoke_b` de `constructor_bots_db` en el VPS.
- [ ] Sesión 29 · Seguridad post-deploy: rotar claves que estuvieron en `.env.example` (Groq, Gemini, DeepSeek) y cambiar las 3 contraseñas de PostgreSQL en `.env.vps` para no compartirlas con local.
- [ ] Sesión 29 · Conectar `/api/v1/handoffs/session` en la UI del widget público (saludo contextual usando `display_name_tentative` solo si es usable, vínculo de conversación a `contact_id` y `attribution_id`, y vista pública limpia sin Inspector/Jev).
- [ ] Sesión 29 · Confirmar si `/root/crm-reyes` en VPS recibe webhooks reales de Meta (de ser así, replicar las 3 variables `CONSTRUCTOR_BOTS_HANDOFF_*` en su `.env`).
- [ ] Sesión 29 · Actualizar aviso de privacidad para cubrir Google Contacts y el traspaso teléfono/nombre a `constructor_de_bots`.
- [ ] Sesión 30 · Próxima sesión (prioridad indicada por César): construir/conectar la vista pública del **widget** (`GET /api/v1/handoffs/session`, saludo contextual sin PII). César reporta al cierre que el flujo quedó funcionando excelente. Opcional: aplicar en `Vista-WhatsApp.html` los 4 textos cortos y botones distintos propuestos en `SESION-2026-12-29-30.md`.
- [ ] Sesión 31 · Verificar tras despliegue en Vercel de CRM V2 (`5264774`) que al escanear un QR (`Contacto:<slug>`) llegue primero `.vcf` + texto (👇) y 3 s después el video tutorial.

- [ ] Sesión 31 · Revisar con César chat-v01 y pago-v01. Primer paso propuesto tras su aprobación, apertura del widget público desde el loader. Cobro pausado.

- [ ] Sesión 31 · Actualización que prevalece sobre la anterior. Primero loader-v01 original de ActivaQR. Después revisar chat-v02.png, efectos de miniaturas y botones. Prever identidad configurable para cada empresa.

- [ ] Sesión 32 · Validar con César apertura y cabecera del widget público. Comparar con futura captura. Antes de publicar, sustituir demostración por canal público aislado, revisar acceso al laboratorio y API interna, integrar sesión de entrada y redirecciones. VPS y cobros sin cambios.

- [ ] Sesión 33 · Prioridad propuesta tras aceptación visual. Validar primero el vínculo de sesión con /chat/ sin duplicar contacto ni atribución, después dos turnos con memoria y seguimiento. Ver SESION-2026-12-30-33.md. Sin cambio de entrada pública todavía.

- [ ] Sesión 34 · César prueba chat e Inspector en el mismo navegador. Revisar dos turnos, historial tras recarga, guardado, relectura y atribución. Antes de publicar revisar configuración de acceso y límites, y reconstruir la imagen con /deploy-vps solo tras validación. Audio, imágenes, pedidos y pagos aplazados.

- [ ] Sesión 35 · César reintenta abrir el chat tras sincronizar config.py. Despliegue con /deploy-vps si se prolonga el trabajo local.

- [ ] Sesión 36 · Antes de publicar resolver cotización sin fuente. Propuesta de validar importes contra la FAQ autorizada antes de emitir. César revisa escritura y párrafos en local.

- [ ] Sesión 37 · Resolver selección de V1/V2 en el widget de prueba conservando sesiones. No asumir que la biblioteca de salud sirve para todos los sectores ni que evita precios sin respaldo.

- [ ] Próxima sesión tras cierre 38 · Revisar biblioteca universal de Contacto Digital y ejemplos sectoriales (supermercados, spas, barberías, lubricadoras y salud). V1 conectada solo en local, pendiente validación de César. V2 e historiales conservados. Resolver importes sin respaldo antes de publicar. Ver SESION-2026-12-30-38.md.

- [ ] Sesión 39 · Revisar con César qué usar cuando se desconoce la actividad y cómo elegir ejemplos al conocerla. Conservar pruebas V1/V2. Sigue pendiente impedir importes sin fuente.

- [ ] Sesión 39 · Revisar la propuesta de investigación multisectorial y validar cualquier resultado antes de incorporarlo.

### Siguiente tarea solicitada por César · sesión 39 · Protección contra abuso y gasto
- [ ] Antes de publicar, trazar por separado QR de descarga directa, QR con mensaje de WhatsApp y chat web. Identificar quién paga cada entrega, plantilla, proveedor, IA y reintento. Verificar tarifas y contrato real. Revisar los límites web iniciales de seis avances simultáneos y 240 solicitudes/minuto por proceso fuera de local. No equivalen a cuotas por persona ni presupuesto global.
- [ ] Evaluar la idea de un mensaje diario por número frente a deduplicar eventos por identificador y enfriar solo entregas repetidas del mismo contacto al mismo destinatario, dentro del ámbito de empresa y producto. Preservar otros contactos, reintentos por fallo, correcciones y compra. Entrega simple sin IA cuando proceda. Limitar ráfagas por remitente y destino, reservar presupuesto antes de consumir servicios, alertar y pausar gasto extraordinario sin bloquear toda la atención. Simular localmente duplicados, varios números, QR popular, fallo de entrega y comprador legítimo. Medir coste máximo y bloqueos indebidos. Propuesta pendiente de César, sin integración real.
- [ ] Mantener abiertos validación de biblioteca, precio sin respaldo y revisión de resultados por nicho antes de incorporarlos.
- [ ] Sesión 41 · Plan completo de protección contra spam y gasto redactado como artefacto (`PLAN-PROTECCION-SPAM-Y-GASTO.md`): 6 capas, evaluación de «1 mensaje/día» → enfriamiento por par `(teléfono, slug)` y 3 fases. Pendiente de revisar con César y confirmar con Abel: BSP/tarifas reales, si `Contacto:<slug>` dispara plantillas pagadas y tope diario en USD para el circuit breaker de IA.

- [ ] Sesión 40 · César revisa la versión reorientada de `prompts-por-nicho.md` (22 bloques) con la prioridad de Astra Comercial y el piloto de Loja. Validar los bloques nuevos (taxis, gimnasios, papelerías/copiadoras/imprentas y veterinarias) y la doble dimensión cliente/asociado antes de usarla en campo o incorporar resultados a ALL.

- [ ] Sesión 40 · Condiciones comerciales por definir con César antes de ofrecerlas: reglas del cashback para asociados (porcentaje, acumulación, retiro, plazos, reserva), relación con la comisión de vendedor (15 % según FAQ 090) y con la compra anticipada de distribuidor; no presentar las propuestas de Astra como hechos.
- [ ] Sesión 41 · Auditoría y deploy VPS (`074262b`):
  - Desplegado en `https://activaqr-chat.178.238.238.158.sslip.io/chat/` con `CHAT_LIBRARY_VERSION=V1`, ambas bibliotecas (`biblioteca-v1`, `biblioteca-v2`) y las 4 claves de IA (`JEV`, `DEEPSEEK_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`) activas en `constructor_bots_api` (`healthy`, `CHECK_PROVIDER: OK`).
  - **Siguiente prueba de César:** reintentar el mensaje en `https://activaqr-chat.178.238.238.158.sslip.io/chat/` (o presionar **Reintentar**).
  - **Plan anti-spam aprobado** (`PLAN-PROTECCION-SPAM-Y-GASTO.md`): reglas separadas WhatsApp (par teléfono/slug + freno por volumen) vs `/chat/` (IP real + cuota por sesión + límite 15 → 20 turnos + circuit breaker IA). Confirmar con Abel si el carrusel de los 2 min usa `marketing template` o mensaje interactivo *free-form*.
  - **Siguiente microobjetivo de widget (cuando César valide el texto online):** activar micrófono + transcripción Groq (`app/stt.py`) y completar UI/iconos/menú estilo WhatsApp en `/chat/`.
  - **Visor de BD VPS:** elegir entre DBeaver por túnel SSH (`all_readonly`) o pestaña protegida dentro del futuro CRM/Adminer.
  - **Fix audio desplegado (`1ead8c6`):** corregido `settings.stt_max_audio_mb` → `settings.max_audio_bytes` en `public_chat.py`.
  - **Bucle T3–T6 detectado en VPS (`bf9782e0`):** el razonador/historiador rechazaron `«Si procede»` y `«Si todo está correcto»` como ambiguos y repitieron las mismas 2 preguntas en T3, T4, T5 y T6; además T6 ofreció PayPhone/PayPal aún no conectados en `/chat/`. Pendiente aprobación de César para ajustar `prompt-razonador.md` y `prompt-redactor.md` (regla anti-bucle + no ofrecer pasarelas no conectadas).

- [ ] Sesión 42 · Sustituye la elección activa V1/V2. Aplicar la migración al entorno de prueba autorizado antes de usar el nuevo código. César valida la biblioteca y la recuperación de ficha en el chat. Con Abel comprobar en entorno de pruebas autorizado la recepción y relectura del pedido por identificador. Aclarar si las prohibiciones observadas corresponden a otra etapa. Mantener pendientes de importes sin respaldo y protección de gasto.

- 2026-12-30 · [ ] Sesión 43 · Antes de prueba externa corregir falsos positivos de /pay/status y errores mostrados como pendientes. Verificar contrato actualizado de Abel en entorno de prueba aislado. Hito 6 pendiente de validar propuesta de follow_up_task, sincronización con agenda y aviso interno a César. Ver SESION-2026-12-30-43.md.

- 2026-12-30 · Sesión 43 · [ ] Hito 6 · Validar recuperación del hilo original, retención, verificación del destinatario, categoría de plantilla y alternativa sin WhatsApp. Propuesta de sesión 43.

- [ ] Sesión 43 · [Plan de seguimiento web](../insumos-referencia/PLAN-H6-SEGUIMIENTO-WEB.md) sustituye el orden inicial de esta sesión. S1 pendiente. Primero distinguir solicitud, aceptación y negativa. No crear una tarea por una etiqueta. Conservar separado el pendiente de pagos.

### Sesión 44 · Frentes independientes
- [ ] Seguimiento S1 · Revisar [dibujo](../insumos-referencia/H6-S1-intencion.svg) con César antes de implementar. Después validar en Inspector. S2 detenido.
- [ ] Pagos · Resolver falsos positivos de estado y errores confundidos con pendientes antes de pruebas externas. Mantener revisión de importes.
- [ ] Protección contra abusos y gasto · Revisar plan de sesión 41, tarifas, límites y presupuesto por separado.
- [ ] Biblioteca única · Mantener prueba personal de ficha y biblioteca pendiente de sesión 42.
- [ ] Sesión 44, actualización de S1 · Diseño aprobado e implementación local disponible. Falta probar con mensajes libres y validar personalmente en Inspector → Seguimiento. Sin S2 hasta confirmación de César.

### Sesión 45 · Sustituye las paradas de seguimiento de sesión 44
- [ ] Seguimiento · Validación conjunta de César en laboratorio 8766. Revisar integración de modelos, identidad y retención, agenda real y ficha oficial antes de cualquier ampliación. Cerrar el acceso temporal al acabar el ensayo.
- [ ] Recuperación del chat · Validar el ejemplo sintético y el widget con STT y proveedores reales solo cuando corresponda. La instancia del VPS y su turno no se han tocado. Revisar frecuencia y coste de correcciones por etapa, sin copiar conversaciones a registros generales.
- [ ] Pagos · Continúan pendientes la verificación estricta y los importes. Sin pruebas externas.
- [ ] Abusos y gasto · Continúa independiente el plan de sesión 41. Sin modificación de cuotas ni presupuesto.
- [ ] Sesión 46 · Historiador. Probar localmente consolidación de datos idénticos y reserva de campos ambiguos sin elegir ni sobrescribir, conservando los demás datos válidos y la pregunta ya mostrada. Turno del VPS sin intervenir.
- [ ] Sesión 47 · Revisar con César el [flujo de aclaración de ficha](../insumos-referencia/H5-aclaracion-ficha.svg) antes de modificar el intercambio entre componentes. Sin cierre del turno del VPS.
- [ ] Sesión 48 · Para la misma revisión usar el [plan detallado](../insumos-referencia/PLAN-H5-ACLARACION-FICHA.md). César pidió únicamente planificación. Los casos no se han ejecutado.
- [ ] Sesión 49 · H5 Aclaración de ficha (`AD-01`–`AD-18` + migración `000010` + skill `bibliotecario-datos`) **implementado y verificado técnicamente en aislamiento** ([sesión 49](../historial-sesiones/SESION-2026-12-30-49.md), `EVO-077`). Pendiente antes de conectar el CRM: 1) **re-auditoría adversarial** sobre las correcciones (incluida la migración `000010` y `v_crm_product_dossier`); 2) aplicar `000010` en `all_local_db` y reconstruir `all_local_api` para alinear el backend local; 3) prueba controlada con **DeepSeek real** y validación personal de César; 4) elevar contratos JSON Schema de `bibliotecario-datos` a `v0.2.0` (`BD-011`). No desplegar al VPS ni conectar CRM hasta aprobar re-auditoría.
- [ ] Sesión 49 · Foto/logo + vista previa en `/chat/` (`EVO-078`) **implementado y verificado en aislamiento** (`PHOTO_BRIDGE_OK` y `PLAYWRIGHT_PHOTO_OK`). Componente independiente estilo iPhone extraído en `apps/widget/publico/vcard-preview.js` y `vcard-preview.css` (listo para afinar cuando César comparta captura iPhone). Añadidos los 11 campos extras del plan \$35 (`bio`, `productos_servicios`, `etiquetas`, `google_business`, redes, `menu_digital`) a `FIELD_KEY`, `PREVIEW_KEYS` y `prompt-historiador.md`. Pendiente **antes de desplegar/conectar con Abel**: 1) confirmar con Abel el endpoint para recibir **comprobante de transferencia** (OCR y auditoría del lado de ActivaQR + estado provisional/revocación + alertas de seguimiento 10/20 min); 2) confirmar si `POST /api/payments/chat/create` acepta `foto_url` y los extras del plan \$35 o solo `orders/bot-create`; 3) activar `ACTIVAQR_UPLOAD_ENABLED=1` solo al desplegar (César despliega); 4) re-auditoría adversarial de H5 + migración `000010` + `v_crm_product_dossier`.

## Sesión 50 · 2026-12-30 · Revisión previa al VPS
- [ ] Antes del VPS, alinear x y probar alta y corrección, validar imágenes completas, acordar con Abel y probar la entrega de foto y extras, separar comprobantes de logos y ajustar el redactor. Ver detalle en SESION-2026-12-30-50.md.

## Sesión 51 · 2026-12-30 · Ficha de Contacto Digital
- [ ] Sesión 50 parcialmente resuelta. César debe probar la ficha. Confirmar con Abel extras en payments/chat/create y canal privado para comprobantes. Seguimiento actual solo en pestaña. Sin despliegue. Para soporte futuro, solicitar a ActivaQR la edición autorizada y devolver la vCard actualizada.

## Sesión 52 · 2026-12-30 · Diagnóstico del despliegue
- [ ] Confirmar permisos y finalización del paso 5 para 2cec390. No omitir la sincronización de permisos en el reintento.

## Sesión 53 · 2026-12-30 · Revisión de conversación
- [ ] Verificar retorno de transferencia, método e importe, factura, correo público y prueba aislada de guardado. El SSH de sesión 52 terminó, evitar relanzar solo por la captura inicial.

## Sesión 54 · 2026-12-30 · Prueba real con datos ficticios
- [ ] Separar correo privado y público hasta la emisión, sincronizar Alejandra con estado del logo y extras, verificar resumen previo al pago y retorno de transferencia.

## Sesión 55 · 2026-12-31 · Correo y PayPal
- [ ] Confirmar PayPal Sandbox y entrega posterior a la verificación, soporte de correo privado en ActivaQR, error 503 en el turno anterior y revisión personal de la migración 000011 y del selector de correo.

## Sesión 56 · 2026-12-31 · Actividad QR y autoridad de datos
- [ ] César revisa la [propuesta para Abel](../insumos-referencia/PROPUESTA-QR-DATOS-ABEL.md). Antes de cambios de esquema, identificar en ensayo aislado qué URL se imprime y qué evidencia queda para cada titular. Sin autorización de integración.

## Sesión 57 · 2026-12-31 · Empresa, canal y seguimiento
- [ ] Sustituye el diagnóstico de apertura web de sesión 56 para este flujo. Revisar la [prueba sintética de aislamiento y recurrencia](../insumos-referencia/EMPRESA-CANAL-SEGUIMIENTO-57.md) y aclarar despliegue, finalidad y permisos antes de explotar el historial. Sin ejecución autorizada.

## Sesión 58 · 2026-12-31 · Interpretación verificable y datos de ActivaQR
- [ ] Revisar con César el [encargo a Abel](../insumos-referencia/ABEL-ACTIVAQR-BIBLIOTECARIO-58.md). Verificar en ensayo aislado la separación antes de escribir contactos. Quedan por definir edición de foto, política de impago en ActivaQR y consulta privada con permisos en Astra Comercial. Sin despliegue.
- [x] Cierre 58. Comprobados el acceso a la visión, la aplicación de la sección 13 y los enlaces a los documentos 57 y 58 desde la skill oficial.

## Sesión 59 · 2026-12-31 · Reporte de integración de Abel
- [x] Sesión 59 · Solicitud enviada a Abel de contratos completos, UUID/connection_id y documentos; respondió con el contrato v1, OpenAPI, ámbitos y guías en el commit b0ae09a.
- [ ] Sesión 59 · Revisar con César el [mapeo ALL ↔ ActivaQR](../insumos-referencia/MAPEO-ALL-ACTIVAQR-B0AE09A.md) y enviar a Abel los tres bloqueos: representación/recuperación de todos los campos de ficha y semántica de finalidad/titular; reserva de card_reference/slug antes del pago; idempotencia de PUT dossiers. También confirmar reenvío de correo fallido y limpieza de la prueba con send_email:false. Sin implementación ni llamadas externas.
- [ ] Sesión 59 · Prioridad sustituida por [plan de cliente único](../insumos-referencia/PLAN-HITOS-ALL-ACTIVAQR-CLIENTE-UNICO.md): César debe confirmar que registraya_cd_contacts ampliada será la fila única del cliente y registraya_vcard_registros quedará solo para la tarjeta emitida. Después se pedirá a Abel actualización parcial de contacto, relectura en conversación y bot-create por contact_id. H0 read-only completado; H1–H6 pendientes. Sin escrituras ni cambios de código.
- [ ] Sesión 59 · Confirmar lista final de columnas nuevas para registraya_cd_contacts, incluida ocupacion si corresponde. César precisó que ampliar = ADD COLUMN, sin reutilizar columnas existentes ni profile_json. Enviar a Abel la migración aditiva propuesta y las pruebas de compatibilidad/contrato. No continuar auditoría del código de ActivaQR.
- [ ] Sesión 59 · H1 en curso: enviar a Abel el contrato de fila única (columnas nuevas, PATCH parcial, GET con perfil, reserva de card_reference y bot-create por contact_id). Esperar confirmación/implementación de Abel y luego ejecutar la prueba sintética hasta BEGIN:VCARD con send_email:false. No tocar código de ALL.
- [ ] Sesión 59 · Entregable directo para Abel creado en [ENTREGABLE-ABEL-H1-CLIENTE-UNICO.md](../insumos-referencia/ENTREGABLE-ABEL-H1-CLIENTE-UNICO.md): tres cambios, criterios de aceptación y prueba conjunta. Pendiente que César lo envíe y Abel confirme commit/contrato.
- [ ] Sesión 59 · Preparación local H1 lista en tmp/h1_cliente_unico_test.py; dry-run H1-PREP-001 OK sin red ni escrituras. Para ejecutar la prueba real faltan confirmación/implementación de Abel, credenciales por canal seguro, autorización H1_ALLOW_PROD_TEST=YES y confirmación administrativa del pago sintético. No se modifica código de ALL.
- [ ] Sesión 59 · H1 validado funcionalmente por César. Abel confirmó limpieza de TEST-ALL-H1-2E2D9EF-001- (0 filas en registraya_cd_*). Requisito del adaptador: User-Agent identificable (urllib por defecto recibe Cloudflare 1010). Evidencia en tmp/h1-evidence-H1-2E2D9EF-001.json.
- [ ] Sesión 59 · H2 validado funcionalmente por César. Abel confirmó limpieza de TEST-ALL-H2-2E2D9EF-001- (0 filas en registraya_cd_*). Evidencia tmp/h2-evidence-H2-2E2D9EF-001.json.
- [ ] Sesión 59 · H3.1 transferencia verificada técnicamente: TEST-ALL-H3-2E2D9EF-001-ORDER-001, 4025 centavos USD, verified:true, repetición idempotente y sin emisión. Evidencia tmp/h3-transfer-evidence-H3-2E2D9EF-001.json. Abel confirmó limpieza del prefijo antiguo TEST-ALL-H3-2E2D9EF-001-.
- [ ] Sesión 59 · H3.2 PayPal sandbox verificado con commit 0f8a94a: TEST-ALL-H3-0F8A94A-001-PAYPAL-001 en sandbox.activaqr.178.238.238.158.sslip.io, 4025 centavos USD, verified:true, modal «¡Pago aceptado!», bot-create con send_email:false, vCard cliente-prueba-all-2ba2 y vcf/card/qr/qr_whatsapp 200. No se usó PayPal live. Evidencias tmp/h3-paypal-status-H3-0F8A94A-001.json y tmp/h3-paypal-emit-H3-0F8A94A-001.json.
- [ ] Sesión 59 · H3.3 PayPhone verificado con commit 0f8a94a: TEST-ALL-H3-0F8A94A-001-PAYPHONE-001, 4250 centavos USD, Cajita (TEST), transacción 95406617, modal «¡Pago aceptado!» y verified:true. Evidencia tmp/h3-payphone-status-H3-0F8A94A-001.json.
- [ ] Sesión 59 · H3.4 transferencia con comprobante: la subida no verifica automáticamente; Abel reporta corregido el correo con POST /api/admin/registros/resend-email y auto_email_sent=1. ALL no revalidó ese endpoint porque Abel eliminó la vCard anterior. La entrega de correo queda como fix reportado por Abel, no como verificación independiente.
- [ ] Sesión 59 · H3 validado funcionalmente por César y cerrado; limpieza del prefijo TEST-ALL-H3-0F8A94A-001- confirmada por Abel.
- [ ] Sesión 59 · César confirmó H3 y autorizó avanzar. H3 queda validado funcionalmente y cerrado. H4 y H5 quedan verificados técnicamente; H6 implementado y verificado técnicamente. Los tres quedan pendientes de validación de César antes de cerrarse. Abel confirmó limpieza de H3–H6 y cierre técnico por su parte.
- [ ] Sesión 59 · H4 emisión/edición: vCard cliente-prueba-all-bbho, existing con mismo id/slug/edit_code, vcf/card/qr/qr_whatsapp 200, validate-code y update de profession verificados. Sin correo. Evidencia tmp/h4-emision-edicion-H4-0F8A94A-001.json.
- [ ] Sesión 59 · H5 vcard-requests: TEST-ALL-H5-0F8A94A-001-MSG-001, create/repeated/conflict, intentos accepted/delivered, repetición/conflicto e historial con dos intentos y paginación. Evidencia tmp/h5-vcard-requests-H5-0F8A94A-001.json.
- [ ] Sesión 59 · H6 adaptador único: apps/api/app/activaqr_adapter.py; public_chat.py y checkout.py lo usan. Pagos unificados en payments/chat/create, transferencia sin provider_transaction_id obligatorio, compuerta de cobros intacta. Pruebas H6_ADAPTER_OK, smoke sandbox y regresión ficha/pago OK. Pendiente validación de César. Evidencia tmp/h6-adapter-resultados.json.
- [ ] Sesión 59 · Limpieza confirmada por Abel: TEST-ALL-H3-0F8A94A-001-, TEST-ALL-H4-0F8A94A-001-, TEST-ALL-H5-0F8A94A-001- y TEST-ALL-H6-0F8A94A-001-, incluidas órdenes PayPhone/PayPal, vCards cliente-prueba-all-2ba2/bbho y solicitudes de vCard. Quedan 0 filas de prueba y 150 vCards reales intactas. Correo/OCR quedan del lado de ActivaQR; no bloquean el flujo.
- [ ] Sesión 59 · Revisión de última conversación: corregir que el chat público consulte payments/status sin provider. Con PayPhone verified y transferencia pending para ALL-1C1FFFA3, el verified global puede anunciar un pago incorrecto. Debe filtrarse por order_id+provider, validar importe/moneda/transacción y solo entonces emitir. Además, la conversación/ficha sigue en PostgreSQL de ALL y registraya_cd_* está vacío; falta activar la persistencia remota de H1. Evidencia tmp/analisis-ultima-conversacion.json.

## Sesión 60 · 2026-12-31 · Diagnóstico de persistencia y pago
- [ ] Sesión 60 · **Microobjetivo 1 desplegado local/VPS y verificado técnicamente; pendiente validación personal:** persistencia remota activa con clave presente y asociación de identidad en `0`. Local healthy, migraciones aplicadas, `/api/chat/open` 200 con `persistence.verified=true`. Smoke real sintético en ámbito de pruebas: conversación/turno/2 mensajes escritos y releídos. VPS `8e5e585` healthy, `/chat/` 200 y configuración correcta. Pendiente: 1) César prueba una conversación nueva y confirma en ActivaQR que no hay duplicados; 2) Abel limpia datos sintéticos `TEST-ALL-LOCAL-`; 3) Abel despliega `1209b8c` y avisa para activar `ACTIVAQR_IDENTITY_LINK_ENABLED=1`; 4) después, Microobjetivo 2 botón/pago. Ver [SESION-2026-12-31-60.md](../historial-sesiones/SESION-2026-12-31-60.md).
- [ ] Sesión 60 · **Microobjetivo 2, después del anterior:** botón persistente «Ya pagué, comprobar» asociado al método e importe guardados en servidor. Consultar `payments/status` con `order_id+provider`, validar fila/importe/USD/`verified_at`/transacción y solo entonces llamar `bot-create` con el mismo método/importe y `contact_id`; entregar vCard/QR en chat y conservar idempotencia. Si la respuesta es negativa, el botón debe volver a quedar disponible y persistir tras recargar; cada nuevo clic repite la consulta con el mismo pedido/método, sin crear otro pago ni emitir. Compartir validación con `checkout.py`, sin confiar en `verified` global ni emitir con transferencia pendiente.
- [ ] Sesión 60 · Confirmar configuración de ActivaQR para la integración: `BIBLIOTECARIO_API_KEY` (o nombre acordado), UUID de compañía/producto y `connection_id` por entorno. Hoy `compose.yaml` y `compose.vps.yaml` no los inyectan; no pegar valores secretos en chat/documentos.
- [ ] Sesión 60 · Fijar identidad de la conversación web antes de implementar persistencia: handoff de WhatsApp puede recuperar `phone_e164` desde `handoff`; web directa no tiene teléfono al abrir. Confirmar con el contrato/Abel cómo asociar o deduplicar después ese contacto cuando entregue su WhatsApp. No inventar fusión de clientes.

## Sesión 61 · 2027-01-01 · Grafos técnicos y empresariales
- [ ] César valida el mapa de código y el ensayo de separación empresarial. Antes de activar publicaciones fuera del ensayo, integrar autorización editorial por ámbito y comprobación de fuentes. Migración 12 sin aplicar en bases habituales. No habilitar aprendizaje directo del chat. Se mantienen pendientes de sesión 60. [Evidencia](../historial-sesiones/SESION-2027-01-01-61.md).

## Sesión 62 · 2027-01-01 · Botón de pago y aviso de fotos
- [ ] Mantener el microobjetivo 2 de sesión 60. Revisar por separado la habilitación de fotos y aclarar que el comprobante debe seleccionarse en la página de transferencia. [Diagnóstico](../historial-sesiones/SESION-2027-01-01-62.md)

- [ ] Sesión 62 · Actualiza el microobjetivo 2 de sesión 60. Implementado localmente. César prueba en la demo transferencia, pendiente, recarga y entrega. Pendientes de comprobar en entorno autorizado la integración, fotos públicas, migración 13 y despliegue. Revisar cambio de método y pedidos anteriores antes de publicar. [Sesión 62](../historial-sesiones/SESION-2027-01-01-62.md).

- [ ] Sesión 62 · Confirmar que ActivaQR reserva verified para aprobación definitiva, qué coteja del titular e importe y cómo comunica revocaciones. La prueba de interfaz simulada no acredita el OCR ni el pago real.
