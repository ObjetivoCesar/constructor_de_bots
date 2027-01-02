"""Widget móvil y puente de logos sin red, cookies de clientes ni base de datos."""
from io import BytesIO
from pathlib import Path
import sys
from unittest.mock import Mock, patch
from uuid import uuid4

from PIL import Image
import httpx
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "apps/api"))
from app import photo_bridge as bridge

# No se abre PostgreSQL en esta prueba de contratos.
with patch.dict(sys.modules, {"app.database": Mock(), "psycopg.types.json": Mock()}):
    from app import activaqr_persistence as persistence, memory, chat_payment
    from app.activaqr_adapter import ActivaQRAdapter

base = root / "apps/widget/publico"
image = BytesIO()
Image.new("RGBA", (32, 32), (80, 20, 120, 100)).save(image, "PNG")
raw = image.getvalue()
clean, mime, ext = bridge.clean_image(raw)
assert mime == "image/webp"
url = "https://activaqr-archivos.b-cdn.net/uploads/demo.webp"
cid = uuid4()
with patch.object(bridge, "base_url", return_value="https://example.invalid"), patch.object(bridge.httpx, "post") as http:
    http.return_value = httpx.Response(200, json={"url":url}, request=httpx.Request("POST","https://example.invalid/api/upload"))
    assert bridge.forward_to_activaqr(clean, ext, mime, "demo") == url
    assert http.call_args.args[0] == "https://example.invalid/api/upload"
    assert http.call_args.kwargs["files"]["file"][1] == clean
    token = bridge.sign_photo_token(cid, url, "demo")
    assert bridge.verify_photo_token(cid, token) == url
    try:
        bridge.verify_photo_token(uuid4(), token)
        raise AssertionError("Token de otro hilo")
    except ValueError:
        pass

fields = {"foto_url":dict(field_value=bridge.verify_photo_token(cid, token), titular="titular", finalidad="tarjeta"),
          "correo":dict(field_value="demo@example.invalid")}
cfg = persistence.RemoteConfig("https://example.invalid", "sim", uuid4(), uuid4(), uuid4())
api = Mock(spec=ActivaQRAdapter, origin=cfg.base_url)
api.update_contact.return_value = {"ok": True, "data": {}}
persistence._patch_contact(api, cfg, "demo", persistence.contact_payload(fields), None)
assert api.update_contact.call_args.args[1]["foto_url"] == url
order = dict(provider="transfer", amount_cents=4025, order_id="demo", remote_contact="demo",
             delivery=None, method_version=uuid4(), payment_url="https://example.invalid/transfer")
api.payment_status.return_value = dict(success=True, order_id="demo", verified=True, payments=[
    dict(status="verified", provider="transfer", amount_cents=4025, currency="USD", verified_at="2027-01-01T12:00:00Z")])
api.emit_vcard.return_value = dict(success=True, action="created", plan="digital", status="entregado",
    card_url=cfg.base_url+"/demo", vcf_url=cfg.base_url+"/demo.vcf", qr_url=cfg.base_url+"/qr")
with patch.object(chat_payment,"current",return_value=order), patch.object(memory,"dossier",return_value=fields), patch.object(memory,"require_public_email"), patch.object(persistence,"sync_current",return_value={"contact_id":"demo"}):
    chat_payment.confirm(Mock(),None,cid,uuid4(),None,api)
assert api.emit_vcard.call_args.args[0]["foto_url"] == url

state = dict(conversation=str(cid), messages=[], ficha={"empresa":"Ejemplo"}, upload_enabled=True)
counts = {"uploads":0, "saved":0}
def route(r):
    target = r.request.url
    if target == url:
        return r.fulfill(body=clean, content_type=mime)
    if not target.startswith("https://local.invalid/"):
        return r.abort()
    path = target.split("invalid/")[1].split("?")[0]
    if path == "api/chat/open":
        return r.fulfill(json=state)
    if path == f"api/chat/{cid}/photo":
        counts["uploads"] += 1
        if counts["uploads"] == 1:
            return r.fulfill(status=502,json={"detail":"Error de subida"})
        return r.fulfill(json=dict(uploaded=True, url=url, photo_token=token))
    if path == f"api/chat/{cid}/send":
        data = r.request.post_data_json
        if data["text"] == "/reset":
            state.update(conversation=str(uuid4()), ficha={}, messages=[])
        else:
            assert data["photo_token"] == token
            counts["saved"] += 1
            state["ficha"]["foto_url"] = url
        return r.fulfill(json=state)
    file = base / (path or "index.html")
    if file.is_file() and file.resolve().is_relative_to(base):
        return r.fulfill(path=file)
    r.abort()

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport=dict(width=360,height=740), reduced_motion="reduce")
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/*", route)
    page.goto("https://local.invalid/")
    def photo():
        page.wait_for_selector("#texto:enabled")
        page.set_input_files("#archivos",dict(name="logo.png",mimeType="image/png",buffer=raw))
        page.locator("#enviar").click()
    photo()
    page.get_by_text("Es un comprobante",exact=True).click()
    assert counts["uploads"] == 0
    page.locator("#volver").click()
    photo()
    page.get_by_text("Sí, usar como foto o logo",exact=True).click()
    page.get_by_text("Error de subida",exact=True).wait_for()
    assert counts["saved"] == 0
    page.locator("#enviar").click()
    page.get_by_text("Foto o logo guardado",exact=False).wait_for()
    assert counts == {"uploads":2,"saved":1}
    page.reload()
    page.wait_for_function("() => lastFicha.foto_url === 'https://activaqr-archivos.b-cdn.net/uploads/demo.webp'")
    page.locator("#texto").fill("/reset")
    with page.expect_navigation():
        page.locator("#enviar").click()
    page.wait_for_selector("#texto:enabled")
    assert page.evaluate("() => !lastFicha.foto_url && !document.querySelector('#texto').value && !Object.keys(sessionStorage).some(k=>k.startsWith('chat-pending-'))")
    assert not errors, errors
    browser.close()
print("OK: logo en ficha y emisión simulada, token de hilo, comprobante separado, error, reintento, recarga y reset")
