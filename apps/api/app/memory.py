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
    rows = db.execute("""SELECT DISTINCT ON(p.field_key) p.id,p.field_key,p.field_value,p.quote,p.message_id,p.turn_id
        FROM product_dossier p JOIN conversation_turn t ON t.id=p.turn_id
        JOIN conversation origin ON origin.id=t.conversation_id
        JOIN conversation current_chat ON current_chat.id=%s AND current_chat.contact_id=p.contact_id
        WHERE p.contact_id=%s AND (origin.id=current_chat.id OR
            (origin.library_version IS NULL AND current_chat.library_version IS NULL))
        ORDER BY p.field_key,p.created_at DESC""",(cid,contact))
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
            report = Report(**row["report"])
            require(report.version==t["ordinal"]-1 and report.ultima_respuesta.id==row["id"]
                    and report.ultima_respuesta.raw_text==row["raw_text"],"El informe difiere del original")
        return Context(status="OK" if report else "EMPTY", report=report,
                       ficha=dossier(db,t["contact_id"],cid),etiquetas=tags(db,cid)).model_dump(mode="json")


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


def save(t, summary, messages):
    user,reply = messages[-2:]
    require(user["id"]==str(t["message_id"]) and reply["shown_at"],"Falta la confirmación visible")
    originals = {m["id"]:m["raw_text"] for m in messages}
    require(any(str(c.mensaje)==user["id"] for c in summary.citas),"Falta la cita actual")
    for c in summary.citas:
        require(c.texto.strip() and c.texto in originals.get(str(c.mensaje),""),"Cita no encontrada")
    report = Report(**summary.model_dump(exclude={"etiquetas","datos"}),ultimo_cliente=user,ultima_respuesta=reply,
                    version=t["ordinal"]).model_dump(mode="json")
    saved = dict(conversation_context=report,extracted_fact=[],product_dossier=[],correction_witness=[],omitidos=[])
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
        require(len({f.campo for f in summary.datos})==len(summary.datos),"Campo duplicado")
        for f in summary.datos:
            require(f.cita in t["raw_text"] and f.valor.strip() and f.valor in f.cita,"Dato sin cita literal")
            old = fields.get(f.campo)
            if old and (old["field_value"]==f.valor or not f.corrige):
                saved["omitidos"].append(f.campo+" · sin cambio o sin rectificación explícita")
                continue
            record = uuid4()
            witness = None
            if old:
                witness = dict(contract_version="0.1.0",witness_id=str(uuid4()),entity_key="product_dossier",
                    record_id=old["id"],motivo="Rectificación declarada por el cliente en "+str(t["message_id"]),
                    field_changes=[dict(field_name=f.campo,previous=typed(old["field_value"]),next=typed(f.valor))],
                    authorized_role="BOT_PUBLICO",recorded_at=iso_utc(now()))
                book().validate("correction_witness",witness)
            validate(s,t,"create_or_update_product_dossier",dict(contact_id=t["contact_id"],is_update=bool(old),
                     dossier_fields=[dict(key=f.campo,typed_value=typed(f.valor))]),witness)
            db.execute("""INSERT INTO product_dossier(company_id,product_id,turn_id,id,contact_id,message_id,
                field_key,field_value,quote) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (*ids,record,t["contact_id"],t["message_id"],f.campo,f.valor,f.cita))
            saved["product_dossier"].append(dict(id=str(record),**f.model_dump()))
            if witness:
                db.execute("""INSERT INTO correction_witness(company_id,product_id,turn_id,id,previous_id,next_id,
                    reason,witness) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (*ids,witness["witness_id"],old["id"],record,witness["motivo"],Jsonb(witness)))
                saved["correction_witness"].append(witness)
        db.execute("""INSERT INTO conversation_context(company_id,product_id,turn_id,version,report)
            VALUES (%s,%s,%s,%s,%s)""",(*ids,t["ordinal"],Jsonb(report)))
        db.execute("UPDATE conversation_turn SET state='saved' WHERE id=%s",(t["id"],))
    return saved
