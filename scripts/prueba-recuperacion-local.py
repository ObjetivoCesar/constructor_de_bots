"""Incidente de cita recortada: solo modelo simulado, PostgreSQL desechable, sin red."""
import json
import os
from types import SimpleNamespace
from uuid import uuid4
import anyio
from app import jev, memory as m, integrated, turn_recovery
from app.follow_demo import Demo, CASES, QUESTION, CROPPED
from app.memory_contracts import Send, Display

assert os.environ["DATABASE_URL"]=="postgresql://all_app@127.0.0.1/postgres"


def run():
    prior = dict(ultimo_cliente=dict(raw_text="Otro tema"),
                 ultima_respuesta=dict(id="test",raw_text=QUESTION,shown_at=True,role="assistant"))
    notes = []
    assert integrated.prior_excerpt(CROPPED,prior,notes)==QUESTION and len(notes)==1
    assert integrated.prior_excerpt("Para empezar   a prepararlo,",prior)=="Para empezar a prepararlo,"
    for bad in (CROPPED.replace("negocio","empresa"),"Algo inventado", "Otro tema "+CROPPED):
        assert turn_recovery.restore_assistant(bad,prior) is None
    for value in (dict(shown_at=None),dict(role="user"),dict(raw_text=QUESTION+" "+QUESTION)):
        assert turn_recovery.restore_assistant(CROPPED,dict(prior,ultima_respuesta=dict(prior["ultima_respuesta"],**value))) is None
    big = [dict(id="test",raw_text="x"*20000) for _ in range(12)]
    assert len(turn_recovery.history_input(big,prior)["transcripcion"])==2
    print("OK literal, espacios, omisión, rechazos, contexto largo")
    with jev.tx() as (db,s):
        cid=m.start(db,s,str(uuid4()),True,m.LIBRARY)

    for case in ("pregunta","recorte","referencia","corregible","inválido"):
        text = CASES.get(case,[case])[0]
        with jev.tx() as (db,s):
            tid=m.register(db,s,cid,Send(request_id=uuid4(),text=text))
            turn=m.get_turn(db,cid,tid)
        calls=[]
        class Sim(Demo):
            def complete(self,*args,**kw):
                if kw["system_prompt"].startswith(integrated.prompt("razonador")):
                    calls.append(1)
                    if case not in CASES:
                        bad = case=="inválido" or (case=="corregible" and len(calls)==1)
                        n = dict(destino="directo",tarea="Revisión",cita=text,estado="actual",paso="explicar",
                                 antecedente="Texto inexistente" if bad else "")
                        if case=="referencia":
                            n["referencia"]="ultima_respuesta"
                        return SimpleNamespace(model="sim",provider="local",attempts=[],finish_reason="stop",
                                               reply_text=json.dumps(dict(necesidades=[n])))
                return super().complete(*args,**kw)
        def pipe():
            with jev.tx() as (db,_):
                instance=Sim(m.get_turn(db,cid,tid))
            instance.case=case if case in CASES else "contacto"
            return instance
        try:
            pipe().generate()
        except ValueError:
            assert case=="inválido" and len(calls)==2
            with jev.tx() as (db,_):
                assert m.transcript(db,cid)[-1]["role"]=="user"
            print("OK límite de una regeneración y bloqueo de cita inventada")
            return
        assert case!="inválido"
        evidence=pipe().done["razonador"]["producido"]
        n=evidence["salida"]["necesidades"][0]
        if case=="recorte":
            assert n["antecedente"]==QUESTION and len(calls)==1
            assert evidence["reparaciones"][0]["codigo"]=="ANTECEDENTE_DISCONTINUO"
        if case=="referencia":
            assert n["antecedente"]==reply["raw_text"]
        if case=="corregible":
            assert len(calls)==2 and evidence["reparaciones"][0]["accion"]=="regenerar"
            assert pipe().failed["razonador"]["detail"]["producido"]["incidente"]["codigo"]=="ANTECEDENTE_INVALIDO"
        with jev.tx() as (db,_):
            reply=m.transcript(db,cid)[-1]
        pipe().display(Display(message_id=reply["id"],text=reply["raw_text"]))
        pipe().close()
        assert pipe().t["state"]=="closed"
        print("OK",case,len(calls),"llamadas al razonador")

anyio.run(anyio.to_thread.run_sync,run)
