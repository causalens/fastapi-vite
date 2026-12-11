from fastapi_vite_dara import __version__, settings, vite_asset, vite_hmr_client
from fastapi_vite_dara.loader import ViteLoader
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.templating import Jinja2Templates
from starlette.testclient import TestClient


def test_version():
    assert __version__ == "0.4.0"


def test_homepage(monkeypatch):
    monkeypatch.setattr(settings, "hot_reload", True)
    monkeypatch.setattr(ViteLoader, "instance", None)
    templates = Jinja2Templates(directory="assets/templates")
    templates.env.globals.update(vite_asset=vite_asset, vite_hmr_client=vite_hmr_client)

    async def homepage(request):
        return templates.TemplateResponse(request, "index.html")

    app = Starlette(routes=[Route("/", homepage)])
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.template.name == "index.html"
    assert "request" in response.context
