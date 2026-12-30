"""S1. Comprobación de propuestas del Razonador, sin programar acciones."""
from .memory_contracts import FollowUp

CHOICE = "¿Prefieres que te contacte una persona o un recordatorio en tu calendario?"
OFFER = "¿Quieres un recordatorio en tu calendario para retomar la conversación?"


def verify(need, turn, prior, offer=None):
    proposal = need.seguimiento
    if not proposal:
        if need.destino == "seguimiento":
            raise ValueError("Falta propuesta de seguimiento")
        return None
    if need.destino not in ("seguimiento", "humano", "aclarar"):
        raise ValueError("Destino incompatible con seguimiento")
    previous = prior["ultima_respuesta"] if prior else None
    shown = (previous and previous["role"] == "assistant" and previous["shown_at"]
             and str(previous["turn_id"]) == str(turn["previous_id"]))
    offered = (shown and previous["raw_text"].strip().endswith(OFFER)
               and previous["raw_text"].count("?") == 1)
    link = None
    if proposal.intencion == "aceptar":
        if not (offered and offer and offer["mensaje"] == prior["ultimo_cliente"]["id"]
                and need.antecedente == OFFER and proposal.modalidad == "personal"):
            choice = shown and previous["raw_text"].strip().endswith(CHOICE)
            proposal = FollowUp(intencion="aclarar", modalidad="por aclarar", faltantes=["modalidad" if choice else "antecedente"])
            need.estado = "Sin aceptación comprobada"
            need.paso = "Aclarar qué quiere retomar"
            need.antecedente = CHOICE if choice else ""
        else:
            link = previous["id"]
            if not proposal.plazo or proposal.plazo not in turn["raw_text"]:
                proposal.plazo = offer["plazo"]
                proposal.faltantes = [f for f in offer["faltantes"] if f != "confirmación"]
    elif proposal.intencion == "ofrecer":
        if offered:
            return None  # No reiterar la oferta en el turno inmediato.
        proposal.modalidad = "personal"
    elif proposal.intencion == "rechazar":
        proposal = FollowUp(intencion="rechazar", modalidad="no aplica")
    elif proposal.intencion == "solicitar" and proposal.modalidad == "por aclarar":
        if "modalidad" not in proposal.faltantes:
            proposal.faltantes.append("modalidad")
    if proposal.plazo and proposal.plazo not in turn["raw_text"]:
        if not link or proposal.plazo not in prior["ultimo_cliente"]["raw_text"]:
            proposal.plazo = ""
            if "plazo" not in proposal.faltantes:
                proposal.faltantes.append("plazo")
    return dict(**proposal.model_dump(), autor="cliente", mensaje=str(turn["message_id"]),
                cita=need.cita, antecedente=need.antecedente, oferta_id=link)


def response(items, mixed, text):
    """El Redactor resuelve los otros asuntos. Una única salida de seguimiento."""
    if not items:
        return text
    item = next((i for i in items if i["intencion"] == "rechazar"), items[0])
    action = item["intencion"]
    if action == "rechazar":
        line = "Entendido, gracias por decírmelo."
    elif len(items) > 1:
        line = "¿Qué asunto prefieres retomar primero?"
    elif action == "ofrecer":
        line = OFFER
    elif action == "aceptar":
        line = "Entendido, prefieres un recordatorio en tu calendario. Todavía no hay nada programado."
    elif action == "solicitar" and item["modalidad"] == "humana":
        line = "Entiendo que quieres hablar con una persona. Aún no hay una llamada confirmada."
    elif action == "solicitar" and item["modalidad"] == "por aclarar":
        line = CHOICE
    elif action == "aclarar":
        line = ("¿Prefieres hablar con una persona o usar tu calendario?"
                if "modalidad" in item["faltantes"] else "¿Qué te gustaría retomar?")
    else:
        return text
    return (text.strip() + "\n\n" if mixed else "") + line
