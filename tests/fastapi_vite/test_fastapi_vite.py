# Third Party Libraries
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.templating import Jinja2Templates
from starlette.testclient import TestClient

# Fastapi Vite
from fastapi_vite_dara import __version__, settings, vite_asset, vite_hmr_client

templates = Jinja2Templates(directory="assets/templates")
templates.env.globals["vite_hmr_client"] = vite_hmr_client
templates.env.globals["vite_asset"] = vite_asset


async def homepage(request):
    return templates.TemplateResponse(request, "index.html")


app = Starlette(routes=[Route("/", endpoint=homepage)])


def test_version():
    assert __version__ == "0.4.0"


def test_homepage(monkeypatch):
    monkeypatch.setattr(settings, "hot_reload", True)
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.template.name == "index.html"
    assert "request" in response.context
