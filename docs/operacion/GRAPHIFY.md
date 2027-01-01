# Graphify para ALL

El mapa local ayuda a ubicar llamadas, módulos y tablas. La memoria del Orquestador determina el alcance y las decisiones. Comprueba siempre la implementación en los archivos originales.

## Rutina de cada sesión

Desde la raíz en PowerShell, después de leer la memoria obligatoria, sincroniza y revisa el resumen del [informe](../../tmp/graphify/graphify-out/GRAPH_REPORT.md).

```powershell
$py = 'tmp/graphify/venv/Scripts/python.exe'
$mapa = 'scripts/mapa-codigo.py'
& $py $mapa sync
Get-Content tmp/graphify/graphify-out/GRAPH_REPORT.md -Encoding utf8 -TotalCount 10
```

Antes de explorar dependencias, elige una consulta acotada. Sustituye el ejemplo por el símbolo del microobjetivo. Si hay homónimos o resultados truncados, precisa la ruta.

```powershell
& $py $mapa query sync_current --budget 300
& $py $mapa explain 'apps/api/app/activaqr_persistence.py::sync_current()'
& $py $mapa path apps_api_app_activaqr_persistence_sync_current apps_api_app_activaqr_persistence_ensure_conversation
```

Verifica cada relación en la fuente, especialmente las inferidas. En el ejemplo, busca la llamada dentro de [sync_current](../../apps/api/app/activaqr_persistence.py). Una ausencia en el mapa no descarta una dependencia.

Al cerrar cambios de código o SQL, ejecuta de nuevo `& $py $mapa sync` y comprueba el símbolo modificado. Cada consulta también sincroniza. El [script](../../scripts/mapa-codigo.py) compara rutas y contenido, y reconstruye desde cero ante altas, ediciones o bajas. Para forzar la reconstrucción tras cambiar dependencias o ante daños en el índice, usa `& $py $mapa update`. Si falla, informa y registra el pendiente. Consulta directamente las fuentes mientras tanto.

## Alcance y privacidad

Después de cada bloque, compara las rutas de `git status --short` con `tmp/graphify/estado.json` y las últimas entradas de `tmp/graphify/cambios.jsonl`. Cada reconstrucción registra fecha UTC, altas, bajas, modificaciones y nodos. El primer registro puede partir de una huella anterior. Solo se registran diferencias netas entre sincronizaciones. Sin observador permanente. Git y la memoria conservan las explicaciones y versiones.

Para HTML del widget, contratos JSON del Bibliotecario, Compose, Dockerfile y requisitos de la API y Python de evaluación de productos solo se registran rutas y huellas. Sus contenidos quedan fuera del análisis de símbolos. Verifica manualmente esos cambios y registra en la sesión cualquier archivo fuera de selección.

Solo se copian a un directorio temporal archivos de código de `apps/`, `scripts/`, `db/init/` y `db/migrations/` según las extensiones del script. Incluye archivos nuevos visibles para Git. Revisa la selección antes de añadir directorios privados o lenguajes. No ejecutes Graphify sobre la raíz. Quedan fuera los archivos de entorno, datos, semillas, documentos, HTML, contratos JSON y la memoria. Revisa directamente estilos y scripts sin símbolos. La extracción es estática, sin LLM, conexiones de negocio ni vigilancia en segundo plano.

Entorno, huellas y resultados viven en `tmp/graphify/`, excluido de Git y Docker. No publiques el grafo ni lo edites a mano. El [visor HTML](../../tmp/graphify/graphify-out/graph.html) carga vis-network desde un CDN. En aislamiento usa la terminal y el informe.

## Restauración local

Con uv y Python 3.13 en Windows, si falta el entorno, instala las versiones usadas y genera el mapa. La instalación puede requerir acceso a PyPI. El uso posterior es local.

```powershell
uv --no-config --cache-dir tmp/graphify/cache venv --python 3.13 tmp/graphify/venv
$py = 'tmp/graphify/venv/Scripts/python.exe'
uv --no-config --cache-dir tmp/graphify/cache pip install --python $py 'graphifyy[sql]==0.9.139' 'tree-sitter-sql==0.3.13'
& $py scripts/mapa-codigo.py update
```
