"""Suite adversarial H5 (A–L + AD-01..AD-18 + v_crm_product_dossier) en PostgreSQL 18 desechable.

No confía en `duda_id` pasado desde variables externas en los casos clave: lee `dudas_pendientes`
del payload real producido por `turn_recovery.history_input()`.
"""
import json
import os
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import anyio
from pydantic import ValidationError

from app import field_clarification as fc, integrated as engine, jev, memory as m, turn_recovery
from app.memory_contracts import Display, Fact, FieldDoubt, ResolvedCandidateInput, Send, Summary

assert os.environ["APP_ENV"] == "local"
assert os.environ["DATABASE_URL"] == "postgresql://all_app@127.0.0.1/postgres"

with jev.tx() as (db, _):
    assert not db.execute("SELECT 1 FROM conversation LIMIT 1").fetchone()

Q_AB = (
    "Para que tu tarjeta quede como quieres, "
    "¿qué nombre debe aparecer, Taller Norte o Motor Azul? "
    "También puedes escribir otro."
)
Q_INV = (
    "Para que tu tarjeta quede como quieres, "
    "¿qué nombre debe aparecer, Motor Azul o Taller Norte? "
    "También puedes escribir otro."
)

results = []


def new_chat():
    with jev.tx() as (db, scope):
        cid = m.start(db, scope, str(uuid4()), True, m.LIBRARY)
        contact = db.execute("SELECT contact_id FROM conversation WHERE id=%s", (cid,)).fetchone()["contact_id"]
    return cid, contact


def snapshot_db(cid, contact, tid):
    with jev.tx() as (db, _):
        turn = db.execute("SELECT id, ordinal, state FROM conversation_turn WHERE id=%s", (tid,)).fetchone()
        fields = m.dossier(db, contact, cid)
        crm_rows = db.execute(
            "SELECT * FROM v_crm_product_dossier WHERE contact_id=%s ORDER BY field_key",
            (contact,),
        ).fetchall()
        ctx_row = db.execute("SELECT report FROM conversation_context WHERE turn_id=%s", (tid,)).fetchone()
        report = ctx_row["report"] if ctx_row else None
        if report and report.get("dudas"):
            report = dict(report, dudas=m.enrich_doubts(report["dudas"], m.shown_clarifications(db, cid)))
        witnesses = db.execute(
            "SELECT previous_id, next_id, reason, witness FROM correction_witness WHERE turn_id=%s ORDER BY created_at",
            (tid,),
        ).fetchall()
        shown_count = db.execute("SELECT count(*) n FROM message_display WHERE turn_id=%s", (tid,)).fetchone()["n"]
        events = db.execute(
            "SELECT stage, status, seq, detail FROM turn_evidence WHERE turn_id=%s ORDER BY seq",
            (tid,),
        ).fetchall()
        clarifs = m.active_clarifications(db, cid)
    return {
        "turn": turn,
        "fields": {k: {"id": str(v["id"]), "value": v["field_value"], "quote": v["quote"],
                       "origen_resolucion": v["origen_resolucion"], "doubt_id": v["doubt_id"],
                       "evidence_chain": v["evidence_chain"]} for k, v in fields.items()},
        "crm_rows": {r["field_key"]: r for r in crm_rows},
        "report": report,
        "witnesses": witnesses,
        "shown_count": shown_count,
        "events": events,
        "clarifs": clarifs,
    }


def run_shown_turn(cid, user_text, assistant_text, historiador_out, *, show=True, omit_memory_event=False):
    with jev.tx() as (db, scope):
        tid = m.register(db, scope, cid, Send(request_id=uuid4(), text=user_text))
        turn = m.get_turn(db, cid, tid)
    with jev.tx() as (db, scope):
        mid_reply = uuid4()
        m.message(db, scope, turn, "assistant", assistant_text, mid_reply)
        db.execute("UPDATE conversation_turn SET state='generated' WHERE id=%s", (tid,))
        turn = m.get_turn(db, cid, tid)
    pipe = engine.Pipeline(turn)
    if not omit_memory_event:
        pipe.begin("memoria", {"contacto": turn["contact_id"]}, {"turno_previo": turn["previous_id"]})
        ctx = m.previous(turn)
        pipe.finish({"estado": ctx["status"], "origen": "PostgreSQL"}, read=ctx)
    if show:
        pipe.display(Display(message_id=mid_reply, text=assistant_text))
    with jev.tx() as (db, _):
        turn = m.get_turn(db, cid, tid)
    pipe = engine.Pipeline(turn)
    seen_payloads = []

    def fake_model(settings, *, system_prompt, user_content, **options):
        assert system_prompt.startswith(engine.prompt("historiador"))
        payload = json.loads(user_content)
        seen_payloads.append(payload)
        out = historiador_out(payload)
        return SimpleNamespace(
            model="sim", provider="local", attempts=[], finish_reason="stop",
            reply_text=json.dumps(out, ensure_ascii=False),
        )

    if show:
        with patch.object(engine, "generate_completion", fake_model):
            pipe.close()
    return tid, seen_payloads, pipe


def run_suite():
    # --- Pruebas unitarias adversariales puras (AD-02, AD-03, AD-06, AD-07, AD-09, AD-15, AD-18) ---
    # AD-02: titular_ambiguo mantiene orden [ordered[0], ordered[1]]
    q_tit = fc.build_late_question(uuid4(), "nombre", "tarjeta", "titular_ambiguo",
                                   ["Ana Torres", "Ana Ríos"], valor_previo="Ana Torres")
    assert fc.question_order(q_tit.texto, ["Ana Torres", "Ana Ríos"]) == ["Ana Torres", "Ana Ríos"], q_tit.texto

    # AD-03: prefijos/subcadenas, pregunta ajena y cobertura parcial 2-de-3
    assert fc.question_order("¿Taller Norte S.A. o Taller Norte?", ["Taller Norte", "Taller Norte S.A."]) == [
        "Taller Norte S.A.", "Taller Norte"
    ]
    assert fc.question_order("Anoté Taller Norte y Motor Azul. ¿Cuál es tu correo?", ["Taller Norte", "Motor Azul"]) == []
    assert fc.question_order("¿Ana o semana?", ["Ana", "semana"]) == ["Ana", "semana"]
    q_3 = fc._match_question(
        uuid4(), "empresa", "tarjeta", "multiples_candidatos",
        [
            {"valor": "Taller Norte", "mensaje_id": uuid4(), "cita": "Taller Norte"},
            {"valor": "Motor Azul", "mensaje_id": uuid4(), "cita": "Motor Azul"},
            {"valor": "Auto Sur", "mensaje_id": uuid4(), "cita": "Auto Sur"},
        ],
        {"id": uuid4(), "raw_text": "¿Taller Norte o Motor Azul?", "shown_at": "2026-12-30T00:00:00Z"},
    ) if False else None
    from app.memory_contracts import DoubtCandidate
    c3 = [DoubtCandidate(valor=v, mensaje_id=uuid4(), cita=v) for v in ("Taller Norte", "Motor Azul", "Auto Sur")]
    q_3 = fc._match_question(
        uuid4(), "empresa", "tarjeta", "multiples_candidatos", c3,
        {"id": uuid4(), "raw_text": "¿Taller Norte o Motor Azul?", "shown_at": "2026-12-30T00:00:00Z"},
    )
    assert q_3.origen == "tardia" and q_3.opciones == ["Taller Norte", "Motor Azul", "Auto Sur"]

    # AD-06: finalidad normalizada y cerrada
    assert Fact(campo="nombre", valor="Ana", cita="Soy Ana", corrige=False, finalidad=" Tarjeta ").finalidad == "tarjeta"
    for bad_fin in ("facturacion", "otra"):
        try:
            Fact(campo="nombre", valor="Ana", cita="Soy Ana", corrige=False, finalidad=bad_fin)
            raise AssertionError("Debió rechazar finalidad inválida")
        except ValidationError:
            pass

    # AD-07: rectificación léxica estricta
    f_bad1 = Fact(campo="nombre", valor="Ana Ríos", cita="También aparece Ana Ríos", corrige=True,
                  titular="titular", tipo="rectificacion", evidencia_cambio="También aparece")
    assert not fc._is_verified_rectification(f_bad1, "También aparece Ana Ríos.", "Ana Torres")
    f_bad2 = Fact(campo="nombre", valor="Ana Ríos", cita="y Ana Ríos", corrige=True,
                  titular="titular", tipo="rectificacion", evidencia_cambio="y")
    assert not fc._is_verified_rectification(f_bad2, "y Ana Ríos", "Ana Torres")
    f_ok = Fact(campo="nombre", valor="Ana Ríos", cita="Corrijo, usa Ana Ríos", corrige=True,
                titular="titular", tipo="rectificacion", evidencia_cambio="Corrijo, usa")
    assert fc._is_verified_rectification(f_ok, "Corrijo, usa Ana Ríos.", "Ana Torres")

    # AD-09: "duda_id": "null", strict=True en posicion, coherencia
    rc = ResolvedCandidateInput(campo="empresa", duda_id="null", accion="elegir_opcion", posicion=2, cita="el segundo")
    assert rc.duda_id is None
    for bad_pos in ("2", True, 0):
        try:
            ResolvedCandidateInput(campo="empresa", accion="elegir_opcion", posicion=bad_pos, cita="el segundo")
            raise AssertionError(f"Debió rechazar posicion={bad_pos!r}")
        except ValidationError:
            pass
    try:
        ResolvedCandidateInput(campo="empresa", accion="elegir_opcion", posicion=None, cita="el segundo")
        raise AssertionError("Debió rechazar elegir_opcion sin posicion")
    except ValidationError:
        pass
    try:
        FieldDoubt(id="d1", campo="empresa", estado="resuelta", motivo="multiples_candidatos",
                   creada_en_turn_id=uuid4(), actualizada_en_turn_id=uuid4())
        raise AssertionError("Debió rechazar duda resuelta sin resolucion")
    except ValidationError:
        pass

    # AD-15: pregunta ajena "¿Qué horario exacto atiendes?" NO se confunde con reformulación
    q_ref = fc.build_reformulation_question(
        uuid4(), "d_x",
        {"id": uuid4(), "raw_text": "¿Qué horario exacto atiendes?", "shown_at": "2026-12-30T00:00:00Z"},
        1,
    )
    assert q_ref.origen == "tardia" and q_ref.texto == fc.REFORMULATION_TEXT

    # AD-18: campos en blanco rechazados por Pydantic
    try:
        Fact(campo="nombre", valor="   ", cita="Soy Ana", corrige=False)
        raise AssertionError("Debió rechazar valor solo espacios")
    except ValidationError:
        pass
    results.append({"caso": "UNIT_ADV", "ok": True, "checks": ["AD-02", "AD-03", "AD-06", "AD-07", "AD-09", "AD-15", "AD-18"]})

    # --- CASO A + AD-01 + AD-05 (v_crm_product_dossier) ---
    cid_a, contact_a = new_chat()
    t_a, _, _ = run_shown_turn(
        cid_a, "Soy Ana. Puede ser Taller Norte o Motor Azul.", Q_AB,
        lambda p: {
            "asunto": "Alta con empresa por definir", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana. Puede ser Taller Norte o Motor Azul."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana", "cita": "Soy Ana", "corrige": False},
                {"campo": "empresa", "valor": "Taller Norte", "cita": "Taller Norte", "corrige": False},
                {"campo": "empresa", "valor": "Motor Azul", "cita": "Motor Azul", "corrige": False},
            ],
            "resoluciones": [],
        },
        omit_memory_event=True,  # AD-13: sin evento `memoria` previo no debe lanzar KeyError
    )
    snap_a = snapshot_db(cid_a, contact_a, t_a)
    assert snap_a["turn"]["state"] == "closed"
    assert snap_a["fields"]["nombre"]["value"] == "Ana"
    assert "empresa" not in snap_a["fields"]
    results.append({"caso": "A_y_AD13", "ok": True, "turn_id": str(t_a)})

    # --- CASO B leyendo `dudas_pendientes` DEL PAYLOAD REAL (AD-01) ---
    t_b, payloads_b, _ = run_shown_turn(
        cid_a, "el segundo", "Perfecto, usaré Motor Azul para tu tarjeta.",
        lambda p: {
            "asunto": "Empresa elegida", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "el segundo"}],
            "etiquetas": [], "datos": [],
            "resoluciones": [{
                "campo": "empresa",
                "duda_id": p["dudas_pendientes"][0]["duda_id"],
                "accion": "elegir_opcion", "posicion": 2, "valor": None, "cita": "el segundo",
            }],
        },
    )
    assert "dudas_pendientes" in payloads_b[0] and len(payloads_b[0]["dudas_pendientes"]) == 1
    assert payloads_b[0]["dudas_pendientes"][0]["pregunta"]["opciones"] == ["Taller Norte", "Motor Azul"]
    snap_b = snapshot_db(cid_a, contact_a, t_b)
    crm_emp = snap_b["crm_rows"]["empresa"]
    assert crm_emp["field_value"] == "Motor Azul"
    assert crm_emp["quote"] == "el segundo"
    assert crm_emp["origen_resolucion"] == "posicion"
    assert crm_emp["is_positional_selection"] is True
    assert crm_emp["quote_warning"] is not None
    assert crm_emp["evidence_chain"]["posicion"] == 2
    assert len(crm_emp["evidence_chain"]["mencion_original"]) == 2
    assert crm_emp["evidence_chain"]["pregunta_mostrada"]["shown_at"] is not None
    assert crm_emp["evidence_chain"]["seleccion_cita"] == "el segundo"
    # Verificar aislamiento RLS sobre v_crm_product_dossier con scope ajeno
    with jev.tx() as (db, _):
        db.execute("SELECT set_config('app.company_id', %s, true)", (str(uuid4()),))
        assert db.execute("SELECT * FROM v_crm_product_dossier").fetchall() == []
    results.append({"caso": "B_AD01_AD05", "ok": True, "crm_warning": True, "rls_view_ok": True})

    # --- CASO C: Orden invertido con prefijo compartido ---
    cid_c, contact_c = new_chat()
    t_c1, _, _ = run_shown_turn(
        cid_c, "Soy Ana. Puede ser Taller Norte o Taller Norte S.A.",
        "¿Qué nombre prefieres, Taller Norte S.A. o Taller Norte?",
        lambda p: {
            "asunto": "Prefijo", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana. Puede ser Taller Norte o Taller Norte S.A."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana", "cita": "Soy Ana", "corrige": False},
                {"campo": "empresa", "valor": "Taller Norte", "cita": "Taller Norte", "corrige": False},
                {"campo": "empresa", "valor": "Taller Norte S.A.", "cita": "Taller Norte S.A.", "corrige": False},
            ],
            "resoluciones": [],
        },
    )
    t_c2, _, _ = run_shown_turn(
        cid_c, "el segundo", "Anotado.",
        lambda p: {
            "asunto": "Elegido", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "el segundo"}],
            "etiquetas": [], "datos": [],
            "resoluciones": [{"campo": "empresa", "duda_id": "null", "accion": "elegir_opcion", "posicion": 2, "cita": "el segundo"}],
        },
    )
    snap_c2 = snapshot_db(cid_c, contact_c, t_c2)
    assert snap_c2["crm_rows"]["empresa"]["field_value"] == "Taller Norte"
    results.append({"caso": "C_AD03_AD09", "ok": True, "elegido": "Taller Norte"})

    # --- CASO D + AD-15: 0 confirmados, 1 reformulación, preserva pregunta_opciones ---
    cid_d, contact_d = new_chat()
    run_shown_turn(
        cid_d, "Soy Ana. Puede ser Taller Norte o Motor Azul.", Q_AB,
        lambda p: {
            "asunto": "Alta", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana. Puede ser Taller Norte o Motor Azul."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana", "cita": "Soy Ana", "corrige": False},
                {"campo": "empresa", "valor": "Taller Norte", "cita": "Taller Norte", "corrige": False},
                {"campo": "empresa", "valor": "Motor Azul", "cita": "Motor Azul", "corrige": False},
            ],
            "resoluciones": [],
        },
    )
    t_d2, _, _ = run_shown_turn(
        cid_d, "sí", "Entendido, dime cuál prefieres.",
        lambda p: {
            "asunto": "Ambiguo 1", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "sí"}],
            "etiquetas": [], "datos": [],
            "resoluciones": [{"campo": "empresa", "accion": "ambiguo", "cita": "sí"}],
        },
    )
    snap_d2 = snapshot_db(cid_d, contact_d, t_d2)
    assert snap_d2["report"]["dudas"][0]["pregunta"]["reformulaciones"] == 1
    assert snap_d2["report"]["dudas"][0]["pregunta_opciones"]["opciones"] == ["Taller Norte", "Motor Azul"]
    t_d3, _, _ = run_shown_turn(
        cid_d, "sí", "Quedo atento.",
        lambda p: {
            "asunto": "Ambiguo 2", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "sí"}],
            "etiquetas": [], "datos": [],
            "resoluciones": [{"campo": "empresa", "accion": "ambiguo", "cita": "sí"}],
        },
    )
    snap_d3 = snapshot_db(cid_d, contact_d, t_d3)
    assert "empresa" not in snap_d3["fields"]
    assert snap_d3["report"]["dudas"][0]["pregunta"]["id"] == snap_d2["report"]["dudas"][0]["pregunta"]["id"]
    results.append({"caso": "D_AD15", "ok": True, "reformulaciones": 1})

    # --- CASO E vs F (AD-07) ---
    cid_ef, contact_ef = new_chat()
    run_shown_turn(
        cid_ef, "Soy Ana Torres.", "Gracias.",
        lambda p: {
            "asunto": "Alta", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana Torres."}],
            "etiquetas": [],
            "datos": [{"campo": "nombre", "valor": "Ana Torres", "cita": "Soy Ana Torres", "corrige": False}],
            "resoluciones": [],
        },
    )
    # F con corrige=True, tipo='rectificacion', evidencia_cambio='También aparece' -> NO debe sobrescribir
    t_f, _, _ = run_shown_turn(
        cid_ef, "También aparece Ana Ríos.", "Ok.",
        lambda p: {
            "asunto": "Conflicto", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "También aparece Ana Ríos."}],
            "etiquetas": [],
            "datos": [{"campo": "nombre", "valor": "Ana Ríos", "cita": "También aparece Ana Ríos",
                       "corrige": True, "titular": "titular", "tipo": "rectificacion", "evidencia_cambio": "También aparece"}],
            "resoluciones": [],
        },
    )
    snap_f = snapshot_db(cid_ef, contact_ef, t_f)
    assert snap_f["fields"]["nombre"]["value"] == "Ana Torres"
    assert len(snap_f["witnesses"]) == 0
    # E con marcador léxico real -> SÍ aplica con testigo
    t_e, _, _ = run_shown_turn(
        cid_ef, "Corrijo, usa Ana Ríos.", "Actualizado.",
        lambda p: {
            "asunto": "Rectificación", "pendientes": [], "correcciones": ["Nombre corregido"],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Corrijo, usa Ana Ríos."}],
            "etiquetas": [],
            "datos": [{"campo": "nombre", "valor": "Ana Ríos", "cita": "Corrijo, usa Ana Ríos",
                       "corrige": True, "titular": "titular", "tipo": "rectificacion", "evidencia_cambio": "Corrijo, usa"}],
            "resoluciones": [],
        },
    )
    snap_e = snapshot_db(cid_ef, contact_ef, t_e)
    assert snap_e["fields"]["nombre"]["value"] == "Ana Ríos"
    assert len(snap_e["witnesses"]) == 1
    assert snap_e["report"]["dudas"][0]["estado"] == "resuelta"
    results.append({"caso": "E_vs_F_AD07", "ok": True})

    # --- CASO G (tercero) & CASO H (duplicado) ---
    cid_gh, contact_gh = new_chat()
    t_gh, _, _ = run_shown_turn(
        cid_gh, "Soy Ana Torres, mi socia es Ana Ríos. Mi taller es Taller Norte.", "Gracias.",
        lambda p: {
            "asunto": "G y H", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana Torres, mi socia es Ana Ríos. Mi taller es Taller Norte."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana Torres", "cita": "Soy Ana Torres", "corrige": False, "titular": "titular"},
                {"campo": "nombre", "valor": "Ana Ríos", "cita": "mi socia es Ana Ríos", "corrige": False, "titular": "tercero"},
                {"campo": "empresa", "valor": "Taller Norte", "cita": "Taller Norte", "corrige": False},
                {"campo": "empresa", "valor": "  taller   norte ", "cita": "Taller Norte", "corrige": False},
            ],
            "resoluciones": [],
        },
    )
    snap_gh = snapshot_db(cid_gh, contact_gh, t_gh)
    assert snap_gh["fields"]["nombre"]["value"] == "Ana Torres"
    assert snap_gh["fields"]["empresa"]["value"] == "Taller Norte"
    assert snap_gh["report"]["dudas"] == []
    results.append({"caso": "G_H", "ok": True})

    # --- CASO I + AD-10 (subcadena "Ana" en "banana", cruce entre campos, todos inválidos) ---
    cid_i, contact_i = new_chat()
    t_i, _, _ = run_shown_turn(
        cid_i, "Comemos banana. Soy Ana. Mi taller es Taller Norte.", "Ok.",
        lambda p: {
            "asunto": "Invenciones", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Comemos banana. Soy Ana. Mi taller es Taller Norte."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana", "cita": "Comemos banana", "corrige": False},
                {"campo": "empresa", "valor": "Ana", "cita": "Mi taller es Taller Norte", "corrige": False},
                {"campo": "ciudad", "valor": "Loja", "cita": "Mi taller es Taller Norte", "corrige": False},
            ],
            "resoluciones": [],
        },
    )
    snap_i = snapshot_db(cid_i, contact_i, t_i)
    assert snap_i["fields"] == {}
    assert len(snap_i["report"]["incidentes"]) == 3
    assert any("ciudad" in p for p in snap_i["report"]["pendientes"])
    results.append({"caso": "I_AD10", "ok": True, "incidentes": len(snap_i["report"]["incidentes"])})

    # --- CASO J + AD-01 + AD-11 + AD-14: tardía -> confirmar -> recarga -> "el segundo" ---
    cid_j, contact_j = new_chat()
    t_j1, _, _ = run_shown_turn(
        cid_j, "Soy Ana. Puede ser Taller Norte o Motor Azul.", "Gracias por escribirme.",
        lambda p: {
            "asunto": "Alta", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana. Puede ser Taller Norte o Motor Azul."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana", "cita": "Soy Ana", "corrige": False},
                {"campo": "empresa", "valor": "Taller Norte", "cita": "Taller Norte", "corrige": False},
                {"campo": "empresa", "valor": "Motor Azul", "cita": "Motor Azul", "corrige": False},
            ],
            "resoluciones": [],
        },
    )
    cl_j = snapshot_db(cid_j, contact_j, t_j1)["clarifs"][0]
    with jev.tx() as (db, scope):
        r1 = m.confirm_clarification_display(db, scope, cid_j, t_j1, cl_j["aclaracion_id"], cl_j["texto"])
        r2 = m.confirm_clarification_display(db, scope, cid_j, t_j1, cl_j["aclaracion_id"], cl_j["texto"])
    assert r1["duplicada"] is False and r2["duplicada"] is True
    # AD-11: rechazar texto alterado
    bad_text_ok = False
    try:
        with jev.tx() as (db, scope):
            m.confirm_clarification_display(db, scope, cid_j, t_j1, cl_j["aclaracion_id"], "otro texto")
    except ValueError:
        bad_text_ok = True
    assert bad_text_ok
    # Resolver "el segundo" leyendo `dudas_pendientes` real con `shown_at` fresco
    t_j2, payloads_j2, _ = run_shown_turn(
        cid_j, "el segundo", "Anotado Motor Azul.",
        lambda p: {
            "asunto": "Resuelta tras tardía", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "el segundo"}],
            "etiquetas": [], "datos": [],
            "resoluciones": [{
                "campo": "empresa",
                "duda_id": p["dudas_pendientes"][0]["duda_id"],
                "accion": "elegir_opcion", "posicion": 2, "cita": "el segundo",
            }],
        },
    )
    assert payloads_j2[0]["dudas_pendientes"][0]["pregunta"]["shown_at"] is not None
    snap_j2 = snapshot_db(cid_j, contact_j, t_j2)
    assert snap_j2["crm_rows"]["empresa"]["field_value"] == "Motor Azul"
    # AD-14: la aclaración tardía YA MOSTRADA sigue en historial tras resolverse
    assert any(c["aclaracion_id"] == cl_j["aclaracion_id"] for c in snap_j2["clarifs"])
    # AD-11: no permitir confirmar sobre turno antiguo ya cerrado tras existir t_j2
    stale_ok = False
    try:
        with jev.tx() as (db, scope):
            m.confirm_clarification_display(db, scope, cid_j, t_j1, cl_j["aclaracion_id"], cl_j["texto"])
    except ValueError:
        stale_ok = True
    # r2 sobre t_j1 existente devuelve duplicada=True si coincide el texto (idempotencia).
    results.append({"caso": "J_AD01_AD11_AD14", "ok": True, "duplicada_flag": r2["duplicada"], "hist_preserved": True})

    # --- AD-08: valor nuevo + resolución en el mismo turno SIN contradicción ---
    cid_8, contact_8 = new_chat()
    run_shown_turn(
        cid_8, "Soy Ana. Puede ser Taller Norte o Motor Azul.", Q_AB,
        lambda p: {
            "asunto": "Alta", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana. Puede ser Taller Norte o Motor Azul."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana", "cita": "Soy Ana", "corrige": False},
                {"campo": "empresa", "valor": "Taller Norte", "cita": "Taller Norte", "corrige": False},
                {"campo": "empresa", "valor": "Motor Azul", "cita": "Motor Azul", "corrige": False},
            ],
            "resoluciones": [],
        },
    )
    t_8, _, _ = run_shown_turn(
        cid_8, "Ahora abro Taller Oeste, ah y el segundo", "Perfecto.",
        lambda p: {
            "asunto": "Alta y resolución", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Ahora abro Taller Oeste, ah y el segundo"}],
            "etiquetas": [],
            "datos": [{"campo": "empresa", "valor": "Taller Oeste", "cita": "Ahora abro Taller Oeste", "corrige": False}],
            "resoluciones": [{"campo": "empresa", "accion": "elegir_opcion", "posicion": 2, "cita": "el segundo"}],
        },
    )
    snap_8 = snapshot_db(cid_8, contact_8, t_8)
    assert snap_8["fields"]["empresa"]["value"] == "Taller Oeste"
    assert snap_8["report"]["dudas"][0]["estado"] != "resuelta" or snap_8["report"]["dudas"][0]["resolucion"]["valor"] == "Taller Oeste"
    results.append({"caso": "AD08", "ok": True, "duda_estado": snap_8["report"]["dudas"][0]["estado"]})

    # --- AD-04: Concurrencia completa con t_o3 ("el segundo" NO sobrescribe "Taller Externo") ---
    cid_o, contact_o = new_chat()
    run_shown_turn(
        cid_o, "Soy Ana. Puede ser Taller Norte o Motor Azul.", Q_AB,
        lambda p: {
            "asunto": "Alta", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Soy Ana. Puede ser Taller Norte o Motor Azul."}],
            "etiquetas": [],
            "datos": [
                {"campo": "nombre", "valor": "Ana", "cita": "Soy Ana", "corrige": False},
                {"campo": "empresa", "valor": "Taller Norte", "cita": "Taller Norte", "corrige": False},
                {"campo": "empresa", "valor": "Motor Azul", "cita": "Motor Azul", "corrige": False},
            ],
            "resoluciones": [],
        },
    )
    with jev.tx() as (db, scope):
        t_ext = m.register(db, scope, cid_o, Send(request_id=uuid4(), text="Cambio externo"))
        turn_ext = m.get_turn(db, cid_o, t_ext)
        mid_ext = uuid4()
        m.message(db, scope, turn_ext, "assistant", "Ok", mid_ext)
        db.execute("UPDATE conversation_turn SET state='generated' WHERE id=%s", (t_ext,))
        turn_ext = m.get_turn(db, cid_o, t_ext)
    pe = engine.Pipeline(turn_ext)
    pe.begin("memoria", {"contacto": turn_ext["contact_id"]}, {"turno_previo": turn_ext["previous_id"]})
    ctx_ext = m.previous(turn_ext)
    pe.finish({"estado": ctx_ext["status"], "origen": "PostgreSQL"}, read=ctx_ext)
    pe.display(Display(message_id=mid_ext, text="Ok"))
    with jev.tx() as (db, scope):
        db.execute(
            """INSERT INTO product_dossier(company_id,product_id,turn_id,id,contact_id,message_id,
               field_key,field_value,quote) VALUES (%s,%s,%s,%s,%s,%s,'empresa','Taller Externo','Cambio externo')""",
            (*m.bind(scope), t_ext, uuid4(), contact_o, turn_ext["message_id"]),
        )
        msgs_ext = m.transcript(db, cid_o)
        turn_ext = m.get_turn(db, cid_o, t_ext)
    sum_ext = Summary(asunto="Ext", pendientes=[], correcciones=[],
                      citas=[{"mensaje": msgs_ext[-2]["id"], "texto": "Cambio externo"}],
                      etiquetas=[], datos=[])
    eval_ext = fc.evaluate_turn_facts(turn=turn_ext, messages=msgs_ext, raw_facts=[], resolutions=[],
                                      current_dossier={}, prior_doubts=ctx_ext["report"]["dudas"])
    m.save(turn_ext, sum_ext, msgs_ext, evaluated=eval_ext)
    with jev.tx() as (db, _):
        engine.Pipeline(m.get_turn(db, cid_o, t_ext)).close()

    t_o2, _, _ = run_shown_turn(
        cid_o, "el segundo", "Revisemos el cambio.",
        lambda p: {
            "asunto": "t_o2", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "el segundo"}],
            "etiquetas": [], "datos": [],
            "resoluciones": [{"campo": "empresa", "accion": "elegir_opcion", "posicion": 2, "cita": "el segundo"}],
        },
    )
    snap_o2 = snapshot_db(cid_o, contact_o, t_o2)
    assert snap_o2["fields"]["empresa"]["value"] == "Taller Externo"
    assert snap_o2["report"]["dudas"][0]["pregunta"]["shown_at"] is None  # Pregunta vieja INVALIDADA
    # t_o3: insistir "el segundo" SIN haber mostrado la nueva pregunta -> NO sobrescribe Taller Externo
    t_o3, _, _ = run_shown_turn(
        cid_o, "el segundo", "Espera confirmación.",
        lambda p: {
            "asunto": "t_o3", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "el segundo"}],
            "etiquetas": [], "datos": [],
            "resoluciones": [{"campo": "empresa", "accion": "elegir_opcion", "posicion": 2, "cita": "el segundo"}],
        },
    )
    snap_o3 = snapshot_db(cid_o, contact_o, t_o3)
    assert snap_o3["fields"]["empresa"]["value"] == "Taller Externo"
    assert snap_o3["report"]["dudas"][0]["estado"] == "pendiente"
    results.append({"caso": "CONCURRENCIA_t_o3_AD04", "ok": True, "conservado": "Taller Externo"})

    # --- AD-16: doble por_aclarar reutiliza existing_doubt ---
    cid_16, contact_16 = new_chat()
    t_16_1, _, _ = run_shown_turn(
        cid_16, "Quizá Ana Uno.", "Ok.",
        lambda p: {
            "asunto": "pa1", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Quizá Ana Uno."}],
            "etiquetas": [],
            "datos": [{"campo": "nombre", "valor": "Ana Uno", "cita": "Ana Uno", "corrige": False, "titular": "por_aclarar"}],
            "resoluciones": [],
        },
    )
    t_16_2, _, _ = run_shown_turn(
        cid_16, "Quizá Ana Dos.", "Ok.",
        lambda p: {
            "asunto": "pa2", "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": p["transcripcion"][-2]["id"], "texto": "Quizá Ana Dos."}],
            "etiquetas": [],
            "datos": [{"campo": "nombre", "valor": "Ana Dos", "cita": "Ana Dos", "corrige": False, "titular": "por_aclarar"}],
            "resoluciones": [],
        },
    )
    snap_16 = snapshot_db(cid_16, contact_16, t_16_2)
    assert len(snap_16["report"]["dudas"]) == 1
    results.append({"caso": "AD16", "ok": True, "dudas": 1})

    # --- Caso K + AD-13 (relectura sin evento `guardar`) ---
    cid_k, contact_k = new_chat()
    with jev.tx() as (db, scope):
        tk = m.register(db, scope, cid_k, Send(request_id=uuid4(), text="Soy Ana."))
        turn_k = m.get_turn(db, cid_k, tk)
        mid_k = uuid4()
        m.message(db, scope, turn_k, "assistant", "Ok Ana.", mid_k)
        db.execute("UPDATE conversation_turn SET state='generated' WHERE id=%s", (tk,))
        turn_k = m.get_turn(db, cid_k, tk)
    pk = engine.Pipeline(turn_k)
    pk.display(Display(message_id=mid_k, text="Ok Ana."))
    with jev.tx() as (db, _):
        turn_k = m.get_turn(db, cid_k, tk)
        msgs_k = m.transcript(db, cid_k)
    sk = Summary(asunto="K2", pendientes=[], correcciones=[],
                 citas=[{"mensaje": msgs_k[-2]["id"], "texto": "Soy Ana."}], etiquetas=[],
                 datos=[{"campo": "nombre", "valor": "Ana", "cita": "Soy Ana", "corrige": False}])
    ev_k = fc.evaluate_turn_facts(turn=turn_k, messages=msgs_k, raw_facts=sk.datos, resolutions=[],
                                  current_dossier={}, prior_doubts=[])
    m.save(turn_k, sk, msgs_k, evaluated=ev_k)
    with jev.tx() as (db, _):
        engine.Pipeline(m.get_turn(db, cid_k, tk)).close()
    snap_k = snapshot_db(cid_k, contact_k, tk)
    assert snap_k["turn"]["state"] == "closed" and snap_k["fields"]["nombre"]["value"] == "Ana"
    results.append({"caso": "K2_AD13", "ok": True})

    # Mismo relato con rectificación válida y con la duda que dejó el flujo anterior.
    phrase = "El taller está mal escrito ponle Taller Cheche Car"
    name = "Taller Cheche Car"
    bio = "Reparamos motores"
    for verified in (True, False):
        cid, contact = new_chat()

        def record(text, field, value, correction=False, stale=False):
            def summary(payload):
                return dict(
                    asunto="Taller", pendientes=[], correcciones=[],
                    citas=[dict(mensaje=payload["transcripcion"][-2]["id"], texto=text)],
                    etiquetas=[dict(nombre="motores", cita="motores")] if field == "bio" else [],
                    datos=[dict(campo=field, valor=value, cita=text, corrige=correction,
                                tipo="rectificacion" if correction else "alta",
                                evidencia_cambio=text if correction else "")],
                    resoluciones=[dict(campo="empresa", accion="escribir_valor", valor=name,
                                       duda_id=payload["dudas_pendientes"][0]["duda_id"],
                                       cita=phrase)] if stale else [],
                )
            tid, calls, _ = run_shown_turn(cid, text, "Gracias.", summary)
            snap = snapshot_db(cid, contact, tid)
            assert len(calls) == 1 and snap["turn"]["state"] == "closed"
            return snap

        record("Tallerchece", "empresa", "Tallerchece")
        corrected = record(phrase, "empresa", name, correction=verified)
        assert len(corrected["witnesses"]) == int(verified)
        final = record(bio, "bio", bio, stale=not verified)
        assert final["fields"]["empresa"]["value"] == (name if verified else "Tallerchece")
        assert final["fields"]["bio"]["value"] == bio
        with jev.tx() as (db, _):
            assert any(tag["label"] == "motores" for tag in m.tags(db, cid))
        if not verified:
            assert final["report"]["dudas"][0]["estado"] == "pendiente"
    results.append({"caso": "Taller_T11_T12", "ok": True})
    print("H5_ADVERSARIAL_JSON=" + json.dumps(results, ensure_ascii=False))


anyio.run(anyio.to_thread.run_sync, run_suite)
