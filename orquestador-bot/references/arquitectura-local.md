# Arquitectura y límites del entorno local

## Objetivo

Permitir desarrollar y probar Contacto Digital en una computadora local con una base nueva, sin dependencia de producción. La arquitectura final se decide después de auditar el repositorio real.

## Decisiones y propuestas

| Tema | Estado | Definición |
|---|---|---|
| Entorno | Acordado | Primera etapa local. |
| Contenedores | Acordado | Usar Docker; Docker Compose recomendado para reproducibilidad. |
| Base de datos | Acordado | Crear una base nueva e independiente. |
| Motor PostgreSQL | Recomendación técnica | Preferido para un CRM/producto relacional; confirmar compatibilidad en Hito 1. |
| Widget | Acordado | Será la entrada local de mensajes de prueba. |
| Mapa | Prioridad aprobada | Visualización dinámica de la ejecución real. |
| LLM API | Acordado | Backend llama al proveedor seleccionado; César configura la clave local. |
| Proveedor/modelo | ADR-020 y ADR-021, actualización de sesión 12 | Gemini fue el perfil del cierre del Hito 4. En 5.6.1 el perfil local de texto pasó a DeepSeek (`deepseek-flash`). Audio permanece en Groq Whisper (`whisper-large-v3-turbo`). Jev está en diseño para evaluación separada. |
| Framework/ORM | Pendiente | Inspeccionar repositorio antes de decidir. |
| Canales comerciales | Fuera de alcance | No conectar WhatsApp/redes en esta fase. |

## Límites de red y datos

- La base debe ser creada para este proyecto y estar en un volumen Docker independiente.
- El puerto de base de datos debe escuchar solo en `127.0.0.1`.
- No usar nombres de base, usuarios, contraseñas ni URLs de CRM V2, Contacto-QR, Horminor u otros proyectos.
- La aplicación local no escribe a servicios productivos.
- La única conexión externa prevista es una solicitud saliente desde el backend al proveedor LLM.
- Usar mensajes y perfiles sintéticos. No importar conversaciones reales con datos personales sin autorización y un plan de minimización/protección.

## Gestión de secretos

- Crear `.env` local a partir de `.env.example`.
- Mantener `.env` en `.gitignore`.
- No pegar la clave en el chat, en un archivo Markdown, en el código o en el navegador.
- No devolver la clave en logs ni trazas.
- Si una clave se filtra, revocarla y generar otra.
- El frontend nunca recibe `LLM_API_KEY`.

Variables sugeridas (nombres a adaptar al stack encontrado):

- `APP_ENV`
- `DATABASE_URL`
- `LLM_PROVIDER`
- `LLM_BASE_URL` (solo si el proveedor lo requiere)
- `LLM_API_KEY`
- `LLM_MODEL`
- `LLM_TIMEOUT_SECONDS`
- `LOG_LEVEL`

## Adaptador LLM

La aplicación debe invocar un contrato interno de proveedor/modelo en lugar de repartir llamadas específicas de Gemini, DeepSeek u otro proveedor por el código. Esto facilita cambiar de proveedor sin rediseñar el razonador.

### Jev · configuración propuesta para 5.6.1

El ejemplo público reserva `JEV=`. César asigna el valor en privado. El proceso de la API local todavía no recibe esa variable por Compose. Cuando se apruebe la implementación, añadir solo en `api.environment` la línea `JEV: ${JEV:-}`. El adaptador HTTP del backend leerá `os.getenv("JEV", "").strip()` y usará el valor exclusivamente como autorización Bearer en POST a `https://api.typesafe.ai/v1/systemone`. Sin clave, detener la evaluación antes de la solicitud. No registrar cabeceras, credenciales ni cuerpos de error sin filtrar. Sin redirecciones, acceso del navegador a la clave, sustitución del proveedor de texto ni reintentos con otro modelo. La configuración es opcional para el recorrido normal. Ver [guía de TypeSafe](https://docs.typesafe.ai/introduction/quickstart).

No significa abstraer todos los detalles de todos los modelos desde el primer día. Implementar un proveedor y conservar un punto claro de sustitución es suficiente para la primera versión.

## Persistencia y cambios de esquema

- Usar migraciones versionadas; no modificar tablas manualmente sin registrar el cambio.
- Mantener esquema separado por producto o una estrategia de aislamiento documentada. La opción se decide tras el modelo de datos.
- La traza y eventos de prueba deben persistir con una política de retención definida.
- Documentar cómo resetear solo los datos de prueba y cómo respaldar antes de migrar.

## Docker Compose de referencia

`templates/local-dev/compose.yaml` contiene solo un servicio PostgreSQL local. Es una plantilla para copiar a la raíz después de revisar el repositorio. No instala ni presume el framework de la aplicación.

Antes de usarla, inspeccionar puertos ocupados, versiones, archivos Compose existentes y políticas de Docker del proyecto. No reemplazar archivos de infraestructura existentes sin comparar.

Actualización sesión 13. Compose inyecta JEV únicamente al backend y monta evaluation en solo lectura. Laboratorio habilitado en APP_ENV local. Rutas GET /api/local/jev y POST /turn y /change bajo el mismo prefijo. El contrato de evaluación usa modelos cerrados, opciones verificadas, consultas fijas y scoped_transaction. La tabla evaluation_event no duplica input_event ni execution_trace porque se requiere un historial de evaluaciones y revisiones fuera del bot. Claves de alcance, sesión, tipo, fecha e identidad se indexan o tipan. JSONB contiene las preguntas y evidencia de estructura variable. Migración 20261227000003 por dbmate con RLS forzado y clave compuesta. Sin actualización ni borrado desde all_app. Exclusivamente datos sintéticos. El filtro de patrones no garantiza anonimización. No hay autenticación individual en esta interfaz local.
