# Auditoría técnica permanente — Agente conversacional Gato (`orminorth`)

- **Fecha:** 2026-12-25
- **Origen:** Hito 1 / Microobjetivo 1.2 (solo lectura; sin ejecutar código, Docker ni pruebas).
- **Repositorio auditado:** `C:\Users\Cesar\Documents\GRUPO EMPRESARIAL REYES\PROYECTOS\Julio Villavicencio\orminorth`
- **Alcance:** Exclusivamente el **agente conversacional Gato** (texto, voz, extracción, expediente, contexto, incompletos y rol de LLM/skills/código/BD). **No** se auditó el ERP completo ni reglas de negocio propias de la constructora.
- **Documento relacionado:** [FALLOS-E-INFORME-ABEL.md](./FALLOS-E-INFORME-ABEL.md)

---

## 1. Hallazgo arquitectónico central

Gato **no es un único archivo**, sino una arquitectura por capas en la que conviven dos generaciones:

1. **Capa heredada (determinística / no imitar):** `services/core-api/app/asistente/orquestador.py` (`planear()`) usa coincidencias de palabras (`_quiere()`) y regex (`_RE_RECORDATORIO`).
2. **Capa conversacional moderna (la relevante para ALL):** `razonador.py` + `expediente.py` + `voz/` + `cerebro/extractor.py` + `cerebro/hechos.py` + `asistente/skills/contrato.py` + migraciones `074`, `085`, `087`, `098`.

---

## 2. Inventario de componentes y archivos auditados

| Capa | Archivo | Qué se leyó | Estado de evidencia |
|---|---|---|---|
| Entrada / fachada | `services/core-api/app/asistente/gato.py` | Completo (98 líneas) | Verificado en código |
| Planificador legado | `services/core-api/app/asistente/orquestador.py` | Líneas 1–300 de 424 | Verificado en código |
| Razonador LLM | `services/core-api/app/asistente/razonador.py` | Líneas 1–300 de 694 | Verificado en código |
| Expediente de solo lectura | `services/core-api/app/asistente/expediente.py` | Completo (224 líneas) | Verificado en código |
| Asuntos operativos | `services/core-api/app/asistente/asuntos_operativos.py` | Completo (117 líneas) | Verificado en código |
| Memoria de turnos | `services/core-api/app/asistente/memoria.py` | Completo (77 líneas) | Verificado en código |
| Ciclo de conversación | `services/core-api/app/asistente/conversaciones.py` | Líneas 1–260 de 352 | Verificado en código |
| Pilares y ACL por rol | `services/core-api/app/asistente/pilares.py` | Completo (273 líneas) | Verificado en código |
| Guarda de cifras | `services/core-api/app/asistente/guardas.py` | Completo (154 líneas) | Verificado en código |
| Redactor determinístico | `services/core-api/app/asistente/redactor.py` | Líneas 1–200 de 473 | Verificado en código |
| Puente HTTP al Cerebro | `services/core-api/app/asistente/cerebro_bridge.py` | Líneas 1–250 de 257 | Verificado en código |
| Tool-calling opcional | `services/core-api/app/asistente/proveedores.py` | Líneas 1–160 de 364 | Verificado en código |
| Contrato de skills | `services/core-api/app/asistente/skills/contrato.py` | Completo (188 líneas) | Verificado en código |
| Debounce WhatsApp | `services/core-api/app/m1_whatsapp/debounce.py` | Líneas 1–100 de 254 | Verificado en código |
| Ingesta de audio | `services/core-api/app/voz/ingesta.py` | Líneas 1–220 de 390 | Verificado en código |
| Proveedores STT | `services/core-api/app/voz/stt.py` | Completo (141 líneas) | Verificado en código |
| Normalizador español EC | `services/core-api/app/voz/normalizador_ec.py` | Líneas 1–160 de 849 | Verificado en código |
| Extractor LLM de hechos | `services/core-api/app/cerebro/extractor.py` | Líneas 1–220 de 1575 | Verificado en código |
| Modelo de hechos citados | `services/core-api/app/cerebro/hechos.py` | Líneas 1–180 de 311 | Verificado en código |
| Gato público (WhatsApp) | `services/core-api/app/gato_publico/servicio.py` | Líneas 1–200 de 394 | Verificado en código |
| Esquema SQL memoria | `db/migrations/074_gato_memoria.sql` | Completo (25 líneas) | Verificado en SQL |
| Esquema SQL voz/cerebro | `db/migrations/085_voz_cerebro.sql` | Líneas 1–200 de 313 | Verificado en SQL |
| Esquema SQL correcciones | `db/migrations/087_cerebro_correcciones.sql` | Completo (65 líneas) | Verificado en SQL |
| Esquema SQL conversaciones | `db/migrations/098_gato_conversaciones.sql` | Completo (190 líneas) | Verificado en SQL |

---

## 3. Flujo de voz y texto

### 3.1 Mensajes escritos
- **Panel web:** `gato.py` construye un `Actor` (rol, nombre, `actor_id`, `conversacion_id`) y pasa el turno a `orquestador.py`. Se guarda en `gato_turnos` con `client_turn_id` único para evitar duplicados por reintento del cliente.
- **WhatsApp (M1):** `m1_whatsapp/debounce.py` agrupa mensajes fragmentados por teléfono durante una ventana de silencio (14 s documentado en PDR y `.env.example`), usando `RedisBufferStore` con fallback automático a `MemoryBufferStore` si Redis no responde.

### 3.2 Audios y transcripción
1. `voz/ingesta.py` valida formato y tamaño, y calcula **SHA-256** del audio para deduplicar.
2. Si ya existe en `voz_ingestas` con un trabajo `COMPLETADO`, reutiliza la transcripción sin duplicar el binario.
3. Si es nuevo, lo guarda en `BUNNY` (producción) o `SANDBOX` (local) bajo `inbox_voz/<fecha>/<sha16>.<ext>` (no exige `cliente_id` previo; el vínculo posterior va en `voz_ingesta_media_links`).
4. Registra un trabajo en `voz_trabajos_stt` (cola con reintentos e índice único parcial que garantiza un solo `COMPLETADO` por ingesta).
5. `voz/stt.py` resuelve `ProveedorSTT`: cascada de claves **Groq (`whisper-large-v3`)**; si no hay credenciales, usa `SinProveedor` y devuelve `DEGRADADO_SIN_CREDENCIAL` **sin inventar texto**.
6. La transcripción inmutable se persiste en `voz_transcripciones` (`texto_crudo`, `texto_normalizado`, `segmentos_json`, `confianza_global`, `duracion_ms`).

### 3.3 Normalización con mapa de alineación
`voz/normalizador_ec.py` convierte expresiones ecuatorianas (números en palabras, `m³`, moneda, tramos dictados) manteniendo en cada `TokenNormalizado` su rango `crudo_inicio/crudo_fin` y asociándolo a `PalabraSTT` (`start_ms/end_ms`). **Regla dura:** no corrige dígitos ni inventa ventanas de tiempo.

---

## 4. Extracción de información (`cerebro/`)

- `extractor.py` (prompt `cerebro-v7`, DeepSeek) recibe `texto_normalizado`, palabras con milisegundos, clientes conocidos y pistas de vocabulario (`v_cerebro_vocabulario`).
- Devuelve un objeto JSON validado como `SobreIn` con lista cerrada de claves (`CLAVES`).
- Separa múltiples instrucciones en un mismo mensaje/audio mediante el campo `encargo` (`1, 2, 3...`).
- Cada hecho (`HechoCitado`) incluye:
  - `cita` literal exacta del texto normalizado.
  - `Evidencia` (`cita`, `sostiene`, `crudo_inicio/crudo_fin`, `start_ms/end_ms`, `confianza`, `hablante`).
  - **Estado epistémico:** `EXTRAIDO`, `INFERIDO`, `TENTATIVO`, `NO_DIJO`, `INAUDIBLE_NO_ENTENDI`, `BAJA_CONFIANZA_STT`, `CORREGIDO_EN_AUDIO`, `CORREGIDO_POR_HUMANO`.
- **Regla de seguridad:** `HechoCitado.utilizable` devuelve `False` para `TENTATIVO` — lo dudoso o aproximado **no dispara acciones**, se pregunta.
- Se guarda en `cerebro_extracciones` (append-only, con `idempotency_key` que incluye `version_prompt`, tokens, latencia y costo en USD).

---

## 5. Acumulación y actualización del expediente

- **`expediente.py` (solo lectura):** lee `cerebro_borradores` (`acciones_propuestas_json`, `preguntas_pendientes_json`) y el estado de diálogo de cada asunto abierto. Arma una ficha compacta agrupada por dominio (`cliente`, `cotizacion`, `envio`, `agenda`, `recordatorio`, `tarea`, `otros`), más una vista previa aritmética con `Decimal`.
- **Propósito:** inyectar al razonador lo que el sistema **ya sabe** para no volver a preguntar datos resueltos.
- **Inmutabilidad y correcciones:**
  - Los borradores tienen `borrador_padre_id`, `version` y `lock_version`.
  - Cuando una persona corrige un dato, `cerebro_correcciones` (trigger `BEFORE UPDATE OR DELETE` → `append-only`) registra el par `valor_anterior → valor_nuevo` + `cita`, y marca el borrador previo como `SUPERADO_POR_CORRECCION`.
  - La vista `v_cerebro_vocabulario` agrupa correcciones repetidas para retroalimentar al prompt del extractor.

---

## 6. Memoria y razonamiento

- **Cabecera (`gato_conversaciones`, mig. `098`):** una sola conversación abierta por actor (`uq_gato_conversacion_abierta_actor`), con `cerrada_en`, `titulo`, `resumen`, `estado_dialogo_json` y `lock_version`.
- **Turnos (`gato_turnos`, mig. `074` + `098`):** historial append-only, aislado por `actor_id` (`PermissionError` si otro actor intenta leerlo), con `client_turn_id` único.
- **Ventana de contexto (`memoria.py`):** carga los **últimos 8 turnos** (`LIMITE_TURNOS = 8`, recorte a `4000` caracteres).
- **Puente N:M (`gato_turno_borradores`):** vincula cada turno con uno o varios borradores del Cerebro.
- **Razonador (`razonador.py`):** clasifica cada turno en `modo` (`nuevo`, `continuar`, `confirmar`, `estado`, `aclarar`, `consulta`, `legado`, `explicar`) y `acto` (`instruir`, `responder_dato`, `corregir`, `confirmar`, `consultar`, `rechazar_pregunta`, `no_entender`, `cancelar`, `cambiar_tema`, `delegar`) usando Pydantic (`Lectura`, `DatosTurno`). `autoriza=True` solo si aprueba lo mostrado sin cambios.
- **Skills (`skills/contrato.py`):** contrato `PREPARA → AUTORIZA → EJECUTA` mediante `Puertos` desacoplados.
- **Guarda de cifras (`guardas.py`):** bloquea cualquier monto, volumen o conteo de clientes en la respuesta que no coincida (`±0.01`) con fichas autorizadas o dictados explícitos del usuario.

---

## 7. Papel real de cada capa

| Capa | Responsabilidad en Gato |
|---|---|
| **LLM** | Interpretar intención, separar encargos, proponer hechos con cita literal y clasificar actos conversacionales. **No calcula ni autoriza.** |
| **Instrucciones / Prompts** | Tono, reloj local (`America/Guayaquil`), `CRITERIOS_CONVERSACION`, reglas de negación/duda/cita y lista cerrada de claves. |
| **Skills** | Preparar (detectar faltantes y choques), pedir autorización y ejecutar mediante puertos desacoplados. |
| **Código (Python + Pydantic)** | Validar tipos/JSON, normalizar, ejecutar aritmética (`Decimal`), aplicar `guardas.verificar()` y hacer cumplir ACL por rol. |
| **Base de datos (PostgreSQL)** | Fuente única de verdad, evidencia append-only, idempotencia, concurrencia (`lock_version`) y una conversación abierta por actor. |

---

## 8. Patrones reutilizables para ALL (principios, no código)

1. Separar comprensión (LLM) de verdad/validación/aritmética (código + BD).
2. Exigir **cita literal** y **estado epistémico** (`TENTATIVO` nunca dispara acciones).
3. Inyectar **expediente estructurado de solo lectura** en cada turno para no repreguntar.
4. Separar cabecera de conversación, turnos append-only e idempotentes, y borradores versionados.
5. Registrar correcciones humanas como datos append-only que retroalimentan al extractor.
6. Aplicar guarda determinística de cifras antes de enviar la respuesta.
7. Diseñar skills con contrato `PREPARA → AUTORIZA → EJECUTA` vía puertos.
8. Aplicar debounce por canal y degradación honesta cuando falta una credencial externa.

---

## 9. Limitaciones y aspectos NO verificados

- **No ejecutado:** no se levantó Docker, no se corrieron pruebas (`pytest`) ni se hicieron llamadas reales a DeepSeek, Groq o Bunny.
- **Archivos no leídos en su totalidad:** `cerebro/compilador.py`, `cerebro/router.py`, `asistente/router.py`, `m1_whatsapp/pipeline.py`, `docs/GATO_CORPUS.md`, `docs/GOLDEN_SET_GATO.jsonl`.
- **Single-tenant:** Gato está diseñado para una sola empresa (HORMINOR), con roles internos (`SUPERADMIN`, `SECRETARIA`, `CONTADORA`, `BODEGA`, `CHOFER`) y sin aislamiento por `company_id` ni `product_id`.
- **Fallos y riesgos detectados:** ver [FALLOS-E-INFORME-ABEL.md](./FALLOS-E-INFORME-ABEL.md).
