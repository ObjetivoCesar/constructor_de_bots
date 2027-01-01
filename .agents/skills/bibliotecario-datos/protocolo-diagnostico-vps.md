# Protocolo de diagnóstico de evidencia y logs del Constructor (VPS)

**Cuándo leerlo:** ante un 503/500 del chat público, una respuesta vacía, un fallo de etapa, un incidente reportado o antes de cambiar un prompt o flujo. No aplica a ActivaQR (`Contacto-QR-main`, MySQL): son dos softwares distintos.

## 1. Cuándo se activa y quién ejecuta

- **Sí:** error de turno en el Constructor de bots, incidente de conversación, o revisión previa a una corrección.
- **No:** curiosidad, revisión masiva de conversaciones, diagnóstico de ActivaQR, cambios de datos o migraciones.
- **Autorización:** César autoriza la consulta de solo lectura en el VPS. El agente del Constructor la ejecuta; César no ejecuta comandos y Abel/ActivaQR no intervienen en el Constructor.
- **Secretos:** nunca leer, imprimir ni copiar `.env.vps`. Si la conexión remota necesita el nombre de la base, se carga en el shell remoto sin mostrar el archivo.

## 2. Dónde está la evidencia

Software: **Constructor de bots**. VPS: host y carpeta definidos en `scripts/deploy.ps1` (hoy `root@178.238.238.158`, `/root/constructor-de-bots`). Contenedores: `constructor_bots_db` (PostgreSQL 18, base `POSTGRES_DB`, por defecto `all_vps`) y `constructor_bots_api`. PostgreSQL no tiene puerto público.

| Fuente | Qué aporta | Precauciones |
|---|---|---|
| `turn_evidence` | Etapas del turno, `status`, `stage`, `detail` con `producido.error` e incidentes | Es la fuente principal del fallo. No volcar `detail` completo |
| `execution_trace` | Tiempos, duración, estado, proveedor/modelo | Útil para descartar caídas técnicas |
| `conversation_turn` | `ordinal`, `state`, `created_at` (timestamptz) | `created_at` está en UTC en la base |
| `system_log` | Bloqueos determinísticos y alertas | No contiene necesariamente la causa del pipeline |
| `conversation_message` | Texto original de cliente y asistente | Contiene datos personales: solo con autorización expresa |
| Logs Docker | Arranque, excepciones y caídas del proceso | Rotación de 10 MB × 3: no son archivo histórico fiable |

## 3. Regla crítica de ámbito

`all_readonly` tiene `BYPASSRLS`. Por eso **toda consulta debe filtrar explícitamente** por el ámbito local resuelto y por una ventana de tiempo acotada.

- No usar `ACTIVAQR_COMPANY_ID` ni `ACTIVAQR_PRODUCT_ID` para las tablas locales: son identificadores externos de ActivaQR. Los UUID locales del Constructor se generan en su propia base.
- Resolver el ámbito por códigos activos: `company.code = 'activaqr'` y `product_instance.code = 'contacto-digital'`, con `status = 'active'` y `deleted_at IS NULL`. Los UUID pueden cambiar si se reconstruye la base; nunca darlos por fijos.
- Reportar horas en `America/Bogota`; filtrar con desplazamiento explícito (`TIMESTAMPTZ '...-05'`).

## 4. Cómo ejecutar la consulta de solo lectura

1. Confirmar que el incidente es del Constructor y que hay autorización de César para esa consulta.
2. Ejecutar en el contenedor como `all_readonly`, dentro de una transacción `READ ONLY`, con `statement_timeout = '5s'` y SQL fijo. No aceptar SQL libre de un LLM ni de un usuario.
3. Plantilla mínima de consulta (solo cambiar la ventana de tiempo; no añadir columnas con textos ni datos personales):

```sql
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout = '5s';
WITH scope AS (
    SELECT c.id AS company_id, p.id AS product_id
    FROM company c
    JOIN product_instance p ON p.company_id = c.id
    WHERE c.code = 'activaqr' AND c.status = 'active' AND c.deleted_at IS NULL
      AND p.code = 'contacto-digital' AND p.status = 'active' AND p.deleted_at IS NULL
)
SELECT t.created_at AT TIME ZONE 'America/Bogota' AS inicio,
       e.created_at AT TIME ZONE 'America/Bogota' AS fallo,
       t.ordinal, t.state AS estado_actual,
       e.stage AS etapa, e.status AS estado_etapa,
       left(e.detail #>> '{producido,error}', 160) AS error_seguro,
       e.detail #>> '{producido,incidente,codigo}' AS incidente,
       e.detail #>> '{producido,proveedor}' AS proveedor,
       e.detail #>> '{producido,modelo}' AS modelo
FROM conversation_turn t
JOIN scope s ON t.company_id = s.company_id AND t.product_id = s.product_id
JOIN turn_evidence e ON e.turn_id = t.id
 AND e.company_id = t.company_id AND e.product_id = t.product_id
WHERE e.status = 'failed'
  AND t.created_at >= TIMESTAMPTZ '2027-01-01 11:17:00-05'
  AND t.created_at <  TIMESTAMPTZ '2027-01-01 11:22:00-05'
ORDER BY e.seq LIMIT 50;
COMMIT;
```

4. Ejecución remota permitida (solo agente, nunca pedírsela a César):

```powershell
$sql = Get-Content -Raw -Encoding UTF8 'ruta\consulta.sql'
$remote = 'set -euo pipefail; set -a; . /root/constructor-de-bots/.env.vps; set +a; DB=${POSTGRES_DB:-all_vps}; exec docker exec -i constructor_bots_db psql -X -v ON_ERROR_STOP=1 -U all_readonly -d $DB'
$sql | ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 root@178.238.238.158 $remote
```

## 5. Cómo interpretar y cerrar

- **Con filas:** registrar hora, etapa, clase de error, código de proveedor e incidente. Si el error es `ValueError`, leer el mensaje corto de `producido.error` (es un literal del código, no texto del cliente).
- **Sin filas:** no concluir de inmediato que no hubo fallo. Verificar primero que el ámbito se resolvió por códigos locales activos y que la ventana de tiempo es correcta (Bogotá vs UTC). Ampliar la ventana dentro del mismo ámbito; si sigue vacío, revisar logs Docker del periodo con `--since`/`--until`. Si ya rotaron, reportar `EMPTY` con la limitación, sin inventar causa.
- **Salida segura por defecto:** guardar el resultado en `tmp/diagnosticos/` (ignorado por Git) si hace falta, sin textos, teléfonos, correos, perfiles, tokens ni `.env.vps`. Resumir en el historial de sesión y actualizar `mapa-observabilidad.md` y `pendientes.md`.
- **No hacer:** cambiar `APP_ENV` a `local`, habilitar `/inspector` en VPS, abrir el puerto de PostgreSQL, exponer `all_readonly` en una API ni ejecutar escrituras/DDL durante el diagnóstico.

## 6. Lecciones registradas (2027-01-01)

- El 503 de las 11:19 quedó en `turn_evidence` del turno ordinal 1: 7 filas de fallo en etapa `razonador`, `ValueError · Referencia anterior sin respaldo` / incidente `ANTECEDENTE_INVALIDO`, proveedor `deepseek`, modelo `deepseek-flash`. No fue error de red ni del proveedor.
- La primera consulta devolvió 0 filas porque usaba los UUID externos de ActivaQR en lugar de los UUID locales resueltos por código. Revisar siempre ese ámbito antes de concluir ausencia de evidencia.
