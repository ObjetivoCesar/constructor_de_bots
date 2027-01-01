"""Motor integrado y adaptador de laboratorio. El cliente nunca aporta el historial."""
import json
import os
import secrets
from datetime import datetime
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, ValidationError
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from fastapi.encoders import jsonable_encoder as encode

from app import chat_payment, field_clarification, follow_up, jev, memory as m, turn_recovery
from app.checkout import Action, checkout
from app.config import get_settings
from app.knowledge import load_knowledge_catalog, source_reference
from app.interview import interview_status
from app.llm import generate_completion
from app.memory import require
from app.memory_contracts import ClarificationDisplay, Decision, Display, Selection, Send, Summary


def local(request: Request, response: Response):
    jev.local(request)
    if request.url.hostname not in ("localhost","127.0.0.1","::1"):
        raise HTTPException(403,"Solo entorno local")
    response.headers["Cache-Control"]="no-store"


router = APIRouter(prefix="/api/local/memory", dependencies=[Depends(local)])
COOKIE = "all_local_identity"


def prompt(name):
    if name not in {"razonador","comercial","redactor","historiador"}:
        raise HTTPException(404)
    return (jev.ROOT / f"prompt-{name}.md").read_text("utf8")


def prior_excerpt(quote, prior, repairs=None):
    """Recupera una cita continua del turno anterior, conservando su formato real."""
    if not quote:
        return ""
    require(prior and quote.strip(), "Referencia anterior sin respaldo")
    texts = [prior[key]["raw_text"] for key in ("ultimo_cliente", "ultima_respuesta")]
    for text in texts:
        match = turn_recovery.continuous(text,quote)
        if match:
            return match
    if repairs is not None:
        restored = turn_recovery.restore_assistant(quote,prior)
        if restored:
            repairs.append(dict(codigo="ANTECEDENTE_DISCONTINUO",accion="recuperar_original",
                                origen=prior["ultima_respuesta"]["id"],resultado="verificado"))
            return restored
    raise ValueError("Referencia anterior sin respaldo")


def redactor_times(state):
    """Presenta ambos instantes en hora local sin alterar el informe original."""
    current = datetime.fromisoformat(state["fecha_actual"]).astimezone(jev.BOGOTA)
    previous = state["ultima_interaccion"]
    if not previous:
        return {"ultima_interaccion": None, "minutos_desde_respuesta": None}
    last = datetime.fromisoformat(previous.replace("Z", "+00:00")).astimezone(jev.BOGOTA)
    return {"ultima_interaccion": last.isoformat(),
            "minutos_desde_respuesta": int((current - last).total_seconds() // 60)}


def questions():
    modules = json.loads((jev.ROOT/"jev-modulos.json").read_text("utf8"))["modulos"]
    qs,_ = jev.material()
    return {k:{f:qs[k][f] for f in ("type","instructions","criteria")} for k in modules}


@router.get("/prompts/{name}", response_class=PlainTextResponse)
def show_prompt(name: str):
    if name=="jev":
        return jev.commercial_context()+"\n\n"+json.dumps(questions(),ensure_ascii=False,indent=2)
    return prompt(name)


class LibraryChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    share_with_deepseek: Literal["UNICA"] = "UNICA"


def check_provider():
    from urllib.parse import urlparse
    from app.llm import _provider_config
    provider,_,url,_ = _provider_config(get_settings())
    if provider!="deepseek" or urlparse(url).hostname!="api.deepseek.com" or urlparse(url).scheme!="https":
        raise HTTPException(409,"Las pruebas de biblioteca requieren el proveedor DeepSeek autorizado.")


@router.post("/new")
def new(request: Request,response: Response, choice: LibraryChoice | None=None):
    version = m.LIBRARY
    check_provider()
    m.commercial_library()
    token = request.cookies.get(COOKIE)
    fresh = not token
    token = token or secrets.token_urlsafe(32)
    with jev.tx() as (db,s):
        cid = m.start(db,s,token,fresh,version)
    response.set_cookie(COOKIE,token,httponly=True,samesite="strict",max_age=31536000,path="/api/local/memory")
    return dict(id=cid,library_version=version)


@router.get("/list")
def conversations(request: Request):
    if COOKIE not in request.cookies:
        return []
    with jev.tx() as (db,_):
        contact = m.owner(db,request.cookies[COOKIE])
        return db.execute("""SELECT c.id,c.created_at,c.library_version,count(t.id) total FROM conversation c
            LEFT JOIN conversation_turn t ON t.conversation_id=c.id WHERE c.contact_id=%s
            GROUP BY c.id ORDER BY c.created_at DESC""",(contact,)).fetchall()


@router.get("/{cid}/pedido")
def read_order(cid: UUID, request: Request):
    with jev.tx() as (db,scope):
        return checkout(db,scope,cid,request.cookies.get(COOKIE))


@router.post("/{cid}/pedido")
def update_order(cid: UUID, request: Request, item: Action):
    if request.headers.get("sec-fetch-site")!="same-origin":
        raise HTTPException(403,"Usa el widget local.")
    with jev.tx() as (db,scope):
        return checkout(db,scope,cid,request.cookies.get(COOKIE),item)


@router.get("/{cid}/transferencia")
def transfer_preview(cid: UUID, request: Request):
    """Datos de consulta del laboratorio, fuera de mensajes y evidencias."""
    if request.headers.get("sec-fetch-site") != "same-origin":
        raise HTTPException(403, "Abre la vista desde el laboratorio local.")
    with jev.tx() as (db,_):
        m.owner(db,request.cookies.get(COOKIE),cid)
    fields = ("banco","tipo_cuenta","titular","cuenta","identificacion","correo")
    try:
        bank = json.loads(Path("/app/local-activaqr/transferencia.json").read_text("utf-8-sig"))
        if not isinstance(bank, dict) or not all(isinstance(bank.get(k),str) and bank[k].strip() for k in fields):
            raise ValueError
    except (OSError, ValueError):
        raise HTTPException(503, "Los datos de transferencia no están disponibles.") from None
    return {k:bank[k] for k in fields}


@router.get("/{cid}")
def inspect(cid: UUID, request: Request, after: int=0):
    with jev.tx() as (db,_):
        contact = m.owner(db,request.cookies.get(COOKIE),cid)
        return inspect_owned(db, contact, cid, after)


def inspect_owned(db, contact, cid, after):
    turns = db.execute("""SELECT id,ordinal,state,trace_id,input_event_id,request_id,previous_id,created_at
        FROM conversation_turn WHERE conversation_id=%s ORDER BY ordinal""",(cid,)).fetchall()
    events = db.execute("""SELECT e.*,x.duration_ms FROM turn_evidence e
        JOIN conversation_turn t ON t.id=e.turn_id JOIN execution_trace x ON x.event_id=e.event_id
        WHERE t.conversation_id=%s AND e.seq>%s ORDER BY e.seq""",(cid,after)).fetchall()
    version=db.execute("SELECT library_version FROM conversation WHERE id=%s",(cid,)).fetchone()["library_version"]
    latest_ctx = db.execute("""SELECT c.report FROM conversation_context c
        JOIN conversation_turn t ON t.id=c.turn_id AND t.state='closed'
        WHERE t.conversation_id=%s ORDER BY t.ordinal DESC LIMIT 1""",(cid,)).fetchone()
    doubts = m.enrich_doubts(latest_ctx["report"].get("dudas", []) if latest_ctx else [], m.shown_clarifications(db, cid))
    return dict(contact=contact,turns=turns,events=events,messages=m.transcript(db,cid),
                library_version=version,tags=m.tags(db,cid),fields=m.dossier(db,contact,cid),
                dudas=doubts,aclaraciones=m.active_clarifications(db,cid))


@router.post("/{cid}/{tid}/clarification-shown")
def clarification_shown(cid: UUID, tid: UUID, item: ClarificationDisplay, request: Request):
    with jev.tx() as (db, s):
        m.owner(db, request.cookies.get(COOKIE), cid)
        try:
            result = m.confirm_clarification_display(db, s, cid, tid, item.aclaracion_id, item.text)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None
    notify = result.pop("_notify", False)
    if notify:
        m.notify_memory_updated()
    return result


@router.post("/{cid}/send")
def send(cid: UUID, item: Send, request: Request):
    if not item.text.strip() or "\x00" in item.text:
        raise HTTPException(422,"Escribe texto válido sin caracteres nulos.")
    with jev.tx() as (db,s):
        m.owner(db,request.cookies.get(COOKIE),cid)
        tid = m.register(db,s,cid,item)
    return dict(id=tid)


def run_jev(body):
    require(jev.key(),"Jev no configurado")
    res = httpx.post("https://api.typesafe.ai/v1/systemone",json=body,
                     headers={"Authorization":"Bearer "+jev.key()},timeout=30)
    res.raise_for_status()
    data = res.json()
    answers = jev.parse(data,body["questions"])
    return dict(modelo=data["model"],alternativas=answers,
                orientacion=jev.decide({k:a["choice"] for k,a in answers.items()}))


class Pipeline:
    def complete(self, *args, **kwargs):
        return generate_completion(*args, **kwargs)

    def classify(self, body):
        return run_jev(body)

    def provider_check(self):
        check_provider()

    def __init__(self,t):
        self.t = t
        self.stage = "registro"
        self.actual = {}
        self.available = {}
        self.raw = {}
        self.start = m.now()
        with jev.tx() as (db,_):
            self.failed = {r["stage"]:r for r in db.execute("""SELECT DISTINCT ON (stage) stage,seq,detail
                FROM turn_evidence WHERE turn_id=%s AND status='failed'
                AND stage IN ('razonador','historiador','comercial') ORDER BY stage,seq DESC""",(t["id"],))}
            self.done = {r["stage"]:r["detail"] for r in db.execute("""SELECT stage,detail FROM turn_evidence
                WHERE turn_id=%s AND status IN ('succeeded','skipped') ORDER BY seq""",(t["id"],))}

    def begin(self,stage,available,actual):
        self.stage,self.available,self.actual,self.raw,self.start = stage,available,actual,{},m.now()
        m.emit(self.t,stage,"running",available,actual)

    def finish(self,result,saved=None,read=None,status="succeeded"):
        m.emit(self.t,self.stage,status,self.available,self.actual,result,saved,read,self.start)
        self.done[self.stage] = {"producido":result,"recuperado":read or {},"guardado":saved or {}}
        return result

    def model(self,name,data,validator=None,*,correction=None):
        if name in self.done:
            return self.done[name]["producido"]["salida"]
        # Revalidate only a completed answer with identical inputs, never a transport failure.
        original = self.failed.get(name)
        if original and validator and not correction:
            detail = original["detail"]
            result = detail["producido"]
            text = result.get("texto")
            if (text and detail["recibido"].get("datos")==encode(data)
                    and result.get("error","").startswith(("ValidationError","ValueError"))):
                self.raw = {}
                try:
                    out = validator(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
                except ValueError:
                    self.raw = {}
                else:
                    notes = self.raw
                    self.begin(name,{"evento_original":original["seq"]},detail["recibido"])
                    self.finish(dict(notes,salida=out,texto=text,modelo=result.get("modelo"),
                                     revalidado=original["seq"],intentos=[]))
                    return out
        system = prompt(name)
        if correction:
            system += "\nCorrección única. El resultado anterior no pasó la validación de "+correction+". Genera de nuevo el JSON completo con las mismas fuentes. No inventes datos ni sustituyas evidencia por una paráfrasis."
        content = json.dumps(data,ensure_ascii=False,separators=(",",":"))
        self.begin(name,{"fuentes":list(data),"plantilla":name,"turno":self.t["id"],
                         "etapas_previas":list(self.done)},
                   {"instrucciones":system,"datos":data,"temperatura":0.1,"max_tokens":4096})
        require(len(content)<=180000,"Cobertura incompleta. Excede el límite local de 180000 caracteres. Original conservado.")
        r = self.complete(get_settings(),system_prompt=system,user_content=content,
                                temperature=0.1,max_tokens=4096)
        self.raw = dict(modelo=r.model,proveedor=r.provider,texto=r.reply_text,
                        intentos=[dict(estado=a.status,error=a.error_code,ms=a.duration_ms) for a in r.attempts])
        require(r.reply_text and r.finish_reason not in ("length","MAX_TOKENS"),"Modelo sin respuesta completa")
        out = r.reply_text
        if validator:
            try:
                out = validator(out.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
            except ValueError as exc:
                code = ("ANTECEDENTE_INVALIDO" if str(exc)=="Referencia anterior sin respaldo" else
                        "CONTRATO_INVALIDO" if isinstance(exc,ValidationError) else "EVIDENCIA_INVALIDA")
                self.raw["incidente"] = dict(codigo=code, etapa=name, resultado="bloqueado")
                if correction or original or name not in ("razonador","historiador","comercial"):
                    raise
                self.raw["incidente"]["resultado"] = "corrección solicitada"
                m.emit(self.t,name,"failed",self.available,self.actual,
                       dict(self.raw,error=type(exc).__name__+" · "+code),began=self.start)
                return self.model(name,data,validator,correction=code)
        if name=="historiador" and "informe_previo" in data:
            self.raw.setdefault("reparaciones",[]).append(dict(codigo="HISTORIAL_EXTENSO",
                accion="informe_verificado_y_turno_actual",resultado="verificado",etapa=name))
        if correction:
            self.raw.setdefault("reparaciones",[]).append(dict(codigo=correction,accion="regenerar",
                    resultado="verificado",etapa=name))
        self.finish(dict(self.raw,salida=out))
        return out

    def generate(self):
        t = self.t
        if "registro" not in self.done:
            self.begin("registro",{"origen":"Widget · texto sin historial"},{"texto":t["raw_text"],"envio":t["request_id"]})
            with jev.tx() as (db,_):
                original = m.transcript(db,t["conversation_id"])[-1]
            require(original["raw_text"]==t["raw_text"],"El texto releído difiere del original")
            self.finish({"texto":original["raw_text"]},{"conversation_message":original["id"],
                "conversation_turn":t["id"],"input_event":t["input_event_id"]},{"PostgreSQL":original})
        if "memoria" in self.done:
            ctx = self.done["memoria"]["recuperado"]
        else:
            self.begin("memoria",{"contacto":t["contact_id"]},{"turno_previo":t["previous_id"],"conversacion":t["conversation_id"]})
            ctx = m.previous(t)
            self.finish({"estado":ctx["status"],"origen":"PostgreSQL"},read=ctx)
        prior = ctx["report"]
        state = dict(empresa=get_settings().company_code,mensaje_actual=t["raw_text"],
                     informe_previo=prior,ficha=ctx["ficha"],etiquetas=ctx["etiquetas"],
                     fecha_actual=t["created_at"].astimezone(jev.BOGOTA).isoformat(),
                     ultima_interaccion=prior["ultima_respuesta"]["shown_at"] if prior else None,
                     zona="America/Bogota")
        if "jev" in self.done:
            jev_result = self.done["jev"]["producido"]
        else:
            body = dict(model="jev-latest",state=dict(state,contexto_comercial=jev.commercial_context()),questions=questions())
            self.begin("jev",{"origen":"Informe, ficha y etiquetas de PostgreSQL","modulos":list(body["questions"]),
                "adaptador":"Texto íntegro sin los recortes del formulario de laboratorio"},body)
            jev_result = self.finish(self.classify(body))

        def decision(raw):
            plan = Decision.model_validate_json(raw)
            proposals = []
            for n in plan.necesidades:
                require(n.cita.strip() and n.cita in t["raw_text"],"Cita actual inválida")
                if n.referencia:
                    require(prior and not n.antecedente and not n.seguimiento
                            and n.destino in ("comercial","directo","aclarar"),"Referencia anterior sin respaldo")
                    n.antecedente = prior[n.referencia]["raw_text"]
                elif not n.seguimiento or n.seguimiento.intencion != "aceptar":
                    repairs = [] if not n.seguimiento and n.destino in ("comercial","directo","aclarar") else None
                    n.antecedente = prior_excerpt(n.antecedente, prior, repairs)
                    if repairs:
                        self.raw.setdefault("reparaciones",[]).extend(repairs)
                offer = m.previous_offer(t) if prior and n.seguimiento and n.seguimiento.intencion == "aceptar" else None
                proposal = follow_up.verify(n, t, prior, offer)
                if proposal:
                    proposals.append(proposal)
            result = plan.model_dump(exclude_none=True,exclude={"necesidades":{"__all__":{"seguimiento"}}})
            result["seguimientos"] = proposals
            if any(p["intencion"] in ("rechazar","ofrecer","aceptar","solicitar") for p in proposals):
                result["accion"] = "esperar"
            signals = {}
            for item in plan.senales:
                if item.cita.strip() and item.cita in t["raw_text"]:
                    signals.setdefault(item.tipo,item.model_dump())
            result["senales"] = list(signals.values())
            if result["accion"]=="avanzar" and not ({"preparacion","decision"} & signals.keys()):
                result["accion"]="ninguna"
            return result

        with jev.tx() as (db, _):
            state["pedido_actual"] = chat_payment.conversation_context(db, t["conversation_id"])
        state["entrevista"] = interview_status(ctx["ficha"], prior, state["pedido_actual"])
        library = m.commercial_library()
        plan = self.model("razonador",dict(state,jev=jev_result,
                          orientacion_comercial=library["orientacion"]),decision)
        needs = plan["necesidades"]
        drafts = [dict(n,estado_envio="Borrador local",mensaje=str(t["message_id"]),turno=str(t["id"]))
                  for n in needs if n["destino"] not in ("comercial","directo","aclarar","seguimiento")]
        if "derivacion" not in self.done:
            self.begin("derivacion",plan,{"destinos":[n["destino"] for n in needs]})
            self.finish({"borradores":drafts} if drafts else {"motivo":"Sin otros destinos"},
                        status="succeeded" if drafts else "skipped")
        sources = []
        choice = {"vacios":[]}
        if any(n["destino"]=="comercial" for n in needs):
            self.stage = "comercial"
            catalog = load_knowledge_catalog(str(get_settings().knowledge_file))
            def select(raw):
                sel = Selection.model_validate_json(raw)
                require(all(k in catalog.by_id for k in sel.faq),"Referencia FAQ desconocida")
                return sel.model_dump()
            choice = self.model("comercial",dict(solicitudes=needs,indice=catalog.selector_catalog,
                                 version=catalog.source_path.name,huella=catalog.source_sha256),select)
            for k in dict.fromkeys(choice["faq"]):
                entry = catalog.by_id[k]
                sources.append(dict(source_reference(entry,catalog),pregunta=entry.question,
                                    fragmento=entry.public_answer if entry.answerable else None))
            if "fuentes" in self.done:
                sources = self.done["fuentes"]["producido"]["fuentes"]
            if "fuentes" not in self.done:
                self.begin("fuentes",{"documento":catalog.source_path.name},choice)
                self.finish({"fuentes":sources},read={"fragmentos":sources})
        elif "comercial" not in self.done:
            self.begin("comercial",plan,{"solicitudes":[]})
            self.finish({"motivo":"Sin petición comercial"},status="skipped")
        draft = dict(state,plan=plan,fuentes=sources,vacios=choice["vacios"],borradores=drafts)
        draft.update(redactor_times(state))
        with jev.tx() as (db, _):
            choice = m.email_choice(db, t["conversation_id"], ctx["ficha"])
            draft["pedido_actual"] = chat_payment.conversation_context(db, t["conversation_id"])
        draft["entrevista"] = interview_status(ctx["ficha"], prior, draft["pedido_actual"])
        draft["estado_tarjeta"] = {
            "publicar_correo": choice["publish"] if choice else None,
            "subida_fotos": os.getenv("ACTIVAQR_UPLOAD_ENABLED", "0").strip() == "1",
            "extras_en_pago": False,
        }
        self.provider_check()
        if self.done.get("biblioteca", {}).get("producido", {}).get("version") != m.LIBRARY:
            self.begin("biblioteca",{"version":m.LIBRARY},
                       {"accion":plan["accion"],"faq":[s["faq_id"] for s in sources]})
            guide = m.commercial_guidance(library, sources, plan["accion"])
            self.finish({"version":m.LIBRARY,"destino":"Redactor Comercial"},
                        read={"guia_comercial":guide})
        draft["biblioteca_comercial"] = self.done["biblioteca"]["recuperado"]["guia_comercial"]
        reply = self.model("redactor",draft)
        proposals = plan.get("seguimientos", [])
        reply = follow_up.response(proposals, len(needs) > len(proposals), reply)
        mid = uuid4()
        self.begin("generada",{"autor":"Alejandra"},{"texto":reply})
        with jev.tx() as (db,s):
            m.message(db,s,t,"assistant",reply,mid)
            db.execute("UPDATE conversation_turn SET state='generated' WHERE id=%s",(t["id"],))
        self.finish({"texto":reply},{"conversation_message":mid})

    def display(self,item):
        t = self.t
        self.begin("mostrada",{"turno":t["id"]},item.model_dump(mode="json"))
        with jev.tx() as (db,s):
            row = db.execute("""SELECT raw_text FROM conversation_message WHERE id=%s AND role='assistant'
                AND turn_id=%s""",(item.message_id,t["id"])).fetchone()
            require(row and row["raw_text"]==item.text,"El texto en pantalla difiere del guardado")
            db.execute("INSERT INTO message_display(company_id,product_id,turn_id,message_id) VALUES (%s,%s,%s,%s)",
                       (*m.bind(s),t["id"],item.message_id))
            db.execute("UPDATE conversation_turn SET state='shown' WHERE id=%s",(t["id"],))
        self.finish({"confirmacion":"Mostrada en el widget. Lectura humana sin comprobar."},{"message_display":item.message_id})

    def close(self):
        t = self.t
        with jev.tx() as (db,_):
            messages = m.transcript(db,t["conversation_id"])
            current_dossier = m.dossier(db,t["contact_id"],t["conversation_id"])
        if t["state"]!="saved":
            # AD-13: releer SIEMPRE prior_report fresco enriquecido con shown_clarifications actuales.
            prior_ctx = m.previous(t)
            prior_report = prior_ctx["report"]
            prior_doubts = (prior_report or {}).get("dudas") or []
            def check(raw):
                summary = Summary.model_validate_json(raw)
                originals = {r["id"]:r["raw_text"] for r in messages}
                require(all(c.texto.strip() and c.texto in originals.get(str(c.mensaje),"") for c in summary.citas)
                        and any(str(c.mensaje)==str(t["message_id"]) for c in summary.citas),"Citas sin respaldo")
                require(messages[-2]["id"]==str(t["message_id"]) and messages[-2]["role"]=="user"
                        and messages[-2]["raw_text"]==t["raw_text"],"Mensaje de origen inconsistente")
                prior = [r for r in messages[:-2] if r["role"]=="user"]
                current_tags = []
                for entry in summary.etiquetas:
                    require(entry.cita.strip(),"Cita vacía en etiquetas")
                    if entry.cita in t["raw_text"]:
                        current_tags.append(entry)
                        continue
                    refs = [r["id"] for r in prior if entry.cita in r["raw_text"]]
                    require(refs,"Cita de etiquetas sin respaldo literal del cliente")
                    self.raw.setdefault("omitidos",[]).append(dict(tipo="etiquetas",cita=entry.cita,
                        mensajes=refs,motivo="Cita de un turno anterior. No se registra como nueva."))
                summary.etiquetas = current_tags
                require(all(tag.nombre.strip() for tag in summary.etiquetas),"Etiqueta sin nombre")
                evaluated = field_clarification.evaluate_turn_facts(
                    turn=t,
                    messages=messages,
                    raw_facts=summary.datos,
                    resolutions=summary.resoluciones,
                    current_dossier=current_dossier,
                    prior_doubts=prior_doubts,
                )
                if evaluated["omitted"]:
                    self.raw.setdefault("omitidos",[]).extend(evaluated["omitted"])
                if evaluated["incidents"]:
                    self.raw.setdefault("incidentes",[]).extend(evaluated["incidents"])
                    self.raw.setdefault("incidente",dict(
                        codigo=evaluated["incidents"][0]["codigo"],
                        etapa="historiador",
                        resultado="rechazado_sin_guardar",
                    ))
                return summary.model_dump(mode="json")
            history = turn_recovery.history_input(messages,prior_report)
            out = self.model("historiador",history,check)
            summary_obj = Summary(**out)
            # AD-13: releer dossier justo antes de evaluar para minimizar ventana de carrera.
            with jev.tx() as (db,_):
                fresh_dossier = m.dossier(db,t["contact_id"],t["conversation_id"])
            evaluated = field_clarification.evaluate_turn_facts(
                turn=t,
                messages=messages,
                raw_facts=summary_obj.datos,
                resolutions=summary_obj.resoluciones,
                current_dossier=fresh_dossier,
                prior_doubts=prior_doubts,
            )
            self.begin("guardar",{"turno":t["id"]},out)
            saved = m.save(t,summary_obj,messages,evaluated=evaluated)
            self.finish({"version":t["ordinal"],"dudas":len(saved.get("dudas") or []),
                         "incidentes":evaluated["incidents"]},saved)
        self.begin("relectura",{"origen":"Transacción independiente"},{"turno":t["id"]})
        with jev.tx() as (db,_):
            report_row = db.execute("SELECT report FROM conversation_context WHERE turn_id=%s",(t["id"],)).fetchone()
            require(report_row is not None,"Falta el informe guardado para relectura")
            report = report_row["report"]
            reread = m.transcript(db,t["conversation_id"])[-2:]
            require(reread==messages[-2:] and reread[0]["raw_text"]==t["raw_text"] and report["ultimo_cliente"]==reread[0] and
                    report["ultima_respuesta"]==reread[1] and report["version"]==t["ordinal"],"Cierre inconsistente")
            fields = m.dossier(db,t["contact_id"],t["conversation_id"])
            tags = m.tags(db,t["conversation_id"])
            stored = self.done.get("guardar",{}).get("guardado")
            if stored:
                require(report==stored["conversation_context"],"Versión distinta del informe guardado")
                require(all(any(str(row["id"])==tag["id"] and row["quote"]==tag["cita"]
                    and row["label"]==tag["nombre"] for row in tags) for tag in stored["extracted_fact"]),
                    "No se pudo cotejar una etiqueta")
                for field in stored["product_dossier"]:
                    row = db.execute("SELECT field_value,quote,origen_resolucion,doubt_id FROM product_dossier WHERE id=%s AND turn_id=%s",
                                     (field["id"],t["id"])).fetchone()
                    require(row and row["field_value"]==field["valor"] and row["quote"]==field["cita"]
                            and row["origen_resolucion"]==field.get("origen_resolucion","literal")
                            and row["doubt_id"]==field.get("doubt_id"),
                            "No se pudo cotejar un dato de ficha")
            else:
                # AD-13: aun al reanudar desde `saved` sin evento `guardar` en memoria,
                # cotejar integridad real de filas del turno en PostgreSQL.
                turn_dossier_rows = db.execute(
                    "SELECT id,field_key,field_value,quote,origen_resolucion,doubt_id,evidence_chain FROM product_dossier WHERE turn_id=%s",
                    (t["id"],)).fetchall()
                for row in turn_dossier_rows:
                    require(row["quote"] and row["field_value"], "Fila de ficha incompleta")
                    if row["origen_resolucion"] == "posicion":
                        require(row["doubt_id"] and row["evidence_chain"],
                                "Fila posicional sin evidencia de 3 mensajes")
                require(report.get("ultimo_cliente") and report.get("ultima_respuesta"),
                        "Informe sin mensajes originales verificables")
        self.finish({"coincide":True},read=dict(conversation_message=reread,conversation_context=report,
                                                product_dossier=fields,extracted_fact=tags))
        with jev.tx() as (db,_):
            db.execute("UPDATE conversation_turn SET state='closed' WHERE id=%s",(t["id"],))


@router.post("/{cid}/{tid}/run")
def run(cid: UUID,tid: UUID,request: Request,item: Display | None=None):
    with jev.tx() as (lock,_):
        m.owner(lock,request.cookies.get(COOKIE),cid)
        return advance_owned(lock, cid, tid, item)


def advance_owned(lock, cid, tid, item=None):
    """El adaptador ya comprobó la pertenencia de la conversación."""
    if not lock.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s)) AS ok",(str(cid),)).fetchone()["ok"]:
        raise HTTPException(409,"Turno en curso en otra solicitud.")
    t = m.get_turn(lock,cid,tid)
    pipe = Pipeline(t)
    try:
        if t["state"]=="processing":
            pipe.generate()
        elif t["state"]=="generated" and item:
            pipe.display(item)
            pipe.close()
        elif t["state"] in ("shown","saved"):
            pipe.close()
    except Exception as exc:
        reason = type(exc).__name__
        if isinstance(exc,ValidationError):
            reason += " · " + ", ".join(".".join(map(str,err["loc"]))+" ("+err["type"]+")"
                for err in exc.errors(include_input=False)[:3])
        if type(exc) is ValueError and len(str(exc))<150:
            reason += " · "+str(exc)
        if isinstance(exc,httpx.HTTPStatusError):
            reason += " · proveedor "+str(exc.response.status_code)
        m.emit(t,pipe.stage,"failed",pipe.available,pipe.actual,dict(pipe.raw,error=reason),began=pipe.start)
        raise HTTPException(503,"Pendiente en "+pipe.stage+" · "+reason) from None
    return {"id":tid}
