"""Recuperación local de evidencia. Nunca reconstruye citas del cliente ni permisos."""
import json
import re


def continuous(text, quote):
    if quote in text:
        return quote
    # Comparar tokens sin expresiones regulares generadas por el usuario.
    words = quote.split()
    if not words:
        return None
    flat = " ".join(words)
    spans = list(re.finditer(r"\S+",text))
    normalized = " ".join(s.group() for s in spans)
    i = normalized.find(flat)
    if i < 0:
        return None
    # Los extremos de una cita pueden estar en medio de una palabra.
    def offset(pos):
        for span in spans:
            if pos < len(span.group()):
                return span.start()+pos
            pos -= len(span.group())+1
        raise ValueError("Referencia anterior sin respaldo")
    return text[offset(i):offset(i+len(flat)-1)+1]


def restore_assistant(quote, prior):
    """Una omisión interior, dos anclas largas únicas, un solo mensaje mostrado."""
    answer = prior["ultima_respuesta"]
    if not answer.get("shown_at") or answer.get("role")!="assistant":
        return None
    tokens = quote.casefold().split()
    if not 12 <= len(tokens) <= 240:
        return None
    head,tail = " ".join(tokens[:6])," ".join(tokens[-6:])
    if min(len(head),len(tail)) < 20:
        return None
    normalized = " ".join(prior["ultimo_cliente"]["raw_text"].casefold().split())
    if head in normalized or tail in normalized:
        return None
    original = answer["raw_text"]
    spans = list(re.finditer(r"\S+",original))
    words = [m.group().casefold() for m in spans]
    starts = [i for i in range(len(words)) if words[i:i+6]==tokens[:6]]
    ends = [i+6 for i in range(len(words)) if words[i:i+6]==tokens[-6:]]
    if len(starts)!=1 or len(ends)!=1:
        return None
    start,end = starts[0],ends[0]
    gap = end-start-len(tokens)
    if not 1 <= gap <= 80:
        return None
    if not any(words[start:start+k]==tokens[:k] and words[start+k+gap:end]==tokens[k:]
               for k in range(6,len(tokens)-5)):
        return None
    return original[spans[start].start():spans[end-1].end()]


def history_input(messages, prior):
    pending_doubts = [
        {
            "duda_id": d["id"],
            "campo": d["campo"],
            "finalidad": d.get("finalidad", "tarjeta"),
            "motivo": d.get("motivo"),
            "valor_previo": d.get("valor_previo"),
            "candidatos": [{"valor": c["valor"], "mensaje_id": c["mensaje_id"], "cita": c["cita"]}
                           for c in d.get("candidatos", [])],
            "pregunta": d.get("pregunta"),
            "pregunta_opciones": d.get("pregunta_opciones"),
        }
        for d in ((prior or {}).get("dudas") or [])
        if d.get("estado") == "pendiente"
    ]
    full = dict(transcripcion=messages)
    if pending_doubts:
        full["dudas_pendientes"] = pending_doubts
    if len(json.dumps(full,ensure_ascii=False,separators=(",",":"))) <= 180000:
        return full
    if not prior or prior["ultima_respuesta"]["id"]!=messages[-3]["id"]:
        raise ValueError("Informe anterior sin verificar")
    compact = dict(informe_previo=prior, transcripcion=messages[-2:])
    if pending_doubts:
        compact["dudas_pendientes"] = pending_doubts
    return compact
