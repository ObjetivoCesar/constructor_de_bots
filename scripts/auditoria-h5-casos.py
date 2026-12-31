"""Reauditoría H5. Anexo al arnés de prueba-aclaracion-ficha-local.py, solo PG efímero."""
def fact(value,field="empresa",**kw):
    return dict(campo=field,valor=value,cita=value,corrige=False)|kw

def submit(pair, text, reply="Entendido.", facts=None, resolve=None):
    cid,contact=pair
    def simulated(p):
        return dict(asunto="Prueba",pendientes=[],correcciones=[],etiquetas=[],
                    citas=[dict(mensaje=p["transcripcion"][-2]["id"],texto=text)],
                    datos=facts or [],resoluciones=resolve(p) if resolve else [])
    tid,_,_=run_shown_turn(cid,text,reply,simulated)
    return snapshot_db(cid,contact,tid)

def conflict(pair,question=Q_AB):
    return submit(pair,"Taller Norte o Motor Azul",question,[fact("Taller Norte"),fact("Motor Azul")])

def choose(text,position,field="empresa"):
    return lambda p:[dict(campo=field,duda_id=p["dudas_pendientes"][0]["duda_id"],
                          accion="elegir_opcion",posicion=position,cita=text)]

def audit():
    def report(label,condition,observed):
        print(json.dumps(dict(case=label,ok=condition,observed=observed),ensure_ascii=True),flush=True)
    for label,text,pos,field,expected in [
        ("control","el segundo",2,"empresa","Motor Azul"),
        ("si","sí",2,"empresa",None),
        ("ordinal","el primero",2,"empresa",None),
        ("negacion","No quiero el segundo",2,"empresa",None),
        ("campo","el segundo",2,"nombre",None),
        ("fuera","el tercero",3,"empresa",None)]:
        pair=new_chat()
        conflict(pair)
        s=submit(pair,text,resolve=choose(text,pos,field))
        value=s["crm_rows"].get("empresa",{}).get("field_value")
        report(label,value==expected,dict(value=value,state=s["turn"]["state"],doubt=s["report"]["dudas"][0]["estado"]))
    pair=new_chat()
    s=conflict(pair,"Me mencionaste dos nombres: «Taller Norte» y «Motor Azul». ¿Cuál prefieres que aparezca en tu Contacto Digital?")
    report("captura",len(s["clarifs"])==0,dict(late=len(s["clarifs"]),question=s["report"]["dudas"][0]["pregunta"]["origen"]))
    pair=new_chat()
    submit(pair,"Soy Ana Torres.",facts=[fact("Ana Torres","nombre")])
    text="No cambia mi nombre. Mi socia es Ana Ríos."
    s=submit(pair,text,facts=[fact("Ana Ríos","nombre",corrige=True,tipo="rectificacion",evidencia_cambio="No cambia mi nombre")])
    val=s["crm_rows"]["nombre"]["field_value"]
    report("rectificacion",val=="Ana Torres",dict(value=val,witness=len(s["witnesses"])))
    pair=new_chat()
    s=submit(pair,"Mi socia es Ana Ríos.",facts=[fact("Ana Ríos","nombre",titular=None)])
    report("titular_nulo","nombre" not in s["crm_rows"],s["fields"].get("nombre",{}).get("value"))
    pair=new_chat()
    s=submit(pair,"Soy Ana. Estoy entre Taller Norte y Motor Azul.",facts=[fact("Ana","nombre"),fact("Taller Norte",tipo="alternativa")])
    report("alternativa_unica","empresa" not in s["crm_rows"],s["fields"].get("empresa",{}).get("value"))
    pair=new_chat()
    submit(pair,"Soy Ana Torres.",facts=[fact("Ana Torres","nombre")])
    with jev.tx() as (db,scope):
        other=m.create_conversation(db,scope,pair[1],uuid4(),m.LIBRARY)
    s=submit((other,pair[1]),"Soy Ana Ríos.",facts=[fact("Ana Ríos","nombre")])
    with jev.tx() as (db,_):
        local=m.dossier(db,pair[1],pair[0])["nombre"]["field_value"]
    report("dos_hilos",s["crm_rows"]["nombre"]["field_value"]==local,
           dict(chat1=local,crm=s["crm_rows"]["nombre"]["field_value"],witness=len(s["witnesses"])))
    pair=new_chat()
    try:
        s=submit(pair,"Taller Norte o Motor Azul",("Información adicional. "*190)+Q_AB,
                 [fact("Taller Norte"),fact("Motor Azul")])
        report("larga",s["turn"]["state"]=="closed",s["turn"]["state"])
    except ValueError as exc:
        with jev.tx() as (db,_):
            state=db.execute("SELECT state FROM conversation_turn WHERE conversation_id=%s",(pair[0],)).fetchone()["state"]
        report("larga",False,dict(error=str(exc)[:150],state=state))
    pair=new_chat()
    s=conflict(pair,Q_INV)
    s=submit(pair,"el segundo",resolve=choose("el segundo",2))
    report("orden_invertido",s["crm_rows"]["empresa"]["field_value"]=="Taller Norte",s["crm_rows"]["empresa"]["field_value"])

anyio.run(anyio.to_thread.run_sync,audit)
