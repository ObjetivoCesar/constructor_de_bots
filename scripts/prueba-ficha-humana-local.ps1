$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$env:APP_ENV='local'
$env:PYTHONPATH='apps/api;tmp/test51deps'
$env:PYTHONUTF8='1'
$env:PGPASSWORD=[guid]::NewGuid().ToString('N')
$pg=docker run --pull never -d --rm -p 127.0.0.1::5432 --tmpfs /var/lib/postgresql -e POSTGRES_DB=ensayo51 -e POSTGRES_PASSWORD=$env:PGPASSWORD postgres:18-alpine
if($LASTEXITCODE -or $pg -notmatch '^[a-f0-9]{64}$'){throw 'PostgreSQL temporal'}
try {
  foreach($i in 1..40){docker exec $pg pg_isready -h 127.0.0.1 -U postgres -q; if(!$LASTEXITCODE){break}; Start-Sleep -Milliseconds 400}
  $port=(docker port $pg 5432/tcp).Split(':')[-1]
  $env:DATABASE_URL="postgresql://all_app@127.0.0.1:$port/ensayo51"
  $sql="CREATE ROLE all_app LOGIN PASSWORD '$env:PGPASSWORD'; CREATE ROLE all_readonly; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO all_app; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE,SELECT ON SEQUENCES TO all_app;"
  foreach($file in (Get-ChildItem db/migrations/*.sql | Sort-Object Name)){ $sql+="`n"+((Get-Content -LiteralPath $file.FullName -Raw -Encoding utf8) -split '-- migrate:down')[0] }
  $sql+="`n"+(Get-Content db/seeds/001_demo_data.sql -Raw -Encoding utf8)
  $sql | docker exec -i $pg psql -q -v ON_ERROR_STOP=1 -U postgres -d ensayo51
  if($LASTEXITCODE){throw 'migraciones'}
  python -B -u scripts/prueba-ficha-humana-local.py
  if($LASTEXITCODE){throw 'prueba de ficha'}
} finally {docker stop -t 2 $pg | Out-Null}
