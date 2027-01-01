"""Señales de entrevista. No autorizan cobros ni emisión."""

SOCIAL_FIELDS = ("instagram", "facebook", "linkedin", "tiktok", "youtube", "x")


def interview_status(fields, report, order):
    def present(key):
        return bool((fields.get(key, {}).get("field_value") or "").strip())

    missing = [label for label, keys in (
        ("nombre o empresa", ("nombre", "empresa")),
        ("WhatsApp público", ("telefono",)),
        ("correo de entrega", ("correo",)),
        ("foto o logo", ("foto_url",)),
        ("una red social", SOCIAL_FIELDS),
    ) if not any(map(present, keys))]
    pending = any(d["estado"] == "pendiente" for d in (report or {}).get("dudas", []))
    return {
        "faltantes_para_resumen": missing,
        "guiar_al_pago": not missing and not pending and order["estado"] == "sin_pedido",
    }
