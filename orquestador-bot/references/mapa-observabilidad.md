# Widget y mapa dinámico de trazabilidad

## Propósito

El widget permite que César escriba como usuario final. El mapa dinámico es el principal instrumento de supervisión del desarrollo: muestra lo que el backend realmente hizo con cada mensaje y permite localizar errores sin leer toda la conversación ni adivinar.

## Principio de veracidad

El frontend no debe dibujar una secuencia teórica ni inferir que un módulo trabajó. Cada nodo del mapa debe originarse en un evento emitido por el backend. Si un evento no se produjo, no se muestra como ejecutado. Una etapa fallida debe verse como fallida.

## Flujo conceptual

1. Widget envía un mensaje al backend.
2. Backend crea `trace_id`, `conversation_id` y `message_id`.
3. Cada componente emite eventos de inicio, resultado, omisión o error.
4. El backend persiste los eventos y los emite al navegador.
5. El mapa actualiza nodos/relaciones en tiempo real.
6. César selecciona un nodo para inspeccionar detalles y evidencia.

Para el envío se puede usar HTTP. Para las actualizaciones servidor→navegador, SSE es la opción inicial recomendada por ser un flujo unidireccional sencillo. WebSocket solo se justifica si aparece una necesidad bidireccional real.

## Identificadores

Cada evento debe incluir, cuando aplique:
- `event_id`
- `trace_id`
- `parent_span_id` o identificador de evento padre
- `company_id` (obligatorio desde `trusted_scope`, `ADR-015`)
- `product_id` (obligatorio desde `trusted_scope`, `ADR-015`)
- `conversation_id`
- `message_id`
- `component`
- `event_type`
- `status`
- `started_at` / `ended_at` / `duration_ms`
- `contract_version` (alineado con los contratos de `bibliotecario-datos`, antes `schema_version`)

## Datos de inspección

Cuando corresponda y sea seguro:
- Resumen de la entrada.
- Resumen de la salida estructurada.
- Identificadores de fuentes consultadas.
- Acción solicitada y resultado.
- Proveedor/modelo y versión de prompt/skill.
- Tokens y latencia cuando el proveedor los reporte.
- Código de error y mensaje saneado.
- Evidencia/ID del registro persistido.

No registrar claves, cabeceras de autorización, secretos, datos personales innecesarios ni cadenas privadas de pensamiento. Se puede mostrar un resumen estructurado de la decisión del razonador, la intención detectada, nivel de confianza si se define, y fuentes usadas; no se debe afirmar que eso es el pensamiento interno literal del modelo.

## Estados visuales

Usar estados consistentes, al menos:
- `pending`
- `running`
- `succeeded`
- `failed`
- `skipped`
- `waiting_human` (cuando realmente exista espera de intervención)

Los estados no deben ser asignados por una animación del frontend; derivan de eventos del backend.

## Diseño de interacción

La pantalla de pruebas debe permitir:
- Escribir un mensaje y ver la respuesta.
- Seleccionar una conversación o ejecución anterior.
- Ver el mapa de eventos de esa ejecución.
- Abrir el detalle de cada nodo.
- Filtrar por estado, componente y error.
- Comparar la entrada, salida y fuente consultada.
- Identificar duración y versión del sistema.

El mapa puede representar bifurcaciones o componentes ejecutados en paralelo; no debe asumir que todo sistema es una cadena lineal.

## Persistencia

Los eventos de trazabilidad relevantes se conservan en la base local para reconstruir la ejecución después de terminar. A partir de la migración `db/migrations/20261226000002_observability_and_input_events.sql` (Microobjetivo 3.2, `EVO-019`), la persistencia se separa en **3 responsabilidades** para no inflar `execution_trace`:

1. **`input_event` (1 fila por mensaje/entrada):** tiempo canónico (`received_at` UTC + `client_timezone`, sin columnas redundantes de calendario), canal/atribución (`entry_point`, `campaign_code`, `ad_id`, `utm_*`, `referrer_url`, `external_post_id`, `attribution_meta`), ubicación aproximada nullable sin IP cruda (`geo_country`, `geo_region`, `geo_city`, `geo_source`), `device_type`, `locale`, `is_test` y `extra_meta jsonb` flexible.
2. **`execution_trace` (1 fila por nodo/span real):** compatible con OpenTelemetry (`trace_id`, `event_id`, `parent_span_id`, `otel_span_id`, `status` para semáforo del mapa, `started_at`/`ended_at`/`duration_ms`, `contract_version`, resúmenes seguros y `attributes jsonb`).
3. **`system_log` (append-only para `all_app`):** bloqueos determinísticos, alertas y errores (`company_id` y `product_id` nullable solo para registrar bloqueos `MISSING_SCOPE`).

Los eventos macro (crisis económica, elecciones, feriados, FIAVL) irán en una tabla futura separada (`external_context_event`, por rango de fechas) cruzable por `JOIN` contra `input_event.received_at`. Los **compromisos** propuestos por el LLM (con cita literal y validación determinística) pertenecen al Hito 6, **no** a `execution_trace`.

**Implementación disponible desde Microobjetivos 3.3 y 3.4:** `POST /api/v1/local/messages` registra una entrada sintética y sus evidencias; `GET /api/v1/local/traces/{trace_id}` consulta la ejecución real; `GET /api/v1/local/traces` lista las recientes. El widget local vive en `http://127.0.0.1:8000/widget/` (la raíz redirige ahí), abre ejecuciones anteriores, pinta el semáforo a partir de las filas reales de `input_event`, `execution_trace` y `system_log`, y recibe por SSE (`GET /api/v1/local/events/stream`) solo trazas ya releídas después del COMMIT. La lectura de `input_event` exige `AND deleted_at IS NULL`. El texto del mensaje todavía no se persiste (Hito 6) y no hay LLM (Hito 4). **Validado funcionalmente por César y cerrado el 2026-12-26** (`SESION-2026-12-26-07.md` §9); siguiente: Hito 4.

**Ampliación implementada en 4.1 (validada funcionalmente por César y cerrada el 2026-12-26):** el widget acepta texto y audio. `POST /api/v1/local/audio-messages` recibe audio en memoria, Groq Whisper lo transcribe y el LLM responde; `POST /api/v1/local/messages` hace lo propio con texto. El mapa ya no es una cadena fija de tres tablas: pinta **una etapa por cada fila real** de `execution_trace` (`input.received`/`input.audio_received`, `stt.transcription`, uno o más `llm.completion`) más las filas de `input_event` y `system_log`. Cada intento del LLM guarda proveedor, modelo, latencia, tokens si existen, alias de clave y error saneado; los fallos y timeouts quedan `failed` con log `ERROR`, nunca como respuestas satisfactorias. El texto, audio, transcripción y respuesta viajan solo en memoria/pantalla; no se persisten (Hito 6). César confirmó *"Perfecto esta probado"*. **Hito 4 cerrado con DeepSeek diferido (`ADR-021`)**; siguiente Hito 5 / 5.1. Evidencia: `SESION-2026-12-26-08.md`, `EVO-022`, `EVO-023`, `ADR-020` y `ADR-021`.

**Ampliación implementada en 5.1 (validada funcionalmente por César y cerrada el 2026-12-26):** el widget responde desde la Parte III del expediente autorizado de Contacto Digital. `POST /api/v1/local/messages` y `/audio-messages` ejecutan una selección semántica de FAQ y una redacción grounded; la respuesta inmediata y la traza muestran `knowledge.consulted` con `source_refs` (documento, versión, FAQ, sección y SHA-256). El mapa sigue pintando solo filas reales: entrada, STT si aplica, `knowledge.consulted`, `llm.completion` y log. Los casos `[VALIDAR]`/`[PILOTO]` quedan `waiting_human` con `VALIDATION_PENDING_ITEM_BLOCKED`; sin fuente queda `skipped` sin respuesta factual inventada; los fallos técnicos quedan `failed`. No se crean nodos ficticios de orquestador/razonador, no hay migración ni persistencia de conversación. César validó el comportamiento y el pipeline, y precisó que el razonamiento adicional queda para microobjetivos posteriores. Evidencia: `SESION-2026-12-26-09.md` §10, `EVO-024` y `docs/operacion/ENTORNO-LOCAL.md`.

**Ampliación implementada en 5.2 (validada funcionalmente por César y cerrada el 2026-12-26):** el razonador mínimo separa hasta dos intenciones y propone una FAQ por intención. El pipeline muestra `reasoning.completed` con `resolution`, `intent_count`, `matched_count`, `pending_count`, `source_count` e `intents` (etiqueta, subpregunta, FAQ y resultado), seguido de una fila real `knowledge.consulted` por intención y `llm.completion`. `matched` responde todas las partes; `partial` responde la autorizada y declara la pendiente; `blocked` queda `waiting_human`; `no_match` queda `skipped`; `failed` conserva el error. No hay embeddings, nodos ficticios, migración ni persistencia de conversación. Jev queda como evaluación pendiente para otros módulos, sin cambiar el proveedor activo. Evidencia: `SESION-2026-12-26-10.md` §9, `EVO-025` y `docs/operacion/ENTORNO-LOCAL.md`.

**Reorganización del widget en pestañas (2026-12-26, pedido de César; validada funcionalmente al cerrar 5.2):** la ventana tiene 4 pestañas de toda la ventana: `Probar` (compositor + historial), `Respuesta` (texto de respuesta → tarjetas de fuentes/intenciones → explicación y DBeaver), `Pipeline` (mapa + detalle de etapa con intenciones/fuentes arriba de ids/tokens/fechas) y `Línea de tiempo` (al hacer clic abre esa etapa en `Pipeline`; el historial también abre `Pipeline`). Al enviar se abre automáticamente `Respuesta`. Sin cambios de backend, BD, prompts ni contratos; el mapa y el detalle siguen mostrando solo filas reales. Evidencia: `SESION-2026-12-26-10.md` §10, `EVO-025`, capturas `tmp/hito5_tabs_*.png` y navegador escritorio/móvil con 0 errores y sin desbordamiento (traza `e5ce8157-802c-4437-a917-7f6b6550147b`).

**Ampliación implementada en 5.3 (validada funcionalmente por César y cerrada el 2026-12-26):** el mismo mensaje puede responder con fuentes y además extraer una ficha de Contacto Digital. Una llamada LLM separada (`dossier_extractor`, prompt `5.3.0-dossier`) propone campos; el backend verifica evidencia literal, omisiones explícitas y formato. La etapa real `dossier.extracted` se persiste por intento en `execution_trace` con `trace_payload` de cada campo (`key`, `label`, `group`, `required_for`, `status`, `format_status`) y conteos del resumen (`present_count`, `omitted_count`, `pending_count`, `profile`, `minimum_status`), **sin valores ni evidencia literal**. La respuesta HTTP conserva valores/evidencia solo en memoria para la tarjeta «Ficha detectada en este mensaje» del widget; al recargar y abrir una traza guardada, `Respuesta` muestra la ficha sin valores (`SIN VALORES GUARDADOS`), `Pipeline` muestra el nodo `Extracción de ficha` con nombres y estados, y `Línea de tiempo` lista la etapa. Un fallo del extractor no tumba la respuesta: se registra `WARNING` con `log_code = INTERNAL_ERROR` y mensaje específico (el contrato solo admite `gate_error_code` en `WARNING+`). Sin migración, tablas ni contratos nuevos; sin memoria entre mensajes. Evidencia: `SESION-2026-12-26-10.md` §13, `EVO-026`, `docs/operacion/ENTORNO-LOCAL.md`, capturas `tmp/hito5_dossier_*.png`. **Validación:** César confirmó *«está excelente el 5,3 … avancemos al siguiente»*; 5.3 queda cerrado (§14).

**5.4 validado por César y cerrado.** César aprobó la opción A con vigencia desde el 26 de diciembre de 2026. FAQ 053 v2 autoriza transferencia bancaria y PayPal por USD 40,25 y PayPhone por USD 42,50 con comisión incluida. **5.5 cerrado por indicación expresa de César.** Ficha básica y edición, dos QR imprimibles en 055 y revisión de transferencias en 111. Fuente v4. Ver SESION-2026-12-26-11.md y EVO-028.

## Herramientas recomendadas

- Estándar OpenTelemetry en columnas de PG18 desde el inicio; en local **no** se despliega `OTel Collector` + múltiples bases (Time Series / Trace / Column Store). Al escalar en VPS se conectará el SDK hacia un collector externo sin rehacer las tablas.
- Logs estructurados JSON con `trace_id`.
- SSE para actualización del mapa en tiempo real (con nodos, semáforo de colores y panel de logs).
- Playwright para probar el widget y la correspondencia de estados (solo cuando César lo apruebe).

OpenTelemetry complementa el registro de negocio; no reemplaza el historial de mensajes, los eventos funcionales ni la evidencia de base de datos.

## Criterios de aceptación del mapa

1. Toda ejecución de prueba tiene identificador rastreable.
2. Los eventos del mapa provienen del backend.
3. Se puede abrir una ejecución histórica.
4. El estado visual coincide con el resultado real.
5. Un error de API, razonamiento o persistencia es localizable.
6. La entrada, salida y fuentes se muestran sin exponer secretos.
7. El mapa no presenta chain-of-thought ni lo simula.
En 5.4, reasoning.completed (5.4.0-reasoner) → knowledge.consulted por intención → llm.completion (5.4.0) solo si hay fuente autorizada → dossier.extracted (5.3.0-dossier). Sin fuente se omite el redactor. La traza mixta e29e8827-208d-472a-b1b3-e908316796f9 identifica 048 y 053 v2.
En 5.5 se usa 5.5.1-reasoner y redactor 5.5.0 con fuente v3. La consulta de estado individual sin fuente omite la redacción y requiere revisión humana. Traza 080edb09-4eee-4358-b386-099a7a5c3c91.
Corrección 5.5 v4. Para una transferencia realizada, la FAQ 111 se muestra con confirmación humana, knowledge.consulted en waiting_human y texto público de la fuente sin llamada al redactor si es la única intención. Para entrega más verificación, 055 y 111 generan respuesta parcial. Razonador 5.5.2 y redactor 5.5.3.
Actualización final de la corrección v4. Razonador 5.5.3 y redactor 5.5.4. La validación previa a resolver la intención descarta la 111 incompatible con PayPal o PayPhone. Una redacción que prometa registro o seguimiento puede sustituirse por el texto de la fuente sin otra llamada.

## 5.6.1 · Decisión antes de las FAQ

Cada intento de interpretación posterior al texto o transcripción produce context.evaluated (context_router). El mapa muestra rutas, número de intercambios previos recibidos, índices citados y decisión de consultar u omitir la biblioteca. Las referencias indican qué turnos señaló el modelo, sin revelar razonamiento interno. Los índices son relativos a la ventana enviada, desde 1. Los intentos fallidos no habilitan el acceso a fuentes por sí solos.

La vista inmediata muestra la cita literal del mensaje actual. Las trazas nuevas de reasoning.completed almacenan códigos de fuente y estado sin etiqueta libre ni subpregunta. context.evaluated no almacena citas ni preguntas. La llamada de contexto es distinta del redactor (llm.completion). La respuesta de una ruta sin biblioteca puede usar una aclaración o un texto de orientación aunque el redactor figure omitido. La derivación es solo propuesta local. Se conserva una traza separada por entrada.

5.6.1-context.5 incorpora social en context.evaluated. La vista inmediata muestra saludo, gesto y origen declarado si fueron detectados. No se guarda la cita de origen en la traza. Pendiente de prueba personal.

5.6.1-context.6 añade atencion y sus motivos en actions. Contexto y ruta muestra el modelo de la ejecución. El histórico de Gemini sigue identificado por su modelo original.

<a id="jev-561"></a>
## 5.6.1 · Solo Jev · diseño pendiente de implementación

**01 Probar.** Selector «Bot completo / Solo Jev» separado del formato de entrada. En Solo Jev, texto sintético y un informe previo opcional editable, con atribución a Cliente y Alejandra. Empezar sin informe, permitir limpiar y mostrar por separado el informe enviado y el mensaje actual. En esta evaluación no se ejecuta el Historiador. No inventar una respuesta de Alejandra a partir de una etiqueta. El botón «Clasificar con Jev» enviará exclusivamente al evaluador local.

**02 Respuesta.** Abrir automáticamente «Clasificación de Jev» tras el envío. Mostrar el mensaje, el informe previo y dos bloques visibles juntos, apilados en móvil.

| Bloque | Encabezado | Desglose visible |
|---|---|---|
| Flujo | Elección y confianza de flujo | Comercial, Seguimiento, Soporte, Administración, Contestar directo |
| Producto | Elección y confianza de producto | Contacto Digital, Contacto Business, Catálogo, Sitio Web Completo, Indeterminado |

Ordenar cada lista por probabilidad descendente, con nombre, porcentaje y barra. Destacar la opción devuelta y conservar empates. La confianza de cada pregunta se muestra aparte de las probabilidades de las opciones. «Indeterminado» puede tener confianza alta. No mezclarlo con fallo de API ni convertir una confianza baja en «Contestar directo». No aplicar umbrales ni alterar la respuesta de Jev. Permitir desplegar los campos seguros de la respuesta estructurada y la versión de criterios. Sin respuesta comercial ni ficha.

**03 Pipeline y 04 Línea de tiempo.** Solo eventos reales del evaluador. Mostrar versión del modelo devuelta, duración, versión de preguntas, presencia de informe, uso si está disponible y estado. No invocar el intérprete anterior, biblioteca, RAG, redactores, ficha, CRM ni canales. Sin persistencia nueva de conversación. Separar configuración ausente, rechazo de credencial, tiempo agotado y salida incompleta. Ante error, retirar resultados anteriores y señalar el fallo sin fabricar una clasificación.

**Comprobación futura por César.** Una pregunta sobre precio genérico permite observar por separado ruta y producto. Comparar «Lo segundo» con y sin alternativas previas permite comprobar el uso de contexto. La vista deberá mostrar lo que Jev devolvió aunque difiera de lo esperado.

### Implementación de sesión 13 · sustituye la propuesta de selector para la evaluación

Entrada desde el enlace Laboratorio Jev del widget. Vista propia /widget/jev.html con Clasificar, Indicadores, Casos y Preguntas. Formulario manual con informe explícito, sin generación automática. Cada envío queda en una conversación local. Revisión de las siete prioritarias y las demás desplegables con probabilidades. Elegir Incorrecta y luego la esperada, o Correcta. El resultado se asigna a la conversación. Se conserva el registro anterior de cambios. No se escribe en el Pipeline del bot ni se disparan acciones reales.

Indicadores por grupos de desarrollo, reserva y manuales, con filtro de resultado y últimas 20, 30, 40 o todas por mensaje más reciente. Aciertos sobre evaluadas. Referencia de matriz salvo revisión humana que prevalece. Alta confianza provisional ≥ 0,90 sobre confidence. Cambios mide si al retirar una única respuesta se modifica la bandeja o tarea de lab-1 manteniendo el resto constante. Las otras 19 preguntas no tienen regla de consumo. La métrica no estima ventas causales ni demuestra que la tarea elegida sea acertada. El filtro por resultado es descriptivo. Los resultados actuales son sintéticos.

### Sesión 45 · Recuperación y seguimiento
turn_evidence registra incidente y reparaciones en producido por etapa. La recuperación local se muestra como reparación dentro del evento correcto. La regeneración conserva el fallo anterior. En el ensayo 8766 se filtra por hilo y titular. follow_up_event distingue alta, revisión, archivo solicitado, retorno y aviso interno. Solo las gestiones humanas propias se exponen a la simulación de agenda.

## Sesión 62 · Acceso a la evidencia en VPS y evaluación de fallos

### Qué existe y qué no existe

La estrategia de observabilidad sí quedó implementada, pero hay que distinguir cuatro almacenes:

| Evidencia | Dónde vive | Qué permite comprobar | Límite en VPS |
|---|---|---|---|
| Mensajes originales | `conversation_message` | Qué escribió cada autor y qué respuesta se mostró | Contiene datos personales; no exponerla públicamente |
| Evidencia por etapa | `turn_evidence` | `disponible`, `recibido`, `producido`, `guardado` y `recuperado` de cada etapa, incluido `producido.error` | Persistente, pero sin una herramienta soportada de consulta en VPS |
| Trazas y tiempos | `execution_trace` | Estado, etapa, duración, proveedor/modelo cuando se informaron y resumen seguro | El detalle del error del turno está principalmente en `turn_evidence` |
| Logs de infraestructura | Docker `json-file` | Arranque, excepciones fuera del pipeline y caídas del proceso | Rotación de 10 MB × 3 archivos: no es archivo histórico fiable |

Además existe `system_log` para bloqueos determinísticos, alertas y errores del Bibliotecario. Un fallo del pipeline de conversación no debe buscarse únicamente allí.

**Brecha encontrada:** `apps/api/app/main.py` solo monta `integrated` y `jev` cuando `APP_ENV=local`; `public_chat.py` solo registra `/api/chat/inspector` bajo esa misma condición. En VPS, `APP_ENV=vps`, por lo que la evidencia se sigue escribiendo pero el Inspector no está disponible. Cambiar el VPS a `local` no es una solución: habilitaría documentación y rutas de laboratorio/escritura que deben permanecer fuera del canal público.

**Advertencia de seguridad:** `db/init/001_readonly_user.sh` crea `all_readonly` con `BYPASSRLS`. Aunque solo tenga `SELECT`, puede leer todos los ámbitos. Cualquier consulta debe ejecutarse en el servidor, con SQL fijo y filtros explícitos de empresa/producto; nunca exponer ese rol mediante una API pública ni aceptar SQL libre.

### Propuesta: expediente privado de evaluación por turno

Reutilizar la evidencia existente en lugar de crear otro sistema de logs. El primer microobjetivo propuesto es un extractor privado, sin cambios en el runtime del chat:

1. **Script local de diagnóstico** (`scripts/diagnostico-turno-vps.ps1`, propuesto): se conecta por SSH al VPS y ejecuta una consulta SQL versionada y fija dentro de `constructor_bots_db`, en una transacción `READ ONLY` y con `statement_timeout`.
2. **Entrada acotada:** `turn_id`, `conversation_id` o ventana de tiempo; nunca SQL arbitrario. La consulta fija siempre filtra `company_id` y `product_id` aunque el rol tenga `BYPASSRLS`.
3. **Salida segura por defecto:** JSON/CSV en `tmp/diagnosticos/` (fuera de Git) con turno, estado, etapa, `seq`, estado de etapa, duración, clase de error y código HTTP del proveedor. Sin textos, teléfonos, correos, perfiles, claves ni `detail` completo.
4. **Modo completo autorizado:** opcional y separado, para evaluación de comprensión/redacción. Incluye `recibido`, `producido`, `guardado` y `recuperado`, pero solo se guarda localmente con acceso restringido. No se envía a otro LLM ni se pega en el chat sin autorización expresa de tratamiento de datos.
5. **Sin nueva superficie pública:** no se habilita `/inspector` en VPS ni se cambia `APP_ENV`. Si después se necesita una vista web, se diseñará un router exclusivamente de lectura, con autenticación administrativa separada y acceso por túnel SSH, sin montar las rutas `integrated` de escritura.
6. **Evaluación reproducible:** cada expediente conserva SHA de código, fecha, IDs, etapas, estados, duración, modelo/prompt cuando existan y resultado. Los casos útiles pasan a la estrategia de `pruebas-validacion.md` como conversaciones de referencia; una corrección de prompt debe enlazar el expediente que la motivó y su regresión.

### Cómo se comprueba

- Provocar en local un fallo controlado de una etapa y comprobar que el expediente señala esa etapa y clase sin mostrar texto en modo seguro.
- Ejecutar la consulta del turno de las 11:19 en el ámbito autorizado y obtener etapa/clase/código, o un `EMPTY` explícito si no quedó evidencia.
- Verificar que el modo seguro no contiene `raw_text`, `detail` completo ni datos de contacto.
- Confirmar que no aparece ninguna ruta nueva en el chat público y que el despliegue no cambia `APP_ENV`.

### Diagnóstico ejecutado del turno de las 11:19

César autorizó la consulta de solo lectura en el VPS del Constructor y el agente la ejecutó como `all_readonly` en transacción `READ ONLY`. La primera corrida devolvió 0 filas porque usaba los UUID externos `ACTIVAQR_COMPANY_ID`/`ACTIVAQR_PRODUCT_ID`; se corrigió resolviendo el ámbito local por códigos activos (`company.code='activaqr'` + `product_instance.code='contacto-digital'`) mediante una CTE de ámbito. Los UUID locales no coinciden con los externos y pueden cambiar si se reconstruye la base.

Resultado para el turno de las 11:19 (hora Bogotá):

- 7 filas de fallo en `turn_evidence`, todas del turno ordinal 1, estado `processing`, etapa `razonador`.
- Clase `ValueError`; mensaje corto `Referencia anterior sin respaldo`; incidente `ANTECEDENTE_INVALIDO`; proveedor `deepseek`, modelo `deepseek-flash`.
- No hay código HTTP de proveedor: no fue caída de red ni error 5xx del proveedor.
- Los fallos van de 11:19:14 a 11:20:22; el primer intento y su corrección automática fallaron, y los reintentos posteriores repitieron el mismo error hasta devolver 503.
- El razonador devolvió una referencia/antecedente sin respaldo en el primer turno, cuando no existe informe previo. La causa exacta del comportamiento del modelo y la corrección de prompt/contrato quedan pendientes de decisión y validación; no se modificó el runtime.

El protocolo operativo quedó en `.agents/skills/bibliotecario-datos/protocolo-diagnostico-vps.md`, enlazado desde `SKILL.md` y `router.md`. `tmp/diagnostico-turno-1119.sql` queda como ejemplo temporal ya corregido; la fuente permanente es el protocolo de la skill.
