"""Solo en PostgreSQL efímero sin red. Simula modelos y frontera HTTP de pagos."""
import json
import os
from unittest.mock import patch
from types import SimpleNamespace
from uuid import uuid4, uuid5

import anyio
import httpx
from fastapi import HTTPException, Request, Response

from app import integrated as engine, jev, memory, public_chat as chat
from app.checkout import checkout, Action
from app.memory_contracts import Display, Send


def test():
    assert os.environ["APP_ENV"] == "local"
    assert os.environ["DATABASE_URL"] == "postgresql://all_app@127.0.0.1/postgres"
    with jev.tx() as (db, scope):
        assert not db.execute("SELECT 1 FROM conversation LIMIT 1").fetchone()
    guide = memory.commercial_library()
    assert memory.commercial_guidance(guide, [], "ninguna")["experiencias"] == []
    assert not memory.commercial_guidance(guide, [{"faq_id":"001","fragmento":None}], "ninguna")["temas"]
    token = str(uuid4())
    request = Request(dict(type="http", headers=[(b"cookie", f"{chat.COOKIE}={token}".encode())]))
    with jev.tx() as (db, scope):
        cid = chat.conversation_id(scope, "web:"+token)
        memory.start(db, scope, token, True, chat.LIBRARY, conversation_id=cid)
        contact = memory.owner(db,token,cid)
        for version in ("V1","V2",None):
            origin = "web:"+str(uuid4())
            old_id = uuid5(scope.product_id, f"{origin}:library:{version}" if version else origin)
            memory.create_conversation(db,scope,contact,old_id,version)
            assert chat.resume(db,scope,contact,origin,True)==old_id
    print("OK recuperación de V1, V2 y original sin cambiar sus identificadores")
    values = dict(empresa="Muebles Prueba", correo="prueba@example.invalid", telefono="0990000000")
    for i, changes in enumerate([values.copy(), {"correo":"corregido@example.invalid"}]):
        values.update(changes)
        text = ("Corrijo " if i else "Quiero información. ") + " ".join(changes.values())
        with jev.tx() as (db, scope):
            assert chat.session(request, db, scope, Response())[0] == cid
            tid = memory.register(db, scope, cid, Send(request_id=uuid4(), text=text))
        def pipeline():
            with jev.tx() as (db, _):
                return engine.Pipeline(memory.get_turn(db,cid,tid))
        def model(settings, *, system_prompt, user_content, **options):
            name = next(n for n in ("razonador","comercial","redactor","historiador")
                        if system_prompt == engine.prompt(n))
            data = json.loads(user_content)
            if name == "razonador":
                assert data["orientacion_comercial"] == guide["orientacion"]
                if i:
                    assert data["ficha"]["correo"]["field_value"] == "prueba@example.invalid"
                out = dict(necesidades=[dict(destino="comercial", tarea="uso", cita=text,
                           antecedente="", paso="informar", estado="actual")])
            elif name == "comercial":
                out = dict(faq=["001"], vacios=[])
            elif name == "redactor":
                assert data["biblioteca_comercial"]["temas"][0]["id"] == "T1"
                assert "biblioteca_sectorial" not in data
                out = "Respuesta sintética"
            else:
                assert name=="historiador"
                out = dict(asunto="Prueba", pendientes=[], correcciones=[], etiquetas=[],
                           citas=[dict(mensaje=data["transcripcion"][-2]["id"], texto=text)],
                           datos=[dict(campo=k,valor=v,cita=text,corrige=bool(i)) for k,v in changes.items()])
            return SimpleNamespace(model="local",provider="simulado",attempts=[],finish_reason="stop",
                                   reply_text=out if isinstance(out,str) else json.dumps(out))
        with patch.object(engine,"generate_completion",model), patch.object(engine,"run_jev",return_value={}), patch.object(engine,"check_provider"):
            pipeline().generate()
            with jev.tx() as (db, _):
                reply = memory.transcript(db,cid)[-1]
            pipeline().display(Display(message_id=reply["id"], text=reply["raw_text"]))
            pipeline().close()
        with jev.tx() as (db, scope):
            assert memory.get_turn(db,cid,tid)["state"]=="closed"
            assert {k:v["field_value"] for k,v in memory.dossier(db,contact,cid).items()} == values
            assert db.execute("SELECT count(*) n FROM correction_witness WHERE turn_id=%s",(tid,)).fetchone()["n"] == i
            assert db.execute("SELECT count(*) n FROM conversation_context").fetchone()["n"]==i+1
            evidence = pipeline().done
            assert evidence["biblioteca"]["recuperado"]["guia_comercial"] == evidence["redactor"]["recibido"]["datos"]["biblioteca_comercial"]
            assert len(memory.transcript(db,cid))==2*(i+1)
    print("OK biblioteca, dos turnos, informe, ficha y corrección releídos")
    payment=chat.PayCreateIn(method="payphone")
    with patch.dict(os.environ,ACTIVAQR_ADMIN_KEY="",ACTIVAQR_BASE_URL="https://example.invalid"), patch.object(httpx,"post") as post:
        try:
            chat.create_payment_link(cid,payment,request)
        except HTTPException as exc:
            assert exc.status_code==503
        else:
            raise AssertionError("Falta el bloqueo sin clave")
        post.assert_not_called()
        os.environ["ACTIVAQR_ADMIN_KEY"]="ficticia"
        post.return_value=httpx.Response(200,json={"success":True,"payment_url":"https://example.invalid/test"})
        chat.create_payment_link(cid,payment,request)
        body=post.call_args.kwargs["json"]
        assert body["name"]==values["empresa"] and body["email"]==values["correo"] and body["whatsapp"]==values["telefono"]
    print("OK bloqueo sin clave y envío simulado con empresa, correo corregido y teléfono")
    with jev.tx() as (db, scope):
        initial=checkout(db,scope,cid,token)
        assert initial["order"] is None
        profile=dict(tipo_perfil="negocio",nombre_negocio=values["empresa"],email=values["correo"],whatsapp=values["telefono"])
        order=checkout(db,scope,cid,token,Action(action="save",profile=profile,source_fields=initial["source_fields"]))["order"]
    with jev.tx() as (db, scope):
        checkout(db,scope,cid,token,Action(action="confirm",version_id=order["id"]))
    with jev.tx() as (db, scope):
        saved=checkout(db,scope,cid,token)["order"]
        assert saved["profile"]==profile and saved["confirmed_at"] and not saved["verified_at"] and not saved["started_at"]
    print("OK pedido de laboratorio confirmado y releído sin iniciar pago")


async def main():
    await anyio.to_thread.run_sync(test)


if __name__=="__main__":
    anyio.run(main)
