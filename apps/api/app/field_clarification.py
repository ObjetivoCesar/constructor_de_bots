"""Aclaración determinística de campos en conflicto sin bloquear el turno (H5).

Separa datos confirmados, menciones de terceros, invenciones del extractor y dudas
pendientes. Nunca sobrescribe un dato existente por `corrige=true` sin evidencia
léxica de rectificación, nunca elige una opción por posición sin una pregunta
efectivamente mostrada y en orden exacto, y construye una cadena auditable de
evidencia de 3 mensajes para el CRM.
"""
from __future__ import annotations

import hashlib
import re
from uuid import UUID

from app.memory_contracts import (
    DoubtCandidate,
    DoubtQuestion,
    DoubtResolution,
    Fact,
    FieldDoubt,
    ResolvedCandidateInput,
)

FIELD_LABELS = {
    "nombre": "nombre",
    "empresa": "nombre de negocio",
    "profesion": "profesión",
    "ciudad": "ciudad",
    "telefono": "teléfono",
    "correo": "correo",
    "cargo": "cargo",
    "direccion": "dirección",
    "web": "sitio web",
    "bio": "descripción",
    "productos_servicios": "productos y servicios",
    "etiquetas": "etiquetas",
    "google_business": "Google Maps",
    "instagram": "Instagram",
    "facebook": "Facebook",
    "linkedin": "LinkedIn",
    "tiktok": "TikTok",
    "youtube": "YouTube",
    "x": "X",
    "menu_digital": "menú o catálogo",
}

REFORMULATION_TEXT = "¿Me escribes el nombre exacto que quieres mostrar?"

# Marcadores deterministas de rectificación/sustitución explícita del titular (AD-07).
_RECTIFICATION_RE = re.compile(
    r"\b("
    r"corrijo|corrección|correccion|rectifico|en\s+realidad|quise\s+decir|"
    r"perd[oó]n|me\s+equivoqu[eé]|equivocado|equivocada|"
    r"cambia(?:r|lo|la)?(?:\s+a|\s+por)?|sustituye|reemplaza|"
    r"no\s+es\b.{0,40}\bsino\b|pon\s+|usa\s+|mejor\s+pon|mejor\s+usa|"
    r"actualiza(?:r|lo|la)?\s+a"
    r")\b",
    flags=re.IGNORECASE,
)


def norm_value(value: str) -> str:
    """Colapsa espacios y mayúsculas/minúsculas. NO quita acentos, apellidos ni razones sociales."""
    return " ".join((value or "").split()).casefold()


def _stable_id(prefix: str, *parts: str) -> str:
    raw = "|".join(parts).encode("utf-8")
    return f"{prefix}_{hashlib.sha256(raw).hexdigest()[:16]}"


def _boundary_pattern(value: str) -> re.Pattern[str] | None:
    """Construye regex con límites de palabra/no-alfanumérico para evitar subcadenas (AD-03/AD-10)."""
    words = value.split()
    if not words:
        return None
    inner = r"\s+".join(re.escape(w) for w in words)
    return re.compile(rf"(?<!\w){inner}(?!\w)", flags=re.IGNORECASE)


def _contains_whole_value(text: str, value: str) -> bool:
    pat = _boundary_pattern(value)
    if not pat or not text:
        return False
    return pat.search(text) is not None


def _question_segments(assistant_text: str) -> list[str]:
    """Extrae únicamente las oraciones interrogativas (contienen '?')."""
    if not assistant_text or "?" not in assistant_text:
        return []
    # Dividir preservando signos de pregunta: cada bloque terminado en '?' (o con '¿...?' ).
    segments: list[str] = []
    for match in re.finditer(r"[^.!?\n¿]*¿[^?]*\?|[^.!?\n]+\?", assistant_text):
        seg = match.group(0).strip()
        if seg:
            segments.append(seg)
    return segments


def question_order(assistant_text: str, values: list[str]) -> list[str]:
    """Devuelve las opciones que aparecen EN LA MISMA oración interrogativa, EN ORDEN VISIBLE.

    - Empareja por límites de palabra (`(?<!\\w)...(?!\\w)`).
    - Consume spans de mayor a menor longitud para evitar que `"Taller Norte"` se
      empareje sobre `"Taller Norte S.A."` (AD-03).
    """
    unique_values: list[str] = []
    seen_norm: set[str] = set()
    for v in values:
        k = norm_value(v)
        if k and k not in seen_norm:
            seen_norm.add(k)
            unique_values.append(v)
    if not unique_values:
        return []

    segments = _question_segments(assistant_text)
    if not segments:
        return []

    best: list[str] = []
    for seg in segments:
        # Buscar spans de mayor a menor longitud para evitar colisión de prefijos.
        by_len = sorted(unique_values, key=lambda s: len(norm_value(s)), reverse=True)
        occupied: list[tuple[int, int]] = []
        matched: list[tuple[int, str]] = []
        for v in by_len:
            pat = _boundary_pattern(v)
            if not pat:
                continue
            for m in pat.finditer(seg):
                start, end = m.span()
                if any(not (end <= s or start >= e) for s, e in occupied):
                    continue
                occupied.append((start, end))
                matched.append((start, v))
                break
        matched.sort(key=lambda item: item[0])
        ordered = [v for _, v in matched]
        if len(ordered) > len(best):
            best = ordered
    return best


def format_options(options: list[str]) -> str:
    if not options:
        return ""
    if len(options) == 1:
        return options[0]
    if len(options) == 2:
        return f"{options[0]} o {options[1]}"
    return ", ".join(options[:-1]) + f" o {options[-1]}"


def build_late_question(
    turn_id: UUID | str,
    campo: str,
    finalidad: str,
    motivo: str,
    options: list[str],
    valor_previo: str | None = None,
) -> DoubtQuestion:
    ordered = list(options)
    if motivo == "titular_ambiguo" and valor_previo and len(ordered) == 2:
        # AD-02: respetar SIEMPRE ordered[0] primero y ordered[1] segundo.
        text = (
            f"Para que tu tarjeta quede como quieres, ¿debe aparecer "
            f"{ordered[0]} o {ordered[1]}? También puedes escribir a quién corresponde cada nombre."
        )
    elif campo in ("empresa", "nombre"):
        text = (
            f"Para que tu tarjeta quede como quieres, ¿qué nombre debe aparecer, "
            f"{format_options(ordered)}? También puedes escribir otro."
        )
    else:
        label = FIELD_LABELS.get(campo, campo)
        text = (
            f"Para que tu tarjeta quede como quieres, ¿qué {label} debe aparecer, "
            f"{format_options(ordered)}? También puedes escribir otro."
        )
    # Aserción de invariante: el orden visible DEBE coincidir con `ordered`.
    parsed = question_order(text, ordered)
    if len(ordered) >= 2 and [norm_value(x) for x in parsed] != [norm_value(x) for x in ordered]:
        raise ValueError("El texto de aclaración no preserva el orden exacto de las opciones")
    qid = _stable_id(
        "acl",
        str(turn_id),
        campo,
        finalidad,
        motivo,
        *[norm_value(o) for o in ordered],
    )
    return DoubtQuestion(
        id=qid,
        origen="tardia",
        texto=text,
        opciones=ordered,
        message_id=None,
        turn_id=UUID(str(turn_id)),
        shown_at=None,
        reformulaciones=0,
    )


def build_reformulation_question(
    turn_id: UUID | str,
    doubt_id: str,
    reply_msg: dict,
    reform_count: int,
) -> DoubtQuestion:
    reply_text = reply_msg.get("raw_text") or ""
    segs = _question_segments(reply_text)
    if reply_msg.get("shown_at") and segs and any(
        re.search(r"\b(nombre|dato|opci[oó]n|escrib|exacto|preciso|cu[aá]l)\b", s, flags=re.IGNORECASE)
        for s in segs
    ) and not re.search(r"\b(horario|precio|correo|tel[eé]fono|whatsapp|direcci[oó]n|factura)\b", " ".join(segs), flags=re.IGNORECASE):
        return DoubtQuestion(
            id=_stable_id("resp", str(reply_msg["id"]), doubt_id),
            origen="respuesta",
            texto=reply_text,
            opciones=[],
            message_id=UUID(str(reply_msg["id"])),
            turn_id=UUID(str(turn_id)),
            shown_at=reply_msg["shown_at"],
            reformulaciones=reform_count,
        )
    return DoubtQuestion(
        id=_stable_id("ref", str(turn_id), doubt_id, str(reform_count)),
        origen="tardia",
        texto=REFORMULATION_TEXT,
        opciones=[],
        message_id=None,
        turn_id=UUID(str(turn_id)),
        shown_at=None,
        reformulaciones=reform_count,
    )


def _match_question(
    turn_id: UUID | str,
    campo: str,
    finalidad: str,
    motivo: str,
    candidates: list[DoubtCandidate],
    reply_msg: dict,
    valor_previo: str | None = None,
) -> DoubtQuestion:
    values = [c.valor for c in candidates]
    reply_text = reply_msg.get("raw_text") or ""
    visible = question_order(reply_text, values)
    # AD-03: exigir cobertura COMPLETA de todos los candidatos en la misma pregunta.
    if reply_msg.get("shown_at") and len(visible) == len(values) and len(visible) >= 2:
        return DoubtQuestion(
            id=_stable_id("resp", str(reply_msg["id"]), campo, finalidad, *[norm_value(v) for v in visible]),
            origen="respuesta",
            texto=reply_text,
            opciones=visible,
            message_id=UUID(str(reply_msg["id"])),
            turn_id=UUID(str(turn_id)),
            shown_at=reply_msg["shown_at"],
            reformulaciones=0,
        )
    return build_late_question(turn_id, campo, finalidad, motivo, values, valor_previo=valor_previo)


def _is_verified_rectification(fact: Fact, user_text: str, old_value: str | None) -> bool:
    """`corrige=true` por sí solo nunca basta: exige marcador léxico real en `evidencia_cambio` (AD-07)."""
    if not fact.corrige:
        return False
    if fact.titular != "titular":
        return False
    if fact.tipo != "rectificacion":
        return False
    ev = fact.evidencia_cambio.strip()
    if len(ev) < 3 or ev not in user_text:
        return False
    if norm_value(ev) == norm_value(fact.valor):
        return False
    if old_value and norm_value(ev) == norm_value(old_value):
        return False
    if _RECTIFICATION_RE.search(ev):
        return True
    marker = re.search(r"\b(?:mal\s+escrit[oa]|ponle|ponme)\b", ev, re.I)
    if not marker or fact.campo not in {"nombre", "empresa"}:
        return False
    # Un fragmento como «ponle» puede estar precedido por una negación.
    start = user_text.index(ev) + marker.start()
    clause = re.split(r"[.!?;\n]", user_text[:start])[-1]
    if re.search(r"\b(?:no|nunca|tampoco|sin)\b", clause, re.I):
        return False
    tail = user_text[start + len(marker.group()):]
    pattern = _boundary_pattern(fact.valor)
    value = pattern.search(tail) if pattern else None
    if not value:
        return False
    # «Ponle un logo a Taller Norte» no solicita cambiar el nombre.
    return bool(re.fullmatch(
        r"""[\s,:«"“]*(?:(?:ponle|ponme|es|debe ser|como nombre|el nombre de)\s+)*[«"“]?""",
        tail[:value.start()], re.I,
    ))


def _dedupe_facts(facts: list[Fact]) -> list[Fact]:
    """Consolida duplicados con espacios o mayúsculas preservando la primera grafía declarada."""
    unique: list[Fact] = []
    seen: set[str] = set()
    for fact in facts:
        key = norm_value(fact.valor)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(fact)
    return unique


def _dedupe_candidates(candidates: list[DoubtCandidate]) -> list[DoubtCandidate]:
    unique: list[DoubtCandidate] = []
    seen: set[str] = set()
    for cand in candidates:
        key = norm_value(cand.valor)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(cand)
    return unique


def _same_uuid(a, b) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return str(a) == str(b)


def _build_evidence_chain(doubt: FieldDoubt, resolution: DoubtResolution) -> dict:
    return {
        "doubt_id": doubt.id,
        "campo": doubt.campo,
        "finalidad": doubt.finalidad,
        "origen": resolution.origen,
        "posicion": resolution.posicion,
        "valor_elegido": resolution.valor,
        "mencion_original": [c.model_dump(mode="json") for c in resolution.mencion_original],
        "pregunta_mostrada": (
            resolution.pregunta_mostrada.model_dump(mode="json")
            if resolution.pregunta_mostrada
            else None
        ),
        "seleccion_turn_id": str(resolution.seleccion_turn_id),
        "seleccion_message_id": str(resolution.seleccion_message_id),
        "seleccion_cita": resolution.seleccion_cita,
    }


def _find_matching_resolution(
    doubt: FieldDoubt,
    pending_list: list[FieldDoubt],
    resolutions: list[ResolvedCandidateInput],
) -> ResolvedCandidateInput | None:
    for res in resolutions:
        if res.duda_id and res.duda_id == doubt.id:
            return res
    same_field = [
        d for d in pending_list
        if d.campo == doubt.campo and d.finalidad == doubt.finalidad and d.estado == "pendiente"
    ]
    if len(same_field) == 1:
        for res in resolutions:
            if not res.duda_id and res.campo == doubt.campo:
                return res
    return None


def _invalidate_doubt_for_external_change(
    doubt: FieldDoubt,
    old: dict | None,
    turn_id: UUID,
    reply_msg: dict,
) -> FieldDoubt:
    """AD-04: si la ficha cambió externamente, INVALIDA la pregunta vieja y añade `old` como candidato."""
    old_val = old["field_value"] if old else None
    old_id = UUID(str(old["id"])) if old else None
    doubt.valor_previo = old_val
    doubt.version_previa_id = old_id
    doubt.motivo = "conflicto_con_ficha"
    doubt.actualizada_en_turn_id = turn_id
    doubt.estado = "pendiente"
    doubt.resolucion = None
    if old:
        existing_norms = {norm_value(c.valor) for c in doubt.candidatos}
        if norm_value(old_val) not in existing_norms:
            doubt.candidatos = [
                DoubtCandidate(
                    valor=old_val,
                    mensaje_id=UUID(str(old["message_id"])),
                    cita=old["quote"],
                    titular="titular",
                ),
                *doubt.candidatos,
            ]
    # Generar nueva pregunta tardía (shown_at=None) que incluya el nuevo estado real de la ficha.
    values = [c.valor for c in doubt.candidatos]
    doubt.pregunta = build_late_question(
        turn_id, doubt.campo, doubt.finalidad, "conflicto_con_ficha", values, valor_previo=old_val
    )
    doubt.pregunta_opciones = None
    return doubt


def evaluate_turn_facts(
    *,
    turn: dict,
    messages: list[dict],
    raw_facts: list[Fact],
    resolutions: list[ResolvedCandidateInput],
    current_dossier: dict[str, dict],
    prior_doubts: list[FieldDoubt],
) -> dict:
    """Evalúa datos, terceros, invenciones, conflictos y resoluciones de dudas."""
    user_text = turn["raw_text"]
    turn_id = UUID(str(turn["id"]))
    msg_id = UUID(str(turn["message_id"]))
    reply_msg = messages[-1]
    prior_user_msgs = [r for r in messages[:-2] if r["role"] == "user"]

    omitted: list[dict] = []
    incidents: list[dict] = []
    confirmed_facts: list[dict] = []
    pending_messages: list[str] = []

    # 1. Filtrar respaldo literal (en `fact.cita` con límites de palabra), turno actual y terceros.
    current_valid: list[Fact] = []
    invalid_fields: set[str] = set()
    for fact in raw_facts:
        cita = fact.cita.strip()
        if not cita:
            raise ValueError("Cita vacía en datos")
        if cita not in user_text:
            refs = [r["id"] for r in prior_user_msgs if cita in r["raw_text"]]
            if not refs:
                raise ValueError("Cita de datos sin respaldo literal del cliente")
            omitted.append(
                {
                    "tipo": "datos",
                    "campo": fact.campo,
                    "cita": fact.cita,
                    "mensajes": refs,
                    "motivo": "Cita de un turno anterior. No se registra como nueva.",
                }
            )
            continue
        if fact.titular == "tercero":
            omitted.append(
                {
                    "tipo": "dato",
                    "campo": fact.campo,
                    "cita": fact.cita,
                    "motivo": "Dato de tercero. No se asigna al titular ni se ofrece como alternativa.",
                }
            )
            continue
        # AD-10: el valor DEBE aparecer como palabra/frase completa DENTRO de su propia `cita`.
        if not _contains_whole_value(cita, fact.valor):
            incident = {
                "codigo": "EXTRACCION_SIN_RESPALDO",
                "tipo": "dato",
                "campo": fact.campo,
                "cita": fact.cita,
                "motivo": "Valor de ficha sin respaldo literal completo en su propia cita del cliente.",
            }
            incidents.append(incident)
            omitted.append(incident)
            invalid_fields.add(fact.campo)
            continue
        current_valid.append(fact)

    # Agrupar por campo (AD-06: `finalidad` cerrada a 'tarjeta' mientras product_dossier tenga UNIQUE(turn_id, field_key)).
    grouped: dict[str, list[Fact]] = {}
    for fact in current_valid:
        grouped.setdefault(fact.campo, []).append(fact)

    # AD-10: si TODOS los hechos de un campo fueron inválidos, igualmente registrar el aviso pendiente.
    for inv_field in sorted(invalid_fields - set(grouped.keys())):
        label = FIELD_LABELS.get(inv_field, inv_field)
        pending_messages.append(f"Confirmar {label} tras incidencia técnica en la extracción")

    # Copiar dudas previas vigentes (solo las pendientes continúan activas).
    doubts: list[FieldDoubt] = [
        FieldDoubt.model_validate(d.model_dump(mode="json") if isinstance(d, FieldDoubt) else d)
        for d in prior_doubts
        if (d.estado if isinstance(d, FieldDoubt) else d.get("estado")) == "pendiente"
    ]
    resolved_fields: set[str] = set()
    touched_doubt_ids: set[str] = set()
    confirmed_fields_this_turn: set[str] = set()

    # 2. Procesar grupos del turno actual.
    for campo, items in grouped.items():
        finalidad = "tarjeta"
        deduped = _dedupe_facts(items)
        old = current_dossier.get(campo)
        old_id = UUID(str(old["id"])) if old else None
        old_val = old["field_value"] if old else None

        # AD-10: si hubo una invención del extractor para este mismo campo, no asumir ganador.
        if campo in invalid_fields:
            label = FIELD_LABELS.get(campo, campo)
            pending_messages.append(f"Confirmar {label} tras incidencia técnica en la extracción")
            omitted.append(
                {
                    "tipo": "dato",
                    "campo": campo,
                    "motivo": "Se descartó una extracción sin respaldo en este campo; no se asume automáticamente el candidato restante.",
                }
            )
            continue

        if len(deduped) >= 2:
            candidates = [
                DoubtCandidate(
                    valor=f.valor.strip(),
                    mensaje_id=msg_id,
                    cita=f.cita,
                    titular="por_aclarar" if f.titular == "por_aclarar" else "titular",
                )
                for f in deduped
            ]
            existing_doubt = next(
                (d for d in doubts if d.estado == "pendiente" and d.campo == campo and d.finalidad == finalidad),
                None,
            )
            if existing_doubt:
                merged = _dedupe_candidates(existing_doubt.candidatos + candidates)
                grew = len(merged) > len(existing_doubt.candidatos)
                existing_doubt.candidatos = merged
                existing_doubt.valor_previo = old_val
                existing_doubt.version_previa_id = old_id
                existing_doubt.actualizada_en_turn_id = turn_id
                question = _match_question(
                    turn_id, campo, finalidad, "multiples_candidatos", merged, reply_msg, valor_previo=old_val
                )
                # AD-16: si crecieron los candidatos, actualizar pregunta siempre.
                if grew or question.origen == "respuesta" or existing_doubt.pregunta is None:
                    existing_doubt.pregunta = question
                    if question.opciones:
                        existing_doubt.pregunta_opciones = question
                touched_doubt_ids.add(existing_doubt.id)
                all_cands = merged
            else:
                question = _match_question(
                    turn_id, campo, finalidad, "multiples_candidatos", candidates, reply_msg, valor_previo=old_val
                )
                doubt_id = _stable_id(
                    "duda",
                    str(turn_id),
                    campo,
                    finalidad,
                    *[norm_value(c.valor) for c in sorted(candidates, key=lambda c: norm_value(c.valor))],
                )
                doubts.append(
                    FieldDoubt(
                        id=doubt_id,
                        campo=campo,
                        finalidad=finalidad,
                        titular="por_aclarar" if any(c.titular == "por_aclarar" for c in candidates) else "titular",
                        estado="pendiente",
                        motivo="multiples_candidatos",
                        valor_previo=old_val,
                        version_previa_id=old_id,
                        candidatos=candidates,
                        pregunta=question,
                        pregunta_opciones=question if question.opciones else None,
                        creada_en_turn_id=turn_id,
                        actualizada_en_turn_id=turn_id,
                    )
                )
                touched_doubt_ids.add(doubt_id)
                all_cands = candidates
            pending_messages.append(
                f"Aclarar {FIELD_LABELS.get(campo, campo)}: {format_options([c.valor for c in all_cands])}"
            )
            omitted.append(
                {
                    "tipo": "dato",
                    "campo": campo,
                    "motivo": "Dos valores distintos compiten por el mismo campo. Queda pendiente de aclaración.",
                }
            )
            continue

        # Exactamente 1 valor único tras consolidar duplicados (Caso H).
        fact = deduped[0]
        if fact.titular == "por_aclarar":
            candidates = []
            if old:
                candidates.append(
                    DoubtCandidate(
                        valor=old["field_value"],
                        mensaje_id=UUID(str(old["message_id"])),
                        cita=old["quote"],
                        titular="titular",
                    )
                )
            candidates.append(
                DoubtCandidate(
                    valor=fact.valor.strip(),
                    mensaje_id=msg_id,
                    cita=fact.cita,
                    titular="por_aclarar",
                )
            )
            # AD-16: reutilizar existing_doubt si ya existe para este campo.
            existing_doubt = next(
                (d for d in doubts if d.estado == "pendiente" and d.campo == campo and d.finalidad == finalidad),
                None,
            )
            if existing_doubt:
                merged = _dedupe_candidates(existing_doubt.candidatos + candidates)
                existing_doubt.candidatos = merged
                existing_doubt.titular = "por_aclarar"
                existing_doubt.motivo = "titular_ambiguo"
                existing_doubt.valor_previo = old_val
                existing_doubt.version_previa_id = old_id
                existing_doubt.actualizada_en_turn_id = turn_id
                question = _match_question(
                    turn_id, campo, finalidad, "titular_ambiguo", merged, reply_msg, valor_previo=old_val
                )
                existing_doubt.pregunta = question
                if question.opciones:
                    existing_doubt.pregunta_opciones = question
                touched_doubt_ids.add(existing_doubt.id)
            else:
                question = _match_question(
                    turn_id, campo, finalidad, "titular_ambiguo", candidates, reply_msg, valor_previo=old_val
                )
                doubt_id = _stable_id("duda", str(turn_id), campo, finalidad, norm_value(fact.valor))
                doubts.append(
                    FieldDoubt(
                        id=doubt_id,
                        campo=campo,
                        finalidad=finalidad,
                        titular="por_aclarar",
                        estado="pendiente",
                        motivo="titular_ambiguo",
                        valor_previo=old_val,
                        version_previa_id=old_id,
                        candidatos=candidates,
                        pregunta=question,
                        pregunta_opciones=question if question.opciones else None,
                        creada_en_turn_id=turn_id,
                        actualizada_en_turn_id=turn_id,
                    )
                )
                touched_doubt_ids.add(doubt_id)
            pending_messages.append(f"Aclarar titularidad de {FIELD_LABELS.get(campo, campo)}: {fact.valor.strip()}")
            continue

        # ¿Es un valor nuevo o igual al existente?
        if old is None:
            confirmed_facts.append(
                {
                    "campo": campo,
                    "valor": fact.valor.strip(),
                    "cita": fact.cita,
                    "corrige": False,
                    "finalidad": finalidad,
                    "titular": "titular",
                    "origen_resolucion": "literal",
                    "doubt_id": None,
                    "evidence_chain": None,
                    "motivo_cambio": None,
                    "expected_previous_id": None,
                }
            )
            confirmed_fields_this_turn.add(campo)
            # AD-08: si había una duda abierta para este campo, resolverla SOLO con el valor guardado
            # o marcarla como tocada/invalidada para que paso 3 jamás la resuelva con otro valor.
            for d in doubts:
                if d.estado == "pendiente" and d.campo == campo and d.finalidad == finalidad:
                    if fact.tipo == "rectificacion" or any(
                        norm_value(c.valor) == norm_value(fact.valor) for c in d.candidatos
                    ):
                        resolution = DoubtResolution(
                            valor=fact.valor.strip(),
                            origen="texto_explicito",
                            mencion_original=d.candidatos,
                            pregunta_mostrada=d.pregunta,
                            seleccion_turn_id=turn_id,
                            seleccion_message_id=msg_id,
                            seleccion_cita=fact.cita,
                        )
                        d.estado = "resuelta"
                        d.actualizada_en_turn_id = turn_id
                        d.resolucion = resolution
                        confirmed_facts[-1]["origen_resolucion"] = "texto_explicito"
                        confirmed_facts[-1]["doubt_id"] = d.id
                        confirmed_facts[-1]["evidence_chain"] = _build_evidence_chain(d, resolution)
                        resolved_fields.add(campo)
                    else:
                        # Valor distinto que no coincide con candidatos previos: anular resolución posicional.
                        d.estado = "descartada"
                        d.actualizada_en_turn_id = turn_id
                    touched_doubt_ids.add(d.id)
            continue

        if norm_value(old["field_value"]) == norm_value(fact.valor):
            omitted.append(
                {
                    "tipo": "dato",
                    "campo": campo,
                    "cita": fact.cita,
                    "motivo": "Mismo valor ya guardado en la ficha.",
                }
            )
            continue

        # Valor distinto al existente: Caso E (rectificación con evidencia léxica) vs Caso F (conflicto).
        if _is_verified_rectification(fact, user_text, old_val):
            entry = {
                "campo": campo,
                "valor": fact.valor.strip(),
                "cita": fact.cita,
                "corrige": True,
                "finalidad": finalidad,
                "titular": "titular",
                "origen_resolucion": "rectificacion",
                "doubt_id": None,
                "evidence_chain": None,
                "motivo_cambio": f"Rectificación declarada por el cliente en {msg_id}: {fact.evidencia_cambio.strip()}",
                "expected_previous_id": str(old["id"]),
            }
            confirmed_facts.append(entry)
            confirmed_fields_this_turn.add(campo)
            for d in doubts:
                if d.estado == "pendiente" and d.campo == campo and d.finalidad == finalidad:
                    resolution = DoubtResolution(
                        valor=fact.valor.strip(),
                        origen="rectificacion",
                        mencion_original=d.candidatos,
                        pregunta_mostrada=d.pregunta,
                        seleccion_turn_id=turn_id,
                        seleccion_message_id=msg_id,
                        seleccion_cita=fact.cita,
                    )
                    d.estado = "resuelta"
                    d.actualizada_en_turn_id = turn_id
                    d.resolucion = resolution
                    entry["doubt_id"] = d.id
                    entry["evidence_chain"] = _build_evidence_chain(d, resolution)
                    touched_doubt_ids.add(d.id)
            resolved_fields.add(campo)
        else:
            candidates = [
                DoubtCandidate(
                    valor=old["field_value"],
                    mensaje_id=UUID(str(old["message_id"])),
                    cita=old["quote"],
                    titular="titular",
                ),
                DoubtCandidate(
                    valor=fact.valor.strip(),
                    mensaje_id=msg_id,
                    cita=fact.cita,
                    titular="por_aclarar",
                ),
            ]
            existing_doubt = next(
                (d for d in doubts if d.estado == "pendiente" and d.campo == campo and d.finalidad == finalidad),
                None,
            )
            if existing_doubt:
                merged = _dedupe_candidates(existing_doubt.candidatos + candidates)
                grew = len(merged) > len(existing_doubt.candidatos)
                existing_doubt.candidatos = merged
                existing_doubt.valor_previo = old_val
                existing_doubt.version_previa_id = old_id
                existing_doubt.actualizada_en_turn_id = turn_id
                question = _match_question(
                    turn_id, campo, finalidad, "conflicto_con_ficha", merged, reply_msg, valor_previo=old_val
                )
                if grew or question.origen == "respuesta" or existing_doubt.pregunta is None:
                    existing_doubt.pregunta = question
                    if question.opciones:
                        existing_doubt.pregunta_opciones = question
                touched_doubt_ids.add(existing_doubt.id)
            else:
                question = _match_question(
                    turn_id, campo, finalidad, "conflicto_con_ficha", candidates, reply_msg, valor_previo=old_val
                )
                doubt_id = _stable_id("duda", str(turn_id), campo, finalidad, "conflicto", norm_value(fact.valor))
                doubts.append(
                    FieldDoubt(
                        id=doubt_id,
                        campo=campo,
                        finalidad=finalidad,
                        titular="por_aclarar",
                        estado="pendiente",
                        motivo="conflicto_con_ficha",
                        valor_previo=old_val,
                        version_previa_id=old_id,
                        candidatos=candidates,
                        pregunta=question,
                        pregunta_opciones=question if question.opciones else None,
                        creada_en_turn_id=turn_id,
                        actualizada_en_turn_id=turn_id,
                    )
                )
                touched_doubt_ids.add(doubt_id)
            pending_messages.append(
                f"Confirmar {FIELD_LABELS.get(campo, campo)}: mantener «{old_val}» o cambiar a «{fact.valor.strip()}»"
            )
            omitted.append(
                {
                    "tipo": "dato",
                    "campo": campo,
                    "cita": fact.cita,
                    "motivo": "Sin rectificación inequívoca. Se conserva el valor anterior y se deja pendiente de aclaración.",
                }
            )

    # 3. Intentar resolver dudas previas no tocadas en el paso 2 (Casos B, C, D, L).
    pending_snapshot = [d for d in doubts if d.estado == "pendiente" and d.id not in touched_doubt_ids]
    for doubt in doubts:
        if doubt.estado != "pendiente" or doubt.id in touched_doubt_ids:
            continue
        if doubt.campo in resolved_fields or doubt.campo in confirmed_fields_this_turn:
            continue
        res = _find_matching_resolution(doubt, pending_snapshot, resolutions)
        if res and res.accion != "aplazar" and res.cita.strip() and res.cita not in user_text:
            refs = [r["id"] for r in prior_user_msgs if res.cita in r["raw_text"]]
            if refs:
                omitted.append({
                    "tipo": "duda", "campo": doubt.campo, "cita": res.cita,
                    "mensajes": refs,
                    "motivo": "Cita de un turno anterior. La duda sigue pendiente.",
                })
                res = None
        if not res or res.accion == "aplazar":
            pending_messages.append(
                f"Pendiente aclarar {FIELD_LABELS.get(doubt.campo, doubt.campo)}: "
                f"{format_options([c.valor for c in doubt.candidatos])}"
            )
            continue

        if not res.cita.strip() or res.cita not in user_text:
            raise ValueError("Cita de resolución sin respaldo literal del cliente")

        if res.accion == "elegir_opcion":
            # AD-15: si hubo reformulación, usar `pregunta_opciones` solo si la pregunta actual sigue vigente.
            question = doubt.pregunta if (doubt.pregunta and doubt.pregunta.opciones) else doubt.pregunta_opciones
            if not question or not question.shown_at or not question.opciones:
                omitted.append(
                    {
                        "tipo": "duda",
                        "campo": doubt.campo,
                        "motivo": "No existe pregunta mostrada con opciones ordenadas para resolver por posición.",
                    }
                )
                pending_messages.append(
                    f"Pendiente aclarar {FIELD_LABELS.get(doubt.campo, doubt.campo)}: falta pregunta mostrada"
                )
                continue
            if res.posicion is None or not (1 <= res.posicion <= len(question.opciones)):
                omitted.append(
                    {
                        "tipo": "duda",
                        "campo": doubt.campo,
                        "motivo": "Posición elegida fuera del rango de opciones mostradas.",
                    }
                )
                pending_messages.append(
                    f"Pendiente aclarar {FIELD_LABELS.get(doubt.campo, doubt.campo)}: selección inválida"
                )
                continue

            # AD-04: control de concurrencia optimista: si cambió la ficha, invalidar pregunta vieja.
            old = current_dossier.get(doubt.campo)
            current_prev_id = old["id"] if old else None
            if not _same_uuid(current_prev_id, doubt.version_previa_id):
                _invalidate_doubt_for_external_change(doubt, old, turn_id, reply_msg)
                omitted.append(
                    {
                        "tipo": "duda",
                        "campo": doubt.campo,
                        "motivo": "La ficha cambió después de la pregunta. Se invalidaron las opciones anteriores y se solicita nueva confirmación.",
                    }
                )
                pending_messages.append(
                    f"Confirmar {FIELD_LABELS.get(doubt.campo, doubt.campo)}: el dato cambió tras la pregunta"
                )
                continue

            chosen = question.opciones[res.posicion - 1]
            if not any(norm_value(c.valor) == norm_value(chosen) for c in doubt.candidatos):
                raise ValueError("Opción mostrada sin candidato respaldado")

            resolution = DoubtResolution(
                valor=chosen,
                origen="posicion",
                posicion=res.posicion,
                mencion_original=doubt.candidatos,
                pregunta_mostrada=question,
                seleccion_turn_id=turn_id,
                seleccion_message_id=msg_id,
                seleccion_cita=res.cita,
            )
            doubt.estado = "resuelta"
            doubt.resolucion = resolution
            doubt.actualizada_en_turn_id = turn_id
            confirmed_facts.append(
                {
                    "campo": doubt.campo,
                    "valor": chosen,
                    "cita": res.cita,
                    "corrige": bool(old),
                    "finalidad": doubt.finalidad,
                    "titular": "titular",
                    "origen_resolucion": "posicion",
                    "doubt_id": doubt.id,
                    "evidence_chain": _build_evidence_chain(doubt, resolution),
                    "motivo_cambio": (
                        f"Selección por posición ({res.posicion}) sobre duda {doubt.id} "
                        f"en pregunta {question.id} (msg {msg_id})"
                    ),
                    "expected_previous_id": str(doubt.version_previa_id) if doubt.version_previa_id else None,
                }
            )
            confirmed_fields_this_turn.add(doubt.campo)
            continue

        if res.accion == "escribir_valor":
            val = (res.valor or "").strip()
            # AD-10: normalizar con _contains_whole_value (case-insensitive, límites de palabra).
            if not val or not _contains_whole_value(res.cita, val):
                incident = {
                    "codigo": "EXTRACCION_SIN_RESPALDO",
                    "tipo": "duda",
                    "campo": doubt.campo,
                    "cita": res.cita,
                    "motivo": "Valor explícito de resolución sin respaldo literal completo.",
                }
                incidents.append(incident)
                omitted.append(incident)
                pending_messages.append(f"Pendiente aclarar {FIELD_LABELS.get(doubt.campo, doubt.campo)}")
                continue
            old = current_dossier.get(doubt.campo)
            current_prev_id = old["id"] if old else None
            if not _same_uuid(current_prev_id, doubt.version_previa_id):
                _invalidate_doubt_for_external_change(doubt, old, turn_id, reply_msg)
                pending_messages.append(
                    f"Confirmar {FIELD_LABELS.get(doubt.campo, doubt.campo)}: el dato cambió tras la pregunta"
                )
                continue
            resolution = DoubtResolution(
                valor=val,
                origen="texto_explicito",
                mencion_original=doubt.candidatos,
                pregunta_mostrada=doubt.pregunta,
                seleccion_turn_id=turn_id,
                seleccion_message_id=msg_id,
                seleccion_cita=res.cita,
            )
            doubt.estado = "resuelta"
            doubt.resolucion = resolution
            doubt.actualizada_en_turn_id = turn_id
            confirmed_facts.append(
                {
                    "campo": doubt.campo,
                    "valor": val,
                    "cita": res.cita,
                    "corrige": bool(old),
                    "finalidad": doubt.finalidad,
                    "titular": "titular",
                    "origen_resolucion": "texto_explicito",
                    "doubt_id": doubt.id,
                    "evidence_chain": _build_evidence_chain(doubt, resolution),
                    "motivo_cambio": f"Valor exacto confirmado sobre duda {doubt.id} (msg {msg_id})",
                    "expected_previous_id": str(doubt.version_previa_id) if doubt.version_previa_id else None,
                }
            )
            confirmed_fields_this_turn.add(doubt.campo)
            continue

        if res.accion == "ambiguo":
            # AD-15: preservar `pregunta_opciones` al reformular por primera vez.
            current_ref = doubt.pregunta.reformulaciones if doubt.pregunta else 0
            doubt.actualizada_en_turn_id = turn_id
            if current_ref < 1:
                if doubt.pregunta and doubt.pregunta.opciones and not doubt.pregunta_opciones:
                    doubt.pregunta_opciones = doubt.pregunta
                doubt.pregunta = build_reformulation_question(turn_id, doubt.id, reply_msg, current_ref + 1)
                pending_messages.append(
                    f"Reformulación única para aclarar {FIELD_LABELS.get(doubt.campo, doubt.campo)}"
                )
            else:
                omitted.append(
                    {
                        "tipo": "duda",
                        "campo": doubt.campo,
                        "motivo": "Respuesta sigue siendo ambigua tras una reformulación. Se mantiene abierta sin repetir.",
                    }
                )
                pending_messages.append(
                    f"Pendiente aclarar {FIELD_LABELS.get(doubt.campo, doubt.campo)} (sin repetir pregunta)"
                )

    return {
        "confirmed_facts": confirmed_facts,
        "doubts": [d.model_dump(mode="json") for d in doubts],
        "omitted": omitted,
        "incidents": incidents,
        "pending_messages": pending_messages,
    }
