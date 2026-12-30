"""Adaptador sin red. Casos elegidos por el operador, nunca clasifica texto libre."""
import json
from types import SimpleNamespace
from . import integrated, follow_up

QUESTION = ("Para empezar a prepararlo, cuéntame si es para ti o para un negocio. "
            "Si es para ti, necesito tus nombres y apellidos; si es para un negocio, el nombre del negocio.")
CROPPED = QUESTION.replace("Si es para ti, necesito tus nombres y apellidos; si", "Si")
CASES = {
    "aplazar": ("Estoy ocupado, seguimos en dos minutos", "ofrecer", "personal", "en dos minutos"),
    "aceptar": ("Sí", "aceptar", "personal", ""),
    "rechazar": ("No me interesa", "rechazar", "no aplica", ""),
    "minutos": ("Contáctame en dos minutos", "solicitar", "por aclarar", "en dos minutos"),
    "mes": ("Quiero un recordatorio en un mes", "solicitar", "personal", "en un mes"),
    "año": ("Quiero un recordatorio en un año", "solicitar", "personal", "en un año"),
    "fecha": ("Lo quiero en mi calendario el próximo mes", "solicitar", "personal", "el próximo mes"),
    "equipo": ("Quiero que me llame una persona en dos minutos", "solicitar", "humana", "en dos minutos"),
    "precio": ("¿Cuánto cuesta?", "", "", ""),
    "mixto": ("¿Cuánto cuesta? Lo vemos el mes que viene", "ofrecer", "personal", "el mes que viene"),
    "contacto": ("Quiero guardar su contacto oficial", "", "", ""),
    "pregunta": ("Prueba de recuperación · Me interesa comprar", "", "", ""),
    "recorte": ("Es para mi negocio. El correo te lo confirmo luego.", "", "", ""),
}


class Demo(integrated.Pipeline):
    def provider_check(self):
        pass

    def classify(self, body):
        return {"modelo":"Simulación local", "caso":self.case}

    def complete(self, settings, *, system_prompt, user_content, **kwargs):
        data = json.loads(user_content)
        text,action,mode,when = CASES[self.case]
        if system_prompt.startswith(integrated.prompt("razonador")):
            needs = []
            base = dict(tarea="Ensayo", paso="revisar", estado="propuesto", antecedente="")
            if self.case in ("precio","mixto"):
                needs.append(dict(base,destino="comercial",cita="¿Cuánto cuesta?"))
            if action:
                missing = ["confirmación"] if action=="ofrecer" else []
                if self.case in ("fecha","mixto"):
                    missing.extend(["día","hora"])
                needs.append(dict(base,destino="humano" if mode=="humana" else "seguimiento",
                                  cita=text,antecedente=follow_up.OFFER if action=="aceptar" else "",
                                  seguimiento=dict(intencion=action,modalidad=mode,plazo=when,faltantes=missing)))
            if self.case=="recorte" and data["informe_previo"] and data["informe_previo"]["ultima_respuesta"]["raw_text"]==QUESTION:
                needs.append(dict(base,destino="directo",cita=text,antecedente=CROPPED))
            if not needs:
                needs.append(dict(base,destino="directo",cita=text))
            out = dict(necesidades=needs)
        elif system_prompt.startswith(integrated.prompt("comercial")):
            out = dict(faq=["048"],vacios=[])
        elif system_prompt == integrated.prompt("redactor"):
            if self.case=="pregunta":
                out = QUESTION
            elif self.case=="recorte":
                out = "Entendido, es para tu negocio. El correo puede quedar pendiente. ¿Qué nombre quieres mostrar?"
            elif self.case=="contacto":
                out = "Todavía no tengo una ficha oficial verificada para compartir."
            elif data["fuentes"]:
                out = data["fuentes"][0]["fragmento"] or "Precio pendiente de revisión."
            else:
                out = "Puedes revisar el horario antes de confirmar tu recordatorio."
        else:
            out = dict(asunto="Ensayo de seguimiento", pendientes=[], correcciones=[], etiquetas=[], datos=[],
                       citas=[dict(mensaje=data["transcripcion"][-2]["id"],texto=data["transcripcion"][-2]["raw_text"])])
        return SimpleNamespace(model="simulado",provider="local",attempts=[],finish_reason="stop",
                               reply_text=out if isinstance(out,str) else json.dumps(out,ensure_ascii=False))
