"""Regresión acotada para el puerto de ensayo. No imprime códigos ni cookies."""
from datetime import datetime,timedelta,timezone
from uuid import uuid4
import httpx

base = "http://127.0.0.1:8766"
def browser():
    return httpx.Client(base_url=base,headers={"origin":base},timeout=40,trust_env=False)

a,b = browser(),browser()
def post(url,body=None,status=200,client=a):
    r=client.post(url,json=body or {})
    assert r.status_code==status,(url,r.status_code,r.text[:180])
    if status==200:
        return r.content if url.startswith("/calendar") else r.json()


def send(case):
    tid=post(path+"/message",dict(case=case,request=str(uuid4())))["id"]
    msg=a.get(path).json()["messages"][-1]
    post(path+"/shown/"+tid,dict(message_id=msg["id"],text=msg["raw_text"]))
    result=a.get(path).json()
    assert result["last"]["state"]=="closed"
    print(case, "cerrado",flush=True)
    return result


def create(result,mode="personal",local=None):
    data=dict(turn=result["last"]["id"],zone="America/Guayaquil",local=local)
    due=post(path+"/preview",data)["due"]
    payload=dict(data,mode=mode,due=due,subject="consulta",request=str(uuid4()))
    key=post(path+"/confirm",payload)["id"]
    assert post(path+"/confirm",payload)["id"]==key
    post(path+"/confirm",dict(payload,subject="registro"),409)
    return key


cid=post("/new")["id"]
path="/thread/"+cid
assert b.get(path).status_code==403
send("aplazar")
result=send("aceptar")
key=create(result)
card=a.get(path).json()["tasks"][0]
assert card["evidence"]["plazo"]=="en dos minutos"
ics=post("/calendar/"+key+"/1")
assert b"BEGIN:VEVENT" in ics and b"URL:http://127.0.0.1:8766/#volver=" in ics and max(map(len,ics.split(b"\r\n")))<=75
assert result["code"].encode() not in ics
ref=dict(reference=card["reference"])
post("/return",ref,403,b)
ticket=post("/return",dict(ref,code=result["code"]),client=b)
assert post("/redeem",ticket,client=b)["id"]==cid
post("/redeem",ticket,403,b)
assert b.get(path).json()["messages"]==result["messages"]
ticket=post("/return",ref)
edit="/edit/cliente/"+key
change=dict(request=str(uuid4()),revision=1,action="reprogramar",reason="Otra fecha de prueba",
            local=(datetime.now(timezone.utc)+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
post(edit,change)
post(edit,change)
post(edit,dict(change,request=str(uuid4())),409)
post("/redeem",ticket,403)
post("/return",ref,403)
post("/calendar/"+key+"/1",{},409)
post("/calendar/"+key+"/2")
post(edit,dict(request=str(uuid4()),revision=2,action="cancelar",reason="Cancelación en laboratorio"))
post("/calendar/"+key+"/3",{},409)
assert not a.get("/agenda").json()["changes"]
print("OK retorno, duplicados, testigo, conflicto, revocación y calendario",flush=True)
res=send("equipo")
when=(datetime.now(timezone.utc)-timedelta(hours=5)+timedelta(seconds=16)).replace(tzinfo=None).isoformat()
human=create(res,"humana",when)
assert len(a.get("/agenda").json()["changes"])==1
post("/edit/cliente/"+human,dict(request=str(uuid4()),revision=1,action="cancelar",reason="Cambio no permitido"),403)
send("rechazar")
send("contacto")
send("mixto")
send("fecha")
send("mes")
send("año")
import time
for i in range(15):
    page=a.get("/agenda").json()
    if any(e["kind"]=="aviso interno" for e in page["changes"]):
        break
    time.sleep(2)
assert sum(e["kind"]=="aviso interno" for e in page["changes"])==1
assert not a.get("/agenda?after="+str(page["cursor"])).json()["changes"]
for revision,action in enumerate(("iniciar","realizar"),1):
    post("/edit/agenda/"+human,dict(request=str(uuid4()),revision=revision,action=action,reason="Acción interna de ensayo"))
assert a.get("/agenda").json()["changes"][-1]["state"]=="realizada"
print("OK aviso, cursor y agenda simulada")
