"""Bibliotecario de seguimiento v0.2.0. El adaptador identifica al titular antes de entrar."""
from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4
from fastapi import HTTPException
from psycopg.types.json import Jsonb
from .follow_contracts import Change, Create, Schedule, Witness
from .follow_time import resolve


def check(ok, reason="No disponible para esta sesión.", status=409):
    if not ok:
        raise HTTPException(status, reason)


def proposal(db, cid, item: Schedule):
    row = db.execute("""SELECT t.id,t.created_at,t.previous_id,m.id message_id,m.raw_text,
        e.detail->'producido'->'salida'->'seguimientos' AS items
        FROM conversation_turn t JOIN conversation_message m ON m.turn_id=t.id AND m.role='user'
        JOIN turn_evidence e ON e.turn_id=t.id AND e.stage='razonador' AND e.status='succeeded'
        JOIN message_display d ON d.turn_id=t.id
        WHERE t.id=%s AND t.conversation_id=%s AND t.state='closed'
        AND NOT EXISTS(SELECT 1 FROM conversation_turn n WHERE n.conversation_id=t.conversation_id
                        AND n.ordinal>t.ordinal) ORDER BY e.seq DESC LIMIT 1""", (item.turn,cid)).fetchone()
    check(row and row["items"] and item.index < len(row["items"]), "Revisa el último mensaje antes de confirmar.")
    p = row["items"][item.index]
    check(p["mensaje"]==str(row["message_id"]) and p["cita"].strip() and p["cita"] in row["raw_text"])
    check(p["intencion"] in ("solicitar","aceptar") and
          all(i["intencion"] not in ("rechazar","cancelar") for i in row["items"]))
    origin = row["created_at"]
    if p["oferta_id"]:
        prior = db.execute("""SELECT t.created_at FROM conversation_turn t
            JOIN message_display d ON d.turn_id=t.id
            WHERE t.id=%s AND t.conversation_id=%s AND d.message_id=%s""",
            (row["previous_id"],cid,p["oferta_id"])).fetchone()
        check(prior)
        if p["plazo"] not in row["raw_text"]:
            origin = prior["created_at"]
    due = resolve(origin,p["plazo"],item.zone,item.local)
    check(due > datetime.now(timezone.utc),"Ese momento ya pasó. Elige otro día y hora.",422)
    return p, due


def task(db, contact, key):
    row = db.execute("SELECT * FROM follow_up_task WHERE id=%s AND contact_id=%s", (key,contact)).fetchone()
    check(row, status=404)
    return row


def event(db, row, action, actor, request=None, fingerprint="", witness=None):
    db.execute("""INSERT INTO follow_up_event(company_id,product_id,task_id,request,kind,revision,actor,fingerprint,witness)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (row["company_id"],row["product_id"],row["id"],request or uuid4(),action,
         row["revision"],actor,fingerprint,Jsonb(witness.model_dump(mode="json")) if witness else None))


def replay(db, contact, target, item):
    # Serializar escrituras por titular para que el cursor de agenda respete el orden de commit.
    db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("follow:"+str(contact),))
    fingerprint = sha256((str(target)+item.model_dump_json()).encode()).hexdigest()
    old = db.execute("""SELECT task_id,fingerprint FROM follow_up_event e JOIN follow_up_task t
        ON t.id=e.task_id WHERE e.request=%s AND t.contact_id=%s""",(item.request,contact)).fetchone()
    check(not old or old["fingerprint"]==fingerprint,"Identificador reutilizado con datos distintos.")
    return old and old["task_id"],fingerprint


def create(db, scope, contact, cid, item: Create):
    key,fp = replay(db,contact,cid,item)
    if key:
        return key
    db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",("register:"+str(cid),))
    p,due = proposal(db,cid,item)
    check(item.due==due and p["modalidad"] in ("por aclarar",item.mode),"Revisa la modalidad y la fecha.")
    check(not db.execute("""SELECT id FROM follow_up_task WHERE conversation_id=%s AND
        subject=%s AND mode=%s AND (turn_id=%s OR state IN ('programada','en curso'))""",
        (cid,item.subject,item.mode,item.turn)).fetchone(),"Ya existe esa gestión. Revisa la tarjeta para cambiarla.")
    row = db.execute("""INSERT INTO follow_up_task(company_id,product_id,contact_id,conversation_id,turn_id,
        message_id,id,reference,mode,subject,evidence,zone,due)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
        (scope.company_id,scope.product_id,contact,cid,item.turn,p["mensaje"],uuid4(),uuid4(),
         item.mode,item.subject,Jsonb(p),item.zone,due)).fetchone()
    event(db,row,"confirmada","cliente",item.request,fp)
    return row["id"]


def change(db, contact, key, item: Change, actor):
    prior,fp = replay(db,contact,key,item)
    if prior:
        return
    row = task(db,contact,key)
    check(row["revision"]==item.revision,"La gestión cambió. Vuelve a leerla.")
    check(row["state"] in ("programada","en curso"),"La gestión está cerrada.")
    check((actor=="agenda") == (row["mode"]=="humana"),status=403)
    states = {"cancelar":"cancelada","realizar":"realizada","iniciar":"en curso"}
    due,state = row["due"],row["state"]
    if item.action=="reprogramar":
        due = resolve(due,"",row["zone"],item.local)
        check(due>datetime.now(timezone.utc) and due!=row["due"],"Elige otra fecha futura.",422)
        before,after = row["due"],due
    else:
        check(actor=="agenda" or item.action=="cancelar",status=403)
        state = states[item.action]
        check(state!=row["state"])
        before,after = row["state"],state
    witness = Witness(previous=before,next=after,revision=item.revision,reason=item.reason,actor=actor)
    updated = db.execute("""UPDATE follow_up_task SET due=%s,state=%s,revision=revision+1,
        updated_at=clock_timestamp(),reference=%s WHERE id=%s AND revision=%s RETURNING *""",
        (due,state,uuid4(),key,item.revision)).fetchone()
    check(updated,"Conflicto de revisión.")
    event(db,updated,item.action,actor,item.request,fp,witness)


def notices(db, now):
    owners = db.execute("""SELECT DISTINCT contact_id FROM follow_up_task t WHERE mode='humana'
        AND state='programada' AND due<=%s AND NOT EXISTS(SELECT 1 FROM follow_up_event e
        WHERE e.task_id=t.id AND e.revision=t.revision AND kind='aviso interno') ORDER BY contact_id""",(now,))
    for owner in owners.fetchall():
        contact = owner["contact_id"]
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",("follow:"+str(contact),))
        for row in db.execute("""SELECT * FROM follow_up_task t WHERE contact_id=%s AND mode='humana'
            AND state='programada' AND due<=%s AND NOT EXISTS(SELECT 1 FROM follow_up_event e
            WHERE e.task_id=t.id AND e.revision=t.revision AND kind='aviso interno')""",(contact,now)).fetchall():
            event(db,row,"aviso interno","servidor")
