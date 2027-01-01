"""Graphify local. Ejecutar con el Python del entorno indicado en docs/operacion/GRAPHIFY.md."""
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "tmp/graphify"
CLI = BASE / "venv/Scripts/graphify.exe"
OUT = BASE / "graphify-out"
FILES = ("graph.json", "GRAPH_REPORT.md", "graph.html")
EXTENSIONS = {".py", ".js", ".cjs", ".mjs", ".ts", ".tsx", ".jsx", ".css", ".sql", ".ps1", ".sh"}
CONTRACTS = ".agents/skills/bibliotecario-datos/contracts"
EXTRA = {"compose.yaml", "compose.vps.yaml", "apps/api/Dockerfile", "apps/api/requirements.txt"}


def sources():
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
         "--", "apps", "scripts", "db/migrations", "db/init", CONTRACTS,
         "products/*/*/evaluation/*.py", *sorted(EXTRA)], cwd=ROOT)
    for name in sorted(set(names.decode().split("\0")) - {""}):
        path = ROOT / name
        parts = Path(name).parts
        if name.startswith(CONTRACTS + "/"):
            if path.suffix != ".json":
                continue
            parts = parts[1:]
        elif name not in EXTRA and path.suffix.lower() not in EXTENSIONS | {".html"}:
            continue
        if any(
            p.startswith(".") or p.lower() in {"data", "private", "secrets", "node_modules", "dist", "venv"}
            for p in parts
        ):
            continue
        if path.resolve() != path or not path.is_file():
            continue
        yield name, path.read_bytes()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(directory, *args):
    subprocess.run([CLI, *args], cwd=directory, check=True,
                   env={**os.environ, "PYTHONUTF8": "1", "GRAPHIFY_QUERY_LOG_DISABLE": "1"})


def main(action="sync", *args):
    if action not in {"sync", "update", "query", "path", "explain"}:
        raise SystemExit("Uso: mapa-codigo.py [sync|update|query|path|explain] ...")
    tracked = dict(sources())
    source = {k: v for k, v in tracked.items()
              if Path(k).suffix.lower() in EXTENSIONS and not k.startswith("products/")}
    if not source:
        raise SystemExit("Sin fuentes. Revisar la selección antes de actualizar.")
    stamp = BASE / "estado.json"
    signature = {name: digest(data) for name, data in tracked.items()}
    previous = json.loads(stamp.read_text(encoding="utf8")) if stamp.exists() else {}
    if action == "update" or previous != signature or not all(
        (OUT / f).is_file() for f in FILES
    ):
        # Una entrada limpia evita conservar símbolos de archivos retirados.
        with tempfile.TemporaryDirectory(dir=BASE) as folder:
            work = Path(folder) / "ALL"
            for name, data in source.items():
                target = work / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            run(work, "update", ".")
            result = work / "graphify-out"
            graph = json.loads((result / "graph.json").read_bytes())
            if not graph["nodes"] or not all((result / f).is_file() for f in FILES):
                raise SystemExit("Salida incompleta. Se conserva el mapa anterior.")
            OUT.mkdir(exist_ok=True)
            stamp.unlink(missing_ok=True)
            for file in FILES:
                (result / file).replace(OUT / file)
            changes = {
                "utc": datetime.now(timezone.utc).isoformat(),
                "added": sorted(signature.keys() - previous.keys()),
                "removed": sorted(previous.keys() - signature.keys()),
                "modified": sorted(k for k in signature.keys() & previous.keys() if signature[k] != previous[k]),
                "nodes": len(graph["nodes"]),
            }
            with (BASE / "cambios.jsonl").open("a", encoding="utf8") as log:
                log.write(json.dumps(changes) + "\n")
            stamp.write_text(json.dumps(signature, indent=2), encoding="utf8")
    if action in {"query", "path", "explain"}:
        run(BASE, action, *args)
    else:
        graph = json.loads((OUT / "graph.json").read_bytes())
        print(f"Graphify actualizado. {len(tracked)} archivos vigilados, {len(source)} de entrada, {len(graph['nodes'])} nodos.")


if __name__ == "__main__":
    main(*sys.argv[1:])
