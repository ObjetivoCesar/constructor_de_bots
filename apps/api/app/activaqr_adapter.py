"""Adaptador único de ALL hacia las APIs de ActivaQR.

Centraliza transporte, autenticación, User-Agent y errores. No contiene reglas
comerciales ni acceso a MySQL. Los módulos de ALL deciden qué operación llamar.
"""
from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import httpx


class ActivaQRError(RuntimeError):
    """Fallo controlado de ActivaQR, sin exponer credenciales ni respuestas sensibles."""

    def __init__(self, message: str, *, status_code: int = 502, code: str | None = None,
                 payload: dict[str, Any] | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.payload = payload or {}


class ActivaQRAdapter:
    """Cliente HTTP único para pagos, emisión y consultas de ActivaQR."""

    def __init__(self, admin_key: str, base_url: str = "https://activaqr.com", *,
                 bibliotecario_key: str | None = None, timeout: float = 12.0):
        self.admin_key = (admin_key or "").strip()
        self.bibliotecario_key = (bibliotecario_key or "").strip()
        self.base_url = (base_url or "").strip().rstrip("/")
        self.origin = self.base_url
        self.timeout = timeout
        if not self.base_url:
            raise ValueError("Falta la URL base de ActivaQR")

    def _headers(self, auth: str) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "User-Agent": "ALL-ActivaQR-Adapter/1.0",
        }
        if auth == "admin":
            if not self.admin_key:
                raise ActivaQRError("Falta la clave administrativa de ActivaQR.",
                                    status_code=503, code="missing_admin_key")
            headers["x-admin-key"] = self.admin_key
        elif auth == "bibliotecario":
            if not self.bibliotecario_key:
                raise ActivaQRError("Falta la clave del Bibliotecario de ActivaQR.",
                                    status_code=503, code="missing_bibliotecario_key")
            headers["x-api-key"] = self.bibliotecario_key
        else:
            raise ValueError("Tipo de autenticación no admitido")
        return headers

    def request(self, path: str, body: dict[str, Any] | None = None, *, read: bool = False,
                auth: str = "admin", method: str | None = None) -> dict[str, Any]:
        """Ejecuta una operación JSON y devuelve el objeto de respuesta.

        Los errores HTTP se elevan como ActivaQRError con el código estable de
        ActivaQR cuando existe. No se incluyen claves en mensajes ni trazas.
        """
        url = f"{self.base_url}/api/{path.lstrip('/')}"
        headers = self._headers(auth)
        try:
            if method:
                response = httpx.request(
                    method.upper(), url, headers=headers, json=body or {}, timeout=self.timeout,
                    follow_redirects=False, trust_env=False,
                )
            elif read:
                response = httpx.get(
                    url, headers=headers, params=body or {}, timeout=self.timeout,
                    follow_redirects=False, trust_env=False,
                )
            else:
                response = httpx.post(
                    url, headers=headers, json=body or {}, timeout=self.timeout,
                    follow_redirects=False, trust_env=False,
                )
        except httpx.HTTPError:
            raise ActivaQRError("No se pudo conectar con ActivaQR.",
                                status_code=502, code="network_error") from None
        try:
            payload = response.json() if response.content else {}
        except ValueError:
            raise ActivaQRError("ActivaQR devolvió una respuesta inválida.",
                                status_code=502, code="invalid_response") from None
        if response.status_code >= 400:
            code = payload.get("code") if isinstance(payload, dict) else None
            message = payload.get("error") if isinstance(payload, dict) else None
            raise ActivaQRError(
                message or "ActivaQR rechazó la operación.",
                status_code=response.status_code,
                code=code if isinstance(code, str) else None,
                payload=payload if isinstance(payload, dict) else {},
            )
        if not isinstance(payload, dict):
            raise ActivaQRError("ActivaQR devolvió una respuesta inválida.",
                                status_code=502, code="invalid_response")
        return payload

    # Pagos y emisión -------------------------------------------------
    def create_payment(self, order_id: str, method: str, name: str, email: str,
                       whatsapp: str) -> dict[str, Any]:
        body = {
            "order_id": order_id,
            "method": method,
            "name": name,
            "email": email,
            "whatsapp": whatsapp,
        }
        return self.request("payments/chat/create", body)

    def change_payment_method(self, order_id: str, current_method: str, new_method: str,
                              idempotency_key: str) -> dict[str, Any]:
        return self.request("payments/chat/change-method", {
            "order_id": order_id, "current_method": current_method,
            "new_method": new_method, "idempotency_key": idempotency_key,
        })

    def payment_status(self, order_id: str, provider: str | None = None) -> dict[str, Any]:
        body = {"order_id": order_id}
        if provider:
            body["provider"] = provider
        return self.request("payments/status", body, read=True)

    def capture_paypal(self, order_id: str) -> dict[str, Any]:
        return self.request("payments/paypal/capture", {"order_id": order_id})

    def emit_vcard(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("orders/bot-create", payload)

    def resend_email(self, *, registro_id: str | None = None,
                     slug: str | None = None) -> dict[str, Any]:
        if bool(registro_id) == bool(slug):
            raise ValueError("Indica id o slug, no ambos")
        body = {"id": registro_id} if registro_id else {"slug": slug}
        return self.request("admin/registros/resend-email", body)

    # Bibliotecario ---------------------------------------------------
    def bibliotecario(self, path: str, body: dict[str, Any] | None = None, *,
                      read: bool = False, method: str | None = None) -> dict[str, Any]:
        return self.request(path, body, read=read, auth="bibliotecario", method=method)

    def create_conversation(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.bibliotecario("bibliotecario/v1/conversations", payload)

    def get_conversation(self, conversation_id: str, company_id: str,
                         product_id: str) -> dict[str, Any]:
        return self.bibliotecario(
            f"bibliotecario/v1/conversations/{conversation_id}",
            {"company_id": company_id, "product_id": product_id}, read=True,
        )

    def get_whatsapp_continuity(self, company_id: str, product_id: str,
                                contact_external_ref: str) -> dict[str, Any]:
        return self.bibliotecario(
            "bibliotecario/v1/whatsapp-continuity",
            {"company_id": company_id, "product_id": product_id,
             "contact_external_ref": contact_external_ref},
            read=True,
        )

    def register_whatsapp_continuity(self, company_id: str, product_id: str,
                                     contact_external_ref: str,
                                     external_conversation_id: str) -> dict[str, Any]:
        return self.bibliotecario(
            "bibliotecario/v1/whatsapp-continuity",
            {"company_id": company_id, "product_id": product_id,
             "contact_external_ref": contact_external_ref,
             "external_conversation_id": external_conversation_id},
        )

    def reset_test_contact(self, company_id: str, product_id: str,
                           contact_external_ref: str, *, dry_run: bool = False) -> dict[str, Any]:
        body: dict[str, Any] = {
            "company_id": company_id,
            "product_id": product_id,
            "contact_external_ref": contact_external_ref,
        }
        if dry_run:
            body["dry_run"] = True
        return self.bibliotecario("bibliotecario/v1/test/reset", body, method="POST")

    def update_contact(self, contact_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self.bibliotecario(
            f"bibliotecario/v1/contacts/{contact_id}", payload, method="PATCH",
        )

    def create_turn(self, conversation_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self.bibliotecario(
            f"bibliotecario/v1/conversations/{conversation_id}/turns", payload,
        )

    def update_turn(self, conversation_id: str, turn_id: str,
                    payload: dict[str, Any]) -> dict[str, Any]:
        return self.bibliotecario(
            f"bibliotecario/v1/conversations/{conversation_id}/turns/{turn_id}",
            payload, method="PATCH",
        )

    def create_message(self, conversation_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self.bibliotecario(
            f"bibliotecario/v1/conversations/{conversation_id}/messages", payload,
        )

    def list_messages(self, conversation_id: str, company_id: str, product_id: str,
                      *, page: int = 1, limit: int = 200) -> dict[str, Any]:
        return self.bibliotecario(
            f"bibliotecario/v1/conversations/{conversation_id}/messages",
            {"company_id": company_id, "product_id": product_id,
             "page": page, "limit": limit}, read=True,
        )

    def create_vcard_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.bibliotecario("bibliotecario/vcard-requests", payload)

    def create_vcard_attempt(self, request_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self.bibliotecario(f"bibliotecario/vcard-requests/{request_id}/attempts", payload)

    def list_vcard_requests(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.bibliotecario("bibliotecario/vcard-requests", filters or {}, read=True)


def public_https_url(value: str | None, allowed_hosts: set[str]) -> bool:
    """Valida enlaces devueltos por ActivaQR antes de entregarlos al navegador."""
    if not isinstance(value, str) or not value or any(ch in value for ch in "\r\n\t "):
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        return False
    return parsed.scheme == "https" and parsed.hostname in allowed_hosts


def payphone_payment_url(value: str | None, base_url: str) -> bool:
    """Valida la Cajita de PayPhone sin aceptar redirecciones ni parámetros."""
    if not public_https_url(value, {urlsplit(base_url).hostname or ""}):
        return False
    parsed = urlsplit(value)
    return parsed.path.startswith("/pagar/payphone/") and not parsed.query and not parsed.fragment