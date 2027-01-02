"""Servidor aislado para probar subida de logo/foto (mock de /api/upload) y vista previa."""
import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from pathlib import Path
from io import BytesIO
from uuid import UUID
from PIL import Image
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit
import httpx

assert os.environ["APP_ENV"] == "local"
assert os.environ["DATABASE_URL"].startswith("postgresql://all_app@127.0.0.1:")
assert os.environ["DATABASE_URL"].endswith("/ensayo51")
os.environ.update(ACTIVAQR_ADMIN_KEY="sim", ACTIVAQR_CHAT_EXTRAS_ENABLED="1",
                  ACTIVAQR_BASE_URL="https://activaqr.invalid",
                  EVALUATION_DIR=str(Path("products/activaqr/contacto-digital/evaluation").resolve()))
from app import checkout, memory, jev

os.environ["ACTIVAQR_UPLOAD_ENABLED"] = "1"

from app import integrated as engine, main as app_main, photo_bridge

FAKE_CDN_URL = "https://activaqr-archivos.b-cdn.net/uploads/ferreteria-minos/test-logo.webp"


RESTO = dict(nombre="Ana Pérez", profesion="Ingeniera", ciudad="Loja", cargo="Gerente",
             direccion="Calle 22", web="https://ejemplo.com", bio="Atención personalizada",
             productos_servicios="Pintura", etiquetas="ferretería", google_business="https://maps.example/local",
             facebook="fb/luna", linkedin="in/luna", tiktok="@luna1", youtube="@luna2",
             menu_digital="https://ejemplo.com/menu")


def fake_completion(settings, *, system_prompt, user_content, **options):
    data = json.loads(user_content)
    if system_prompt.startswith(engine.prompt("razonador")):
        text = data["mensaje_actual"]
        reply = json.dumps({
            "necesidades": [{
                "destino": "directo", "tarea": "Preparar tarjeta",
                "cita": text, "antecedente": "", "paso": "responder", "estado": "actual",
            }],
            "senales": [], "accion": "ninguna",
        }, ensure_ascii=False)
    elif system_prompt.startswith(engine.prompt("redactor")):
        reply = "Recibido, aquí tienes la vista previa de tu Contacto Digital."
    elif system_prompt.startswith(engine.prompt("historiador")):
        last_user = data["transcripcion"][-2]
        text = last_user["raw_text"]
        datos = []
        if "Ferretería Minos" in text:
            datos.extend([
                {"campo": "empresa", "valor": "Ferretería Minos", "cita": "Ferretería Minos", "corrige": False},
                {"campo": "telefono", "valor": "0963410409", "cita": "0963410409", "corrige": False},
                {"campo": "correo", "valor": "minos@ejemplo.com", "cita": "minos@ejemplo.com", "corrige": False},
                {"campo": "instagram", "valor": "instagram.com/ferreteriaminos", "cita": "instagram.com/ferreteriaminos", "corrige": False},
            ])
            datos.append(dict(campo="x", valor="@minos", cita="@minos", corrige=False))
        if text.startswith("Corrijo mi correo"):
            datos.append(dict(campo="correo", valor="luna@example.com", cita="luna@example.com",
                              corrige=True, tipo="rectificacion", evidencia_cambio=text))
        if text.startswith("Mis otros datos"):
            datos.extend(dict(campo=k, valor=v, cita=v, corrige=False) for k,v in RESTO.items())
        if text.startswith("Datos para mi Contacto Digital:"):
            for line in text.splitlines()[1:]:
                label, value = line.split(": ", 1)
                key = {"Corrijo Empresa o marca": "empresa", "Corrijo Ciudad": "ciudad",
                       "Corrijo Google Maps": "google_business"}[label]
                datos.append(dict(campo=key, valor=value, cita=value, corrige=True,
                                  tipo="rectificacion", evidencia_cambio=line))
        if "Me equivoqué" in text:
            for key, value in [("empresa","Ferretería Luna"),("x","@luna")]:
                datos.append(dict(campo=key, valor=value, cita=value, corrige=True,
                                  tipo="rectificacion", evidencia_cambio=text))
        reply = json.dumps({
            "asunto": "Preparación de Contacto Digital",
            "pendientes": [], "correcciones": [],
            "citas": [{"mensaje": last_user["id"], "texto": text}],
            "etiquetas": [], "datos": datos, "resoluciones": [],
        }, ensure_ascii=False)
    else:
        reply = json.dumps({"faq": [], "vacios": []})
    return SimpleNamespace(model="sim", provider="local", attempts=[], finish_reason="stop", reply_text=reply)


buf = BytesIO()
Image.new("RGB", (1500, 900), "red").save(buf, "PNG")
png = buf.getvalue()
uploads, payments, checks, errors = [], [], [], []


def upload(raw, ext, mime, slug):
    assert Image.open(BytesIO(raw)).size == (1200, 720)
    uploads.append(raw)
    return FAKE_CDN_URL.replace("test-logo", str(len(uploads)))


def payment(url, **kwargs):
    if url.endswith("/api/orders/bot-create"):
        body = kwargs["json"]
        assert body["contact_id"] == "demo" and body["payment_method"] == "transfer"
        assert body["foto_url"].endswith("/2.webp")
        assert body["google_business"] == "https://maps.example/quito"
        links = {k:"https://activaqr.invalid/test" for k in ("card_url","vcf_url","qr_url")}
        return httpx.Response(200, json=dict(success=True, action="created", plan="digital", status="pagado", **links))
    assert url == "https://activaqr.invalid/api/payments/chat/create"
    payments.append(kwargs["json"])
    return httpx.Response(200, json=dict(success=True, payment_url="https://activaqr.invalid/banco"))


def status(url, **kwargs):
    assert url == "https://activaqr.invalid/api/payments/status"
    checks.append(url)
    order = payments[0]["order_id"]
    assert kwargs["params"] == dict(order_id=order, provider="transfer")
    paid = len(checks) == 2
    row = dict(provider="transfer", amount_cents=4025, currency="USD",
               status="verified" if paid else "pending", verified_at="2027-01-01T00:00:00Z" if paid else None)
    return httpx.Response(200, json=dict(success=True, order_id=order, verified=paid, payments=[row]))


def intercept(route):
    req = route.request
    u = urlsplit(req.url)
    if u.hostname == "activaqr-archivos.b-cdn.net":
        return route.fulfill(body=png, content_type="image/png")
    if u.hostname != "127.0.0.1":
        return route.abort()
    res = client.request(req.method, req.url, content=req.post_data_buffer,
                         headers={"sec-fetch-site":"same-origin", "content-type":req.headers.get("content-type","")})
    if res.status_code >= 400 and not (res.status_code == 422 and u.path.endswith("/pay")):
        print(u.path, res.status_code, res.text[:200])
    route.fulfill(status=res.status_code, body=res.content, content_type=res.headers.get("content-type",""))


def ready():
    page.wait_for_selector("#texto:not([disabled])")
    assert not errors, errors


def send(text):
    page.fill("#texto", text)
    page.click("#enviar")
    ready()


def attach():
    page.set_input_files("#archivos", dict(name="foto.png", mimeType="image/png", buffer=png))
    page.wait_for_selector("#fotos img")
    page.click("#enviar")
    page.wait_for_selector("dialog[open]")


with (
    patch("app.activaqr_persistence.sync_current", return_value={"contact_id":"demo"}),
    patch.object(engine, "generate_completion", fake_completion),
    patch.object(engine, "run_jev", lambda body: {"modelo":"sim", "alternativas":{}, "orientacion":"directo"}),
    patch.object(engine, "check_provider", lambda: None),
    patch.object(photo_bridge, "forward_to_activaqr", upload),
    patch.object(httpx, "post", payment), patch.object(httpx, "get", status),
    TestClient(app_main.app, base_url="http://127.0.0.1") as client,
    sync_playwright() as pw,
):
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width":360,"height":740}, reduced_motion="reduce")
    page.set_default_timeout(25000)
    page.route("**/*", intercept)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1/chat/")
    page.wait_for_selector("main:not([inert])")
    ready()
    page.click("#adjuntar")
    page.click('[data-pick="receipt"]')
    page.get_by_text("Preparar transferencia", exact=True).click()
    page.get_by_text("Confirmar y generar enlace", exact=True).click()
    page.get_by_text("Vuelve al chat", exact=False).wait_for()
    assert not payments
    page.click("#volver")
    send("Soy Ferretería Minos, WhatsApp 0963410409, correo minos@ejemplo.com, instagram.com/ferreteriaminos y X @minos")
    page.get_by_text("¿Quieres que publiquemos", exact=False).wait_for()
    cid = UUID(page.evaluate("cid"))
    def request_payment():
        return client.post(f"/api/chat/{cid}/pay",headers={"sec-fetch-site":"same-origin"},json={"method":"paypal"})
    assert request_payment().status_code == 409 and not payments
    page.click("#preview-btn")
    editor = page.frame_locator("#panel iframe")
    assert "minos@ejemplo.com" not in editor.locator("#card").inner_text()
    assert not editor.locator('[name="correo"]').input_value()
    page.click("#volver")
    page.get_by_text("Solo para entrega",exact=True).click()
    ready()
    page.reload()
    ready()
    assert request_payment().status_code == 409 and not payments
    assert "minos@ejemplo.com" not in page.inner_text("#vcard-compact-slot")
    page.get_by_text("Sí, mostrar en mi tarjeta",exact=True).click()
    ready()
    page.reload()
    ready()
    assert "minos@ejemplo.com" in page.inner_text("#vcard-compact-slot")
    previous = client.post("/api/chat/open",headers={"sec-fetch-site":"same-origin"}).json()["email_choice"]
    send("Corrijo mi correo, ahora es luna@example.com")
    page.get_by_text("¿Quieres que publiquemos",exact=False).wait_for()
    assert "luna@example.com" not in page.inner_text("#vcard-compact-slot")
    stale = client.post(f"/api/chat/{cid}/email-choice",headers={"sec-fetch-site":"same-origin"},
                        json={"field_id":previous["id"],"publish":True})
    assert stale.status_code == 409 and request_payment().status_code == 409 and not payments
    page.get_by_text("Sí, mostrar en mi tarjeta",exact=True).click()
    ready()
    assert "luna@example.com" in page.inner_text("#vcard-compact-slot")
    print("OK correo pendiente, privado, público, recarga, cambio y rechazo de autorización anterior")
    for width in (320, 360, 412):
        page.set_viewport_size({"width":width, "height":740})
        assert page.locator("header").evaluate("(el) => el.scrollWidth <= el.clientWidth"), width
    page.click("#preview-btn")
    assert "@minos" in editor.locator("#card").inner_text()
    page.click("#volver")
    send("Me equivoqué, mi negocio es Ferretería Luna y mi X es @luna")
    page.click("#preview-btn")
    tarjeta = editor.locator("#card").inner_text()
    assert "@luna" in tarjeta and "Ferretería Luna" in tarjeta, tarjeta
    page.click("#volver")
    print("OK cambio de negocio y X")
    send("Mis otros datos son " + ", ".join(RESTO.values()))
    page.click("#preview-btn")
    editor.get_by_role("button", name="Ubicación", exact=True).click()
    editor.locator("[name=ciudad]").fill("Quito")
    editor.locator("[name=google_business]").fill("https://maps.example/quito")
    editor.locator("#next").click()
    editor.locator("#save").click()
    ready()
    page.reload()
    ready()
    page.click("#preview-btn")
    assert "Quito" in editor.locator("#card").inner_text()
    assert "https://maps.example/quito" in editor.locator("#card").inner_text()
    page.click("#volver")
    print("OK editor, corrección de ciudad y Google Maps persistida tras recarga")
    attach()
    page.get_by_text("Quitar imagen", exact=True).click()
    assert not uploads
    with patch.dict(os.environ, ACTIVAQR_UPLOAD_ENABLED="0", ACTIVAQR_CHAT_EXTRAS_ENABLED="0"):
        page.reload()
        ready()
        attach()
        page.get_by_text("Vista previa en esta pestaña").click()
        assert "No se publica" in page.inner_text("#aviso") and not uploads
    page.reload()
    ready()
    attach()
    page.get_by_text("Sí, usar como foto o logo").click()
    ready()
    page.click("#preview-btn")
    editor.get_by_role("button", name="Imagen", exact=True).click()
    editor.locator("#file").set_input_files(dict(name="nueva.png", mimeType="image/png", buffer=png))
    editor.locator("#clear").wait_for()
    editor.locator("#next").click()
    assert len(uploads) == 1
    editor.locator("#save").click()
    page.wait_for_selector("#panel", state="hidden")
    ready()
    page.reload()
    ready()
    assert page.get_attribute("#vcard-compact-slot img", "src").endswith("/2.webp")
    cid = UUID(page.evaluate("cid"))
    bad = client.post(f"/api/chat/{cid}/photo", headers={"sec-fetch-site":"same-origin"},
                      files={"file": ("incompleta.png", png[:8], "image/png")})
    assert bad.status_code == 415
    print("OK cancelar, comprimir, reemplazar foto, recargar y rechazar archivo dañado")
    page.clock.install()
    attach()
    page.get_by_text("Es un comprobante").click()
    page.get_by_text("Preparar transferencia",exact=True).click()
    page.get_by_text("Confirmar y generar enlace", exact=True).click()
    page.get_by_text("Recordarme la revisión en 10 y 20 minutos").click()
    assert len(uploads) == 2 and len(payments) == 1
    assert "x" not in payments[0] and "foto_url" not in payments[0]
    page.clock.fast_forward(600001)
    page.wait_for_function("document.querySelector('#seguimiento').textContent.includes('pendiente')")
    page.clock.fast_forward(600001)
    page.wait_for_function("document.querySelector('#pedido').textContent.includes('Pago confirmado')")
    assert len(checks) == 2 and not errors, errors
    print("OK comprobante separado y consultas a 10 y 20 minutos")
    with patch.dict(os.environ, ACTIVAQR_UPLOAD_ENABLED="0", ACTIVAQR_CHAT_EXTRAS_ENABLED="0"):
        page.reload()
        ready()
        attach()
        assert page.get_by_text("Vista previa en esta pestaña").is_hidden()
        assert "ya fue emitida" in page.inner_text("dialog") and len(uploads) == 2
        page.get_by_text("Quitar imagen",exact=True).click()
        page.click("#pagar-btn")
        assert "Ver QR" in page.inner_text("dialog")
        assert not errors, errors
    print("OK faltan datos, cabecera móvil y modo sin subida")
    browser.close()
    with jev.tx() as (db, scope):
        token = client.cookies.get("all_chat_session")
        refs = checkout.checkout(db,scope,cid,token)["source_fields"]
        assert len(refs) == 21, refs.keys()
        cmd = checkout.Action(action="save",source_fields=refs,profile=dict(tipo_perfil="negocio",
            nombre_negocio="Ferretería Luna",whatsapp="0963410409",email="luna@example.com"))
        row = checkout.checkout(db,scope,cid,token,cmd)["order"]
        assert row["profile"]["foto_url"].endswith("/2.webp") and row["profile"]["x"] == "@luna"
        assert db.execute("SELECT count(*) n FROM correction_witness").fetchone()["n"] >= 3
    gateway = checkout.ActivaQR("sim")
    links = {k:"https://activaqr.com/test" for k in ("card_url","vcf_url","edit_url","qr_url","qr_whatsapp_url")}
    with patch.object(gateway, "call", return_value=dict(action="created", status="pagado", plan="digital",
                                                       edit_code="sim", **links)) as receiver:
        gateway.delivery(dict(row, verified_at=True, confirmed_at=True, started_at=True,
                              provider="transfer", amount_cents=4025))
        path, payload = receiver.call_args.args
        assert path == "orders/bot-create"
        assert payload["google_business"] == "https://maps.example/quito"
        assert all(payload[k] == row["profile"][k] for k in memory.CARD_EXTRAS)
    print("OK 21 campos, testigos y entrega simulada de foto y 11 extras")
