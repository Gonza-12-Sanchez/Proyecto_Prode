import pytest
from fastapi.testclient import TestClient


def crear_cliente(*, cors_origins=()):
    from ensayo.backend.api import create_app

    # Sin context manager no corre el lifespan: no necesita PostgreSQL.
    return TestClient(create_app("postgresql://invalido", "token", cors_origins=cors_origins))


@pytest.mark.parametrize("origen", ["http://127.0.0.1:5173", "https://ensayo.pages.dev"])
def test_get_con_origen_permitido_devuelve_allow_origin(origen):
    client = crear_cliente(cors_origins=(origen,))

    response = client.get("/openapi.json", headers={"Origin": origen})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origen


@pytest.mark.parametrize("origen", ["http://127.0.0.1:5173", "https://ensayo.pages.dev"])
def test_preflight_options_devuelve_allow_origin(origen):
    client = crear_cliente(cors_origins=(origen,))

    response = client.options(
        "/api/ensayo/partido",
        headers={"Origin": origen, "Access-Control-Request-Method": "GET"},
    )

    assert 200 <= response.status_code < 300
    assert response.headers["access-control-allow-origin"] == origen


@pytest.mark.parametrize("origen", ["http://127.0.0.1:5173", "https://ensayo.pages.dev"])
def test_preflight_post_push_permite_authorization_y_content_type(origen):
    client = crear_cliente(cors_origins=(origen,))

    response = client.options(
        "/api/ensayo/push/probar",
        headers={
            "Origin": origen,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, content-type",
        },
    )

    assert 200 <= response.status_code < 300
    assert response.headers["access-control-allow-origin"] == origen
    metodos = {
        metodo.strip().upper()
        for metodo in response.headers["access-control-allow-methods"].split(",")
    }
    assert {"GET", "POST"} <= metodos
    cabeceras = {
        cabecera.strip().lower()
        for cabecera in response.headers["access-control-allow-headers"].split(",")
    }
    assert {"authorization", "content-type"} <= cabeceras
    assert "access-control-allow-credentials" not in response.headers


@pytest.mark.parametrize("origen", ["http://127.0.0.1:5173", "https://ensayo.pages.dev"])
def test_origen_no_permitido_no_devuelve_allow_origin(origen):
    client = crear_cliente(cors_origins=("https://permitido.example",))

    response = client.get("/openapi.json", headers={"Origin": origen})

    assert "access-control-allow-origin" not in response.headers


def test_sin_cors_configurado_no_devuelve_allow_origin():
    client = crear_cliente()

    response = client.get("/openapi.json", headers={"Origin": "http://127.0.0.1:5173"})

    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize(
    ("valor", "permitido", "rechazado"),
    [
        (" https://a.example , , https://b.example ,", "https://b.example", "https://c.example"),
        ("https://a.example", "https://a.example", "https://b.example"),
    ],
)
def test_app_from_env_parsea_cors(monkeypatch, valor, permitido, rechazado):
    from ensayo.backend.api import app_from_env

    monkeypatch.setenv("C02_DATABASE_URL", "postgresql://invalido")
    monkeypatch.setenv("C02_WRITE_TOKEN", "token")
    monkeypatch.setenv("C02_CORS_ORIGINS", valor)
    monkeypatch.delenv("C02_BZZOIRO_TOKEN", raising=False)
    monkeypatch.delenv("C02_BZZOIRO_EVENTO", raising=False)

    client = TestClient(app_from_env())

    permitida = client.get("/openapi.json", headers={"Origin": permitido})
    assert permitida.headers["access-control-allow-origin"] == permitido
    rechazada = client.get("/openapi.json", headers={"Origin": rechazado})
    assert "access-control-allow-origin" not in rechazada.headers


def test_app_from_env_sin_cors_no_devuelve_allow_origin(monkeypatch):
    from ensayo.backend.api import app_from_env

    monkeypatch.setenv("C02_DATABASE_URL", "postgresql://invalido")
    monkeypatch.setenv("C02_WRITE_TOKEN", "token")
    monkeypatch.delenv("C02_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("C02_BZZOIRO_TOKEN", raising=False)
    monkeypatch.delenv("C02_BZZOIRO_EVENTO", raising=False)

    client = TestClient(app_from_env())

    response = client.get("/openapi.json", headers={"Origin": "http://127.0.0.1:5173"})
    assert "access-control-allow-origin" not in response.headers
