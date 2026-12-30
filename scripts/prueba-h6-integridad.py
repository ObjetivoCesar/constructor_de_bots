"""S2–S4. Solo mediante prueba-h6-integridad.ps1, en una base vacía sin red."""
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from contextlib import contextmanager

import anyio
from fastapi import HTTPException
from psycopg.errors import InsufficientPrivilege
from pydantic import ValidationError

from app import jev, memory as m, follow_store as store
from app.database import scoped_transaction
from app.follow_contracts import Schedule, Create, Change
from app.follow_demo import Demo, CASES
from app.follow_time import resolve
from app.memory_contracts import Send, Display

URL = "postgresql://all_app@127.0.0.1/postgres"
if not __debug__ or os.environ.get("DATABASE_URL") != URL or os.environ.get("APP_ENV") != "local":
    raise RuntimeError("Se requiere el contenedor desechable")


@contextmanager
def rejects(error, status=None):
    try:
        yield
    except error as e:
        if status:
            assert e.status_code == status
    else:
        raise AssertionError(f"Se esperaba {error.__name__}")


def test_time():
    zone = "America/Guayaquil"
    # 31 de enero en Loja y 1 de febrero en UTC.
    jan = datetime(2028, 2, 1, 2, 30, tzinfo=timezone.utc)
    assert resolve(jan, "en dos minutos", zone) == jan + timedelta(seconds=120)
    assert resolve(jan, "en un mes", zone) == datetime(2028, 3, 1, 2, 30, tzinfo=timezone.utc)
    leap = datetime(2028, 2, 29, 12, tzinfo=timezone.utc)
    assert resolve(leap, "en un año", zone) == leap.replace(year=2029, day=28)
    assert resolve(jan, "", zone, datetime(2028, 2, 2, 9)) == jan.replace(day=2, hour=14, minute=0)
    with rejects(HTTPException, 422):
        resolve(jan, "el próximo mes", zone)
    for extra in [{"zone":"America/Invalid"}, {"local":"2028-02-30T11:30"},
                  {"company_id":uuid4()}, {"version":"0.1.0"}]:
        with rejects(ValidationError):
            Schedule(**dict({"turn":uuid4(), "zone":zone}, **extra))
    with rejects(ValidationError):
        Change(request=uuid4(), revision=1, action="cancelar", reason="x          ")
    print("OK S2/S3: tiempo de origen, fin de mes, bisiesto, aclaración, zona y contratos cerrados")


def test_db():
    token = str(uuid4())
    with jev.tx() as (db, s):
        assert not db.execute("SELECT id FROM conversation LIMIT 1").fetchone()
        cid = m.start(db, s, token, True, m.LIBRARY)
        owner = m.owner(db, token, cid)
        tid = m.register(db, s, cid, Send(request_id=uuid4(), text=CASES["mes"][0]))

    def pipeline():
        with jev.tx() as (db, _):
            pipe = Demo(m.get_turn(db, cid, tid))
        pipe.case = "mes"
        return pipe

    pipeline().generate()
    with jev.tx() as (db, _):
        msg = m.transcript(db, cid)[-1]
    pipeline().display(Display(message_id=msg["id"], text=msg["raw_text"]))
    pipeline().close()
    plan = Schedule(turn=tid, zone="America/Bogota")
    with jev.tx() as (db, s):
        with rejects(HTTPException, 409):
            store.proposal(db, uuid4(), plan)
        _, due = store.proposal(db, cid, plan)
        item = Create(**plan.model_dump(), request=uuid4(), due=due, mode="personal", subject="consulta")
        with rejects(RuntimeError):
            with db.transaction():
                store.create(db, s, owner, cid, item)
                raise RuntimeError("Fallo simulado antes de commit")
        assert not db.execute("SELECT id FROM follow_up_task").fetchone()
        assert not db.execute("SELECT seq FROM follow_up_event").fetchone()
        key = store.create(db, s, owner, cid, item)
        db.execute("""INSERT INTO follow_up_pass(company_id,product_id,task_id,digest,revision,expires)
                      VALUES(%s,%s,%s,%s,1,now()+interval '2 minutes')""",
                   (s.company_id, s.product_id, key, str(uuid4())))
    counts = """SELECT (SELECT count(*) FROM follow_up_task) t,
                       (SELECT count(*) FROM follow_up_event) e, (SELECT count(*) FROM follow_up_pass) p"""
    with jev.tx() as (db, s):
        assert store.create(db, s, owner, cid, item) == key
        assert db.execute(counts).fetchone() == dict(t=1,e=1,p=1)
        with rejects(HTTPException, 404):
            store.task(db, uuid4(), key)
        with rejects(InsufficientPrivilege), db.transaction():
            db.execute("UPDATE follow_up_event SET kind='alterado' WHERE task_id=%s", (key,))
    print("OK S4: rollback atómico, reintento, lectura independiente, otro contacto, eventos inmutables")
    for company, product in [("activaqr","otro-demo"), ("demo-barber","agenda-demo")]:
        with scoped_transaction(URL, company, product, uuid4()) as (db, other):
            assert db.execute(counts).fetchone() == dict(t=0,e=0,p=0)
            assert not db.execute("UPDATE follow_up_task SET revision=2 WHERE id=%s RETURNING id",(key,)).fetchone()
            with rejects(InsufficientPrivilege), db.transaction():
                db.execute("""INSERT INTO follow_up_event(company_id,product_id,task_id,request,kind,
                              revision,actor,fingerprint) VALUES(%s,%s,%s,%s,'ensayo',1,'cliente','')""",
                           (s.company_id,s.product_id,key,uuid4()))
    with jev.tx() as (db, _):
        assert store.task(db, owner, key)["revision"] == 1
    print("OK RLS: lectura y modificación bloqueadas en otro producto y otra empresa")


test_time()
anyio.run(anyio.to_thread.run_sync, test_db)
