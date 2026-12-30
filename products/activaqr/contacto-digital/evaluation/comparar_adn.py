"""Prueba manual aislada. Una ejecución completa consume ocho solicitudes."""
import json
import time
from pathlib import Path
import httpx
from app import jev

ROOT = Path(__file__).parent
MESSAGES = [
    "Buenas noches, estaba viendo un video en tiktok y me salio lo suyo ¿podria indicarme como funciona?",
    "Me comentaron que ustedes ayudan a restaurantes para que los comensales puedan ver el menú con un QR pero no esos pdf, algo que muestra videos y la orden sale en el computador",
    "acabo de recibir un archivo que tiene la información de un médico, me ayuda para que me hagan una para mi y ¿cuanto cuesta?",
    "Amigo o amiga les felicito un gran software el que tienen, buen día",
]

def run():
    questions = {q["id"]: {k:q[k] for k in ("type","instructions","criteria")}
                 for q in json.loads((ROOT/"questions.json").read_text("utf8"))}
    version = jev.hashlib.sha256(json.dumps(questions,sort_keys=True).encode()).hexdigest()[:12]
    if len(questions)!=26 or version!="56977be26f21" or not jev.key():
        raise SystemExit("Comprobar versión de preguntas o configuración")
    adn = (ROOT/"adn-jev-v1.md").read_text("utf8")
    model = "jev-latest"
    with httpx.Client(timeout=30) as client:
        for i, msg in enumerate(MESSAGES,1):
            for include in (False, True):
                state = dict(empresa=jev.get_settings().company_code, informe_previo=None, mensaje_actual=msg)
                if include:
                    state["contexto_comercial"] = adn
                start = time.monotonic()
                res = client.post("https://api.typesafe.ai/v1/systemone",
                    json=dict(model=model,state=state,questions=questions),
                    headers={"Authorization":"Bearer "+jev.key()})
                if res.status_code!=200:
                    raise SystemExit(f"HTTP {res.status_code}, caso {i}, ADN {include}")
                data = res.json()
                answers = jev.parse(data,questions)
                if model!="jev-latest" and model!=data["model"]:
                    raise SystemExit("Cambio de modelo")
                model = data["model"]
                tokens = data["usage"]["input_tokens"]
                print(json.dumps(dict(caso=i,adn=include,modelo=model,version=version,
                    tokens=tokens,usd_lista=round(tokens*jev.RATE/1e6,12),
                    ms=round(1000*(time.monotonic()-start)),answers=answers,
                    decision=jev.decide({k:v["choice"] for k,v in answers.items()}))),flush=True)

if __name__=="__main__":
    run()
