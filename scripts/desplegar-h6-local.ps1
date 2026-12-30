param([switch]$WebOnly)
$ErrorActionPreference='Stop'
$base=Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $base
if((Get-NetConnectionProfile -InterfaceAlias 'Wi-Fi').NetworkCategory -ne 'Private'){throw 'Se requiere Wi-Fi privado'}
$Wifi=(Get-NetIPAddress -InterfaceAlias 'Wi-Fi' -AddressFamily IPv4).IPAddress
if($Wifi -notmatch '^192\.168\.\d+\.\d+$'){throw 'Revisar red privada'}
if(!$WebOnly){
  docker network create --internal all_h6_test
  if($LASTEXITCODE){throw 'Red ya existente o no disponible'}
  $pg=docker run --pull never -d --name all_h6_pg --rm --network all_h6_test --tmpfs /var/lib/postgresql -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18-alpine
  if($LASTEXITCODE){throw 'PostgreSQL temporal'}
  foreach($i in 1..25){docker exec $pg pg_isready -h 127.0.0.1 -U postgres -q; if(!$LASTEXITCODE){break}; Start-Sleep -Milliseconds 400}
  $sql='CREATE ROLE all_app LOGIN; CREATE ROLE all_readonly; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO all_app; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE,SELECT ON SEQUENCES TO all_app;'
  foreach($file in (Get-ChildItem db/migrations/*.sql | Sort-Object Name)){ $sql+="`n"+((Get-Content -LiteralPath $file.FullName -Raw -Encoding utf8) -split '-- migrate:down')[0] }
  $sql+="`n"+(Get-Content db/seeds/001_demo_data.sql -Raw -Encoding utf8)
  $sql | docker exec -i $pg psql -q -v ON_ERROR_STOP=1 -U postgres
  if($LASTEXITCODE){throw 'migraciones'}
}
  docker run --pull never --rm -d --name all_h6_web --network all_h6_test -e FOLLOW_LAB=isolated -e "FOLLOW_HOSTS=127.0.0.1:8766,${Wifi}:8766" --read-only -v "${base}/apps/api/app:/app/app:ro" -v "${base}/apps/widget:/app/widget:ro" -v "${base}/products/activaqr/contacto-digital/knowledge:/knowledge:ro" -v "${base}/products/activaqr/contacto-digital/evaluation:/evaluation:ro" -v "${base}/.agents/skills/bibliotecario-datos/contracts:/contracts:ro"  -e APP_ENV=local -e DATABASE_URL=postgresql://all_app@all_h6_pg/postgres -e BIBLIOTECARIO_CONTRACTS_DIR=/contracts -e KNOWLEDGE_FILE=/knowledge/ActivaQR_Expediente_y_FAQ_2026-12-29-v5.md constructordebots-api:latest python -B -m uvicorn app.follow_lab:app --host 0.0.0.0 --port 8000 --no-access-log
if($LASTEXITCODE){throw "No se inició el laboratorio"}
if(!$WebOnly){
  docker run --pull never --rm -d --name all_h6_entry --read-only --cap-drop ALL --user 65534:65534 -p 127.0.0.1:8766:8000 -p "${Wifi}:8766:8000" -v "${base}/scripts/h6-relay.py:/relay.py:ro" constructordebots-api:latest python -B /relay.py
  if($LASTEXITCODE){throw 'Entrada no disponible'}
  docker network connect all_h6_test all_h6_entry
  if($LASTEXITCODE){throw 'No se pudo enlazar la entrada'}
}
