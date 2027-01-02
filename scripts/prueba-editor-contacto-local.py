"""Editor de Contacto Digital en navegador. Intercepta toda solicitud, sin servicios reales."""
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import mimetypes

ROOT = Path(__file__).resolve().parents[1] / "apps/widget/publico"


def ensayo(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 810}, reduced_motion="reduce")
    page.set_default_timeout(4000)
    errors, sends, photos = [], [], []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    ficha = dict(nombre="Ana Vera", empresa="Estudio Norte", telefono="0990000000",
                 web="https://example.org", facebook="https://facebook.com/"+"a"*70,
                 ciudad="Loja", google_business="https://maps.app.goo.gl/example", bio="Texto inicial")
    snapshot = dict(conversation="demo", messages=[], ficha=ficha, upload_enabled=True,
                    chat_extras_enabled=True, email_choice=dict(id="test",publish=False,address="privado@example.com"))

    def respond(route):
        uri = urlsplit(route.request.url)
        path = uri.path
        if uri.netloc == "localhost" and path.startswith("/chat/"):
            file = (ROOT / (path[6:] or "index.html")).resolve()
            if file.is_relative_to(ROOT) and file.is_file():
                return route.fulfill(path=file, content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
        if uri.netloc == "localhost":
            if path == "/api/chat/open":
                return route.fulfill(json=snapshot)
            if path == "/api/chat/demo/photo":
                photos.append(True)
                return route.fulfill(json=dict(uploaded=True,url="/chat/marca/logo.png",photo_token="prueba"))
            if path == "/api/chat/demo/send":
                data = route.request.post_data_json
                sends.append(data)
                if data.get("photo_token") == "prueba":
                    ficha["foto_url"] = "/chat/marca/logo.png"
                if "Ciudad: Quito" in data["text"]:
                    ficha["ciudad"] = "Quito"
                return route.fulfill(json=snapshot)
        errors.append(path)
        route.abort()

    page.route("**/*", respond)
    page.goto("http://localhost/chat/")
    btn = page.locator("#preview-btn")
    editor = page.frame_locator("#panel iframe")
    def abrir():
        btn.click()
        editor.locator("#save").wait_for()
    def click(name):
        editor.get_by_role("button", name=name, exact=True).click()
    abrir()
    assert "privado@" not in editor.locator("#card").inner_text()
    assert editor.locator("#extra svg").count() >= 4
    assert editor.locator("body").evaluate("el=>el.scrollWidth<=innerWidth")
    assert page.locator("header").evaluate("el=>el.scrollWidth<=el.clientWidth")
    editor.locator("#extra button").filter(has_text="Google Maps").click()
    editor.locator("[name=ciudad]").fill("Cuenca")
    page.click("#volver")
    assert not sends
    abrir()
    click("Ubicación")
    assert editor.locator("[name=ciudad]").input_value() == "Loja"
    editor.locator("[name=ciudad]").fill("Quito")
    editor.locator("#next").click()
    click("Enviar cambios al chat")
    page.wait_for_function("!busy && lastFicha.ciudad==='Quito'")
    assert len(sends)==1 and sends[0]["text"].splitlines()[1:]==["Corrijo Ciudad: Quito"]
    abrir()
    click("Actividad")
    editor.locator("[name=bio]").fill("Valor sin confirmar")
    editor.locator("#next").click()
    click("Enviar cambios al chat")
    page.wait_for_function("!busy && document.getElementById('aviso').textContent.includes('sin confirmar')")
    abrir()
    click("Imagen")
    editor.locator("#file").set_input_files(ROOT / "marca/logo.png")
    editor.locator("#clear").wait_for()
    editor.locator("#next").click()
    assert not photos
    click("Enviar cambios al chat")
    page.wait_for_function("!busy && !!lastFicha.foto_url")
    assert len(photos)==1 and sends[-1]["photo_token"]=="prueba"
    assert not errors, errors
    print("OK",width)
    page.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        browser=p.chromium.launch(channel="chrome")
        for width in (390,320,1280):
            ensayo(browser,width)
        browser.close()

