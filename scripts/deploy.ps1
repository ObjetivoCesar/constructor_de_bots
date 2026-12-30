param(
    [string]$Message = "",
    [switch]$SkipGitPush,
    [switch]$SkipEnvUpload
)

$ErrorActionPreference = 'Stop'

# --- Configuración (sin secretos) ---
$RepoRoot   = (Resolve-Path "$PSScriptRoot\..").Path
$VpsHost    = "root@178.238.238.158"
$RemoteDir  = "/root/constructor-de-bots"
$RepoSshUrl = "git@github-constructor-bots:ObjetivoCesar/constructor_de_bots.git"
$LocalEnv   = Join-Path $RepoRoot ".env.vps"
$ComposeFile = "compose.vps.yaml"
$SshOpts    = @("-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=15")

$ForbiddenPattern = '(^|/)\.env($|\.(?!example$|vps\.example$))|vps-entrada|\.zip$|\.pem$|\.key$|_deploy(\.pub)?$|agenda_vps_nueva|(^|/)id_(rsa|ed25519)'

function Assert-NoForbiddenTrackedFiles {
    Push-Location $RepoRoot
    try {
        $files = git ls-files
        if ($LASTEXITCODE -ne 0) { throw "No se pudo ejecutar 'git ls-files'. ¿Ya corriste 'git init'?" }
        $bad = $files | Where-Object { $_ -match $ForbiddenPattern }
        if ($bad) {
            Write-Host "ABORTADO: archivos sensibles/prohibidos detectados en Git:" -ForegroundColor Red
            $bad | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
            throw "Remueve esos archivos del índice de Git antes de continuar."
        }
    } finally {
        Pop-Location
    }
}

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  Deploy aislado ALL / constructor_de_bots     " -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan

# 1. Preflight local
Write-Host "`n[1/5] Preflight local (secretos y compose)..." -ForegroundColor Yellow
if (-not $SkipEnvUpload -and -not (Test-Path $LocalEnv)) {
    throw "No existe '$LocalEnv'. Copia .env.vps.example a .env.vps y define tus claves reales (nunca se sube a Git)."
}

Assert-NoForbiddenTrackedFiles

# 2. Git commit & push (opcional)
Write-Host "`n[2/5] Sincronizando con GitHub..." -ForegroundColor Yellow
Push-Location $RepoRoot
try {
    if (-not $SkipGitPush) {
        $dirty = git status --porcelain
        if ($dirty) {
            if (-not $Message) {
                $Message = "deploy: $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
            }
            Write-Host "Cambios detectados. Haciendo commit y push..." -ForegroundColor Gray
            git add -A
            Assert-NoForbiddenTrackedFiles
            git commit -m $Message
            if ($LASTEXITCODE -ne 0) { throw "Falló git commit." }
        } else {
            Write-Host "Árbol limpio; verificando push a origin/main..." -ForegroundColor Gray
        }
        git push -u origin main
        if ($LASTEXITCODE -ne 0) { throw "Falló git push origin main." }
    } else {
        Write-Host "SkipGitPush activo: no se hará push." -ForegroundColor Gray
    }
    $LocalSha = (git rev-parse --short HEAD).Trim()
    Write-Host "SHA local: $LocalSha" -ForegroundColor Green
} finally {
    Pop-Location
}

# 3. Clone o pull --ff-only en VPS (con Deploy Key exclusiva y flock)
Write-Host "`n[3/5] Actualizando repositorio en VPS ($RemoteDir)..." -ForegroundColor Yellow
$remoteGitScript = @'
set -euo pipefail
exec 9>/tmp/constructor-bots-deploy.lock
if ! flock -n 9; then
  echo "Ya hay otro deploy en curso." >&2
  exit 1
fi
if [ ! -d "__REMOTE_DIR__/.git" ]; then
  if [ -d "__REMOTE_DIR__" ] && [ "$(ls -A "__REMOTE_DIR__" 2>/dev/null)" ]; then
    echo "ERROR: __REMOTE_DIR__ existe y no es un repo git vacío. Abortando sin borrar nada." >&2
    exit 1
  fi
  git clone "__REPO_URL__" "__REMOTE_DIR__"
fi
cd "__REMOTE_DIR__"
git fetch origin main
git checkout main
git pull --ff-only origin main
echo "REMOTE_SHA=$(git rev-parse --short HEAD)"
'@
$remoteGitScript = $remoteGitScript.Replace('__REMOTE_DIR__', $RemoteDir).Replace('__REPO_URL__', $RepoSshUrl)
($remoteGitScript -replace "`r", "") | & ssh @SshOpts $VpsHost "tr -d '\r' | bash -s"
if ($LASTEXITCODE -ne 0) { throw "Falló git clone/pull en el VPS." }

# 4. Subir .env.vps de forma segura (LF, chmod 600, sin imprimir valores)
Write-Host "`n[4/5] Sincronizando .env.vps (modo seguro 600)..." -ForegroundColor Yellow
if (-not $SkipEnvUpload) {
    # Normalizar a LF para evitar errores '\r' al hacer `source .env.vps` en Linux
    $envBytes = [System.IO.File]::ReadAllBytes($LocalEnv)
    $envText = [System.Text.Encoding]::UTF8.GetString($envBytes) -replace "`r`n", "`n" -replace "`r", "`n"
    [System.IO.File]::WriteAllText($LocalEnv, $envText, (New-Object System.Text.UTF8Encoding($false)))

    # Verificar solo nombres (booleanos, sin imprimir secretos) de claves críticas
    $criticalKeys = @("JEV", "DEEPSEEK_API_KEY", "GEMINI_API_KEY", "GROQ_API_KEY", "ACTIVAQR_ADMIN_KEY", "HANDOFF_API_TOKEN", "HANDOFF_SIGNING_SECRET")
    $kv = @{}
    foreach ($line in ($envText -split "`n")) {
        $trim = $line.Trim()
        if ($trim -and -not $trim.StartsWith("#") -and $trim.Contains("=")) {
            $parts = $trim -split "=", 2
            $kv[$parts[0].Trim()] = $parts[1].Trim().Trim('"').Trim("'")
        }
    }
    $emptyKeys = $criticalKeys | Where-Object { -not $kv.ContainsKey($_) -or -not $kv[$_] }
    if ($emptyKeys) {
        Write-Host "AVISO: claves vacías en .env.vps (sin mostrar valores): $($emptyKeys -join ', ')" -ForegroundColor Yellow
    } else {
        Write-Host "Claves críticas en .env.vps: todas SET." -ForegroundColor Green
    }

    & scp @SshOpts $LocalEnv "${VpsHost}:${RemoteDir}/.env.vps"
    if ($LASTEXITCODE -ne 0) { throw "Falló scp de .env.vps." }
    & ssh @SshOpts $VpsHost "chmod 600 ${RemoteDir}/.env.vps"
    if ($LASTEXITCODE -ne 0) { throw "Falló chmod 600 en .env.vps." }
    Write-Host ".env.vps sincronizado (valores ocultos)." -ForegroundColor Green
} else {
    Write-Host "SkipEnvUpload activo: se conserva .env.vps del VPS." -ForegroundColor Gray
}

# 5. Backup (si aplica), migraciones aditivas, build/up y smoke tests
Write-Host "`n[5/5] Levantando stack aislado, migrando y verificando..." -ForegroundColor Yellow
$remoteDeployScript = @'
set -euo pipefail
exec 9>/tmp/constructor-bots-deploy.lock
flock -n 9 || { echo "Ya hay otro deploy en curso." >&2; exit 1; }

cd "__REMOTE_DIR__"
export IMAGE_TAG="$(git rev-parse --short HEAD)"
BACKUP_DIR="/root/backups/constructor-bots"
mkdir -p "$BACKUP_DIR"

# Validar sintaxis compose sin imprimir secretos
docker compose -f "__COMPOSE_FILE__" --env-file .env.vps config --quiet

# Levantar solo PostgreSQL aislado y esperar healthy
docker compose -f "__COMPOSE_FILE__" --env-file .env.vps up -d db
echo "Esperando a que constructor_bots_db esté healthy..."
for i in $(seq 1 30); do
  STATUS="$(docker inspect -f '{{.State.Health.Status}}' constructor_bots_db 2>/dev/null || echo starting)"
  if [ "$STATUS" = "healthy" ]; then break; fi
  sleep 2
done
if [ "$(docker inspect -f '{{.State.Health.Status}}' constructor_bots_db)" != "healthy" ]; then
  echo "ERROR: constructor_bots_db no quedó healthy." >&2
  exit 1
fi

# Cargar solo nombres de DB/usuario para el backup (sin imprimir contraseñas)
set -a; source .env.vps; set +a
DB_NAME="${POSTGRES_DB:-all_vps}"
DB_ADMIN="${POSTGRES_USER:-all_admin}"
DB_APP="${POSTGRES_APP_USER:-all_app}"
API_PORT="${VPS_API_PORT:-8015}"

# Respaldo previo a migración si ya existen tablas
TABLE_COUNT="$(docker exec constructor_bots_db psql -U "$DB_ADMIN" -d "$DB_NAME" -tAc "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';" </dev/null 2>/dev/null || echo 0)"
if [ "${TABLE_COUNT:-0}" -gt 0 ]; then
  BK_FILE="$BACKUP_DIR/pre_migrate_${IMAGE_TAG}_$(date +%Y%m%d_%H%M%S).dump"
  docker exec constructor_bots_db pg_dump -U "$DB_ADMIN" -d "$DB_NAME" -Fc </dev/null > "$BK_FILE"
  chmod 600 "$BK_FILE"
  echo "Backup previo guardado: $BK_FILE"
else
  echo "BD nueva sin tablas aún: se omite backup previo."
fi

# Migraciones SQL aditivas (dbmate) — </dev/null evita que consuma stdin de bash -s
docker compose -f "__COMPOSE_FILE__" --env-file .env.vps --profile tools run -T --rm migrate up </dev/null

# Construir y levantar API aislada
docker compose -f "__COMPOSE_FILE__" --env-file .env.vps up -d --build api </dev/null

echo "Esperando a que constructor_bots_api esté healthy..."
for i in $(seq 1 30); do
  STATUS="$(docker inspect -f '{{.State.Health.Status}}' constructor_bots_api 2>/dev/null || echo starting)"
  if [ "$STATUS" = "healthy" ]; then break; fi
  sleep 2
done

echo "--- Smoke Tests ---"
curl -fsS "http://127.0.0.1:${API_PORT}/health" | head -c 300; echo ""
HTTP_WIDGET="$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:${API_PORT}/chat/")"
echo "WIDGET_HTTP=$HTTP_WIDGET"
test "$HTTP_WIDGET" -eq 200
HTTP_ROOT="$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:${API_PORT}/")"
echo "ROOT_HTTP=$HTTP_ROOT"
test "$HTTP_ROOT" -eq 307
HTTP_LEGACY="$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:${API_PORT}/widget/")"
echo "LEGACY_WIDGET_HTTP=$HTTP_LEGACY"
test "$HTTP_LEGACY" -eq 307
HTTP_HANDOFF="$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:${API_PORT}/h/smoke-invalid-token")"
echo "HANDOFF_INVALID_HTTP=$HTTP_HANDOFF"
test "$HTTP_HANDOFF" -eq 303
echo "--- Knowledge & bibliotecas ---"
docker exec constructor_bots_api ls -1 /app/knowledge </dev/null | head -n 10
docker exec constructor_bots_api ls -1 /app/knowledge/biblioteca-v1 </dev/null
docker exec constructor_bots_api ls -1 /app/knowledge/biblioteca-v2 </dev/null
docker exec constructor_bots_api python -c "from app import public_chat; print('CHAT_LIBRARY_VERSION=', public_chat.LIBRARY)" </dev/null
echo "--- Puertos del stack (solo 127.0.0.1:${API_PORT}, sin 5432 ni Adminer) ---"
docker compose -f "__COMPOSE_FILE__" --env-file .env.vps ps </dev/null
echo "--- Prueba RLS (0 filas sin app.company_id) ---"
docker exec constructor_bots_db psql -U "$DB_APP" -d "$DB_NAME" -tAc "SELECT count(*) FROM company;" </dev/null 2>/dev/null || echo "RLS_CHECK_SKIPPED_NO_COMPANY_TABLE"
'@
$remoteDeployScript = $remoteDeployScript.Replace('__REMOTE_DIR__', $RemoteDir).Replace('__COMPOSE_FILE__', $ComposeFile)
($remoteDeployScript -replace "`r", "") | & ssh @SshOpts $VpsHost "tr -d '\r' | bash -s"
if ($LASTEXITCODE -ne 0) { throw "Falló el despliegue o smoke test en el VPS." }

Write-Host "`n✅ Despliegue completado (SHA $LocalSha)." -ForegroundColor Green
Write-Host "Acceso seguro local vía túnel SSH:" -ForegroundColor Cyan
Write-Host "  ssh -L 8015:127.0.0.1:8015 $VpsHost" -ForegroundColor Gray
Write-Host "  Luego abre: http://127.0.0.1:8015/chat/" -ForegroundColor Gray
