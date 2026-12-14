from importlib.metadata import version

import pytest
from jinja2 import Environment
from starlette.requests import Request
from starlette.templating import Jinja2Templates

from fastapi_vite_dara import __version__, settings, vite_asset, vite_hmr_client
from fastapi_vite_dara.loader import ViteLoader


@pytest.fixture(autouse=True)
def development(monkeypatch):
    monkeypatch.setattr(ViteLoader, 'instance', None)
    monkeypatch.setattr(ViteLoader, 'manifest', {}, raising=False)
    monkeypatch.setattr(settings, 'hot_reload', True)
    monkeypatch.setattr(settings, 'is_react', True)
    monkeypatch.setattr(settings, 'static_url', '/static/')
    monkeypatch.setattr(settings, 'server_protocol', 'http')
    monkeypatch.setattr(settings, 'server_host', 'localhost')
    monkeypatch.setattr(settings, 'server_port', 3000)


def test_version():
    assert __version__ == version('fastapi-vite-dara')


def test_homepage():
    templates = Jinja2Templates(directory='assets/templates')
    templates.env.globals.update(vite_hmr_client=vite_hmr_client, vite_asset=vite_asset)
    response = templates.TemplateResponse(Request({'type': 'http'}), 'index.html')
    assert response.status_code == 200
    assert response.template.name == 'index.html'
    assert 'request' in response.context
    assert b'http://localhost:3000/static/@vite/client' in response.body
    assert b'http://localhost:3000/static/assets/javascript/main.tsx' in response.body


@pytest.mark.parametrize(
    'static_url, origin',
    [
        ('/app/static/', 'http://localhost:3000'),
        ('https://vite.example.test/app/static/', 'https://vite.example.test'),
    ],
)
def test_same_origin_template(monkeypatch, static_url, origin):
    monkeypatch.setattr(settings, 'static_url', static_url)
    template = Environment(autoescape=True).from_string(
        '{{ vite_hmr_client(same_origin=True) }}'
        '{{ vite_asset("entry.tsx?v=1", same_origin=True) }}'
    )
    html = template.render(vite_hmr_client=vite_hmr_client, vite_asset=vite_asset)
    assert "from '/app/static/@react-refresh'" in html
    assert '<script type="module" src="/app/static/@vite/client">' in html
    assert '<script type="module" src="/app/static/entry.tsx?v=1">' in html
    assert '://' not in html

    # Rendering another page with the same loader still uses the configured server.
    assert f'{origin}/app/static/@react-refresh' in vite_hmr_client()
    assert f'{origin}/app/static/@vite/client' in vite_hmr_client()
    assert f'async="" defer="" src="{origin}/app/static/entry.tsx"' in vite_asset(
        'entry.tsx'
    )


def test_same_origin_without_react(monkeypatch):
    monkeypatch.setattr(settings, 'is_react', False)
    html = vite_hmr_client(same_origin=True)
    assert '@react-refresh' not in html
    assert 'src="/static/@vite/client"' in html


def test_production_uses_manifest_regardless_of_same_origin(monkeypatch, tmp_path):
    manifest = tmp_path / 'manifest.json'
    manifest.write_text('{"entry.tsx": {"file": "app.js", "css": ["app.css"]}}')
    monkeypatch.setattr(settings, 'hot_reload', False)
    monkeypatch.setattr(settings, 'manifest_path', str(manifest))
    monkeypatch.setattr(settings, 'static_url', 'https://cdn.example.test/assets/')

    assert not vite_hmr_client(same_origin=True).strip()
    html = vite_asset('entry.tsx', {'type': 'module'}, same_origin=True)
    assert html == vite_asset('entry.tsx', {'type': 'module'})
    assert 'href="https://cdn.example.test/assets/app.css"' in html
    assert 'src="https://cdn.example.test/assets/app.js"' in html
