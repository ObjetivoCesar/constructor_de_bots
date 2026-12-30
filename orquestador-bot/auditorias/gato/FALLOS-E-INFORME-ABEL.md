# Informe técnico para Abel — Hallazgos observados en el agente Gato (`orminorth`)

- **Fecha:** 2026-12-25
- **Destinatario:** Abel (encargado técnico de Horminor / `orminorth`).
- **Origen:** Auditoría estática de solo lectura sobre el código fuente local de `orminorth` (`C:\Users\Cesar\Documents\GRUPO EMPRESARIAL REYES\PROYECTOS\Julio Villavicencio\orminorth`).
- **Alcance:** Exclusivamente el agente conversacional Gato (`asistente/`, `voz/`, `cerebro/`, `gato_publico/`).
- **Nota metodológica:** Este informe contiene **únicamente** hallazgos directamente observables en las líneas leídas. **No** se ejecutó el sistema ni pruebas; no se afirma que ninguno de estos puntos esté ya corregido ni que se haya reproducido en producción.

---

## Resumen rápido

| ID | Severidad | Archivo | Función / sección | Estado de corrección |
|---|---|---|---|---|
| F-01 | Media (arquitectura) | `app/asistente/orquestador.py` | `planear()` | Abierto — pendiente revisión de Abel |
| F-02 | Media (robustez) | `app/asistente/razonador.py` | `DatosTurno.model_validate`, `Lectura` | Mitigado parcialmente en código (revisar resto de campos) |
| F-03 | Media (seguridad de datos) | `app/asistente/guardas.py` | `verificar()` | Abierto — limitación observable |
| F-04 | Media (despliegue/red) | `app/asistente/cerebro_bridge.py` | `BASE_URL`, `interpretar()` | Abierto — pendiente revisión de Abel |
| F-05 | Baja–Media (contexto) | `app/asistente/memoria.py` y `conversaciones.py` | `cargar()` (`LIMITE_TURNOS = 8`) | Abierto — limitación observable |
| F-06 | Media (observabilidad) | `app/asistente/expediente.py` | `cargar()` | Abierto — pendiente revisión de Abel |
| F-07 | Baja–Media (voz / observabilidad) | `app/voz/ingesta.py` | `ingestar_audio()`, `_config_almacenamiento()` | Abierto — pendiente revisión de Abel |
| F-08 | Baja–Media (contratos BD / normalización) | `.agents/skills/bibliotecario-datos/contracts/ficha_dato.json`, `SKILL.md`, `roles/02_guardian.md` | `version` / `esquema_version` | Abierto — pendiente revisión de Abel |
| F-09 | Baja–Media (contratos BD / roles) | `.agents/skills/bibliotecario-datos/roles/03_privacidad.md` vs `contracts/consulta.json` | Enum `rol` (`CLIENTE`) | Abierto — pendiente revisión de Abel |
| F-10 | Baja (documentación / skills BD) | `.agents/skills/custodio-bd-horminor/` | Falta `SKILL.md` en esa ruta | Abierto — pendiente revisión de Abel |

---

## Detalle individual de cada hallazgo

### F-01 — Coexistencia de planificador por palabras clave con el razonador LLM
- **Archivo:** `services/core-api/app/asistente/orquestador.py` (líneas ~54–230).
- **Función:** `planear(pregunta: str) -> Plan`.
- **Comportamiento observado (evidencia):** El archivo conserva una ruta determinística basada en `_quiere(t, (...))` y regex (`_RE_RECORDATORIO`), mientras el proyecto ya cuenta con `app/asistente/razonador.py` (clasificación semántica con LLM y Pydantic).
- **Comportamiento esperado:** Una sola ruta clara de interpretación de intención (LLM), reservando el código determinístico para validación, permisos y ejecución.
- **Impacto:** Riesgo de respuestas rígidas, falsos positivos/negativos en mensajes con múltiples intenciones y comportamiento inconsistente entre turnos que entran por una u otra ruta.
- **Estado:** Abierto (sin evidencia de migración completa ni de corrección).

### F-02 — Coerción parcial de tipos JSON devueltos por DeepSeek
- **Archivo:** `services/core-api/app/asistente/razonador.py` (líneas ~115–175).
- **Función / clase:** `_coerce_bool()`, `DatosTurno.model_validate()`, `Lectura`.
- **Comportamiento observado (evidencia):** El propio código documenta que DeepSeek a veces devuelve `"true"/"false"` como cadena en lugar de booleano (`personal`) y que `pregunta` fallaba antes con `max_length=280` (ya ampliado a `1200`). Sin embargo, `_coerce_bool` se aplica solo a `personal`, no a otros booleanos (`guardar_personal`, `autoriza`) si el modelo incurre en el mismo patrón.
- **Comportamiento esperado:** Manejo consistente de coerción/reintento de validación Pydantic en todos los campos booleanos y límites de longitud alineados con el prompt.
- **Impacto:** Posibles errores de validación (`ValidationError`) que deriven en respuestas de fallo ("no pude interpretar este turno") ante salidas válidas en intención pero imperfectas en tipo JSON.
- **Estado:** Mitigado parcialmente en `personal` y `pregunta`; revisar si conviene extender la coerción o validación estricta con reintento.

### F-03 — Cobertura parcial en la guarda determinística de cifras
- **Archivo:** `services/core-api/app/asistente/guardas.py` (líneas ~23–154).
- **Función:** `verificar(texto, fichas, textos_autorizados)`.
- **Comportamiento observado (evidencia):** La guarda valida montos con signo `$` (`_MONEY`), cantidades con unidad (`_QTY`: `m³`, `sacos`, `litros`) y conteos de `clientes` (`_CLIENTES`), con tolerancia `±0.01`. No inspecciona porcentajes (`15%`), números escritos en palabras ("treinta dólares", "cien metros") ni fechas.
- **Comportamiento esperado:** Documentar explícitamente qué garantiza `guardas.py` (para no asumir cobertura total) y evaluar si porcentajes/plazos/fechas requieren validación adicional en mensajes críticos o públicos.
- **Impacto:** Un mensaje generado por LLM podría colar un porcentaje o fecha no respaldada, o una cifra escrita en letras, sin disparar `CifraNoVerificada`.
- **Estado:** Abierto (limitación de diseño observable).

### F-04 — URL interna de `cerebro_bridge` fija en código (`127.0.0.1:8000`)
- **Archivo:** `services/core-api/app/asistente/cerebro_bridge.py` (líneas ~20–21, 130–145).
- **Constante / función:** `BASE_URL = "http://127.0.0.1:8000"`, `interpretar()`.
- **Comportamiento observado (evidencia):** El puente hace llamadas HTTP hacia sí mismo usando `BASE_URL = "http://127.0.0.1:8000"` fijado en código (sin leer variable de entorno) y timeout de `120.0` segundos.
- **Comportamiento esperado:** Invocar el servicio interno directamente en proceso (si comparte app) o configurar la URL mediante variable de entorno/settings, evitando loopback HTTP hardcoded.
- **Impacto:** Acoplamiento al puerto interno `8000`, latencia/sobrecarga innecesaria y riesgo de fallo si cambia la topología de despliegue o el puerto del proceso.
- **Estado:** Abierto (sin evidencia de corrección).

### F-05 — Ventana fija de 8 turnos sin inyección del `resumen` en `memoria.cargar()`
- **Archivos:** `services/core-api/app/asistente/memoria.py` (`LIMITE_TURNOS = 8`, líneas ~12–48) y `services/core-api/app/asistente/conversaciones.py` (`cerrar_y_abrir()`, líneas ~130–185).
- **Comportamiento observado (evidencia):** `memoria.cargar()` devuelve únicamente los últimos 8 turnos (`pregunta`/`respuesta`, recortados a `4000` chars). No incorpora `titulo` ni `resumen` de `gato_conversaciones`.
- **Comportamiento esperado:** Garantizar que, en hilos largos, todo dato operativo relevante viva en `estado_dialogo_json` / `cerebro_borradores` (vía `expediente.py`) y que el usuario sepa si una referencia textual de hace más de 8 turnos ya salió de la ventana.
- **Impacto:** Pérdida silenciosa de contexto textual en conversaciones de más de 8 turnos si algún matiz no quedó estructurado en el borrador.
- **Estado:** Abierto (comportamiento observable; verificar si es aceptable para operación real).

### F-06 — Captura silenciosa de excepciones en `expediente.cargar()`
- **Archivo:** `services/core-api/app/asistente/expediente.py` (líneas ~156–168).
- **Función:** `cargar(pool, asuntos, foco)`.
- **Comportamiento observado (evidencia):** Los bloques `try/except Exception:` devuelven `filas = {}`, `ejecutados = set()` e `iva_por_resistencia = {}` sin registrar ningún log ni marcar degradación en el expediente.
- **Comportamiento esperado:** Registrar al menos un `log.warning(..., exc_info=True)` y, de ser posible, incluir una bandera de lectura degradada para distinguir *"no hay datos"* de *"falló la consulta SQL"*.
- **Impacto:** Si ocurre un error real de BD o esquema (ej. columna faltante tras una migración), Gato pierde el expediente en silencio y vuelve a preguntar al usuario datos que sí estaban guardados, dificultando el diagnóstico.
- **Estado:** Abierto (sin evidencia de corrección).

### F-07 — Reutilización de transcripción STT sin chequear versión de modelo y `except Exception` silencioso
- **Archivo:** `services/core-api/app/voz/ingesta.py` (líneas ~42–46, 128–160).
- **Funciones:** `_config_almacenamiento()`, `ingestar_audio()`.
- **Comportamiento observado (evidencia):**
  1. `_config_almacenamiento()` captura `except Exception:` sin log al leer `integraciones.bunny`, pudiendo caer silenciosamente a `SANDBOX` si falla la consulta.
  2. `ingestar_audio()` reutiliza cualquier transcripción `COMPLETADO` con el mismo `(audio_sha256, canal_origen)` sin comprobar si cambió el modelo o la versión del normalizador.
- **Comportamiento esperado:** Registrar warning en fallo de lectura de configuración y documentar si la caché por SHA-256 debe invalidarse cuando cambia el modelo STT/normalizador (o permitir un flag explícito de re-transcripción).
- **Impacto:** En producción podría enviarse un audio a `SANDBOX` local sin aviso claro si falla la lectura de settings, o reutilizarse transcripciones de un modelo STT antiguo.
- **Estado:** Abierto (sin evidencia de corrección).

---

## Hallazgos adicionales en skills de BD (Microobjetivo 1.4 — para normalización)

### F-08 — Desalineación de versiones en `ficha_dato.json` y documentación de `bibliotecario-datos`
- **Archivos:** `.agents/skills/bibliotecario-datos/contracts/ficha_dato.json`, `SKILL.md`, `roles/02_guardian.md`.
- **Comportamiento observado (evidencia):** El archivo `ficha_dato.json` declara `"version": "1.3.0"`, pero su propiedad `esquema_version` exige `"enum": ["1.1.0"]`, mientras que tanto `SKILL.md` como `roles/02_guardian.md` lo referencian como `(v1.2.0)`.
- **Comportamiento esperado:** Una sola versión canónica coherente entre el archivo de esquema, la propiedad interna `esquema_version` y la documentación.
- **Impacto:** Confusión al mantener o validar contratos y riesgo de que validadores/consumidores rechacen fichas por versión inesperada.
- **Estado:** Abierto — pendiente normalización de Abel.

### F-09 — Rol `CLIENTE` documentado en `roles/03_privacidad.md` pero ausente en `consulta.json`
- **Archivos:** `.agents/skills/bibliotecario-datos/roles/03_privacidad.md` vs `.agents/skills/bibliotecario-datos/contracts/consulta.json`.
- **Comportamiento observado (evidencia):** `roles/03_privacidad.md` establece reglas para el rol `CLIENTE` (*"Un CLIENTE solo consulta su propio `cliente_id`"*), pero el enum `rol` en `consulta.json` solo admite `SUPERADMIN`, `CONTADORA`, `SECRETARIA`, `BODEGA` y `BOT_PUBLICO`.
- **Comportamiento esperado:** Mantener alineada la lista de roles entre la política de privacidad y el JSON Schema que valida las consultas (agregarlo si aplica o aclarar que hoy se enruta únicamente como `BOT_PUBLICO`).
- **Impacto:** Ambigüedad en las reglas de autorización para cualquier desarrollador o agente que implemente la skill.
- **Estado:** Abierto — pendiente revisión de Abel.

### F-10 — Carpeta `custodio-bd-horminor` sin `SKILL.md` propio
- **Ruta:** `.agents/skills/custodio-bd-horminor/`.
- **Comportamiento observado (evidencia):** En esa ruta únicamente existen los 4 archivos dentro de `contracts/` (`custodio_query_request.json`, `custodio_mutation_request.json`, `custodio_correction_witness.json`, `custodio_gate_response.json`); no hay un `SKILL.md` que documente reglas, flujo ni versión de la skill.
- **Comportamiento esperado:** Confirmar si el `SKILL.md` vive en otra ubicación o agregar uno breve en esa ruta para que la skill sea autocontenida y descubrible.
- **Impacto:** Dificulta que agentes futuros comprendan las fronteras exactas del Custodio sin leer código Python directamente.
- **Estado:** Abierto — pendiente revisión de Abel.

---

## Aspectos que NO fueron verificados en esta auditoría

- No se ejecutó la API, Docker ni los tests automatizados (`pytest`).
- No se inspeccionaron por completo `cerebro/compilador.py`, `cerebro/router.py`, `asistente/router.py` ni `m1_whatsapp/pipeline.py`.
- No se probaron integraciones externas reales (DeepSeek, Groq, Bunny, Evolution API).
- No se auditaron el ERP ni reglas de negocio de Horminor.

Si Abel revisa o corrige alguno de estos puntos, se actualizará su estado **únicamente con evidencia verificada** (commit, diff o prueba reproducible).
