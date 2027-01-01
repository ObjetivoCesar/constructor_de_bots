"""Bibliotecario. Operaciones internas de grafo, sin entrada pública ni llamadas a modelos."""
from dataclasses import asdict
import hashlib
import json
import logging
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.database import TrustedScope


class Publication(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)

    request_id: UUID
    subject: Literal["company", "product"]
    predicate: str = Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")
    value: str | None = Field(min_length=1, max_length=1000)  # None retira la relación.
    source_ref: str = Field(min_length=1, max_length=200)
    reason: str = Field(min_length=1, max_length=300)
    expected_revision: int = Field(ge=0, strict=True)


def _root(db, scope: TrustedScope):
    if isinstance(scope, TrustedScope) and all(isinstance(x, UUID) for x in asdict(scope).values()):
        row = db.execute(
            "SELECT * FROM knowledge_root WHERE company_id=%s AND product_id=%s",
            (scope.company_id, scope.product_id),
        ).fetchone()
        if row:
            return row
    logging.getLogger(__name__).warning("knowledge_graph: alcance ausente o incompatible")
    raise PermissionError("SCOPE_MISMATCH")


def graph(db, scope: TrustedScope):
    """Devuelve la raíz y solo las relaciones vigentes del producto actual."""
    root = _root(db, scope)
    edges = db.execute(
        """SELECT subject, predicate, value, revision, source_ref, recorded_at
           FROM knowledge_edge WHERE company_id=%s AND product_id=%s
           ORDER BY subject, predicate""", (scope.company_id, scope.product_id)
    ).fetchall()
    return {"root": root, "edges": edges}


def publish(db, scope: TrustedScope, editor: UUID, item: Publication):
    """Solo en transacción editorial. El servidor aporta el editor autenticado."""
    if not isinstance(editor, UUID) or not isinstance(item, Publication):
        raise PermissionError("EDITOR_REQUIRED")
    _root(db, scope)
    payload = dict(intent="publish", trusted_scope=asdict(scope), editor=editor,
                   payload=item.model_dump(mode="json"))
    fingerprint = hashlib.sha256(json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str
    ).encode()).hexdigest()
    ids = (scope.company_id, scope.product_id)
    # Serializa las publicaciones de un producto hasta el fin de la transacción.
    db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (str(scope.product_id),))
    replay = db.execute(
        """SELECT request_hash, revision FROM knowledge_revision
           WHERE company_id=%s AND product_id=%s AND request_id=%s""",
        (*ids, item.request_id),
    ).fetchone()
    if replay:
        if replay["request_hash"] != fingerprint:
            raise ValueError("PAYLOAD_HASH_MISMATCH_ON_RETRY")
        return {"revision": replay["revision"], "idempotent_replay": True}
    key = (*ids, item.subject, item.predicate)
    prior = db.execute(
        """SELECT revision, value FROM knowledge_revision
           WHERE company_id=%s AND product_id=%s AND subject=%s AND predicate=%s
           ORDER BY revision DESC LIMIT 1""", key,
    ).fetchone()
    if item.expected_revision != (prior["revision"] if prior else 0):
        raise ValueError("STALE_REVISION")
    if item.value is None and (not prior or prior["value"] is None):
        raise ValueError("NOT_PUBLISHED")
    revision = item.expected_revision + 1
    db.execute(
        """INSERT INTO knowledge_revision
           (company_id,product_id,subject,predicate,revision,value,source_ref,approved_by,
            reason,request_id,request_hash) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (*key, revision, item.value, item.source_ref, editor, item.reason, item.request_id, fingerprint),
    )
    return {"revision": revision, "idempotent_replay": False}
