"""Ensayo aislado con dos recomendaciones, historial y pedido previo. Sin navegador ni red externa."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4


def isolated():
    token = uuid4().hex
    os.environ.update(APP_ENV="local", DATABASE_URL="postgresql://all_app@127.0.0.1/postgres",
                      HANDOFF_API_TOKEN=token, HANDOFF_PUBLIC_BASE_URL="http://127.0.0.1",
                      EVALUATION_DIR="evaluation", BIBLIOTECARIO_CONTRACTS_DIR="contracts",
                      KNOWLEDGE_FILE="knowledge/faq.md", ACTIVAQR_PERSISTENCE_ENABLED="0")
    from app import main, integrated, jev, public_chat, handoffs, memory
    from fastapi.testclient import TestClient
    seen = []

    def completion(settings, *, system_prompt, user_content, **kwargs):
        data = json.loads(user_content)
        if system_prompt.startswith(integrated.prompt("razonador")):
            seen.append(data["pedido_actual"])
            if data["pedido_actual"]["estado"] == "pendiente_de_confirmacion":
                assert data["informe_previo"]["version"] == 1
                assert data["ficha"]["empresa"]["field_value"] == "Sol"
            out = dict(necesidades=[dict(destino="directo", tarea="Revisar ficha", cita=data["mensaje_actual"],
                       antecedente="", paso="revisar", estado="actual")], senales=[], accion="ninguna")
        elif system_prompt.startswith(integrated.prompt("redactor")):
            seen.append(data["pedido_actual"])
            out = "Revisa la vista previa de tu ficha."
        elif system_prompt.startswith(integrated.prompt("historiador")):
            msg = data["transcripcion"][-2]
            text = msg["raw_text"]
            name = text.split()[-1]
            fact = dict(campo="empresa", valor=name, cita=name, corrige=name=="Luna")
            if fact["corrige"]:
                fact.update(tipo="rectificacion", evidencia_cambio=text)
            out = dict(asunto="Ficha", pendientes=[], correcciones=[], citas=[dict(mensaje=msg["id"],texto=text)],
                       etiquetas=[], datos=[fact], resoluciones=[])
        else:
            raise AssertionError("Modelo inesperado")
        return SimpleNamespace(model="sim",provider="local",attempts=[],finish_reason="stop",
                               reply_text=out if isinstance(out,str) else json.dumps(out))

    def enter(client, code, phone="+15550100101"):
        response = client.post("/api/v1/handoffs",headers={"Authorization":"Bearer "+token},
            json=dict(event_id=str(uuid4()),client_code=code,phone_e164=phone,display_name="Ana Demo"))
        assert response.status_code == 200, response.text
        resp = client.get(response.json()["handoff_url"], follow_redirects=False)
        assert resp.status_code == 303
        signed = handoffs._verify_session(token,client.cookies[handoffs.SESSION_COOKIE_NAME])
        return signed["attribution_id"]

    def post(client, path, data=None):
        r = client.post("/api/chat/"+path,json=data,headers={"sec-fetch-site":"same-origin"})
        if r.status_code != 200:
            with jev.tx() as (db,_):
                print(db.execute("""SELECT stage, detail->'producido'->>'error' AS error
                    FROM turn_evidence WHERE status='failed' ORDER BY seq DESC LIMIT 1""").fetchone())
            raise AssertionError((r.status_code,r.text))
        return r.json()

    def turn(client, cid, text):
        t = post(client,cid+"/send",dict(text=text,request_id=str(uuid4())))["last"]
        path = cid+"/"+t["id"]+"/advance"
        answer = post(client,path)["messages"][-1]
        closed = post(client,path,dict(message_id=answer["id"],text=answer["text"]))
        assert closed["last"]["state"]=="closed"
        return closed

    with patch.object(integrated,"check_provider",lambda:None), \
         patch.object(integrated,"generate_completion",completion), \
         patch.object(integrated,"run_jev",lambda body:dict(modelo="sim",alternativas={},orientacion="directo")):
        def visitor():
            return TestClient(main.app,base_url="http://127.0.0.1")
        first = visitor()
        a = enter(first,"A")
        start = post(first,"open")
        assert not start["returning"]
        cid = start["conversation"]
        assert turn(first,cid,"Mi empresa es Sol")["ficha"]["empresa"]=="Sol"
        second = visitor()
        b = enter(second,"B")
        with jev.tx() as (db,s):
            # Simula la versión anterior con dos chats separados antes de aplicar continuidad.
            contact = db.execute("SELECT contact_id FROM conversation WHERE id=%s",(cid,)).fetchone()["contact_id"]
            db.execute("""INSERT INTO chat_payment
                (company_id,product_id,conversation_id,order_id,provider,amount_cents,remote_contact,payment_url)
                VALUES (%s,%s,%s,'demo','transfer',4025,'demo','https://activaqr.invalid/test')""",
                (s.company_id,s.product_id,cid))
            other = public_chat.resume(db,s,contact,"handoff:"+b,True)
            assert str(other)!=cid
            memory.register(db,s,other,public_chat.Send(request_id=uuid4(),text="Mensaje sin respuesta"))
            assert db.execute("SELECT state FROM conversation_turn WHERE conversation_id=%s",
                              (other,)).fetchone()["state"] == "processing"
        import psycopg
        with psycopg.connect("postgresql://postgres@127.0.0.1/postgres") as admin:
            admin.execute("DELETE FROM whatsapp_continuity WHERE contact_id=%s",(contact,))
        back = post(second,"open")
        assert back["conversation"]==cid and back["returning"] and len(back["messages"])==2
        assert back["payment"]["order_id"]=="demo" and not back["payment"]["verified"]
        edited = turn(second,cid,"Me equivoqué, mi empresa es Luna")
        assert edited["ficha"]["empresa"]=="Luna" and edited["payment"]==back["payment"]
        assert seen[-2:] == [dict(estado="pendiente_de_confirmacion",metodo="transfer",total_usd="40.25")]*2
        assert post(first,"open")["ficha"]["empresa"]=="Luna"
        with jev.tx() as (db,_):
            sources = db.execute("""SELECT i.extra_meta->>'attribution_id' AS aid FROM conversation_turn t
                JOIN input_event i ON i.id=t.input_event_id WHERE t.conversation_id=%s ORDER BY t.ordinal""",(cid,))
            assert [r["aid"] for r in sources]==[a,b]
        third = visitor()
        enter(third,"C")
        assert post(third,"open")["conversation"]==cid
        stranger = visitor()
        enter(stranger,"A","+15550100202")
        fresh = post(stranger,"open")
        assert fresh["conversation"]!=cid and not fresh["messages"] and not fresh["payment"]
        assert post(visitor(),"open")["conversation"]!=cid
        denied = stranger.post("/api/chat/"+cid+"/send",headers={"sec-fetch-site":"same-origin"},
                               json={"text":"Prueba","request_id":str(uuid4())})
        assert denied.status_code==409
        with jev.tx() as (db,_):
            assert db.execute("SELECT state FROM conversation_turn WHERE conversation_id=%s",
                              (other,)).fetchone()["state"] == "processing"
        print("QR_CONTINUITY_OK EDIT_PENDING_OK ATTRIBUTION_OK ISOLATION_OK")


def isolated_remote():
    """Continuidad en ActivaQR simulada: resolución, registro, espejo y fallos."""
    token = uuid4().hex
    os.environ.update(
        APP_ENV="local", DATABASE_URL="postgresql://all_app@127.0.0.1/postgres",
        HANDOFF_API_TOKEN=token, HANDOFF_PUBLIC_BASE_URL="http://127.0.0.1",
        EVALUATION_DIR="evaluation", BIBLIOTECARIO_CONTRACTS_DIR="contracts",
        KNOWLEDGE_FILE="knowledge/faq.md", ACTIVAQR_PERSISTENCE_ENABLED="1",
        ACTIVAQR_BIBLIOTECARIO_API_KEY="test-key",
        ACTIVAQR_BASE_URL="https://activaqr.test",
        ACTIVAQR_COMPANY_ID="11111111-1111-4111-8111-111111111111",
        ACTIVAQR_PRODUCT_ID="22222222-2222-4222-8222-222222222222",
        ACTIVAQR_CONNECTION_ID="all-test", ACTIVAQR_EXTERNAL_PREFIX="ALL-",
        ACTIVAQR_IDENTITY_LINK_ENABLED="0",
    )
    from uuid import UUID
    from app import main, integrated, jev, handoffs, memory
    from app.activaqr_adapter import ActivaQRAdapter, ActivaQRError, ActivaQRAdapter as Adapter
    from fastapi.testclient import TestClient

    # Historial sintético de 14 turnos, sin acceder a ningún servicio.
    from app import activaqr_persistence as persistence
    from types import SimpleNamespace
    cfg = SimpleNamespace(prefix="ALL-")
    turns = [({"id": i, "state": "closed"}, [
        {"id": f"{i}-{role}", "role": role, "shown": True, "raw_text": "hola"}
        for role in ("user", "assistant")]) for i in range(14)]
    history = ([dict(turn_key=f"ALL-{t['id']}", state="closed") for t, _ in turns],
               [dict(message_key=f"ALL-{m['id']}", shown=True) for _, msgs in turns for m in msgs])
    assert not list(persistence._missing_turns(cfg, turns, history))
    history[1].pop()
    history[1][1]["shown"] = False
    history[0][3]["state"] = "received"
    assert [t["id"] for t,_ in persistence._missing_turns(cfg, turns, history)] == [0,3,13]
    print("QR_HISTORY_14_OK")

    prefix = "ALL-"
    remote = {"contacts": {}, "conversations": {}, "continuity": {},
              "messages": {}, "codes": []}

    def ok(data, code=None):
        body = {"ok": True, "status": "OK", "version": "v1", "data": data}
        if code:
            body["code"] = code
        return body

    def create_conversation(self, payload):
        ext = payload["external_conversation_id"]
        ref = payload["contact"]["external_ref"]
        if ext not in remote["conversations"]:
            remote["contacts"].setdefault(ref, str(uuid4()))
            remote["conversations"][ext] = {
                "id": str(uuid4()), "contact_id": remote["contacts"][ref],
                "external_ref": ref,
            }
        conv = remote["conversations"][ext]
        return ok({"conversation": {"id": conv["id"], "contact_id": conv["contact_id"]}})

    def update_contact(self, contact_id, payload):
        return ok({"contact": {"id": contact_id}})

    def create_turn(self, conversation_id, payload):
        return ok({"turn": {"id": str(uuid4())}})

    def update_turn(self, conversation_id, turn_id, payload):
        return ok({"turn": {"id": turn_id}})

    def create_message(self, conversation_id, payload):
        remote["messages"].setdefault(conversation_id, set()).add(payload["message_key"])
        return ok({"message": {"id": str(uuid4())}})

    def get_conversation(self, conversation_id, company_id, product_id):
        return ok({"id": conversation_id, "turns": []})

    def list_messages(self, conversation_id, company_id, product_id, *, page=1, limit=200):
        keys = sorted(remote["messages"].get(conversation_id, set()))
        return ok({"messages": [{"message_key": k} for k in keys],
                   "pagination": {"has_more": False}})

    def get_whatsapp_continuity(self, company_id, product_id, contact_external_ref):
        ext = remote["continuity"].get((company_id, product_id, contact_external_ref))
        if not ext:
            return ok({"found": False, "company_id": company_id, "product_id": product_id,
                       "contact_id": remote["contacts"].get(contact_external_ref),
                       "conversation_id": None,
                       "contact_external_ref": contact_external_ref,
                       "external_conversation_id": None,
                       "created_at": None, "updated_at": None}, "not_found")
        conv = remote["conversations"][ext]
        return ok({"found": True, "company_id": company_id, "product_id": product_id,
                   "contact_id": conv["contact_id"], "conversation_id": conv["id"],
                   "contact_external_ref": contact_external_ref,
                   "external_conversation_id": ext,
                   "created_at": "2027-01-01T00:00:00.000Z",
                   "updated_at": "2027-01-01T00:00:00.000Z"})

    def register_whatsapp_continuity(self, company_id, product_id,
                                     contact_external_ref, external_conversation_id):
        conv = remote["conversations"].get(external_conversation_id)
        if not conv:
            raise ActivaQRError("Conversación inexistente.", status_code=404,
                                code="conversation_not_found")
        if conv["external_ref"] != contact_external_ref:
            raise ActivaQRError("Conversación de otro contacto.", status_code=409,
                                code="conversation_contact_mismatch")
        key = (company_id, product_id, contact_external_ref)
        existing = remote["continuity"].get(key)
        data = {"found": True, "company_id": company_id, "product_id": product_id,
                "contact_id": conv["contact_id"], "conversation_id": conv["id"],
                "contact_external_ref": contact_external_ref,
                "external_conversation_id": external_conversation_id,
                "created_at": "2027-01-01T00:00:00.000Z",
                "updated_at": "2027-01-01T00:00:00.000Z"}
        if existing and existing != external_conversation_id:
            raise ActivaQRError("Conflicto de continuidad.", status_code=409,
                                code="continuity_conflict", payload={"data": {"existing": data}})
        code = "repeated" if existing else "created"
        remote["continuity"][key] = external_conversation_id
        remote["codes"].append(code)
        return ok(data, code)

    def enter(client, code, phone):
        response = client.post("/api/v1/handoffs",
            headers={"Authorization": "Bearer " + token},
            json=dict(event_id=str(uuid4()), client_code=code, phone_e164=phone,
                      display_name="Demo Remoto"))
        assert response.status_code == 200, response.text
        resp = client.get(response.json()["handoff_url"], follow_redirects=False)
        assert resp.status_code == 303
        return handoffs._verify_session(token, client.cookies[handoffs.SESSION_COOKIE_NAME])

    def visitor():
        return TestClient(main.app, base_url="http://127.0.0.1")

    def open_chat(client):
        return client.post("/api/chat/open", headers={"sec-fetch-site": "same-origin"})

    def conversation_count():
        with jev.tx() as (db, _):
            return db.execute("SELECT count(*) AS n FROM conversation").fetchone()["n"]

    patches = [
        patch.object(integrated, "check_provider", lambda: None),
        patch.object(Adapter, "create_conversation", create_conversation),
        patch.object(Adapter, "update_contact", update_contact),
        patch.object(Adapter, "create_turn", create_turn),
        patch.object(Adapter, "update_turn", update_turn),
        patch.object(Adapter, "create_message", create_message),
        patch.object(Adapter, "get_conversation", get_conversation),
        patch.object(Adapter, "list_messages", list_messages),
        patch.object(Adapter, "get_whatsapp_continuity", get_whatsapp_continuity),
        patch.object(Adapter, "register_whatsapp_continuity", register_whatsapp_continuity),
    ]
    with patches[0], patches[1], patches[2], patches[3], patches[4], \
         patches[5], patches[6], patches[7], patches[8], patches[9]:
        phone = "+15550100303"
        first = visitor()
        enter(first, "R1", phone)
        initial = open_chat(first)
        assert initial.status_code == 200, initial.text
        cid = initial.json()["conversation"]
        assert initial.json()["persistence"]["enabled"] is True
        assert initial.json()["persistence"]["continuity"] == "created"
        with jev.tx() as (db, _):
            contact = db.execute("SELECT contact_id FROM conversation WHERE id=%s",
                                 (cid,)).fetchone()["contact_id"]
        contact_ref = prefix + str(contact)
        assert remote["continuity"][
            ("11111111-1111-4111-8111-111111111111",
             "22222222-2222-4222-8222-222222222222", contact_ref)
        ] == prefix + cid

        # Sin espejo local, el segundo escaneo recupera la conversación canónica.
        import psycopg
        with psycopg.connect("postgresql://postgres@127.0.0.1/postgres") as admin:
            admin.execute("DELETE FROM whatsapp_continuity WHERE contact_id=%s", (contact,))
        second = visitor()
        enter(second, "R2", phone)
        reopened = open_chat(second)
        assert reopened.status_code == 200, reopened.text
        assert reopened.json()["conversation"] == cid
        assert remote["codes"][-1] == "repeated"
        with jev.tx() as (db, _):
            row = db.execute("""SELECT conversation_id FROM whatsapp_continuity
                WHERE contact_id=%s""", (contact,)).fetchone()
            assert str(row["conversation_id"]) == cid

        # Si el espejo local apunta a otra conversación, gana la autoridad remota.
        with jev.tx() as (db, scope):
            alt = uuid4()
            memory.create_conversation(db, scope, contact, alt)
            db.execute("UPDATE whatsapp_continuity SET conversation_id=%s WHERE contact_id=%s",
                       (alt, contact))
        third = visitor()
        enter(third, "R3", phone)
        repaired = open_chat(third)
        assert repaired.status_code == 200, repaired.text
        assert repaired.json()["conversation"] == cid
        with jev.tx() as (db, _):
            assert str(db.execute("""SELECT conversation_id FROM whatsapp_continuity
                WHERE contact_id=%s""", (contact,)).fetchone()["conversation_id"]) == cid

        # Sin espejo y con ActivaQR caído: no se abre un hilo nuevo a ciegas.
        before = conversation_count()
        fourth = visitor()
        enter(fourth, "R4", "+15550100304")
        with patch.object(Adapter, "get_whatsapp_continuity",
                          side_effect=ActivaQRError("Sin red", code="network_error")):
            failed = open_chat(fourth)
        assert failed.status_code == 503, failed.text
        assert conversation_count() == before

        # Con espejo local, un fallo de la consulta usa el hilo ya conocido.
        with patch.object(Adapter, "get_whatsapp_continuity",
                          side_effect=ActivaQRError("Sin red", code="network_error")):
            fallback = visitor()
            enter(fallback, "R5", phone)
            known = open_chat(fallback)
        assert known.status_code == 200, known.text
        assert known.json()["conversation"] == cid

        # Otro contacto no hereda la conversación.
        other = visitor()
        enter(other, "R6", "+15550100305")
        fresh = open_chat(other)
        assert fresh.status_code == 200, fresh.text
        assert fresh.json()["conversation"] != cid
        print("QR_REMOTE_CONTINUITY_OK MIRROR_OK STRICT_FAILURE_OK ISOLATION_OK")


def isolated_reset():
    """Reset de pruebas en ActivaQR simulada: hilo nuevo, pago nuevo y auditoría local."""
    token = uuid4().hex
    os.environ.update(
        APP_ENV="local", DATABASE_URL="postgresql://all_app@127.0.0.1/postgres",
        HANDOFF_API_TOKEN=token, HANDOFF_PUBLIC_BASE_URL="http://127.0.0.1",
        EVALUATION_DIR="evaluation", BIBLIOTECARIO_CONTRACTS_DIR="contracts",
        KNOWLEDGE_FILE="knowledge/faq.md", ACTIVAQR_PERSISTENCE_ENABLED="1",
        ACTIVAQR_BIBLIOTECARIO_API_KEY="test-key",
        ACTIVAQR_BASE_URL="https://activaqr.test",
        ACTIVAQR_COMPANY_ID="11111111-1111-4111-8111-111111111111",
        ACTIVAQR_PRODUCT_ID="22222222-2222-4222-8222-222222222222",
        ACTIVAQR_CONNECTION_ID="all-test", ACTIVAQR_EXTERNAL_PREFIX="ALL-",
        ACTIVAQR_IDENTITY_LINK_ENABLED="1",
    )
    from app import main, integrated, jev, handoffs, memory, public_chat
    from app.activaqr_adapter import ActivaQRAdapter as Adapter, ActivaQRError
    from app.memory_contracts import Send
    from fastapi.testclient import TestClient

    prefix = "ALL-"
    remote = {"contacts": {}, "conversations": {}, "continuity": {},
              "messages": {}, "codes": [], "reset_calls": [], "deny_reset": False}

    def ok(data, code=None):
        body = {"ok": True, "status": "OK", "version": "v1", "data": data}
        if code:
            body["code"] = code
        return body

    def create_conversation(self, payload):
        ext = payload["external_conversation_id"]
        ref = payload["contact"]["external_ref"]
        if ext not in remote["conversations"]:
            remote["contacts"].setdefault(ref, str(uuid4()))
            remote["conversations"][ext] = {
                "id": str(uuid4()), "contact_id": remote["contacts"][ref],
                "external_ref": ref,
            }
        conv = remote["conversations"][ext]
        return ok({"conversation": {"id": conv["id"], "contact_id": conv["contact_id"]}})

    def update_contact(self, contact_id, payload):
        return ok({"contact": {"id": contact_id}})

    def create_turn(self, conversation_id, payload):
        return ok({"turn": {"id": str(uuid4())}})

    def update_turn(self, conversation_id, turn_id, payload):
        return ok({"turn": {"id": turn_id}})

    def create_message(self, conversation_id, payload):
        remote["messages"].setdefault(conversation_id, set()).add(payload["message_key"])
        return ok({"message": {"id": str(uuid4())}})

    def get_conversation(self, conversation_id, company_id, product_id):
        return ok({"id": conversation_id, "turns": []})

    def list_messages(self, conversation_id, company_id, product_id, *, page=1, limit=200):
        keys = sorted(remote["messages"].get(conversation_id, set()))
        return ok({"messages": [{"message_key": k} for k in keys],
                   "pagination": {"has_more": False}})

    def get_whatsapp_continuity(self, company_id, product_id, contact_external_ref):
        ext = remote["continuity"].get((company_id, product_id, contact_external_ref))
        if not ext:
            return ok({"found": False, "company_id": company_id, "product_id": product_id,
                       "contact_id": remote["contacts"].get(contact_external_ref),
                       "conversation_id": None,
                       "contact_external_ref": contact_external_ref,
                       "external_conversation_id": None,
                       "created_at": None, "updated_at": None}, "not_found")
        conv = remote["conversations"][ext]
        return ok({"found": True, "company_id": company_id, "product_id": product_id,
                   "contact_id": conv["contact_id"], "conversation_id": conv["id"],
                   "contact_external_ref": contact_external_ref,
                   "external_conversation_id": ext,
                   "created_at": "2027-01-01T00:00:00.000Z",
                   "updated_at": "2027-01-01T00:00:00.000Z"})

    def register_whatsapp_continuity(self, company_id, product_id,
                                     contact_external_ref, external_conversation_id):
        conv = remote["conversations"].get(external_conversation_id)
        if not conv:
            raise ActivaQRError("Conversación inexistente.", status_code=404,
                                code="conversation_not_found")
        if conv["external_ref"] != contact_external_ref:
            raise ActivaQRError("Conversación de otro contacto.", status_code=409,
                                code="conversation_contact_mismatch")
        key = (company_id, product_id, contact_external_ref)
        existing = remote["continuity"].get(key)
        data = {"found": True, "company_id": company_id, "product_id": product_id,
                "contact_id": conv["contact_id"], "conversation_id": conv["id"],
                "contact_external_ref": contact_external_ref,
                "external_conversation_id": external_conversation_id,
                "created_at": "2027-01-01T00:00:00.000Z",
                "updated_at": "2027-01-01T00:00:00.000Z"}
        if existing and existing != external_conversation_id:
            raise ActivaQRError("Conflicto de continuidad.", status_code=409,
                                code="continuity_conflict", payload={"data": {"existing": data}})
        code = "repeated" if existing else "created"
        remote["continuity"][key] = external_conversation_id
        remote["codes"].append(code)
        return ok(data, code)

    def reset_test_contact(self, company_id, product_id, contact_external_ref,
                           *, dry_run=False):
        remote["reset_calls"].append((company_id, product_id, contact_external_ref, dry_run))
        if remote["deny_reset"]:
            raise ActivaQRError("No permitido.", status_code=403,
                                code="test_reset_not_allowed")
        key = (company_id, product_id, contact_external_ref)
        continuity = 1 if remote["continuity"].pop(key, None) else 0
        ext_convs = [ext for ext, conv in remote["conversations"].items()
                     if conv["external_ref"] == contact_external_ref]
        for ext in ext_convs:
            remote["conversations"].pop(ext, None)
        return ok({"reset": True, "removed": {
            "continuity": continuity, "conversations": len(ext_convs),
            "turns": 0, "messages": 0,
        }})

    def enter(client, code, phone):
        response = client.post("/api/v1/handoffs",
            headers={"Authorization": "Bearer " + token},
            json=dict(event_id=str(uuid4()), client_code=code, phone_e164=phone,
                      display_name="Demo Reset"))
        assert response.status_code == 200, response.text
        resp = client.get(response.json()["handoff_url"], follow_redirects=False)
        assert resp.status_code == 303
        return handoffs._verify_session(token, client.cookies[handoffs.SESSION_COOKIE_NAME])

    def visitor():
        return TestClient(main.app, base_url="http://127.0.0.1")

    def post_ok(client, path, data=None):
        response = client.post("/api/chat/" + path, headers={"sec-fetch-site": "same-origin"},
                               json=data)
        assert response.status_code == 200, (response.status_code, response.text)
        return response.json()

    patches = [
        patch.object(integrated, "check_provider", lambda: None),
        patch.object(Adapter, "create_conversation", create_conversation),
        patch.object(Adapter, "update_contact", update_contact),
        patch.object(Adapter, "create_turn", create_turn),
        patch.object(Adapter, "update_turn", update_turn),
        patch.object(Adapter, "create_message", create_message),
        patch.object(Adapter, "get_conversation", get_conversation),
        patch.object(Adapter, "list_messages", list_messages),
        patch.object(Adapter, "get_whatsapp_continuity", get_whatsapp_continuity),
        patch.object(Adapter, "register_whatsapp_continuity", register_whatsapp_continuity),
        patch.object(Adapter, "reset_test_contact", reset_test_contact),
    ]
    with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], \
         patches[6], patches[7], patches[8], patches[9], patches[10]:
        phone = "+15550100303"
        client = visitor()
        enter(client, "S1", phone)
        opened = post_ok(client, "open")
        cid1 = opened["conversation"]
        with jev.tx() as (db, scope):
            contact = db.execute("SELECT contact_id FROM conversation WHERE id=%s",
                                 (cid1,)).fetchone()["contact_id"]
            memory.register(db, scope, cid1, Send(request_id=uuid4(), text="Historial anterior"))
            db.execute("""INSERT INTO chat_payment
                (company_id,product_id,conversation_id,order_id,provider,amount_cents,
                 remote_contact,payment_url)
                VALUES (%s,%s,%s,'ALL-PRUEBA','transfer',4025,'demo',
                        'https://activaqr.invalid/test')""",
                (scope.company_id, scope.product_id, cid1))
        contact_ref = prefix + str(contact)
        remote_key = ("11111111-1111-4111-8111-111111111111",
                      "22222222-2222-4222-8222-222222222222", contact_ref)
        assert remote["continuity"][remote_key] == prefix + cid1
        assert post_ok(client, "open")["payment"]["order_id"] == "ALL-PRUEBA"

        reset = post_ok(client, cid1 + "/send",
                        {"text": " /RESET ", "request_id": str(uuid4())})
        cid2 = reset["conversation"]
        assert cid2 != cid1 and reset["messages"] == [] and reset["payment"] is None
        assert remote["reset_calls"][-1] == (
            "11111111-1111-4111-8111-111111111111",
            "22222222-2222-4222-8222-222222222222", contact_ref, False,
        )
        assert remote_key not in remote["continuity"]
        with jev.tx() as (db, _):
            mirror = db.execute("""SELECT conversation_id FROM whatsapp_continuity
                WHERE contact_id=%s""", (contact,)).fetchone()
            assert str(mirror["conversation_id"]) == cid2
            assert db.execute("""SELECT count(*) AS n FROM conversation_message m
                JOIN conversation_turn t ON t.id=m.turn_id
                WHERE t.conversation_id=%s""", (cid1,)).fetchone()["n"] == 1
            assert db.execute("SELECT count(*) AS n FROM chat_payment WHERE conversation_id=%s",
                              (cid1,)).fetchone()["n"] == 1
            assert db.execute("SELECT count(*) AS n FROM conversation_turn WHERE conversation_id=%s",
                              (cid2,)).fetchone()["n"] == 0

        # El widget recarga y /open debe abrir el hilo nuevo y registrar su continuidad.
        reopened = post_ok(client, "open")
        assert reopened["conversation"] == cid2
        assert reopened["messages"] == [] and reopened["payment"] is None
        assert reopened["persistence"]["enabled"] is True
        assert reopened["persistence"]["continuity"] == "created"
        assert remote["continuity"][remote_key] == prefix + cid2
        assert prefix + cid2 in remote["conversations"]
        assert db_count(contact) == 2

        # Un contacto no permitido recibe 403 y no se le crea otro hilo local.
        remote["deny_reset"] = True
        denied = client.post("/api/chat/" + cid2 + "/send",
                             headers={"sec-fetch-site": "same-origin"},
                             json={"text": "/reset", "request_id": str(uuid4())})
        assert denied.status_code == 403, denied.text
        remote["deny_reset"] = False
        with jev.tx() as (db, _):
            assert str(db.execute("""SELECT conversation_id FROM whatsapp_continuity
                WHERE contact_id=%s""", (contact,)).fetchone()["conversation_id"]) == cid2
        assert post_ok(client, "open")["conversation"] == cid2
        assert db_count(contact) == 2
        print("REMOTE_RESET_OK CLEAN_HISTORY_OK NEW_PAYMENT_OK LOCAL_AUDIT_OK DENIED_OK")


def db_count(contact):
    from app import jev
    with jev.tx() as (db, _):
        return db.execute("SELECT count(*) AS n FROM conversation WHERE contact_id=%s",
                          (contact,)).fetchone()["n"]


def run(scenario="isolated"):
    root = Path(__file__).resolve().parents[1]
    name = "all-qr-" + uuid4().hex[:12]
    def docker(*args,data=None):
        subprocess.run(["docker",*args],input=data,check=True)
    def sql(body):
        docker("exec","-i",name,"psql","-Xq","-v","ON_ERROR_STOP=1","-U","postgres",data=body.encode())
    docker("run","--pull=never","--rm","-d","--network=none","--name",name,
           "-e","POSTGRES_HOST_AUTH_METHOD=trust","postgres:18-alpine")
    try:
        for _ in range(60):
            if not subprocess.call(["docker","exec",name,"pg_isready","-q","-h","127.0.0.1","-U","postgres"]):
                break
            time.sleep(.5)
        else:
            raise TimeoutError(name)
        sql("""CREATE ROLE all_app LOGIN NOBYPASSRLS; CREATE ROLE all_readonly;
            ALTER DEFAULT PRIVILEGES GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO all_app;
            ALTER DEFAULT PRIVILEGES GRANT USAGE,SELECT ON SEQUENCES TO all_app;""")
        for path in sorted((root/"db/migrations").glob("*.sql")):
            up,down = path.read_text(encoding="utf8").split("-- migrate:down",1)
            sql(up)
            if path.name.endswith("_whatsapp_continuity.sql"):
                rollback = down
        sql((root/"db/seeds/001_demo_data.sql").read_text(encoding="utf8"))
        bundle = io.BytesIO()
        with tarfile.open(fileobj=bundle,mode="w") as tar:
            for path in (root/"apps/api/app").glob("*.py"):
                tar.add(path,arcname="app/"+path.name)
            product = root/"products/activaqr/contacto-digital"
            for path in (product/"evaluation").iterdir():
                if path.suffix in {".md",".json"}:
                    tar.add(path,arcname="evaluation/"+path.name)
            tar.add(product/"knowledge/biblioteca-comercial.json",arcname="knowledge/biblioteca-comercial.json")
            tar.add(root/".agents/skills/bibliotecario-datos/contracts",arcname="contracts")
            tar.add(__file__,arcname="test.py")
        docker("run","--pull=never","--rm","-i","--network=container:"+name,
               "--workdir","/tmp/test","--entrypoint","sh","constructordebots-api:latest",
               "-ec","tar xf - && python test.py "+scenario,data=bundle.getvalue())
        sql(rollback)
        print("QR_DOWN_OK")
    finally:
        docker("rm","-f",name)


if __name__ == "__main__":
    if sys.argv[1:] == ["isolated"]:
        isolated()
    elif sys.argv[1:] == ["isolated-remote"]:
        isolated_remote()
    elif sys.argv[1:] == ["isolated-reset"]:
        isolated_reset()
    else:
        run("isolated")
        run("isolated-remote")
        run("isolated-reset")
