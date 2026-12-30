"""Validación ejecutable de los contratos canónicos bibliotecario-datos v0.1.0."""

import json
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry
from referencing.jsonschema import DRAFT202012


class ContractViolation(ValueError):
    """Una solicitud o respuesta no cumple el contrato cerrado."""


def iso_utc(value: datetime) -> str:
    return (
        value.astimezone(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def request_hash(material: dict[str, Any]) -> str:
    canonical = json.dumps(
        material,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return sha256(canonical).hexdigest()


class ContractBook:
    """Carga una sola vez los JSON Schema y resuelve sus referencias locales."""

    def __init__(self, contracts_dir: Path):
        self.contracts_dir = contracts_dir
        resources: list[tuple[str, Any]] = []
        self.schemas: dict[str, dict[str, Any]] = {}

        for path in sorted(contracts_dir.glob("*.json")):
            schema = json.loads(path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            resource = DRAFT202012.create_resource(schema)
            resources.append((schema["$id"], resource))
            self.schemas[path.stem] = schema

        if not self.schemas:
            raise RuntimeError(f"No se encontraron contratos en {contracts_dir}")

        self.registry = Registry().with_resources(resources)
        self.validators = {
            name: Draft202012Validator(
                schema,
                registry=self.registry,
                format_checker=FormatChecker(),
            )
            for name, schema in self.schemas.items()
        }

    def validate(self, contract_name: str, document: dict[str, Any]) -> None:
        try:
            validator = self.validators[contract_name]
        except KeyError as exc:
            raise ContractViolation(f"Contrato desconocido: {contract_name}") from exc

        errors = sorted(
            validator.iter_errors(document),
            key=lambda error: tuple(str(part) for part in error.path),
        )
        if not errors:
            return

        details = [
            f"{'/'.join(str(part) for part in error.path) or '<raiz>'}: {error.message}"
            for error in errors[:5]
        ]
        raise ContractViolation("; ".join(details))


@lru_cache
def get_contract_book(contracts_dir: str) -> ContractBook:
    return ContractBook(Path(contracts_dir))


def seal_write_request(request: dict[str, Any]) -> dict[str, Any]:
    """Calcula request_hash sobre exactamente los cuatro campos del contrato."""

    sealed = dict(request)
    material = {
        key: sealed[key]
        for key in ("intent", "trusted_scope", "payload", "correction_witness")
    }
    sealed["request_hash"] = request_hash(material)
    return sealed