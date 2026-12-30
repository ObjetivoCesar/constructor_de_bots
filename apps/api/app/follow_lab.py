"""Aplicación independiente de ensayo. No se monta en el router público de ALL."""
import asyncio
import hashlib
import hmac
import logging
import os
import secrets
from contextlib import asynccontextmanager
from datetime import timedelta
from uuid import UUID, uuid4

from fastapi import FastAPI, Request, Response, HTTPException, Query
from fastapi.responses import FileResponse
from . import jev, memory as m, follow_store as store
from .follow_contracts import Create, Schedule, Change, Return, Redeem
from .follow_demo import Demo, CASES
from .follow_time import ical
from .memory_contracts import Closed, Display, Send

if os.getenv("FOLLOW_LAB")!="isolated" or os.getenv("APP_ENV")!="local":
    raise RuntimeError("Solo en el despliegue aislado de seguimiento")

COOKIE = "all_h6_lab"
SECRET = secrets.token_bytes(32)
HOSTS = os.environ["FOLLOW_HOSTS"].split(",")


def scan():
    with jev.tx() as (db,_):
        store.notices(db,m.now())


async def worker():
    while True:
        try:
            await asyncio.to_thread(scan)
        except Exception:
            logging.exception("No se completó el ciclo de avisos internos")
        await asyncio.sleep(10)


@asynccontextmanager
async def lifespan(app):
    job = asyncio.create_task(worker())
    try:
        yield
    finally:
        job.cancel()


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)


@app.middleware("http")
async def guard(request, call_next):
    host = request.headers.get("host")
    if host not in HOSTS or (request.method!="GET" and request.headers.get("origin")!="http://"+host):
        return Response(status_code=403)
    response = await call_next(request)
    response.headers.update({"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
                             "X-Frame-Options":"DENY","X-Content-Type-Options":"nosniff"})
    return response


@app.get("/")
def page():
    return FileResponse("/app/widget/seguimiento.html")


@app.post("/demo-contact")
def demo_contact(request:Request):
    """Solo muestra la mecánica de descarga. No existen datos de contacto aprobados."""
    with jev.tx() as (db,_):
        m.owner(db,request.cookies.get(COOKIE))
    content = ("BEGIN:VCARD\r\nVERSION:3.0\r\nN:Ensayo;Contacto;;;\r\n"
               "FN:Contacto de ensayo (ficticio)\r\nEMAIL:prueba@example.invalid\r\nEND:VCARD\r\n")
    return Response(content,media_type="text/vcard",headers={"Content-Disposition":"attachment; filename=Ensayo.vcf"})


def code(contact):
    return hmac.digest(SECRET,str(contact).encode(),"sha256").hex()[:24]


def session(response,token):
    response.set_cookie(COOKIE,token,httponly=True,samesite="strict",max_age=86400)


@app.post("/new")
def new(request:Request,response:Response):
    token = request.cookies.get(COOKIE)
    with jev.tx() as (db,s):
        if token:
            try:
                m.owner(db,token)
            except HTTPException:
                token = None
        fresh = not token
        token = token or secrets.token_urlsafe(32)
        cid = m.start(db,s,token,fresh,m.LIBRARY)
    session(response,token)
    return {"id":cid}


class Scenario(Closed):
    case: str
    request: UUID


@app.post("/thread/{cid}/message")
def message(cid:UUID, item:Scenario, request:Request):
    store.check(item.case in CASES,status=422)
    with jev.tx() as (db,s):
        m.owner(db,request.cookies.get(COOKIE),cid)
        tid = m.register(db,s,cid,Send(request_id=item.request,text=CASES[item.case][0]))
    return advance(cid,tid,item.case)


def advance(cid,tid,case=None,display=None):
    with jev.tx() as (db,_):
        store.check(db.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s)) ok",(str(cid),)).fetchone()["ok"])
        turn = m.get_turn(db,cid,tid)
        pipe = Demo(turn)
        pipe.case = case or next(k for k,v in CASES.items() if v[0]==turn["raw_text"])
        try:
            if turn["state"]=="processing":
                pipe.generate()
            elif turn["state"]=="generated" and display:
                pipe.display(display)
                pipe.close()
            elif turn["state"] in ("shown","saved"):
                pipe.close()
        except Exception as exc:
            m.emit(turn,pipe.stage,"failed",pipe.available,pipe.actual,
                   dict(pipe.raw,error=type(exc).__name__),began=pipe.start)
            raise HTTPException(503,"Turno guardado. Reabre el hilo para continuar.") from None
    return {"id":tid}


@app.post("/thread/{cid}/resume/{tid}")
def resume(cid:UUID,tid:UUID,request:Request):
    with jev.tx() as (db,_):
        m.owner(db,request.cookies.get(COOKIE),cid)
    return advance(cid,tid)


@app.post("/thread/{cid}/shown/{tid}")
def shown(cid:UUID,tid:UUID,item:Display,request:Request):
    with jev.tx() as (db,_):
        m.owner(db,request.cookies.get(COOKIE),cid)
    return advance(cid,tid,display=item)


@app.get("/thread/{cid}")
def read(cid:UUID,request:Request):
    with jev.tx() as (db,_):
        contact = m.owner(db,request.cookies.get(COOKIE),cid)
        messages = m.transcript(db,cid)
        last = db.execute("SELECT id,state FROM conversation_turn WHERE conversation_id=%s ORDER BY ordinal DESC LIMIT 1",(cid,)).fetchone()
        items = []
        if last:
            row = db.execute("""SELECT detail FROM turn_evidence WHERE turn_id=%s AND stage='razonador'
                AND status='succeeded' ORDER BY seq DESC LIMIT 1""",(last["id"],)).fetchone()
            if row:
                items = row["detail"]["producido"]["salida"]["seguimientos"]
        tasks = db.execute("""SELECT id,subject,mode,due,zone,state,revision,turn_id,reference,evidence
            FROM follow_up_task WHERE conversation_id=%s ORDER BY created_at DESC""",(cid,)).fetchall()
        history = db.execute("""SELECT e.seq,e.kind,e.revision,e.task_id,e.actor,e.created_at,e.witness
            FROM follow_up_event e JOIN follow_up_task t ON t.id=e.task_id
            WHERE t.conversation_id=%s ORDER BY e.seq DESC LIMIT 60""",(cid,)).fetchall()
        threads = db.execute("SELECT id,created_at FROM conversation WHERE contact_id=%s ORDER BY created_at DESC",(contact,)).fetchall()
        incidents = db.execute("""SELECT e.seq,t.ordinal,e.stage,e.status,
              e.detail->'producido'->'reparaciones' AS repairs,
              e.detail->'producido'->'incidente' AS incident
            FROM turn_evidence e JOIN conversation_turn t ON t.id=e.turn_id
            WHERE t.conversation_id=%s AND (e.status='failed' OR
              e.detail->'producido' ? 'reparaciones') ORDER BY e.seq DESC LIMIT 40""",(cid,)).fetchall()
        return dict(messages=messages,last=last,items=items,tasks=tasks,history=history,threads=threads,incidents=incidents,
                    cases={k:v[0] for k,v in CASES.items()},code=code(contact),now=m.now())


@app.post("/thread/{cid}/preview")
def preview(cid:UUID,item:Schedule,request:Request):
    with jev.tx() as (db,_):
        m.owner(db,request.cookies.get(COOKIE),cid)
        _,due = store.proposal(db,cid,item)
        return {"due":due}


@app.post("/thread/{cid}/confirm")
def confirm(cid:UUID,item:Create,request:Request):
    with jev.tx() as (db,s):
        contact = m.owner(db,request.cookies.get(COOKIE),cid)
        key = store.create(db,s,contact,cid,item)
    with jev.tx() as (db,_):
        return {"id":store.task(db,contact,key)["id"]}


@app.post("/edit/{actor}/{key}")
def edit(actor:str,key:UUID,item:Change,request:Request):
    store.check(actor in ("agenda","cliente"),status=403)
    with jev.tx() as (db,_):
        contact = m.owner(db,request.cookies.get(COOKIE))
        store.change(db,contact,key,item,actor)
    return {"id":key}


@app.get("/agenda")
def agenda(request:Request,after:int=Query(default=0,ge=0)):
    # Adaptador ficticio limitado a las gestiones humanas del propio participante.
    with jev.tx() as (db,_):
        contact = m.owner(db,request.cookies.get(COOKIE))
        rows = db.execute("""SELECT e.seq,e.kind,e.revision AS event_revision,t.id,t.subject,t.due,
            t.zone,t.state,t.revision,t.conversation_id FROM follow_up_event e JOIN follow_up_task t
            ON e.task_id=t.id WHERE t.contact_id=%s AND t.mode='humana' AND e.seq>%s ORDER BY e.seq LIMIT 40""",
            (contact,after)).fetchall()
        return {"changes":rows,"cursor":rows[-1]["seq"] if rows else after}


@app.post("/calendar/{key}/{revision}")
def calendar(key:UUID,revision:int,request:Request):
    with jev.tx() as (db,_):
        contact = m.owner(db,request.cookies.get(COOKIE))
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("follow:"+str(contact),))
        row = store.task(db,contact,key)
        store.check(row["revision"]==revision and row["mode"]=="personal" and row["state"]=="programada"
                    and row["due"]>m.now(),"Revisa la fecha y versión del recordatorio.")
        content = ical(row,"http://"+request.headers["host"],m.now())
        store.event(db,row,"archivo solicitado","cliente")
        return Response(content,media_type="text/calendar",headers={"Content-Disposition":"attachment; filename=ActivaQR.ics"})


@app.post("/return")
def prepare(item:Return,request:Request):
    with jev.tx() as (db,_):
        row = db.execute("""SELECT * FROM follow_up_task WHERE reference=%s AND mode='personal'
            AND state='programada'""",(item.reference,)).fetchone()
        authorized = False
        if row:
            try:
                m.owner(db,request.cookies.get(COOKIE),row["conversation_id"])
                authorized = True
            except HTTPException:
                authorized = hmac.compare_digest(code(row["contact_id"]).encode(),item.code.encode())
        store.check(authorized,"Verifica el código de ensayo o la vigencia del enlace.",403)
        ticket = uuid4()
        db.execute("""INSERT INTO follow_up_pass(company_id,product_id,task_id,digest,revision,expires)
            VALUES(%s,%s,%s,%s,%s,%s)""",(row["company_id"],row["product_id"],row["id"],
            hashlib.sha256(ticket.bytes).hexdigest(),row["revision"],m.now()+timedelta(minutes=2)))
        return {"ticket":ticket}


@app.post("/redeem")
def redeem(item:Redeem,response:Response):
    with jev.tx() as (db,_):
        row = db.execute("""UPDATE follow_up_pass p SET used=true FROM follow_up_task t
            WHERE p.digest=%s AND NOT p.used AND p.expires>now() AND t.id=p.task_id AND t.revision=p.revision
            AND t.state='programada' RETURNING t.*""",(hashlib.sha256(item.ticket.bytes).hexdigest(),)).fetchone()
        store.check(row,"Pase vencido, revocado o utilizado.",403)
        token = secrets.token_urlsafe(32)
        db.execute("INSERT INTO contact_identity(company_id,contact_id,token_hash) VALUES(%s,%s,%s)",
                   (row["company_id"],row["contact_id"],hashlib.sha256(token.encode()).hexdigest()))
        store.event(db,row,"retorno","cliente")
        session(response,token)
        return {"id":row["conversation_id"]}
