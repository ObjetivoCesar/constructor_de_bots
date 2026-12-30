# Plan vivo de mudanza a VPS — ALL

> **Qué es:** lista viva que recoge, **mientras construimos en local**, todo lo que deberá cambiar o protegerse al pasar a un servidor VPS propio (producción).
> **Cuándo actualizarlo:** cada vez que cerremos un hito o agreguemos un servicio, rol, variable, tabla o integración nueva.
> **Cuándo leerlo:** al planificar el despliegue a producción (con Abel) y antes de conectar canales reales.

---

## 1. Base de datos y roles

| Punto | En local (hoy) | En VPS (plan previsto) |
|---|---|---|
| Acceso de red | `127.0.0.1:55432` | Solo red interna de Docker (sin exponer puerto `5432` a Internet). |
| Usuario de aplicación (`all_app`) | `NOBYPASSRLS`, contraseña sintética local en `.env` | `NOBYPASSRLS`, contraseña larga única generada en el VPS. |
| Inspección visual (`all_readonly` + Adminer) | `http://127.0.0.1:8088` con `BYPASSRLS` local | **No exponer Adminer público.** Si se necesita, solo por túnel SSH o VPN, idealmente sin `BYPASSRLS` en producción. |
| Migraciones (`all_admin` + `dbmate`) | Ejecutadas manualmente en Docker local | Ejecutadas en el despliegue bajo usuario de migración separado, previo respaldo automático. |

## 2. Respaldos y recuperación ante desastres (hackeo / secuestro)

- **Software (código + migraciones):** en **GitHub privado** (nunca subir `.env` ni respaldos de BD).
- **Datos (PostgreSQL):** respaldo diario **cifrado** con `pg_dump`, enviado **fuera del servidor principal** (ej. Backblaze B2, Cloudflare R2 o S3 con candado anti-borrado). No depender únicamente de la misma cuenta de cPanel.
- **Prueba de restauración:** probar restaurar un respaldo en una base temporal antes de dar por válido el sistema en producción.
- **Recuperación:** servidor limpio → bajar código de GitHub → restaurar último respaldo cifrado → rotar **todas** las contraseñas y claves API.

## 3. Secretos y configuración (`.env`)

- [ ] Rotar todas las contraseñas locales antes de producción (`POSTGRES_PASSWORD`, `POSTGRES_APP_PASSWORD`, `POSTGRES_READONLY_PASSWORD`). En local/VPS, si se interpolan dentro de `DATABASE_URL`, usar caracteres seguros para URI o URL-codificar `@`, `/`, `?`, `#`, `%` y `:`.
- [ ] Agregar claves reales de LLM y canales solo en el `.env` del VPS (nunca en GitHub, chat o frontend).

## 4. Pendiente de ir llenando en próximos hitos

- **Hito 3 (BD observabilidad — 3.2):**
  - **`BD-003`:** revocar `DELETE` al rol `all_app` y limitar tablas globales (`company`, `schema_migrations`) a solo `SELECT` (hoy se mantiene flexible en local por decisión de César).
  - **`BD-009`:** crear migración correctiva para que `execution_trace` sea append-only real: policies de `SELECT` e `INSERT`, sin `UPDATE`/`DELETE` para `all_app` (la policy actual `FOR ALL` permite modificar/borrar dentro del alcance).
  - **`BD-002` (migración `000001`):** evaluar actualizar la política RLS de `product_instance` a `nullif(..., '')::uuid` si es necesario optimizar índice.
  - **OpenTelemetry:** hoy `execution_trace` guarda campos OTel-compatibles (`trace_id`, `parent_span_id`, `otel_span_id`, `attributes`) en PG18. Al escalar a múltiples servicios en VPS, activar exportador SDK hacia `OTel Collector` / Tempo / Jaeger sin cambiar las tablas base.
- **Hito 3 (Widget + FastAPI + `bibliotecario-datos`):** añadir dominios, HTTPS/proxy reverso, CORS y límites de tasa (*rate limiting*). El `EventBroker` SSE actual (`apps/api/app/events.py`) es **en memoria y de un solo proceso**: antes de usar varios workers o réplicas en VPS hay que sustituirlo por un bus compartido (por ejemplo, Redis Pub/Sub o el mecanismo que se apruebe) o fijar un solo worker con esa limitación documentada. Además, el widget debe servirse detrás del mismo origen/HTTPS y revisar caché de archivos estáticos.
- **Hito 4 (LLM API):** añadir proveedor definitivo, timeouts, alertas de costo/errores y rotación de clave.
- **Canales externos (futuro):** añadir webhooks firmados (HMAC), URLs públicas HTTPS y verificación de documentación de Zernio/Meta.
