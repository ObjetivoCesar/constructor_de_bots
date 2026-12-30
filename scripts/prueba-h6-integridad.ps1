$ErrorActionPreference='Stop'
$base=Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $base
$pg=docker run --pull never -d --rm --network none --tmpfs /var/lib/postgresql -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18-alpine
if($LASTEXITCODE -or $pg -notmatch '^[a-f0-9]{64}$'){throw 'No se pudo crear PostgreSQL temporal'}
try {
  foreach($i in 1..25){docker exec $pg pg_isready -h 127.0.0.1 -U postgres -q; if(!$LASTEXITCODE){break}; Start-Sleep -Milliseconds 400}
  $sql='CREATE ROLE all_app LOGIN; CREATE ROLE all_readonly; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO all_app; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE,SELECT ON SEQUENCES TO all_app;'
  foreach($file in (Get-ChildItem db/migrations/*.sql | Sort-Object Name)){ $sql+="`n"+((Get-Content -LiteralPath $file.FullName -Raw -Encoding utf8) -split '-- migrate:down')[0] }
  $sql+="`n"+(Get-Content db/seeds/001_demo_data.sql -Raw -Encoding utf8)
  $sql+="`nINSERT INTO product_instance(company_id,code,name,status) SELECT id,'otro-demo','Prueba aislada','active' FROM company WHERE code='activaqr';"
  $sql | docker exec -i $pg psql -q -v ON_ERROR_STOP=1 -U postgres
  if($LASTEXITCODE){throw 'migraciones'}
  docker run --pull never --rm --network "container:$pg" --read-only -v "${base}/apps/api/app:/app/app:ro" -v "${base}/apps/widget:/app/widget:ro" -v "${base}/products/activaqr/contacto-digital/knowledge:/knowledge:ro" -v "${base}/products/activaqr/contacto-digital/evaluation:/evaluation:ro" -v "${base}/.agents/skills/bibliotecario-datos/contracts:/contracts:ro" -v "${base}/scripts/prueba-h6-integridad.py:/app/prueba.py:ro" -e APP_ENV=local -e DATABASE_URL=postgresql://all_app@127.0.0.1/postgres -e BIBLIOTECARIO_CONTRACTS_DIR=/contracts -e KNOWLEDGE_FILE=/knowledge/ActivaQR_Expediente_y_FAQ_2026-12-29-v5.md constructordebots-api:latest python -B prueba.py
  if($LASTEXITCODE){throw 'Fallo de integridad S2–S4'}
  $parts=(Get-Content db/migrations/20261230000009_follow_up.sql -Raw) -split '-- migrate:down'
  if($parts.Count -ne 2){throw 'Migración 09 inválida'}
  $parts[1] | docker exec -i $pg psql -q -1 -v ON_ERROR_STOP=1 -U postgres
  if($LASTEXITCODE){throw 'Reversión 09'}
  $verified=docker exec $pg psql -At -U postgres -c "SELECT to_regclass('follow_up_task') IS NULL AND to_regclass('follow_up_pass') IS NULL AND to_regclass('follow_up_event') IS NULL AND NOT EXISTS(SELECT FROM pg_constraint WHERE conname='follow_owner') AND EXISTS(SELECT FROM conversation_context)"
  if($LASTEXITCODE -or $verified -ne 't'){throw 'Verificación de reversión'}
  $parts[0] | docker exec -i $pg psql -q -1 -v ON_ERROR_STOP=1 -U postgres
  if($LASTEXITCODE){throw 'Reaplicación 09'}
  Write-Output 'OK migración 09: reversión en base efímera, historial previo conservado, reaplicación'
}finally{docker stop -t 3 $pg | Out-Null}
