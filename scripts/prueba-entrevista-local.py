"""Regresión de entrevista sin base, red ni proveedor. PYTHONPATH=apps/api."""
from uuid import uuid4
from app.field_clarification import evaluate_turn_facts
from app.interview import interview_status
from app.memory_contracts import Fact, FieldDoubt, ResolvedCandidateInput

name = "Taller Cheche Car"
phrase = f"El taller está mal escrito ponle {name}"
old = dict(id=uuid4(), field_value="Tallerchece", message_id=uuid4(), quote="Tallerchece")
previous = dict(id=str(uuid4()), role="user", raw_text=phrase)


def evaluate(text, fact, doubts=(), resolutions=()):
    turn = dict(raw_text=text, id=uuid4(), message_id=uuid4())
    return evaluate_turn_facts(
        turn=turn, messages=[previous, dict(role="user", raw_text=text),
                            dict(role="assistant", raw_text="Gracias", id=uuid4())],
        raw_facts=[fact], resolutions=resolutions, current_dossier={"empresa": old},
        prior_doubts=[FieldDoubt.model_validate(d) for d in doubts])


for text in (phrase, f"Ponme {name}", f"Ponle {name}", f"Está mal escrito, es {name}"):
    fact = Fact(campo="empresa", valor=name, cita=text, corrige=True,
                tipo="rectificacion", evidencia_cambio=text)
    result = evaluate(text, fact)
    saved, = result["confirmed_facts"]
    assert saved["valor"] == name and saved["expected_previous_id"] == str(old["id"])
    assert not result["doubts"]

for text in (f"Nunca ponle {name}", f"Ponle un logo a {name}", f"Está mal escrito, no ponle {name}", f"No está mal escrito {name}", name):
    fact = fact.model_copy(update=dict(cita=text, evidencia_cambio=text))
    result = evaluate(text, fact)
    assert not result["confirmed_facts"]

doubts = result["doubts"]
resolution = ResolvedCandidateInput(campo="empresa", duda_id=doubts[0]["id"],
                                   accion="escribir_valor", valor=name, cita=phrase)
bio = "Reparamos motores"
fact = Fact(campo="bio", valor=bio, cita=bio, corrige=False)
result = evaluate(bio, fact, doubts, [resolution])
assert result["omitted"][0]["mensajes"] == [previous["id"]]
assert result["doubts"][0]["estado"] == "pendiente" and result["pending_messages"]
assert [f["valor"] for f in result["confirmed_facts"]] == [bio]
try:
    evaluate(bio, fact, doubts, [resolution.model_copy(update={"cita": "inventada"})])
except ValueError as exc:
    assert "Cita de resolución" in str(exc)
else:
    raise AssertionError("Se aceptó una cita inventada")

fields = {k: {"field_value": "dato"} for k in ("empresa", "telefono", "correo", "foto_url", "x")}


def ready(data, order="sin_pedido", pending=()):
    return interview_status(data, {"dudas": pending}, {"estado": order})["guiar_al_pago"]


assert ready(fields) and ready(dict(fields, facebook={"field_value": "otra"}))
assert not ready(fields, pending=doubts)
for key in fields:
    assert not ready(dict(fields, **{key: {"field_value": " "}}))
for state in ("entregado", "pendiente_de_confirmacion"):
    assert not ready(fields, state)
fields["nombre"] = fields.pop("empresa")
assert ready(fields)
print("OK: rectificación, duda, evidencia y guía de entrevista")
