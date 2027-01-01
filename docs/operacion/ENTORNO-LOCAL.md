# Operación del entorno local — ALL (Hito 2)

## Recorrido de texto integrado · sesión 24

Abrir [Alejandra](http://127.0.0.1:8000/widget/memoria.html) con el mismo navegador y origen. Usar solo datos ficticios. El widget anterior y su audio conservan su circuito independiente. No usar el chat anterior como prueba de memoria. La API necesita PostgreSQL de ALL, los montajes existentes de contratos, evaluación, FAQ y widget y los proveedores de texto y Jev ya configurados. El código de apps/api/app se incorpora en la imagen al construirla. Si se recrea el contenedor hay que usar una imagen reconstruida con el código actual.

1. En Recorrido, seleccionar un turno y un paso. Revisar sus cinco apartados en Evidencia. La marca de completado acredita una operación técnica. La interpretación la evalúa César. En Prompts se consulta la versión vigente. La entrada de la etapa conserva las instrucciones de ese intento.
2. En Tablas, copiar los identificadores. En DBeaver actualizar public → Tablas con F5. Abrir Datos de conversation_turn y filtrar por conversation_id. Usar id de esa fila como turn_id en conversation_message, message_display, conversation_context, extracted_fact, product_dossier, correction_witness y turn_evidence. El trace_id vincula input_event y execution_trace. El número de versión del informe coincide con ordinal dentro de la conversación.
3. Al recargar, conservar la cookie opaca de identidad. El envío a /send contiene únicamente request_id y text. La confirmación posterior en /run remite id y texto de la respuesta que acaba de mostrarse para cotejarla. Comparar la versión anterior en PostgreSQL con Recuperación de memoria → Recuperado y luego con la entrada efectiva de Jev y del razonador. La ficha es del contacto y puede sobrevivir al abrir otra conversación.
4. Ante error, abrir la primera etapa divergente. Las anotaciones se guardan por evento únicamente en ese navegador. Conservar el identificador de turno y traza. Retomar reintenta el paso pendiente y conserva los eventos previos. Si una llamada quedó sin resultado confirmado, repetirla puede consumir otra llamada. No borrar conversaciones para corregirlas.

Límites de esta versión. Hasta 20 000 caracteres por mensaje. La preparación de cada llamada al modelo de texto se detiene al superar 180 000 caracteres de datos. No se recorta el original. La reconstrucción del informe utiliza el intercambio completo disponible. Una corrección declara un nuevo valor literal y conserva el anterior. Una etiqueta constituye una interpretación con cita, no un dato confirmado.

Guía corta para arrancar, detener, reiniciar, migrar y respaldar la base **PostgreSQL 18** local en Docker.

## Roles de base de datos (aislamiento `ADR-015`)

| Rol | Uso | Permisos | ¿Respeta RLS? |
|---|---|---|---|
| `all_admin` | Solo migraciones (`dbmate`) y administración local | Dueño del esquema | Superusuario (bypass) |
| `all_app` | Futuro backend FastAPI | `SELECT/INSERT/UPDATE/DELETE` (sin DDL) | **Sí (`NOBYPASSRLS`)** |
| `all_readonly` | Adminer (`http://127.0.0.1:8088`) para inspección visual | Solo `SELECT` (sin escritura ni DDL) | No (`BYPASSRLS` solo local para ver todas las empresas) |

> **Nota sobre contraseñas en URI:** si `POSTGRES_APP_PASSWORD` se interpola dentro de `DATABASE_URL`, debe usar caracteres seguros para URI o URL-codificarse (`@`, `/`, `?`, `#`, `%`, `:`). Esto evita errores de conexión sin cambiar el secreto.

## Cómo revisar la BD visualmente con DBeaver Community (atajos)

DBeaver Community (`26.3.1`) es la herramienta recomendada para inspeccionar tablas, columnas y relaciones de forma visual (Adminer sigue disponible en `http://127.0.0.1:8088` como respaldo).

- **Ejecutable en Windows:** `C:\Users\Cesar\AppData\Local\DBeaver\dbeaver.exe`
- **Conexión guardada (`PostgreSQL@127.0.0.1`):**
  - Host: `127.0.0.1` | Puerto: `55432` | Base: `all_local` | Usuario: `all_readonly` *(solo lectura)*
  - Contraseña: `POSTGRES_READONLY_PASSWORD` en tu `.env` local (nunca subir ni pegar en chat).
- **Atajos clave en DBeaver:**
  1. **Ver el diagrama completo de TODAS las tablas:** en la izquierda (`Conexiones`), haz clic derecho en **`public`** (o **`Tablas`**) → **`Ver diagrama`** (o doble clic en **`public`** → pestaña **`Diagrama`**). *(Si abres el diagrama de una sola tabla como `company`, solo ves sus vecinas directas.)*
  2. **Ver todas las columnas de una tabla:** doble clic en la tabla (ej. `input_event` o `execution_trace`) → pestaña **`Propiedades`**.
  3. **Ver las filas/registros de una tabla:** doble clic en la tabla → pestaña **`Datos`**.
  4. **Actualizar después de una migración nueva:** selecciona **`public`** o **`Tablas`** y presiona **`F5`**.

## Comandos del día a día (desde la raíz del proyecto)

- **Arrancar:** `docker compose --env-file .env up -d`
- **Ver estado:** `docker compose --env-file .env ps`
- **Reiniciar:** `docker compose --env-file .env restart`
- **Detener (sin borrar datos):** `docker compose --env-file .env down`
- **Aplicar migraciones (`dbmate`):** `docker compose --env-file .env --profile tools run --rm migrate up`
- **Ver estado de migraciones:** `docker compose --env-file .env --profile tools run --rm migrate status`

## API local FastAPI + widget (Microobjetivos 3.3 y 3.4)

- **Construir/arrancar:** `docker compose --env-file .env up -d --build api`.
- **Widget local (prueba funcional):** `http://127.0.0.1:8000/` (redirige a `http://127.0.0.1:8000/widget/`). Desde ahí escribes un mensaje, ves la confirmación real del backend (`HTTP 201`, `status: accepted`), una explicación en lenguaje simple de qué pasó y qué no pasó, el mapa semáforo de las tres tablas, la línea de tiempo y las ejecuciones anteriores. El texto del mensaje aún no se guarda en PostgreSQL (Hito 6) y no hay respuesta conversacional con LLM (Hito 4).
- **Validación funcional:** Microobjetivos 3.3 y 3.4 **validados por César y cerrados el 2026-12-26**. La prueba fue el widget (no Swagger) más la consulta de las tres filas en DBeaver (`trace_id = 4d9b5380-574c-4739-9c17-a2df69d57804`). Siguiente: Hito 4.
- **Salud:** `http://127.0.0.1:8000/health`.
- **Documentación interactiva (uso técnico):** `http://127.0.0.1:8000/docs`.
- **Enviar un mensaje sintético sin widget (PowerShell):**
  ```powershell
  $body = @{ text = 'Mensaje sintético de prueba'; client_timezone = 'America/Guayaquil'; locale = 'es-EC' } | ConvertTo-Json
  Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/local/messages -Method Post -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
  ```
  La respuesta incluye `trace_id`, `input_event_id`, `execution_trace_event_id` y `system_log_id`.
- **Consultar la evidencia real:** `Invoke-RestMethod http://127.0.0.1:8000/api/v1/local/traces/<trace_id>`; **listar ejecuciones recientes:** `http://127.0.0.1:8000/api/v1/local/traces?limit=20`; **flujo SSE:** `http://127.0.0.1:8000/api/v1/local/events/stream`.
- **Qué buscar en DBeaver (`all_readonly`):** con el `trace_id` que muestra el widget, abre `input_event`, `execution_trace` y `system_log` y filtra por `trace_id` (en `input_event` añade siempre `AND deleted_at IS NULL`). Cada mensaje registra una fila en cada tabla; el mapa solo se pinta verde cuando la API confirma que esas filas existen. Para verlo sin escribir SQL, usa el botón **Copiar consulta para DBeaver** del comprobante, pégala en un Editor SQL y ejecútala con `Ctrl+Enter`: devuelve una fila de cada tabla con el mismo `trace_id`.
- El adaptador usa `all_app` + RLS y `set_config(..., true)` (equivalente parametrizado de `SET LOCAL`) dentro de cada transacción. No hay LLM ni canales reales en esta etapa; el widget y SSE son locales.

## API local Hito 4: texto, audio, LLM y STT (Microobjetivo 4.1)

- **Widget:** `http://127.0.0.1:8000/widget/`. Permite escribir texto o grabar/subir audio. La respuesta real del LLM y la transcripción real de Groq se muestran en pantalla, pero **no se guardan** en PostgreSQL; tampoco se guarda el audio. El mapa muestra una etapa por fila real de `execution_trace` y el log final.
- **Endpoints:**
  - `POST /api/v1/local/messages` (JSON con `text`) → respuesta LLM.
  - `POST /api/v1/local/audio-messages` (multipart, campo `file`) → transcripción Groq → respuesta LLM.
  - Ambos devuelven `HTTP 201` con `llm_status` (`succeeded`, `failed` o `skipped`), `reply_text`, `transcription_text` si aplica y los identificadores de la traza. Si el LLM falla, `reply_text` es `null`: nunca se simula una respuesta.
- **Variables de entorno (solo nombres; los valores viven en tu `.env`):**
  - Texto principal: `LLM_PROVIDER=deepseek`, `DEEPSEEK_API_KEY`, `LLM_MODEL=deepseek-flash`.
  - Pruebas: `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, `GEMINI_API_KEY` y/o `GEMINI_API_KEY_1..5` (también `GEMINI_API_KEYS` separada por comas). La cascada usa alias, nunca muestra claves.
  - Audio: `STT_PROVIDER=groq`, `GROQ_API_KEY` (o `STT_API_KEY`), `STT_MODEL=whisper-large-v3-turbo`, `STT_TIMEOUT_SECONDS`, `STT_MAX_AUDIO_MB`.
  - `LLM_TIMEOUT_SECONDS` controla el timeout real; `LLM_BASE_URL`/`STT_BASE_URL` son opcionales.
- **Cómo probarlo:** abre el widget, envía un texto y revisa respuesta/etapas; luego cambia a **Grabar o subir audio**, graba o elige un archivo, pulsa **Transcribir y responder** y revisa transcripción/respuesta/etapas. Usa **Copiar consulta para DBeaver**: deben aparecer 1 fila de `input_event`, 1 o más de `execution_trace` y 1 de `system_log` con el mismo `trace_id`.
- **Cómo provocar fallos reales (sin simulaciones):**
  - Error de API: pon temporalmente un modelo inexistente en `LLM_MODEL` en tu `.env`, reinicia la API y envía. La etapa `llm.completion` debe quedar `failed` y el log `ERROR`.
  - Timeout: pon temporalmente `LLM_TIMEOUT_SECONDS=0.5` en tu `.env`, reinicia y envía; debe aparecer `LLM_TIMEOUT`. Restaura `45` al terminar.
  - Reinicio con configuración real: `docker compose --env-file .env up -d --build api`.
- **Evidencia técnica 4.1:** texto real `cd327881-4151-478e-8bd7-dfb3554f7084`; audio real `3ae6b8ce-c043-47e1-9b4c-bbca7826543f`; timeout real `58b787af-2099-43ee-81ff-bafc366eb97c`. DeepSeek está implementado pero pendiente de verificación porque `DEEPSEEK_API_KEY` llegó vacía al contenedor.
- **Validación funcional:** **4.1 validado por César y cerrado el 2026-12-26** (*"Perfecto esta probado"*). **Hito 4 cerrado por César** con Gemini/Groq; DeepSeek queda diferido, no verificado y fuera del proveedor activo (`ADR-021`). Siguiente: Hito 5 / 5.1.

## API local Hito 5: primera respuesta con conocimiento autorizado (Microobjetivo 5.1)

- **Estado:** implementado, verificado técnicamente y **validado funcionalmente por César; 5.1 cerrado**.
- **Límite registrado:** el sistema responde a lo que encuentra en la fuente autorizada. Lo que exige razonamiento adicional —combinar información, varias intenciones o ambigüedad— queda para microobjetivos posteriores del Hito 5, no para este cierre.
- **Fuente:** copia exacta de `ActivaQR_Expediente_y_FAQ_2026-12-26.md` en `products/activaqr/contacto-digital/knowledge/`. El cargador usa únicamente **Parte III (110 FAQ de Contacto Digital)**; no incorpora estrategia interna ni videos. SHA-256 de la fotografía: `93703bf045385e07672f6d35368fa92aaed48e6f45118a606681ea40321f67cf`.
- **Flujo real:** entrada → selección semántica de una FAQ → redacción Gemini limitada a esa respuesta → mapa/timeline. Cada etapa se persiste como filas reales; no hay nodos de orquestador/razonador inventados (`ADR-004`). La fuente visible la construye el backend desde la FAQ cargada.
- **Etapa nueva:** `execution_trace.event_type = knowledge.consulted`, `component = knowledge_catalog`, `source_refs` con documento, versión, Parte III, FAQ, sección y hash. `output_summary` muestra `selection_outcome`, `faq_id`, `source_count` y `answerable`.
- **Estados:** `matched`/`succeeded` responde; `blocked`/`waiting_human` no promete `[VALIDAR]`/`[PILOTO]` y ofrece confirmación humana; `no_match`/`skipped` dice que no hay fuente suficiente sin inventar. Un fallo técnico queda `failed` y no se presenta como respuesta satisfactoria.
- **Sin adelanto:** no hay migración, tabla `knowledge_entry`, videos, OCR, extracción de ficha ni persistencia de texto/audio/transcripción/respuesta (Hito 6). DeepSeek sigue diferido (`ADR-021`).
- **Variables no secretas:** `KNOWLEDGE_FILE=/knowledge/ActivaQR_Expediente_y_FAQ_2026-12-26.md` dentro del contenedor; `compose.yaml` monta la carpeta del producto como solo lectura. La clave del LLM sigue únicamente en backend/`.env`.
- **Cómo probarlo:** en `http://127.0.0.1:8000/widget/`, pregunta **«¿Qué valor tiene cada año?»** → respuesta **USD 35 al año más IVA**, fuente FAQ 048 y etapa `knowledge.consulted` verde; **«¿Qué métodos de pago aceptan?»** → confirmación humana sin enumerar métodos; **«¿A qué hora abre la joyería los domingos?»** → sin fuente, sin inventar. Haz clic en `Conocimiento consultado` para ver `selection_outcome`, FAQ y `source_refs`, y reabre la traza desde historial.
- **Evidencia técnica:** texto FAQ 048 `0a21d2f7-2937-45b7-bec3-a596c2215faf`; `[VALIDAR]` `10c803ce-a208-45db-ab60-7d75ffeec44d`; sin fuente `246f7b12-e06a-4817-956b-e6578b698fad`; audio Groq + FAQ 048 `e8a91cf5-2e0a-405b-a990-df0c3db0705a`. Navegador escritorio/móvil sin errores de consola ni peticiones fallidas; `scrollWidth = 390` en 390 px. **Validado funcionalmente por César y cerrado el 2026-12-26.** César precisó que el razonamiento adicional queda para microobjetivos posteriores.

## API local Hito 5: razonamiento de dos intenciones (Microobjetivo 5.2)

- **Estado:** validado funcionalmente por César y cerrado el 2026-12-26 (incluye la reorganización del widget en pestañas).
- **Proveedor:** Gemini para razonamiento y redacción; no se activó Jev ni DeepSeek. Jev queda como evaluación pendiente para clasificación/enrutamiento/validación en otros módulos, comparando calidad antes de optimizar costo/latencia.
- **Flujo real:** entrada → `reasoning.completed` → una fila `knowledge.consulted` por intención → `llm.completion` → `system_log`. El orquestador es código determinístico; no hay un agente/orquestador multi-empresa inventado.
- **Razonador:** recibe la consulta y el catálogo textual de 110 preguntas; devuelve como máximo dos intenciones con FAQ candidata o `null`. El backend valida IDs/fuentes y bloquea `[VALIDAR]`/`[PILOTO]`. No hay embeddings ni base vectorial.
- **Estados:** `matched` responde todas las intenciones; `partial` responde la parte autorizada y declara la otra; `blocked` no promete datos pendientes; `no_match` no inventa; `failed` conserva el error real. El mapa muestra `reasoning.completed` con `resolution`, `intent_count`, `matched_count`, `pending_count`, `source_count` e `intents` (etiqueta, subpregunta, FAQ y resultado).
- **Cómo está organizado el widget (reorganización del 2026-12-26):** la ventana tiene 4 pestañas fijas arriba. **Probar** contiene el compositor y el historial; al enviar un mensaje, el widget cambia solo a **Respuesta**, que muestra primero el texto de la respuesta, luego las tarjetas de fuentes e intenciones y después la explicación y la ayuda para DBeaver. **Pipeline** contiene el mapa y el detalle de la etapa; allí las intenciones y fuentes aparecen arriba de ids, tokens y fechas. **Línea de tiempo** lista los hechos reales; al hacer clic en uno se abre esa etapa en **Pipeline**. Clic en una ejecución del historial también abre **Pipeline**. Las pestañas se manejan con clic o con flechas/`Home`/`End`.
- **Cómo probarlo:** en `http://127.0.0.1:8000/widget/`, pestaña **Probar**: **«¿Cuánto cuesta Contacto Digital y qué información necesito para contratarlo?»** → se abre **Respuesta** con el texto (USD 35 al año más IVA + datos de contratación), dos fuentes (FAQ 048 y 052) y dos intenciones; **«¿Cuánto cuesta Contacto Digital y qué métodos de pago aceptan?»** → precio + confirmación humana para métodos de pago; **«¿Cuánto cuesta Contacto Digital?»** → una sola intención FAQ 048. En **Pipeline**, haz clic en `Razonamiento de la consulta` para ver el plan estructurado con intenciones y fuentes primero. En una traza antigua sin comprobante en memoria, **Respuesta** muestra el aviso de que el texto y el mensaje no se guardan (Hito 6) junto con las fuentes/intenciones persistidas.
- **Evidencia técnica:** dos intenciones `e601211b-5924-447a-a4bc-4c7ba9f798b0`; parcial `[VALIDAR]` `0bf86b4f-9341-4e51-bb52-502bf113e873`; una intención `6ffd8a6e-1037-41e4-a7aa-9dd79bb3fe3d`; sin fuente `f698b3f8-872d-4c9f-b683-4b6c79302c3e`; audio `4823174c-e406-4b17-97da-98e13395813c`; cascada real del razonador `9ccc810e-b76b-4764-8e9d-4b8b41c7e862`. Verificación de pestañas (2026-12-26): dos intenciones `e5ce8157-802c-4437-a917-7f6b6550147b`; parcial `0003ec94-1add-4295-b4ff-1390ebf78c27`; historial `169f868a-4aa0-4087-a25b-39d6b968cfe8`. Navegador escritorio/móvil con 0 errores de consola y 0 peticiones fallidas; `scrollWidth = 390` en 390 px y pestañas en 2×2 en móvil.
- **Sin adelanto:** no hay migración, tabla `knowledge_entry`, ficha de cliente, memoria, videos, OCR, canales reales ni producción. Texto/audio/transcripción/respuesta siguen sin persistirse (Hito 6).

## API local Hito 5: ficha extraída en el mismo mensaje (Microobjetivo 5.3)

- **Estado:** implementado y verificado técnicamente el 2026-12-26; **validado funcionalmente por César y cerrado el 2026-12-26** (*«está excelente el 5,3 … avancemos al siguiente»*). Sin migración, tablas ni contratos nuevos.
- **Qué hace:** un mensaje que mezcla pregunta y datos de Contacto Digital recibe la respuesta normal (fuentes/intenciones de 5.1/5.2) y además una **ficha detectada**. La extracción es una llamada LLM separada (`dossier_extractor`, prompt `5.3.0-dossier`, Gemini) para no alterar el parser de 5.2 (`PROMPT_VERSION = 5.2.0`). El mensaje debe traer los datos explícitamente: no se inventan ni completan.
- **Esquema tomado de la guía `CHATBOT-CONTACTO-DIGITAL-TODO.md` (referencia interna de esquema/formato, no conocimiento público del bot):** 21 campos.
  - Mínimos: `tipo_perfil` (`persona`/`negocio`), `nombres` + `apellidos` (persona) o `nombre_negocio` (negocio; opcionales `contacto_nombre`/`contacto_apellido`), `whatsapp`, `email`.
  - Recomendados: `profesion`, `empresa`, `bio`, `productos_servicios`, `direccion`.
  - Opcionales: `etiquetas`, `web`, `google_business`, `instagram`, `facebook`, `linkedin`, `tiktok`, `youtube`, `x`, `foto_url`. `slug`/`template_id` quedan fuera de 5.3.
- **Estados y reglas:** cada campo queda `presente`, `omitido` o `pendiente`. `presente` exige **evidencia literal** del mensaje (el backend la verifica; si no coincide o el valor no se deriva de ella, el campo queda `pendiente` y sube `evidence_rejected_count`). `omitido` exige señal explícita («no tengo logo», «no uso Facebook», «omite la foto»). Formatos: WhatsApp ecuatoriano `0987654321`/`593987654321`/`+593 99 123 4567` → `+593 991234567` (otros quedan `revisar`); URLs siempre `https://`; usuario social se expande a URL de perfil; email requiere `@` y dominio; etiquetas separadas por comas. El resumen indica `minimum_status` (`completo`/`incompleto`), perfil y faltantes.
- **Resultados:** `dossier_status` en la respuesta HTTP es `extracted`, `empty` o `failed` (también `not_consulted` si la etapa no se ejecutó). Un fallo del extractor no rompe la respuesta: queda `dossier_status = failed` y log `WARNING`/`INTERNAL_ERROR` con mensaje específico.
- **Privacidad:** los valores y la evidencia literal viajan **solo en memoria/pantalla**. En PostgreSQL, la etapa real `dossier.extracted` guarda únicamente nombre, etiqueta, grupo, requisito, estado y formato de cada campo más los conteos; nunca el valor ni la evidencia. `GET /api/v1/local/traces/{trace_id}` no devuelve datos personales de la ficha. El mensaje tampoco se persiste (Hito 6).
- **Widget:** al enviar, se abre `Respuesta` con la tarjeta **«Ficha detectada en este mensaje»** debajo de fuentes e intenciones: conteos (presentes/omitidos/pendientes), banner de mínimo completo o incompleto, campos presentes con valor y evidencia literal, omitidos y nota «solo en pantalla». En **Pipeline**, el nodo `Extracción de ficha` (`OK`, `dossier_extractor`, `5.3.0-dossier`) abre el detalle con los 21 campos (solo nombres/estados, sin valores); **Línea de tiempo** lista la etapa. Si recargas y abres una traza guardada, la tarjeta aparece con **«SIN VALORES GUARDADOS»** y sin evidencia.
- **Cómo probarlo en `http://127.0.0.1:8000/widget/` (pestaña Probar):**
  - «Quiero contratar Contacto Digital. Mi negocio es Barbería Reyes, mi WhatsApp es 0991234567, mi correo es cesar@ejemplo.com, no tengo logo. ¿Cuánto cuesta y qué más necesitan?» → ficha con 4 presentes, 1 omitido (`foto_url`) y 16 pendientes; mínimo completo; respuesta con FAQ 048/052.
  - «Soy una persona particular. Me llamo César Pérez, mi WhatsApp es +593 99 123 4567, mi correo es cesar@ejemplo.com, mi Instagram es @cesar, no uso Facebook. ¿Qué es ActivaQR?» → perfil `persona`, WhatsApp normalizado `+593 991234567`, Instagram expandido a `https://instagram.com/cesar`, `facebook` omitido.
  - «¿Cuánto cuesta Contacto Digital y qué métodos de pago aceptan?» → sin tarjeta de ficha; mensaje de ficha vacía; respuesta parcial honesta con confirmación humana para pagos.
  - Recarga la página y abre la traza desde el historial para comprobar que la ficha guardada **no** muestra valores ni evidencia.
- **Evidencia técnica (2026-12-26):** API negocio `b437c359-833d-4290-8ebe-6b520775975c`; persona `5e2429e6-2e9e-4959-9ecc-59ebef72b34e`; vacío `d1066c9f-4abd-4f0e-8887-34311c7ab092`. Navegador: `01148795-ab6a-466c-8318-3aeb34e08589` (negocio en vivo), `921214a2-973b-46b6-a839-d650eb69904f` (sin datos); móvil 390 px sin desbordamiento y 0 errores de consola; capturas `tmp/hito5_dossier_*.png`. Checks: `HITO5_DOSSIER_CHECKS_OK`, `HITO5_REASONING_CHECKS_OK`, `HITO5_KNOWLEDGE_CHECKS_OK`, `ADAPTER_CHECKS_OK`.
- **Límites y pendientes:** sin pedido, pago, correo, WhatsApp, canales reales, memoria entre mensajes ni persistencia de valores. La guía de integración no se mezcla con la FAQ autorizada. Discrepancias abiertas: FAQ 052 («qué haces») vs `profesion` opcional; FAQ 053 (`[VALIDAR]`) vs métodos/totales de la guía (USD 40.25 transferencia/PayPal `4025`; USD 42.50 PayPhone `4250`). Preguntas para Abel (20 priorizadas, sin enviar): [`docs/operacion/PREGUNTAS-ABEL-CONTACTO-DIGITAL.md`](PREGUNTAS-ABEL-CONTACTO-DIGITAL.md).
- **5.4 validado por César y cerrado.** César aprobó la opción A con vigencia desde el 26 de diciembre de 2026. FAQ 053 v2 autoriza transferencia bancaria y PayPal por USD 40,25 y PayPhone por USD 42,50 con comisión incluida. **5.5 cerrado por indicación expresa de César.** Ficha básica y edición, dos QR imprimibles en 055 y revisión de transferencias en 111. Fuente v4. Ver SESION-2026-12-26-11.md y EVO-028.

## Respaldo y restauración local (`pg_dump`)

- **Crear respaldo en `tmp/` (ignorado por Git):**
  ```powershell
  docker exec all_local_db pg_dump -U all_admin -d all_local --clean --if-exists > tmp/backup_all_local.sql
  ```
- **Restaurar un respaldo local:**
  ```powershell
  Get-Content tmp/backup_all_local.sql -Raw | docker exec -i all_local_db psql -U all_admin -d all_local -v ON_ERROR_STOP=1
  ```

> **Advertencia:** el volumen `all_pgdata` persiste los datos al detener o reiniciar contenedores. **No** ejecutes `docker compose down -v` salvo que quieras borrar por completo tu base local.

## Nota de recuperación ante desastres / hackeo (para producción con Abel)

El plan vivo completo de transición a servidor propio está en [`docs/operacion/PLAN-MUDANZA-VPS.md`](PLAN-MUDANZA-VPS.md). Resumen base:

Separar **software** y **datos** siempre:
1. **Software (código, migraciones, configs sin secretos):** vive en **GitHub** (privado). Nunca subir `.env` ni respaldos de base de datos a GitHub.
2. **Datos (base de datos diaria):** respaldo diario **cifrado** con `pg_dump`, almacenado **fuera del servidor principal** (ej. Backblaze B2 / Cloudflare R2 / S3 con retención/inmutabilidad contra borrado; no únicamente en la misma cuenta de cPanel).
3. **Plan de recuperación ante secuestro/borrado:**
   1. Levantar un servidor limpio con credenciales nuevas.
   2. Descargar el último código desde GitHub y configurar `.env` nuevo.
   3. Restaurar el último respaldo cifrado de base de datos desde el almacenamiento externo.
   4. Rotar **todas** las claves API y contraseñas antes de reabrir servicio.

## API local 5.4 — métodos de pago

La configuración activa usa /knowledge/ActivaQR_Expediente_y_FAQ_2026-12-26-v2.md (SHA-256 2e5b77977471510d012e5852942bc4c76b8e316d8d0e79aa25e33cf7554ca409). Los ejemplos anteriores de bloqueo de 053 corresponden a la versión histórica. En el widget, preguntar «¿Cuánto cuesta Contacto Digital y qué métodos de pago aceptan?» debe mostrar precio anual, métodos, totales y fuentes 048 y 053. Tarjeta o Bitcoin requieren revisión sin afirmar ni negar aceptación. La prueba tmp/check_hito5_payments.py hace ocho consultas a la API local con el proveedor de texto configurado y lee las trazas. No realiza transacciones.

## API local 5.5 — ficha básica y edición
Fuente activa /knowledge/ActivaQR_Expediente_y_FAQ_2026-12-26-v3.md. Probar «¿Puedo empezar sin profesión y editar después?» y «¿Qué recibo por correo después de pagar?». La ficha mínima debe poder completarse sin profesión. Las consultas sobre si llegó un pago concreto requieren revisión. Ver tmp/check_hito5_basic.py y sesión 11. Sin operaciones reales.

### Corrección 5.5 v4
La fuente activa es /knowledge/ActivaQR_Expediente_y_FAQ_2026-12-26-v4.md. En el widget, «¿Qué recibo por correo después de pagar?» debe distinguir los dos QR listos para imprimir. «¿Ya recibieron mi pago por transferencia?» debe ubicar 111 y requerir revisión. «¿Aceptan transferencia?» debe responder con 053. No hay conexión bancaria.

## 5.6.1 · Contexto por turno en prueba local

El widget en http://127.0.0.1:8000/widget/ envía hasta seis pares cliente/Alejandra en memoria de pestaña. El audio usa history en multipart y el texto history en JSON. Solo usar datos sintéticos. «Continuar conversación» mantiene el diálogo, «Nueva conversación» recarga y descarta el contexto. Consultar trazas históricas no restaura el chat. El widget identifica Contacto Digital como producto de origen.

Prueba manual. Escribir «Tengo una imprenta y quiero usar un QR, pero no sé si me sirve para cotizaciones». Si Alejandra ofrece opciones, responder por la posición de automatizar cotizaciones. Verificar en Pipeline que Contexto y ruta identifica la oportunidad y omite la biblioteca. Corregir «Me corrijo, solo quiero que guarden mi contacto para pedirme cotizaciones. ¿Cuánto cuesta?». Comprobar el cambio a producto y precio. El orden de opciones puede variar.

No se crea una conversación persistente ni se delega. Una propuesta de contacto no confirma envío. La ficha de datos de producto sigue limitada al turno actual.

## Actualización de 5.6.1 · Texto DeepSeek
El perfil de api en compose.yaml fija deepseek-flash y su endpoint oficial para todo el texto. Requiere la credencial dedicada DEEPSEEK_API_KEY. LLM_PROVIDER, LLM_MODEL y LLM_BASE_URL genéricos del entorno no cambian este perfil. Groq continúa con audio. Modo de pensamiento extendido desactivado para presupuestos breves. Configuración presente, primera llamada pendiente de César. Recargar el widget para ver el modelo y el motivo de atención directa.

## PayPhone · compuerta local de prueba compartida

- Guía vigente: [GUIA-PRUEBAS-PAYPHONE-ALL.md](GUIA-PRUEBAS-PAYPHONE-ALL.md). Conserva el reporte de Abel del 29 de diciembre y separa lo reportado de lo verificado.
- `compose.yaml` prepara `ACTIVAQR_BASE_URL=https://activaqr.com`, `ACTIVAQR_ADMIN_KEY` vacía y `ALL_PAYPHONE_SHARED_TEST_CONFIRMED=0`. Con esos valores no hay conexión externa ni cobros. Los nombres `ALL_PAYPHONE_TEST_ORIGIN` y `ALL_PAYPHONE_TEST_KEY` quedan obsoletos.
- El contenedor actual fue creado antes de esa configuración y no tiene cargadas las variables. No se recreó durante la revisión para no activar nada ni interrumpir el laboratorio.
- Verificación local sin red: `PAYPHONE_SHARED_TEST_CHECKS_OK`, compilación Python y sintaxis JS. No se probó la Cajita real, el iframe, credenciales, despliegue, retorno, estado externo, PayPal ni emisión.

## Persistencia remota de conversación · ActivaQR

- `apps/api/app/activaqr_persistence.py` sincroniza conversación/contacto/turnos/mensajes con el Bibliotecario por HTTPS. ActivaQR es la autoridad persistente; ALL conserva su estado operativo. No hay acceso MySQL desde ALL.
- Variables en `compose.yaml`/`compose.vps.yaml` y plantillas `.env*.example`: `ACTIVAQR_PERSISTENCE_ENABLED=0` (apagado por defecto), `ACTIVAQR_BIBLIOTECARIO_API_KEY` (o `BIBLIOTECARIO_API_KEY`), `ACTIVAQR_COMPANY_ID`, `ACTIVAQR_PRODUCT_ID`, `ACTIVAQR_CONNECTION_ID`, `ACTIVAQR_PROVIDER=whatsapp`, `ACTIVAQR_EXTERNAL_PREFIX` y `ACTIVAQR_IDENTITY_LINK_ENABLED=0`. Local usa por defecto el ámbito de prueba (`36071772-…`) y prefijo `TEST-ALL-LOCAL-`; la plantilla VPS usa el producto/conexión de producción (`c00755dd-…` / `all-contacto-digital-prod`) y prefijo `ALL-`. Para activar falta cargar la clave por canal seguro y poner `ACTIVAQR_PERSISTENCE_ENABLED=1` en el entorno autorizado; después recrear la API. `ACTIVAQR_EXTERNAL_KEY` ya no es válida para Bibliotecario; pagos/bot-create usan aparte la clave administrativa.
- Al activar, `/open` crea/recupera la conversación y verifica relectura; `/send` guarda turno/mensaje; `/advance` actualiza estado y mostrado. Las claves externas derivan de UUID locales para que los reintentos no dupliquen. Si falta configuración o falla ActivaQR, el endpoint responde 503 recuperable; no simula un guardado.
- Identidad: handoff de WhatsApp usa `handoff.phone_e164` en servidor; web directa usa una identidad técnica estable `web` y no fusiona automáticamente clientes por teléfono. La asociación posterior del WhatsApp al mismo contacto usa `identity` en el PATCH, pero queda apagada hasta desplegar en ActivaQR el commit `1209b8c` y activar `ACTIVAQR_IDENTITY_LINK_ENABLED=1`. Un `409 identity_conflict` nunca fusiona contactos: se guarda la ficha sin vincular y se informa el conflicto.
- Se reserva `card_reference` estable por contacto para la emisión posterior; no se usa el nombre como identificador.
- Verificación local sin red: `tmp/check_activaqr_persistence.py` (`ACTIVAQR_PERSISTENCE_OK`), `tmp/check_public_chat_persistence.py` (`PUBLIC_CHAT_PERSISTENCE_OK`), `tmp/check_persistence_db.py` (`PERSISTENCE_DB_OK`, PostgreSQL 18 desechable con RLS) y regresión `tmp/h6_adapter_test.py` (`H6_ADAPTER_OK`) en contenedor desechable. No se probó todavía contra ActivaQR real ni con una conversación nueva de César; requiere credenciales/ámbito por canal seguro y autorización de prueba.
