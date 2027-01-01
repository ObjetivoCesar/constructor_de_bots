"""Prueba aislada de la interfaz. Intercepta todas las solicitudes."""
from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1] / "apps/widget/publico"
state = dict(conversation="sim", messages=[], payment=None,
             payment_totals=dict(transfer="40.25", paypal="40.25", payphone="42.50"))
created = []
changes = []

def route(r):
    url = r.request.url
    if not url.startswith("https://local.invalid/"):
        return r.abort()
    path = url.split("invalid/")[1].split("?")[0]
    if path == "api/chat/open":
        return r.fulfill(json=state)
    if path == "api/chat/sim/pay":
        method = r.request.post_data_json["method"]
        created.append(method)
        state["payment"] = dict(order_id="TEST", method_version="v1", method=method, amount_usd=state["payment_totals"][method],
                                payment_url="https://test.invalid/pay", verified=False, delivery=None)
        return r.fulfill(json=state["payment"])
    if path == "api/chat/sim/pay/change-method":
        data = state["payment"]
        body = r.request.post_data_json
        assert body["current_method"] == data["method"] and body["order_id"] == "TEST"
        assert body["method_version"] == data["method_version"]
        changes.append(body)
        method = body["method"]
        if len(changes) == 1:
            data.update(requested_method=method, payment_url=None)
            return r.fulfill(status=503, json={"detail":"Cambio en curso."})
        if len(changes) == 4:
            return r.fulfill(json=dict(data, change_error="Tu comprobante está en revisión."))
        data.update(method=method, requested_method=None, amount_usd=state["payment_totals"][method],
                    payment_url="https://test.invalid/"+method, method_version=str(len(changes)))
        return r.fulfill(json=data)
    file = base / (path or "index.html")
    if file.is_file() and file.resolve().is_relative_to(base):
        return r.fulfill(path=file)
    r.abort()

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport=dict(width=360,height=740), reduced_motion="reduce")
    page.set_default_timeout(3500)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/*", route)
    page.goto("https://local.invalid/")
    page.locator("#pagar-btn").click()
    panel = page.locator("#panel")
    panel.get_by_text("Transferencia", exact=True).click()
    panel.get_by_text("Cambiar método").click()
    panel.get_by_text("PayPhone", exact=True).click()
    assert "42.50" in panel.inner_text()
    panel.get_by_text("Cambiar método").click()
    panel.get_by_text("PayPal", exact=True).click()
    assert not created
    panel.get_by_text("Confirmar y generar enlace").click()
    panel.get_by_text("Abrir enlace de pago").wait_for()
    page.locator("#volver").click()
    box = page.locator("#pedido")
    box.get_by_text("Cambiar método").click()
    panel.get_by_text("Transferencia", exact=True).click()
    panel.get_by_text("No he pagado, confirmar cambio").click()
    panel.get_by_text("Reintentar cambio").wait_for()
    page.reload()
    page.locator("#pagar-btn").click()
    panel.get_by_text("Reintentar cambio").click()
    panel.get_by_text("Ver datos y subir comprobante").wait_for()
    assert changes[0] == changes[1]
    assert panel.locator("a").get_attribute("href").endswith("/transfer")
    panel.get_by_text("Cambiar método").click()
    panel.get_by_text("PayPhone", exact=True).click()
    panel.get_by_text("No he pagado, confirmar cambio").click()
    panel.get_by_text("Abrir PayPhone en otra pestaña").wait_for()
    assert "42.50" in box.inner_text()
    panel.get_by_text("Cambiar método").click()
    panel.get_by_text("PayPal", exact=True).click()
    panel.get_by_text("No he pagado, confirmar cambio").click()
    box.get_by_text("Tu comprobante está en revisión.").wait_for()
    assert "PayPhone" in box.inner_text() and len(changes) == 4
    assert created == ["paypal"] and not errors, (created,errors)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("OK selección, total, cambio, recarga, reintento y rechazo")
    browser.close()
