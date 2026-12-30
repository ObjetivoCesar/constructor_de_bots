"""S1: modelos simulados, transacciones y evidencia reales en PostgreSQL desechable."""
import anyio
import json
import os
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from app import integrated as engine, jev, memory, follow_up
from app.memory_contracts import Display, Send

assert os.environ["APP_ENV"] == "local"
assert os.environ["DATABASE_URL"] == "postgresql://all_app@127.0.0.1/postgres"
with jev.tx() as (db, scope):
    assert not db.execute("SELECT 1 FROM conversation LIMIT 1").fetchone()

cases = []
def start():
    global cid
    with jev.tx() as (db, scope):
        cid = memory.start(db, scope, str(uuid4()), True, memory.LIBRARY)


def run(text, action="", mode="por aclarar", when="", missing=(), prior="", expected=None):
    with jev.tx() as (db, scope):
        tid = memory.register(db, scope, cid, Send(request_id=uuid4(), text=text))

    def pipeline():
        with jev.tx() as (db, _):
            return engine.Pipeline(memory.get_turn(db, cid, tid))

    def model(settings, *, system_prompt, user_content, **options):
        name = next(n for n in ("razonador","comercial","redactor","historiador")
                    if system_prompt == engine.prompt(n))
        data = json.loads(user_content)
        if name == "razonador":
            base = dict(tarea="Prueba", paso="responder", estado="actual", antecedente="")
            needs = []
            if "cuesta" in text:
                needs.append(dict(base, destino="comercial", cita="¿Cuánto cuesta?"))
            if action:
                needs.append(dict(base, destino="humano" if mode=="humana" else "seguimiento",
                                  cita=text, antecedente=prior, seguimiento=dict(
                                      intencion=action, modalidad=mode, plazo=when, faltantes=missing)))
            out = dict(necesidades=needs)
        elif name == "comercial":
            out = dict(faq=["048"], vacios=[])
        elif name == "redactor":
            out = "Respuesta comercial simulada." if data["fuentes"] else "Entendido."
        else:
            out = dict(asunto="Ensayo S1", pendientes=[], correcciones=[], etiquetas=[], datos=[],
                       citas=[dict(mensaje=data["transcripcion"][-2]["id"], texto=text)])
        return SimpleNamespace(model="local",provider="simulado",attempts=[],finish_reason="stop",
                               reply_text=out if isinstance(out,str) else json.dumps(out))

    with patch.object(engine,"generate_completion",model), patch.object(engine,"run_jev",return_value={}), patch.object(engine,"check_provider"):
        pipeline().generate()
        with jev.tx() as (db, _):
            reply = memory.transcript(db,cid)[-1]
        pipeline().display(Display(message_id=reply["id"], text=reply["raw_text"]))
        pipeline().close()
    evidence = pipeline().done
    plan = evidence["razonador"]["producido"]["salida"]
    items = plan["seguimientos"]
    assert [i["intencion"] for i in items] == ([expected or action] if action else [])
    assert evidence["relectura"]["recuperado"]["conversation_context"]["ultima_respuesta"]["raw_text"] == reply["raw_text"]
    assert not any(d["destino"]=="seguimiento" for d in evidence["derivacion"]["producido"].get("borradores",[]))
    cases.append(dict(text=text, reply=reply["raw_text"], items=items, thread=str(cid)))
    return items[0] if items else None

def test():
    start()
    assert run("Contáctame en dos minutos","solicitar",when="en dos minutos")["faltantes"]==["modalidad"]
    run("Sí","aceptar","personal",prior=follow_up.OFFER,expected="aclarar")
    start()
    run("En dos minutos","aclarar",when="En dos minutos",missing=["asunto"])
    start()
    run("Estoy ocupado, seguimos en dos minutos","ofrecer","personal","en dos minutos",["confirmación"])
    assert cases[-1]["reply"]==follow_up.OFFER
    item=run("Sí","aceptar","personal",prior=follow_up.OFFER)
    assert item["oferta_id"] and item["plazo"]=="en dos minutos"
    run("Prefiero buscarte yo","rechazar")
    assert "?" not in cases[-1]["reply"]
    start()
    run("Estoy ocupado, seguimos en dos minutos","ofrecer","personal","en dos minutos",["confirmación"])
    run("No me interesa","rechazar",prior=follow_up.OFFER)
    assert "?" not in cases[-1]["reply"]
    start()
    run("Sí","aceptar","personal",prior=follow_up.OFFER,expected="aclarar")
    start()
    run("Quiero que me llame una persona","solicitar","humana")
    start()
    run("¿Cuánto cuesta?")
    assert follow_up.OFFER not in cases[-1]["reply"]
    start()
    run("¿Cuánto cuesta? Lo vemos el mes que viene","ofrecer","personal","el mes que viene",["día","hora","confirmación"])
    assert cases[-1]["reply"].startswith("Respuesta comercial simulada.") and cases[-1]["reply"].endswith(follow_up.OFFER)
    print("S1_JSON="+json.dumps(cases))

anyio.run(anyio.to_thread.run_sync, test)
