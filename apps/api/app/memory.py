"""Bibliotecario del widget local. Cada lectura abre una transacción con alcance propio."""
import os
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

from anyio import from_thread
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder as encode
from psycopg.types.json import Jsonb

from app import jev
from app.config import get_settings
from app.contracts import get_contract_book, seal_write_request, iso_utc
from app.memory_contracts import Context, Evidence, Message, Report


def now():
    return datetime.now(timezone.utc)


def book():
    return get_contract_book(str(get_settings().contracts_dir))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate(scope, t, intent, payload, witness=None):
    data = dict(contract_version="0.1.0", request_id=uuid4(), request_hash="0"*64,
                trusted_scope=dict(company_id=scope.company_id, product_id=scope.product_id,
                    actor_role="BOT_PUBLICO", channel_type="WIDGET_LOCAL" if os.getenv("APP_ENV") == "local" else "CHANNEL_ADAPTER",
                    input_connection_id=scope.input_connection_id),
                trace_meta=dict(trace_id=t["trace_id"], parent_span_id=None,
                    conversation_id=t["conversation_id"], message_id=t.get("message_id"),
                    emitted_at=iso_utc(now())), intent=intent, payload=payload, correction_witness=witness)
    book().validate("write_request", seal_write_request(encode(data)))


LIBRARY = "UNICA"


def commercial_library():
    """Única fuente de orientación. Los hechos del producto siguen en la FAQ."""
    path = get_settings().knowledge_file.with_name("biblioteca-comercial.json")
    data = json.loads(path.read_text("utf8"))
    require(data["version"] == LIBRARY and data["producto"] == "ActivaQR — Contacto Digital",
            "Biblioteca comercial incompatible")
    return data


def commercial_guidance(data, sources, action):
    # Solo se recuperan temas vinculados a fragmentos públicos efectivamente disponibles.
    ids = {s["faq_id"] for s in sources if s.get("fragmento")}
    topics = [t for t in data["temas"] if ids.intersection(t["faq"])]
    if action in ("esperar", "avanzar"):
        topics = []
    selected = {t["id"] for t in topics}
    # Nunca reenviar transcripciones ni metadatos de personas.
    examples = [e["aprendizaje_anonimizado"] for e in data["experiencias"]
                if e.get("estado") == "validada" and selected.intersection(e["temas"])]
    return dict(version=LIBRARY, temas=topics, criterios=data["criterios"],
                experiencias=examples[:1], orientacion=data["orientacion"])


def bind(scope):
    return scope.company_id, scope.product_id


def owner(db, token, cid=None):
    if not token:
        raise HTTPException(403, "Falta la identidad local.")
    row = db.execute("SELECT contact_id FROM contact_identity WHERE token_hash=%s",
                     (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
    if not row:
        raise HTTPException(403, "Identidad local desconocida.")
    contact = row["contact_id"]
    if cid and not db.execute("SELECT 1 FROM conversation WHERE id=%s AND contact_id=%s",
                              (cid, contact)).fetchone():
        raise HTTPException(404, "Esta conversación no pertenece a la sesión.")
    return contact


def start(db, scope, token, fresh, library=None, *, conversation_id=None):
    if fresh:
        contact = uuid4()
        db.execute("INSERT INTO contact(company_id,id) VALUES (%s,%s)", (scope.company_id, contact))
        db.execute("INSERT INTO contact_identity(company_id,contact_id,token_hash) VALUES (%s,%s,%s)",
                   (scope.company_id,contact,hashlib.sha256(token.encode()).hexdigest()))
    else:
        contact = owner(db, token)
    return create_conversation(db, scope, contact, conversation_id or uuid4(), library)


def create_conversation(db, scope, contact, cid, library=None):
    validate(scope, dict(trace_id=uuid4(),conversation_id=cid), "create_conversation", dict(contact_id=contact))
    db.execute("""INSERT INTO conversation(company_id,product_id,id,contact_id,library_version)
                  VALUES (%s,%s,%s,%s,%s)""", (*bind(scope),cid,contact,library))
    return cid


def message(db, scope, t, role, raw, mid):
    require(raw.strip() and "\x00" not in raw, "Texto no almacenable")
    validate(scope, dict(t,message_id=mid), "append_conversation_turn",
             dict(conversation_id=t["conversation_id"],client_turn_id=str(t["id"]),role=role,raw_text=raw))
    db.execute("""INSERT INTO conversation_message(company_id,product_id,turn_id,id,role,raw_text)
               VALUES (%s,%s,%s,%s,%s,%s)""", (*bind(scope),t["id"],mid,role,raw))


def register(db, scope, cid, item, *, attribution_id=None):
    from app.main import _insert_input_event
    db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",("register:"+str(cid),))
    existing = db.execute("""SELECT t.id,m.raw_text FROM conversation_turn t JOIN conversation_message m
        ON m.turn_id=t.id AND m.role='user' WHERE conversation_id=%s AND request_id=%s""",
        (cid,item.request_id)).fetchone()
    if existing:
        if existing["raw_text"] != item.text:
            raise HTTPException(409,"El identificador ya corresponde a otro texto.")
        return existing["id"]
    prior = db.execute("SELECT * FROM conversation_turn WHERE conversation_id=%s ORDER BY ordinal DESC LIMIT 1",
                       (cid,)).fetchone()
    if prior and prior["state"] != "closed":
        raise HTTPException(409,"Hay un turno pendiente. Retómalo antes de continuar.")
    tid,mid,trace,event = uuid4(),uuid4(),uuid4(),uuid4()
    _insert_input_event(db,scope,input_event_id=event,conversation_id=cid,message_id=mid,trace_id=trace,
                        received_at=now(),client_timezone="America/Bogota",locale="es",input_kind="integrated_text", attribution_id=attribution_id)
    db.execute("""INSERT INTO conversation_turn(company_id,product_id,id,conversation_id,request_id,
        trace_id,input_event_id,ordinal,previous_id,state) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'processing')""",
        (*bind(scope),tid,cid,item.request_id,trace,event,prior["ordinal"]+1 if prior else 1,prior["id"] if prior else None))
    message(db,scope,dict(id=tid,conversation_id=cid,trace_id=trace),"user",item.text,mid)
    return tid


def get_turn(db,cid,tid):
    t = db.execute("""SELECT t.*, m.id message_id, m.raw_text, c.contact_id,c.library_version FROM conversation_turn t
        JOIN conversation_message m ON m.turn_id=t.id AND m.role='user'
        JOIN conversation c ON c.id=t.conversation_id WHERE t.id=%s AND c.id=%s""",(tid,cid)).fetchone()
    if not t:
        raise HTTPException(404,"Turno desconocido.")
    return t


def transcript(db,cid):
    rows = db.execute("""SELECT m.id,m.turn_id,m.role,m.raw_text,m.created_at,t.ordinal,d.created_at shown_at
        FROM conversation_message m JOIN conversation_turn t ON t.id=m.turn_id
        LEFT JOIN message_display d ON d.message_id=m.id
        WHERE t.conversation_id=%s ORDER BY t.ordinal,m.role DESC""",(cid,))
    return [Message(**row).model_dump(mode="json") for row in rows]


def dossier(db,contact,cid):
    # Each comparison has its own history. Ordinary chats keep the shared product dossier.
    # AD-05: desempate determinista por ordinal y UUID descendente + metadatos de evidencia CRM.
    rows = db.execute("""SELECT DISTINCT ON(p.field_key)
            p.id,p.field_key,p.field_value,p.quote,p.message_id,p.turn_id,
            p.finalidad,p.titular,p.origen_resolucion,p.doubt_id,p.evidence_chain
        FROM product_dossier p JOIN conversation_turn t ON t.id=p.turn_id
        JOIN conversation origin ON origin.id=t.conversation_id
        JOIN conversation current_chat ON current_chat.id=%s AND current_chat.contact_id=p.contact_id
        WHERE p.contact_id=%s AND (origin.id=current_chat.id OR
            (origin.library_version IS NULL AND current_chat.library_version IS NULL))
        ORDER BY p.field_key,p.created_at DESC,t.ordinal DESC,p.id DESC""",(cid,contact))
    return {r["field_key"]:encode(r) for r in rows}


def tags(db,cid):
    return db.execute("""SELECT f.id,f.message_id,f.turn_id,f.label,f.quote,t.ordinal FROM extracted_fact f
        JOIN conversation_turn t ON t.id=f.turn_id WHERE t.conversation_id=%s ORDER BY t.ordinal,f.created_at""",
        (cid,)).fetchall()


def previous_offer(t):
    """Solo la propuesta del turno cerrado anterior de este hilo, nunca etiquetas."""
    with jev.tx() as (db, _):
        row = db.execute("""SELECT e.detail FROM turn_evidence e
            JOIN conversation_turn t ON t.id=e.turn_id
            WHERE t.id=%s AND t.conversation_id=%s AND t.state='closed'
            AND e.stage='razonador' AND e.status='succeeded'
            ORDER BY e.seq DESC LIMIT 1""", (t["previous_id"], t["conversation_id"])).fetchone()
    items = row["detail"]["producido"]["salida"].get("seguimientos", []) if row else []
    return items[0] if len(items)==1 and items[0]["intencion"]=="ofrecer" else None


def shown_clarifications(db, cid):
    """Devuelve {aclaracion_id: created_at} de aclaraciones tardías ya confirmadas en pantalla."""
    rows = db.execute("""SELECT e.detail->'producido'->>'aclaracion_id' AS aid, e.created_at
        FROM turn_evidence e JOIN conversation_turn t ON t.id=e.turn_id
        WHERE t.conversation_id=%s AND e.stage='aclaracion_mostrada' AND e.status='succeeded'
        ORDER BY e.seq""", (cid,)).fetchall()
    result = {}
    for row in rows:
        if row["aid"] and row["aid"] not in result:
            result[row["aid"]] = row["created_at"]
    return result


def enrich_doubts(doubts, shown_map):
    """Completa `pregunta.shown_at` y `pregunta_opciones.shown_at` desde `turn_evidence`."""
    out = []
    for raw in doubts or []:
        d = raw.model_dump(mode="json") if hasattr(raw, "model_dump") else dict(raw)
        for key in ("pregunta", "pregunta_opciones"):
            q = d.get(key)
            if isinstance(q, dict) and q.get("origen") == "tardia" and not q.get("shown_at"):
                ts = shown_map.get(q.get("id"))
                if ts:
                    q = dict(q, shown_at=ts.isoformat() if hasattr(ts, "isoformat") else ts)
                    d[key] = q
        out.append(d)
    return out


def active_clarifications(db, cid):
    """Proyecta aclaraciones tardías cronológicamente (activas y ya mostradas en el hilo, AD-14).

    Conserva en historial las aclaraciones tardías que ya fueron confirmadas en pantalla
    (`turn_evidence` `aclaracion_mostrada`), aunque la duda haya pasado a `resuelta` o se haya
    reformulado, para que al recargar el navegador no desaparezca la pregunta mostrada.
    """
    shown_map = shown_clarifications(db, cid)
    shown_rows = db.execute("""SELECT e.turn_id, t.ordinal, e.created_at,
            e.detail->'producido'->>'aclaracion_id' AS aid,
            e.detail->'producido'->>'texto' AS texto
        FROM turn_evidence e
        JOIN conversation_turn t ON t.id=e.turn_id
        WHERE t.conversation_id=%s AND e.stage='aclaracion_mostrada' AND e.status='succeeded'
        ORDER BY t.ordinal, e.seq""", (cid,)).fetchall()
    by_id = {}
    for srow in shown_rows:
        aid = srow["aid"]
        if aid and aid not in by_id:
            by_id[aid] = {
                "duda_id": None,
                "aclaracion_id": aid,
                "turn_id": srow["turn_id"],
                "turn_ordinal": srow["ordinal"],
                "campo": None,
                "texto": srow["texto"],
                "opciones": [],
                "shown_at": srow["created_at"],
                "estado": "mostrada_historica",
            }
    row = db.execute("""SELECT c.turn_id, t.ordinal, c.report FROM conversation_context c
        JOIN conversation_turn t ON t.id=c.turn_id AND t.state='closed'
        WHERE t.conversation_id=%s ORDER BY t.ordinal DESC LIMIT 1""", (cid,)).fetchone()
    if row:
        doubts = enrich_doubts(row["report"].get("dudas", []), shown_map)
        for d in doubts:
            for key in ("pregunta", "pregunta_opciones"):
                q = d.get(key)
                if not isinstance(q, dict) or q.get("origen") != "tardia":
                    continue
                aid = q["id"]
                if aid in by_id:
                    by_id[aid]["duda_id"] = d["id"]
                    by_id[aid]["campo"] = d["campo"]
                    by_id[aid]["opciones"] = q.get("opciones", [])
                    by_id[aid]["estado"] = d.get("estado", "pendiente")
                elif d.get("estado") == "pendiente" and key == "pregunta":
                    by_id[aid] = {
                        "duda_id": d["id"],
                        "aclaracion_id": aid,
                        "turn_id": q["turn_id"],
                        "turn_ordinal": row["ordinal"],
                        "campo": d["campo"],
                        "texto": q["texto"],
                        "opciones": q.get("opciones", []),
                        "shown_at": q.get("shown_at"),
                        "estado": "pendiente",
                    }
    items = list(by_id.values())
    items.sort(key=lambda x: (x["turn_ordinal"] or 0, x["aclaracion_id"]))
    return items


def confirm_clarification_display(db, scope, cid, tid, aclaracion_id, text):
    """Registra una única vez (append-only) que una aclaración tardía se mostró en pantalla (AD-11).

    La publicación SSE se realiza DESPUÉS del COMMIT por el caller (nunca dentro de `jev.tx()`).
    """
    db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"clarif:{cid}:{aclaracion_id}",))
    existing = db.execute("""SELECT e.turn_id, e.created_at, e.detail->'producido'->>'texto' AS texto
        FROM turn_evidence e
        JOIN conversation_turn t ON t.id=e.turn_id
        WHERE t.conversation_id=%s AND e.stage='aclaracion_mostrada' AND e.status='succeeded'
        AND e.detail->'producido'->>'aclaracion_id'=%s ORDER BY e.seq LIMIT 1""",
        (cid, aclaracion_id)).fetchone()
    if existing:
        require(str(existing["turn_id"]) == str(tid) and existing["texto"] == text,
                "La aclaración confirmada no coincide con la ya registrada")
        return {"aclaracion_id": aclaracion_id, "shown_at": existing["created_at"],
                "duplicada": True, "_notify": False}
    latest = db.execute("""SELECT t.id, t.ordinal, t.state, t.trace_id, t.input_event_id,
            m.id AS message_id, c.report
        FROM conversation_turn t
        JOIN conversation_context c ON c.turn_id=t.id
        JOIN conversation_message m ON m.turn_id=t.id AND m.role='user'
        WHERE t.conversation_id=%s ORDER BY t.ordinal DESC LIMIT 1""", (cid,)).fetchone()
    require(latest and latest["state"] == "closed",
            "Solo se confirman aclaraciones sobre el último turno cerrado")
    require(str(latest["id"]) == str(tid),
            "La aclaración ya no pertenece al turno vigente")
    target = None
    for d in latest["report"].get("dudas", []):
        if d.get("estado") != "pendiente":
            continue
        q = d.get("pregunta")
        if (isinstance(q, dict) and q.get("id") == aclaracion_id
                and q.get("origen") == "tardia" and str(q.get("turn_id")) == str(tid)):
            target = q
            break
    require(target is not None, "Aclaración tardía no vigente o ya resuelta")
    require(target.get("texto") == text, "La aclaración en pantalla difiere de la registrada")
    stamp = now()
    event = uuid4()
    detail = Evidence(
        disponible={"turno": str(tid), "aclaracion_id": aclaracion_id},
        recibido={"aclaracion_id": aclaracion_id, "text": text},
        producido={"aclaracion_id": aclaracion_id, "texto": text,
                   "confirmacion": "Mostrada en el widget. Lectura humana sin comprobar."},
        guardado={"aclaracion_id": aclaracion_id},
        recuperado={},
    ).model_dump(mode="json")
    from app.main import _trace_request, _insert_execution_trace
    req = _trace_request(
        scope, trace_id=latest["trace_id"], parent_span_id=None,
        conversation_id=cid, message_id=latest["message_id"], event_id=event,
        component="memory_aclaracion_mostrada", event_type="memory.succeeded", trace_status="succeeded",
        started_at=stamp, ended_at=stamp, duration_ms=0,
        safe_summary=f"Turno {latest['ordinal']} · aclaracion_mostrada · succeeded",
    )
    book().validate("write_request", req)
    _insert_execution_trace(db, scope, req, execution_trace_id=uuid4(), input_event_id=latest["input_event_id"])
    db.execute("""INSERT INTO turn_evidence(company_id,product_id,turn_id,event_id,stage,status,detail)
        VALUES (%s,%s,%s,%s,'aclaracion_mostrada','succeeded',%s)""",
        (*bind(scope), tid, event, Jsonb(detail)))
    return {"aclaracion_id": aclaracion_id, "shown_at": stamp, "duplicada": False, "_notify": True}


def notify_memory_updated():
    """Publicar SSE SIEMPRE fuera de `with jev.tx()` (post-COMMIT)."""
    from app.main import broker
    from_thread.run(broker.publish, dict(event="memory", data={"updated": True}))


def previous(t):
    with jev.tx() as (db,_):
        cid = t["conversation_id"]
        report = None
        if t["previous_id"]:
            row = db.execute("""SELECT c.report,m.id,m.raw_text FROM conversation_context c
                JOIN conversation_turn t ON t.id=c.turn_id AND t.state='closed'
                JOIN conversation_message m ON m.turn_id=t.id AND m.role='assistant'
                JOIN message_display d ON d.message_id=m.id AND d.turn_id=t.id
                WHERE t.id=%s AND t.conversation_id=%s""",(t["previous_id"],cid)).fetchone()
            require(row,"Falta el cierre anterior")
            raw_report = dict(row["report"])
            if raw_report.get("dudas"):
                raw_report["dudas"] = enrich_doubts(raw_report["dudas"], shown_clarifications(db, cid))
            report = Report(**raw_report)
            require(report.version==t["ordinal"]-1 and report.ultima_respuesta.id==row["id"]
                    and report.ultima_respuesta.raw_text==row["raw_text"],"El informe difiere del original")
        return Context(status="OK" if report else "EMPTY", report=report,
                       ficha=dossier(db,t["contact_id"],cid),etiquetas=tags(db,cid)).model_dump(mode="json")


def email_choice(db, cid, fields):
    email = fields.get("correo")
    if not email or email.get("titular") != "titular":
        return None
    row = db.execute("""SELECT publish FROM card_email_choice
                        WHERE conversation_id=%s AND dossier_id=%s""",
                     (cid, email["id"])).fetchone()
    return dict(id=email["id"], address=email["field_value"],
                publish=row["publish"] if row else None)


def choose_email(db, scope, cid, contact, field_id, publish):
    db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("register:"+str(cid),))
    choice = email_choice(db, cid, dossier(db, contact, cid))
    if not choice or str(choice["id"]) != str(field_id):
        raise HTTPException(409, "El correo cambió. Revisa la dirección actual.")
    db.execute("""INSERT INTO card_email_choice(company_id, product_id, conversation_id, dossier_id, publish)
                  VALUES (%s,%s,%s,%s,%s)
                  ON CONFLICT(company_id, product_id, conversation_id, dossier_id)
                  DO UPDATE SET publish=EXCLUDED.publish, chosen_at=now()""",
               (*bind(scope), cid, field_id, publish))


def require_public_email(db, cid, fields, address):
    # ActivaQR usa el mismo email para la entrega y el campo EMAIL de la vCard.
    choice = email_choice(db, cid, fields)
    if not choice or choice["publish"] is None or choice["address"] != address:
        raise HTTPException(409, "Confirma en el chat si quieres mostrar este correo en tu tarjeta.")
    if not choice["publish"]:
        raise HTTPException(409, "Tu correo sigue oculto. Para continuar sin publicarlo necesitamos separar el correo de entrega del de la tarjeta. No se inició el pago.")


CARD_EXTRAS = (
    "bio", "productos_servicios", "etiquetas", "google_business", "instagram",
    "facebook", "linkedin", "tiktok", "youtube", "x", "menu_digital", "foto_url",
)


def card_extras(fields):
    """Solo datos guardados por el servidor para la tarjeta del titular."""
    return {key: entry["field_value"] for key in CARD_EXTRAS
            if (entry := fields.get(key)) and entry.get("titular") == "titular"
            and entry.get("finalidad") == "tarjeta" and entry.get("field_value")}


def save_photo_field(db, scope, cid, tid, mid, contact_id, url):
    """Guarda `foto_url` verificada por el servidor en product_dossier con testigo si cambia."""
    fields = dossier(db, contact_id, cid)
    old = fields.get("foto_url")
    if old and old["field_value"] == url:
        return old["id"]
    record = uuid4()
    witness = None
    if old:
        witness = dict(
            contract_version="0.1.0",
            witness_id=str(uuid4()),
            entity_key="product_dossier",
            record_id=old["id"],
            motivo=f"Actualización de foto/logo verificada en servidor (msg {mid})",
            field_changes=[dict(field_name="foto_url", previous=typed(old["field_value"]), next=typed(url))],
            authorized_role="BOT_PUBLICO",
            recorded_at=iso_utc(now()),
        )
        book().validate("correction_witness", witness)
    t_stub = dict(id=tid, conversation_id=cid, trace_id=uuid4(), message_id=mid)
    validate(
        scope, t_stub, "create_or_update_product_dossier",
        dict(contact_id=contact_id, is_update=bool(old),
             dossier_fields=[dict(key="foto_url", typed_value=typed(url))]),
        witness,
    )
    db.execute("""INSERT INTO product_dossier(
            company_id,product_id,turn_id,id,contact_id,message_id,
            field_key,field_value,quote,finalidad,titular,origen_resolucion,doubt_id,evidence_chain)
        VALUES (%s,%s,%s,%s,%s,%s,'foto_url',%s,%s,'tarjeta','titular','literal',NULL,NULL)""",
        (*bind(scope), tid, record, contact_id, mid, url, url))
    if witness:
        db.execute("""INSERT INTO correction_witness(company_id,product_id,turn_id,id,previous_id,next_id,
            reason,witness) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (*bind(scope), tid, witness["witness_id"], old["id"], record, witness["motivo"], Jsonb(witness)))
    return record


def emit(t, stage, status, available=None, received=None, result=None, saved=None, read=None, began=None):
    from app.main import _trace_request, _insert_execution_trace, broker
    end = now()
    began = began or end
    event = uuid4()
    detail = Evidence(disponible=available or {},recibido=received or {},producido=result or {},
                      guardado=saved or {},recuperado=read or {}).model_dump(mode="json")
    with jev.tx() as (db,scope):
        req = _trace_request(scope,trace_id=t["trace_id"],parent_span_id=None,
            conversation_id=t["conversation_id"],message_id=t["message_id"],event_id=event,
            component="memory_"+stage,event_type="memory."+status,trace_status=status,
            started_at=began,ended_at=end,duration_ms=int((end-began).total_seconds()*1000),
            safe_summary=f"Turno {t['ordinal']} · {stage} · {status}")
        book().validate("write_request",req)
        _insert_execution_trace(db,scope,req,execution_trace_id=uuid4(),input_event_id=t["input_event_id"])
        db.execute("""INSERT INTO turn_evidence(company_id,product_id,turn_id,event_id,stage,status,detail)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""",(*bind(scope),t["id"],event,stage,status,Jsonb(detail)))
    from_thread.run(broker.publish,dict(event="memory",data={"updated":True}))


def typed(value):
    return dict(value_type="TEXT",value=value)


def _reopen_doubt_on_race(doubts, doubt_id, campo, old, turn_id):
    """AD-04: invalida pregunta vieja y añade el nuevo valor de la ficha a candidatos."""
    from app.field_clarification import build_late_question, norm_value
    for d in doubts:
        if d.get("estado") != "resuelta":
            continue
        if (doubt_id and d.get("id") != doubt_id) or (not doubt_id and d.get("campo") != campo):
            continue
        d["estado"] = "pendiente"
        d["motivo"] = "conflicto_con_ficha"
        d["resolucion"] = None
        d["valor_previo"] = old["field_value"] if old else None
        d["version_previa_id"] = str(old["id"]) if old else None
        cands = list(d.get("candidatos") or [])
        if old and norm_value(old["field_value"]) not in {norm_value(c["valor"]) for c in cands}:
            cands.insert(0, {
                "valor": old["field_value"],
                "mensaje_id": str(old["message_id"]),
                "cita": old["quote"],
                "titular": "titular",
            })
        d["candidatos"] = cands
        values = [c["valor"] for c in cands]
        q = build_late_question(turn_id, d["campo"], d.get("finalidad", "tarjeta"),
                                "conflicto_con_ficha", values,
                                valor_previo=old["field_value"] if old else None)
        d["pregunta"] = q.model_dump(mode="json")
        d["pregunta_opciones"] = None
        d["actualizada_en_turn_id"] = str(turn_id)


def save(t, summary, messages, *, evaluated=None):
    user,reply = messages[-2:]
    require(user["id"]==str(t["message_id"]) and reply["shown_at"],"Falta la confirmación visible")
    originals = {m["id"]:m["raw_text"] for m in messages}
    require(any(str(c.mensaje)==user["id"] for c in summary.citas),"Falta la cita actual")
    for c in summary.citas:
        require(c.texto.strip() and c.texto in originals.get(str(c.mensaje),""),"Cita no encontrada")
    doubts = list((evaluated or {}).get("doubts") or [])
    incidents = list((evaluated or {}).get("incidents") or [])
    confirmed_entries = (evaluated or {}).get("confirmed_facts")
    if confirmed_entries is None:
        confirmed_entries = [
            dict(
                campo=f.campo, valor=f.valor, cita=f.cita, corrige=f.corrige,
                finalidad=f.finalidad, titular=f.titular, origen_resolucion="literal",
                doubt_id=None, evidence_chain=None, motivo_cambio=None, expected_previous_id=None,
            )
            for f in summary.datos
        ]
    saved = dict(conversation_context=None,extracted_fact=[],product_dossier=[],correction_witness=[],
                 omitidos=list((evaluated or {}).get("omitted") or []),dudas=doubts,incidentes=incidents)
    race_pending = []
    with jev.tx() as (db,s):
        ids = (*bind(s),t["id"])
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",(str(t["contact_id"]),))
        fields = dossier(db,t["contact_id"],t["conversation_id"])
        for tag in summary.etiquetas:
            require(tag.cita in t["raw_text"] and tag.nombre.strip(),"Etiqueta sin evidencia")
            validate(s,t,"append_extracted_fact",dict(conversation_id=t["conversation_id"],turn_id=t["id"],
                fact_field=dict(key="topic",typed_value=typed(tag.nombre)),source_quote=tag.cita,epistemic_status="tentative"))
            row = db.execute("""INSERT INTO extracted_fact(company_id,product_id,turn_id,id,message_id,label,quote)
                VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id""",
                (*ids,uuid4(),t["message_id"],tag.nombre,tag.cita)).fetchone()
            if row:
                saved["extracted_fact"].append(dict(id=str(row["id"]),**tag.model_dump()))
        require(len({f["campo"] for f in confirmed_entries})==len(confirmed_entries),"Campo duplicado")
        for f in confirmed_entries:
            campo, valor, cita = f["campo"], f["valor"].strip(), f["cita"]
            finalidad = f.get("finalidad", "tarjeta")
            titular = f.get("titular", "titular")
            origen = f.get("origen_resolucion", "literal")
            doubt_id = f.get("doubt_id")
            evidence_chain = f.get("evidence_chain")
            require(cita in t["raw_text"] and valor, "Dato sin cita literal")
            if origen == "posicion":
                linked = next(
                    (d for d in doubts if d.get("id") == doubt_id and d.get("campo") == campo
                     and d.get("finalidad", "tarjeta") == finalidad and d.get("estado") == "resuelta"
                     and (d.get("resolucion") or {}).get("origen") == "posicion"
                     and (d.get("resolucion") or {}).get("valor") == valor
                     and (d.get("resolucion") or {}).get("seleccion_cita") == cita
                     and str((d.get("resolucion") or {}).get("seleccion_message_id")) == str(t["message_id"])
                     and ((d.get("resolucion") or {}).get("pregunta_mostrada") or {}).get("shown_at")),
                    None,
                )
                require(linked is not None and evidence_chain is not None,
                        "Selección por posición sin pregunta mostrada verificada")
                q = linked["resolucion"]["pregunta_mostrada"]
                if q["origen"] == "respuesta":
                    shown_ok = db.execute("SELECT 1 FROM message_display WHERE message_id=%s",
                                          (q["message_id"],)).fetchone()
                else:
                    shown_ok = db.execute("""SELECT 1 FROM turn_evidence e
                        JOIN conversation_turn ct ON ct.id=e.turn_id
                        WHERE ct.conversation_id=%s AND e.stage='aclaracion_mostrada'
                        AND e.status='succeeded' AND e.detail->'producido'->>'aclaracion_id'=%s""",
                        (t["conversation_id"], q["id"])).fetchone()
                require(shown_ok is not None, "Falta constancia en BD de la pregunta mostrada")
            else:
                from app.field_clarification import _contains_whole_value
                require(_contains_whole_value(cita, valor), "Dato sin cita literal")
            old = fields.get(campo)
            expected_prev = f.get("expected_previous_id")
            if origen in ("posicion", "texto_explicito", "rectificacion") and expected_prev is not None:
                if not old or str(old["id"]) != str(expected_prev):
                    _reopen_doubt_on_race(doubts, doubt_id, campo, old, t["id"])
                    race_pending.append(f"Confirmar {campo}: la ficha cambió tras la pregunta")
                    saved["omitidos"].append(campo+" · la ficha cambió tras la pregunta; no se sobrescribe")
                    continue
            if origen == "posicion" and expected_prev is None and old is not None:
                _reopen_doubt_on_race(doubts, doubt_id, campo, old, t["id"])
                race_pending.append(f"Confirmar {campo}: la ficha se llenó tras la pregunta")
                saved["omitidos"].append(campo+" · la ficha se llenó tras la pregunta; no se sobrescribe")
                continue
            if old and (old["field_value"]==valor or not f.get("corrige")):
                saved["omitidos"].append(campo+" · sin cambio o sin rectificación explícita")
                continue
            record = uuid4()
            witness = None
            if old:
                reason = f.get("motivo_cambio") or ("Rectificación declarada por el cliente en "+str(t["message_id"]))
                witness = dict(contract_version="0.1.0",witness_id=str(uuid4()),entity_key="product_dossier",
                    record_id=old["id"],motivo=reason[:300],
                    field_changes=[dict(field_name=campo,previous=typed(old["field_value"]),next=typed(valor))],
                    authorized_role="BOT_PUBLICO",recorded_at=iso_utc(now()))
                book().validate("correction_witness",witness)
            validate(s,t,"create_or_update_product_dossier",dict(contact_id=t["contact_id"],is_update=bool(old),
                     dossier_fields=[dict(key=campo,typed_value=typed(valor))]),witness)
            db.execute("""INSERT INTO product_dossier(
                    company_id,product_id,turn_id,id,contact_id,message_id,
                    field_key,field_value,quote,finalidad,titular,origen_resolucion,doubt_id,evidence_chain)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (*ids,record,t["contact_id"],t["message_id"],campo,valor,cita,
                 finalidad,titular,origen,doubt_id,Jsonb(evidence_chain) if evidence_chain is not None else None))
            saved["product_dossier"].append(dict(
                id=str(record),campo=campo,valor=valor,cita=cita,
                corrige=bool(f.get("corrige")),finalidad=finalidad,titular=titular,
                origen_resolucion=origen,doubt_id=doubt_id,evidence_chain=evidence_chain,
            ))
            if witness:
                db.execute("""INSERT INTO correction_witness(company_id,product_id,turn_id,id,previous_id,next_id,
                    reason,witness) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (*ids,witness["witness_id"],old["id"],record,witness["motivo"],Jsonb(witness)))
                saved["correction_witness"].append(witness)
        base_summary = summary.model_dump(exclude={"etiquetas","datos","resoluciones"})
        pending_extra = [p for p in [*(evaluated or {}).get("pending_messages", []), *race_pending]
                         if p not in base_summary["pendientes"]]
        base_summary["pendientes"] = [*base_summary["pendientes"], *pending_extra]
        report = Report(**base_summary, dudas=doubts, incidentes=incidents,
                        ultimo_cliente=user, ultima_respuesta=reply,
                        version=t["ordinal"]).model_dump(mode="json")
        saved["conversation_context"] = report
        saved["dudas"] = report["dudas"]
        db.execute("""INSERT INTO conversation_context(company_id,product_id,turn_id,version,report)
            VALUES (%s,%s,%s,%s,%s)""",(*ids,t["ordinal"],Jsonb(report)))
        db.execute("UPDATE conversation_turn SET state='saved' WHERE id=%s",(t["id"],))
    return saved
