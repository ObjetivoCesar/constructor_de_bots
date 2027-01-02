"""Persistencia idempotente de Contacto Digital en el Bibliotecario de ActivaQR.

ActivaQR es la autoridad persistente de conversación, mensajes y ficha. ALL
conserva su estado operativo local y las referencias de correlación; este
módulo escribe y relectura la copia autorizada mediante API, nunca MySQL.

La activación exige ACTIVAQR_PERSISTENCE_ENABLED=1 y configuración completa.
Sin activación no cambia el comportamiento local. Si está activada y falta
configuración o falla ActivaQR, el error se propaga para no simular un guardado.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any
from uuid import UUID

from app import memory
from app.activaqr_adapter import ActivaQRAdapter, ActivaQRError
from app.config import get_settings


# Campos locales -> columnas aditivas de registraya_cd_contacts.
FIELD_MAP = {
    "nombre": "nombre",
    "nombres": "nombres",
    "apellidos": "apellidos",
    "nombre_negocio": "nombre_negocio",
    "tipo_perfil": "tipo_perfil",
    "empresa": "empresa",
    "profesion": "ocupacion",
    "ocupacion": "ocupacion",
    "telefono": "whatsapp",
    "whatsapp": "whatsapp",
    "correo": "email",
    "email": "email",
    "cargo": "cargo",
    "ciudad": "ciudad",
    "direccion": "direccion",
    "web": "web",
    "bio": "bio",
    "productos_servicios": "productos_servicios",
    "etiquetas": "etiquetas",
    "google_business": "google_business",
    "instagram": "instagram",
    "facebook": "facebook",
    "linkedin": "linkedin",
    "tiktok": "tiktok",
    "youtube": "youtube",
    "x": "x",
    "menu_digital": "menu_digital",
    "foto_url": "foto_url",
}

# El estado remoto queda abierto hasta que el turno local realmente cierre.
TURN_STATE = {
    "processing": "received",
    "generated": "answered",
    "shown": "answered",
    "saved": "answered",
    "closed": "closed",
}


@dataclass(frozen=True)
class RemoteConfig:
    base_url: str
    api_key: str
    company_id: UUID
    product_id: UUID
    connection_id: str
    provider: str = "whatsapp"
    prefix: str = "ALL-"
    identity_link_enabled: bool = False

    @classmethod
    def from_settings(cls) -> "RemoteConfig | None":
        settings = get_settings()
        if not settings.activaqr_persistence_enabled:
            return None
        missing = [
            name for name, value in (
                ("ACTIVAQR_BIBLIOTECARIO_API_KEY", settings.activaqr_bibliotecario_api_key),
                ("ACTIVAQR_COMPANY_ID", settings.activaqr_company_id),
                ("ACTIVAQR_PRODUCT_ID", settings.activaqr_product_id),
                ("ACTIVAQR_CONNECTION_ID", settings.activaqr_connection_id),
            ) if not value
        ]
        if missing:
            raise ActivaQRError(
                "Falta configurar la persistencia de ActivaQR: " + ", ".join(missing),
                status_code=503,
                code="persistence_not_configured",
            )
        if not settings.activaqr_base_url.startswith("https://"):
            raise ActivaQRError(
                "La URL de ActivaQR debe usar HTTPS.",
                status_code=503,
                code="persistence_insecure_url",
            )
        return cls(
            base_url=settings.activaqr_base_url,
            api_key=settings.activaqr_bibliotecario_api_key,
            company_id=settings.activaqr_company_id,
            product_id=settings.activaqr_product_id,
            connection_id=settings.activaqr_connection_id,
            provider=settings.activaqr_provider,
            prefix=settings.activaqr_external_prefix,
            identity_link_enabled=settings.activaqr_identity_link_enabled,
        )

    @property
    def scope(self) -> dict[str, str]:
        return {"company_id": str(self.company_id), "product_id": str(self.product_id)}


def _data(payload: dict[str, Any], action: str) -> dict[str, Any]:
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        raise ActivaQRError(
            f"ActivaQR no confirmó {action}.",
            code="invalid_remote_response",
        )
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ActivaQRError(
            f"ActivaQR devolvió una respuesta incompleta para {action}.",
            code="invalid_remote_response",
        )
    return data


def _identity(db, scope, contact: UUID, attribution_id: UUID | None) -> dict[str, str]:
    """Identidad estable de origen; nunca se toma del texto del cliente."""
    if attribution_id is not None:
        row = db.execute(
            """SELECT h.phone_e164
               FROM attribution a
               JOIN handoff h ON h.id=a.handoff_id
                AND h.company_id=a.company_id AND h.product_id=a.product_id
               WHERE a.id=%s AND a.contact_id=%s
                 AND a.company_id=%s AND a.product_id=%s""",
            (attribution_id, contact, scope.company_id, scope.product_id),
        ).fetchone()
        if row and row.get("phone_e164"):
            return {"channel": "whatsapp", "value": row["phone_e164"]}
    # Web directa: identidad técnica estable. El WhatsApp capturado se guarda
    # como dato de contacto, sin fusionar automáticamente con otro cliente.
    return {"channel": "web", "value": str(contact)}


def _ensure_conversation(adapter: ActivaQRAdapter, cfg: RemoteConfig,
                         cid: UUID, contact: UUID, identity: dict[str, str]) -> dict[str, str]:
    payload = adapter.create_conversation({
        **cfg.scope,
        "connection_id": cfg.connection_id,
        "provider": cfg.provider,
        "external_conversation_id": f"{cfg.prefix}{cid}",
        "contact": {
            "external_ref": f"{cfg.prefix}{contact}",
            "identity": identity,
        },
    })
    data = _data(payload, "la conversación")
    conversation = data.get("conversation") or {}
    remote_cid = conversation.get("id")
    remote_contact = conversation.get("contact_id") or (data.get("contact") or {}).get("id")
    if not remote_cid:
        raise ActivaQRError(
            "ActivaQR no devolvió el identificador de conversación.",
            code="invalid_remote_response",
        )
    if not remote_contact:
        detail = _data(
            adapter.get_conversation(str(remote_cid), str(cfg.company_id), str(cfg.product_id)),
            "la relectura de conversación",
        )
        remote_contact = (detail.get("contact") or {}).get("id")
    if not remote_contact:
        raise ActivaQRError(
            "ActivaQR no devolvió el identificador del cliente.",
            code="invalid_remote_response",
        )
    return {"conversation_id": str(remote_cid), "contact_id": str(remote_contact)}


def resolve_continuity(contact: UUID, *, adapter: ActivaQRAdapter | None = None,
                       config: RemoteConfig | None = None) -> dict[str, Any] | None:
    """Consulta la conversación canónica del contacto en ActivaQR.

    Devuelve None si la persistencia remota no está activa. Si está activa y la
    consulta falla, el error se propaga para no abrir un hilo nuevo a ciegas.
    """
    cfg = config if config is not None else RemoteConfig.from_settings()
    if cfg is None:
        return None
    if adapter is None:
        adapter = ActivaQRAdapter("", cfg.base_url, bibliotecario_key=cfg.api_key)
    payload = adapter.get_whatsapp_continuity(
        str(cfg.company_id), str(cfg.product_id), f"{cfg.prefix}{contact}",
    )
    data = _data(payload, "la continuidad de WhatsApp")
    found = data.get("found")
    if found is False:
        return {"found": False}
    if found is not True:
        raise ActivaQRError(
            "ActivaQR devolvió una continuidad incompleta.",
            code="invalid_remote_response",
        )
    external = data.get("external_conversation_id")
    if not isinstance(external, str) or not external.startswith(cfg.prefix):
        raise ActivaQRError(
            "ActivaQR devolvió una conversación de continuidad inválida.",
            code="invalid_remote_response",
        )
    try:
        cid = UUID(external[len(cfg.prefix):])
    except ValueError:
        raise ActivaQRError(
            "ActivaQR devolvió una conversación de continuidad inválida.",
            code="invalid_remote_response",
        ) from None
    return {
        "found": True,
        "conversation_id": cid,
        "external_conversation_id": external,
        "remote_conversation_id": data.get("conversation_id"),
        "remote_contact_id": data.get("contact_id"),
    }


def register_continuity(adapter: ActivaQRAdapter, cfg: RemoteConfig,
                        contact: UUID, cid: UUID) -> str:
    """Registra la correspondencia de continuidad de forma idempotente."""
    payload = adapter.register_whatsapp_continuity(
        str(cfg.company_id), str(cfg.product_id),
        f"{cfg.prefix}{contact}", f"{cfg.prefix}{cid}",
    )
    data = _data(payload, "la continuidad de WhatsApp")
    if data.get("found") is not True:
        raise ActivaQRError(
            "ActivaQR no confirmó la continuidad de WhatsApp.",
            code="invalid_remote_response",
        )
    code = payload.get("code")
    return code if isinstance(code, str) else "registered"


def reset_test_contact(contact: UUID, *, adapter: ActivaQRAdapter | None = None,
                       config: RemoteConfig | None = None,
                       dry_run: bool = False) -> dict[str, Any]:
    """Ejecuta en ActivaQR el reinicio de pruebas del contacto permitido."""
    cfg = config if config is not None else RemoteConfig.from_settings()
    if cfg is None:
        raise ActivaQRError(
            "El reinicio de pruebas requiere la persistencia de ActivaQR activa.",
            status_code=503,
            code="persistence_disabled",
        )
    if adapter is None:
        adapter = ActivaQRAdapter("", cfg.base_url, bibliotecario_key=cfg.api_key)
    payload = adapter.reset_test_contact(
        str(cfg.company_id), str(cfg.product_id),
        f"{cfg.prefix}{contact}", dry_run=dry_run,
    )
    return _data(payload, "el reinicio de pruebas")


def card_reference(cfg: RemoteConfig, contact: UUID) -> str:
    """Referencia/slug estable y segura para reservar antes del pago."""
    raw = f"{cfg.prefix}{contact}".lower()
    slug = re.sub(r"[^a-z0-9-]+", "-", raw).strip("-")
    return slug[:120]


def _e164(value: str | None) -> str | None:
    """Normaliza teléfonos ecuatorianos habituales sin inventar prefijos."""
    raw = re.sub(r"[\s()\-]", "", str(value or ""))
    if raw.startswith("00"):
        raw = "+" + raw[2:]
    elif re.fullmatch(r"09\d{8}", raw):
        raw = "+593" + raw[1:]
    elif re.fullmatch(r"9\d{8}", raw):
        raw = "+593" + raw
    elif re.fullmatch(r"593\d{9}", raw):
        raw = "+" + raw
    return raw if re.fullmatch(r"\+[1-9]\d{7,14}", raw) else None


def _patch_contact(adapter: ActivaQRAdapter, cfg: RemoteConfig, remote_contact: str,
                   payload: dict[str, str], identity: dict[str, str] | None) -> bool:
    """Actualiza la ficha; si la identidad es de otro contacto, no fusiona."""
    body = {**cfg.scope, **payload}
    if identity:
        body["identity"] = identity
    try:
        _data(adapter.update_contact(remote_contact, body), "la ficha del cliente")
        return False
    except ActivaQRError as exc:
        if not identity or exc.status_code != 409 or exc.code != "identity_conflict":
            raise
        # El teléfono ya pertenece a otro contacto: se conserva el dato de
        # contacto, pero no se vincula ni se fusiona automáticamente.
        body.pop("identity", None)
        _data(adapter.update_contact(remote_contact, body), "la ficha del cliente")
        return True


def contact_payload(fields: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Traduce la ficha local a columnas del cliente, sin enviar terceros."""
    payload: dict[str, str] = {}
    for local_key, remote_key in FIELD_MAP.items():
        entry = fields.get(local_key)
        if not isinstance(entry, dict):
            continue
        if entry.get("titular") not in (None, "titular"):
            continue
        if entry.get("finalidad") not in (None, "tarjeta"):
            continue
        value = entry.get("field_value")
        if isinstance(value, str) and value.strip():
            payload[remote_key] = value.strip()
    if payload.get("nombre"):
        # Conserva el nombre completo y aporta el campo que usa la emisión.
        payload.setdefault("nombres", payload["nombre"])
    if payload.get("empresa"):
        payload.setdefault("nombre_negocio", payload["empresa"])
    if not payload.get("tipo_perfil"):
        if payload.get("nombre_negocio"):
            payload["tipo_perfil"] = "negocio"
        elif payload.get("nombre"):
            payload["tipo_perfil"] = "persona"
    return payload


def _load_turns(db, cid: UUID, turn_id: UUID | None = None):
    sql = """
        SELECT id, trace_id, input_event_id, ordinal, state, created_at
        FROM conversation_turn
        WHERE conversation_id=%s
    """
    params: list[Any] = [cid]
    if turn_id is not None:
        sql += " AND id=%s"
        params.append(turn_id)
    sql += " ORDER BY ordinal"
    turns = db.execute(sql, tuple(params)).fetchall()
    result = []
    for turn in turns:
        messages = db.execute(
            """SELECT m.id, m.role, m.raw_text, m.created_at,
                      (d.message_id IS NOT NULL) AS shown
               FROM conversation_message m
               LEFT JOIN message_display d
                 ON d.message_id=m.id AND d.company_id=m.company_id
                AND d.product_id=m.product_id
               WHERE m.turn_id=%s
               ORDER BY m.created_at, m.role DESC""",
            (turn["id"],),
        ).fetchall()
        result.append((turn, messages))
    return result


def _sync_turn(adapter: ActivaQRAdapter, cfg: RemoteConfig, remote_cid: str,
               turn: dict[str, Any], messages: list[dict[str, Any]]) -> None:
    turn_key = f"{cfg.prefix}{turn['id']}"
    data = _data(adapter.create_turn(remote_cid, {
        **cfg.scope,
        "turn_key": turn_key,
        "input_event_id": str(turn["input_event_id"]),
        "trace_id": str(turn["trace_id"]),
        "state": "received",
    }), "el turno")
    remote_turn = (data.get("turn") or {}).get("id")
    if not remote_turn:
        raise ActivaQRError(
            "ActivaQR no devolvió el identificador del turno.",
            code="invalid_remote_response",
        )
    _data(adapter.update_turn(remote_cid, str(remote_turn), {
        **cfg.scope,
        "state": TURN_STATE.get(turn["state"], "received"),
    }), "el estado del turno")
    for message in messages:
        shown = message["role"] == "user" or bool(message.get("shown"))
        _data(adapter.create_message(remote_cid, {
            **cfg.scope,
            "role": message["role"],
            "raw_text": message["raw_text"],
            "turn_id": str(remote_turn),
            "message_key": f"{cfg.prefix}{message['id']}",
            "shown": shown,
        }), "el mensaje")


def _read_history(adapter: ActivaQRAdapter, cfg: RemoteConfig, remote_cid: str):
    detail = _data(
        adapter.get_conversation(remote_cid, str(cfg.company_id), str(cfg.product_id)),
        "la relectura de conversación",
    )
    remote_messages: list[dict[str, Any]] = []
    page = 1
    while True:
        data = _data(adapter.list_messages(
            remote_cid, str(cfg.company_id), str(cfg.product_id), page=page, limit=200,
        ), "la relectura de mensajes")
        remote_messages.extend(data.get("messages") or [])
        pagination = data.get("pagination") or {}
        if not pagination.get("has_more"):
            break
        page += 1
        if page > 50:
            raise ActivaQRError(
                "La paginación remota excedió el límite de verificación.",
                code="remote_verification_failed",
            )
    return detail.get("turns") or [], remote_messages


def _missing_turns(cfg, turns, history):
    """Solo omitir turnos cerrados que ya constan completos en ActivaQR."""
    remote_turns, remote_messages = history
    closed = {t.get("turn_key") for t in remote_turns
              if isinstance(t, dict) and t.get("state") == "closed"}
    indexed = {m.get("message_key"): m for m in remote_messages if isinstance(m, dict)}
    for turn, messages in turns:
        if (turn["state"] != "closed" or f"{cfg.prefix}{turn['id']}" not in closed
                or not messages):
            yield turn, messages
            continue
        for message in messages:
            saved = indexed.get(f"{cfg.prefix}{message['id']}")
            if (not saved or saved.get("raw_text", message["raw_text"]) != message["raw_text"]
                    or saved.get("role", message["role"]) != message["role"]
                    or (message["role"] == "assistant" and message.get("shown")
                        and saved.get("shown") not in (True, 1))):
                yield turn, messages
                break


def _verify_remote(adapter: ActivaQRAdapter, cfg: RemoteConfig, remote_cid: str,
                   turns, history=None) -> dict[str, int]:
    remote_turns, remote_messages = history or _read_history(adapter, cfg, remote_cid)
    remote_keys = {m.get("message_key") for m in remote_messages if isinstance(m, dict)}
    expected = {
        f"{cfg.prefix}{message['id']}"
        for _, messages in turns for message in messages
    }
    if not expected.issubset(remote_keys):
        raise ActivaQRError(
            "La relectura de ActivaQR no contiene todos los mensajes.",
            code="remote_verification_failed",
        )
    return {
        "turns": len(remote_turns),
        "messages": len(remote_messages),
    }


def sync_current(db, scope, cid: UUID, contact: UUID, attribution_id: UUID | None = None,
                 *, turn_id: UUID | None = None, all_turns: bool = False,
                 verify: bool = False, publish_continuity: bool = False,
                 adapter: ActivaQRAdapter | None = None,
                 config: RemoteConfig | None = None) -> dict[str, Any]:
    """Sincroniza una conversación y, opcionalmente, verifica su relectura.

    Los identificadores externos son estables: reintentar no duplica. El
    parámetro `adapter` permite pruebas sin red.
    """
    cfg = config if config is not None else RemoteConfig.from_settings()
    if cfg is None:
        return {"enabled": False}
    if adapter is None:
        adapter = ActivaQRAdapter(
            "", cfg.base_url, bibliotecario_key=cfg.api_key,
        )
    identity = _identity(db, scope, contact, attribution_id)
    remote = _ensure_conversation(adapter, cfg, cid, contact, identity)
    continuity = None
    if publish_continuity:
        continuity = register_continuity(adapter, cfg, contact, cid)
    fields = memory.dossier(db, contact, cid) or {}
    payload = contact_payload(fields)
    payload.setdefault("card_reference", card_reference(cfg, contact))
    contact_identity = None
    if cfg.identity_link_enabled:
        if identity.get("channel") == "whatsapp":
            contact_identity = identity
        else:
            phone = _e164(payload.get("whatsapp"))
            if phone:
                contact_identity = {"channel": "whatsapp", "value": phone}
    identity_conflict = _patch_contact(
        adapter, cfg, remote["contact_id"], payload, contact_identity,
    )
    turns = _load_turns(db, cid, None if all_turns else turn_id)
    history = None
    pending = turns
    if all_turns and verify and turns:
        history = _read_history(adapter, cfg, remote["conversation_id"])
        pending = list(_missing_turns(cfg, turns, history))
    for turn, messages in pending:
        _sync_turn(adapter, cfg, remote["conversation_id"], turn, messages)
    result: dict[str, Any] = {
        "enabled": True,
        "conversation_id": remote["conversation_id"],
        "contact_id": remote["contact_id"],
        "turns": len(turns),
        "verified": False,
        "identity_conflict": identity_conflict,
    }
    if continuity is not None:
        result["continuity"] = continuity
    if verify:
        result["remote"] = _verify_remote(
            adapter, cfg, remote["conversation_id"], turns, history=None if pending else history,
        )
        result["verified"] = True
    return result