import json
import logging
import os
import shutil
import socket
import subprocess
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

TOKEN_PUSH = "token-push-de-prueba-secreto"
VAPID_PRIVADA = "privada-vapid-de-prueba-secreta"
VAPID_SUBJECT = "mailto:ensayo@example.com"
ENDPOINT_FCM = "https://fcm.googleapis.com/fcm/send/dispositivo-uno-secreto"
P256DH = "p256dh-clave-publica-secreta-de-prueba-uno"
AUTH_SECRET = "auth-clave-secreta-uno"
ENDPOINT_WNS = "https://wns2-abc.notify.windows.com/w/?token=dispositivo-dos-secreto"
P256DH_2 = "p256dh-clave-publica-secreta-de-prueba-dos"
AUTH_SECRET_2 = "auth-clave-secreta-dos"
SECRETOS = (ENDPOINT_FCM, P256DH, AUTH_SECRET, TOKEN_PUSH, VAPID_PRIVADA)


def pg_command(name: str) -> str:
    pg_bin = os.getenv("PRODE_TEST_PG_BIN")
    executable = shutil.which(name, path=pg_bin)
    if executable is None:
        pytest.fail(f"No se encontró {name}. Configurá PRODE_TEST_PG_BIN o PATH.")
    return executable


class PostgresPrueba:
    def __init__(self, directory, port: int, password: str):
        self.data = directory / "data"
        self.log = directory / "postgres.log"
        self.port = port
        self.url = f"postgresql://prode_c02:{password}@127.0.0.1:{port}/postgres"

    def control(self, action: str, *options: str) -> None:
        command = [pg_command("pg_ctl"), "-D", str(self.data), "-w", "-t", "30"]
        subprocess.run([*command, *options, action], check=True, timeout=40)

    def start(self) -> None:
        self.control("start", "-l", str(self.log), "-o", f"-h 127.0.0.1 -p {self.port}")

    def stop(self) -> None:
        self.control("stop", "-m", "fast")


@pytest.fixture(scope="module")
def postgres(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("push-postgres")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    password_file = tmp_path / "password"
    password = "clave-postgres-push-de-prueba"
    password_file.write_text(password + "\n", encoding="ascii")
    database = PostgresPrueba(tmp_path, port, password)
    try:
        subprocess.run(
            [
                pg_command("initdb"), "-D", str(database.data), "-U", "prode_c02",
                "--auth=scram-sha-256", "--pwfile", str(password_file),
                "--encoding=UTF8", "--no-locale",
            ],
            check=True, timeout=45,
        )
    finally:
        password_file.unlink()
    database.start()
    try:
        yield database
    finally:
        database.stop()


@pytest.fixture
def push_db(postgres):
    with psycopg.connect(postgres.url, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS c02_push_envio, c02_push_suscripcion CASCADE")
    return postgres


def encabezados(token: str = TOKEN_PUSH) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def crear_app_push(postgres, **overrides):
    from ensayo.backend.api import create_app

    opciones = {
        "push_token": TOKEN_PUSH,
        "vapid_private_key": VAPID_PRIVADA,
        "vapid_subject": VAPID_SUBJECT,
        **overrides,
    }
    return create_app(postgres.url, "escritura-prueba", **opciones)


def datos_suscripcion(
    endpoint: str = ENDPOINT_FCM,
    usuario: str = "usuario-uno",
    p256dh: str = P256DH,
    auth: str = AUTH_SECRET,
    user_agent: str | None = "Chrome Android",
) -> dict:
    datos = {
        "usuario": usuario,
        "suscripcion": {"endpoint": endpoint, "keys": {"p256dh": p256dh, "auth": auth}},
    }
    if user_agent is not None:
        datos["user_agent"] = user_agent
    return datos


def suscribir(client, **cambios) -> int:
    response = client.post(
        "/api/ensayo/push/suscripcion", json=datos_suscripcion(**cambios), headers=encabezados()
    )
    assert response.status_code == 200, response.text
    return response.json()["suscripcion_id"]


def filas(postgres, tabla: str) -> list[dict]:
    assert tabla in {"c02_push_suscripcion", "c02_push_envio"}
    with psycopg.connect(postgres.url, row_factory=dict_row) as conn:
        return conn.execute(f"SELECT * FROM {tabla} ORDER BY id").fetchall()


def fake_exito(codigo: int = 201, llamadas: list[dict] | None = None):
    def webpush(subscription_info, data, vapid_private_key, vapid_claims, **kwargs):
        if llamadas is not None:
            llamadas.append({
                "subscription_info": subscription_info, "data": data,
                "vapid_private_key": vapid_private_key, "vapid_claims": dict(vapid_claims),
                **kwargs,
            })
        return SimpleNamespace(status_code=codigo)

    return webpush


def error_webpush(codigo: int | None, texto: str = "") -> Exception:
    from pywebpush import WebPushException

    if codigo is None:
        return WebPushException("sin respuesta del servicio")
    return WebPushException(
        f"fallo {codigo}", response=SimpleNamespace(status_code=codigo, headers={}, text=texto)
    )


@pytest.mark.parametrize("endpoint", [
    "https://fcm.googleapis.com/fcm/send/abc:def",
    "https://push.apple.com/web/push/abc",
    "https://web.push.apple.com/abc",
    "https://updates.push.services.mozilla.com/wpush/v2/abc",
    "https://notify.windows.com/w/?token=abc",
    "https://wns2-abc.notify.windows.com/x",
    "https://fcm.googleapis.com:443/x",
])
def test_valida_endpoint_push_conocido(endpoint):
    from ensayo.backend.api import validar_endpoint_push

    assert validar_endpoint_push(endpoint) == endpoint


@pytest.mark.parametrize("endpoint", [
    "http://fcm.googleapis.com/x",
    "https://localhost/x",
    "https://127.0.0.1/x",
    "https://10.0.0.5/x",
    "https://8.8.8.8/x",
    "https://[::1]/x",
    "https://fcm.googleapis.com@evil.example/x",
    "https://user:pass@fcm.googleapis.com/x",
    "https://fcm.googleapis.com.evil.example/x",
    "https://evilfcm.googleapis.com/x",
    "https://sub.fcm.googleapis.com/x",
    "https://push.apple.com.evil.example/x",
    "https://evilpush.apple.com/x",
    "https://notify.windows.com.evil.example/x",
    "https://fcm.googleapis.com:8443/x",
    "https://updates.push.services.mozilla.com:444/x",
    "https:///x",
    "",
    " https://fcm.googleapis.com/x",
    "https://fcm.googleapis.com./x",
    "https://evil.example\\.push.apple.com/x",
    "https://fcm.googleapis.com/\\x",
    "https://web.push.apple.com\\evil.example/x",
    "https://bad_host.push.apple.com/x",
    "https://web.push.apple.com%2e.evil.example/x",
])
def test_rechaza_endpoint_push_invalido(endpoint):
    from ensayo.backend.api import validar_endpoint_push

    with pytest.raises(ValueError):
        validar_endpoint_push(endpoint)


@pytest.mark.parametrize(
    ("ruta", "cuerpo"),
    [
        ("/api/ensayo/push/suscripcion", datos_suscripcion()),
        ("/api/ensayo/push/baja", {"endpoint": ENDPOINT_FCM}),
        ("/api/ensayo/push/probar", {"usuario": "usuario-uno"}),
    ],
)
def test_sin_configuracion_de_push_responde_503_y_la_app_sigue(ruta, cuerpo):
    from ensayo.backend.api import create_app

    client = TestClient(create_app("postgresql://invalido", "escritura"))
    assert client.get("/openapi.json").status_code == 200
    response = client.post(ruta, json=cuerpo, headers=encabezados("cualquiera"))
    assert response.status_code == 503


@pytest.mark.parametrize(
    ("ruta", "cuerpo"),
    [
        ("/api/ensayo/push/suscripcion", datos_suscripcion()),
        ("/api/ensayo/push/baja", {"endpoint": ENDPOINT_FCM}),
        ("/api/ensayo/push/probar", {"usuario": "usuario-uno"}),
    ],
)
@pytest.mark.parametrize("cabecera", [None, "Bearer incorrecto", "Basic dXN1YXJpbzpjbGF2ZQ=="])
def test_push_exige_bearer_con_compare_digest(ruta, cuerpo, cabecera):
    from ensayo.backend.api import create_app

    client = TestClient(create_app(
        "postgresql://invalido", "escritura",
        push_token=TOKEN_PUSH, vapid_private_key=VAPID_PRIVADA, vapid_subject=VAPID_SUBJECT,
    ))
    headers = {} if cabecera is None else {"Authorization": cabecera}
    response = client.post(ruta, json=cuerpo, headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_alta_guarda_suscripcion_sin_exponer_endpoint_ni_claves(push_db, caplog):
    caplog.set_level(logging.DEBUG)
    with TestClient(crear_app_push(push_db)) as client:
        response = client.post(
            "/api/ensayo/push/suscripcion",
            json=datos_suscripcion(user_agent="Chrome en Android"),
            headers=encabezados(),
        )
    assert response.status_code == 200
    body = response.json()
    assert body["usuario"] == "usuario-uno"
    assert body["host"] == "fcm.googleapis.com"
    assert body["activa"] is True
    assert isinstance(body["suscripcion_id"], int)
    assert ENDPOINT_FCM not in response.text
    for secreto in (P256DH, AUTH_SECRET, TOKEN_PUSH, VAPID_PRIVADA):
        assert secreto not in response.text
        assert secreto not in caplog.text
    assert ENDPOINT_FCM not in caplog.text

    suscripciones = filas(push_db, "c02_push_suscripcion")
    assert len(suscripciones) == 1
    fila = suscripciones[0]
    assert fila["id"] == body["suscripcion_id"]
    assert fila["usuario"] == "usuario-uno"
    assert fila["endpoint"] == ENDPOINT_FCM
    assert (fila["p256dh"], fila["auth"]) == (P256DH, AUTH_SECRET)
    assert fila["user_agent"] == "Chrome en Android"
    assert fila["creada_en"].tzinfo is not None
    assert fila["baja_en"] is None


@pytest.mark.parametrize(
    ("cambios", "esperado"),
    [
        ({"endpoint": "http://fcm.googleapis.com/x"}, 422),
        ({"endpoint": "https://fcm.googleapis.com.evil.example/x"}, 422),
        ({"endpoint": "https://evil.example\\.push.apple.com/x"}, 422),
        ({"p256dh": ""}, 422),
        ({"auth": ""}, 422),
        ({"usuario": ""}, 422),
        ({"usuario": "u" * 101}, 422),
        ({"usuario": "   "}, 422),
    ],
)
def test_alta_rechaza_datos_invalidos_sin_persistir(push_db, cambios, esperado):
    with TestClient(crear_app_push(push_db)) as client:
        response = client.post(
            "/api/ensayo/push/suscripcion",
            json=datos_suscripcion(**cambios),
            headers=encabezados(),
        )
    assert response.status_code == esperado
    assert filas(push_db, "c02_push_suscripcion") == []


def test_realta_actualiza_claves_usuario_y_limpia_baja(push_db):
    with TestClient(crear_app_push(push_db)) as client:
        primera = suscribir(client, user_agent="Chrome Android")
        original = filas(push_db, "c02_push_suscripcion")[0]

        baja = client.post(
            "/api/ensayo/push/baja", json={"endpoint": ENDPOINT_FCM}, headers=encabezados()
        )
        assert baja.status_code == 200
        assert baja.json() == {"dada_de_baja": True}
        assert filas(push_db, "c02_push_suscripcion")[0]["baja_en"] is not None

        respuesta = client.post(
            "/api/ensayo/push/suscripcion",
            json=datos_suscripcion(
                usuario="usuario-dos", p256dh=P256DH_2, auth=AUTH_SECRET_2, user_agent=None
            ),
            headers=encabezados(),
        )
    assert respuesta.status_code == 200
    assert respuesta.json()["suscripcion_id"] == primera
    suscripciones = filas(push_db, "c02_push_suscripcion")
    assert len(suscripciones) == 1
    fila = suscripciones[0]
    assert fila["id"] == primera
    assert fila["usuario"] == "usuario-dos"
    assert (fila["p256dh"], fila["auth"]) == (P256DH_2, AUTH_SECRET_2)
    assert fila["user_agent"] is None
    assert fila["baja_en"] is None
    assert fila["creada_en"] == original["creada_en"]


def test_upsert_activo_actualiza_sin_duplicar_endpoint(push_db):
    with TestClient(crear_app_push(push_db)) as client:
        primera = suscribir(client)
        response = client.post(
            "/api/ensayo/push/suscripcion",
            json=datos_suscripcion(
                usuario="usuario-dos", p256dh=P256DH_2, auth=AUTH_SECRET_2,
                user_agent="Edge en Windows",
            ),
            headers=encabezados(),
        )
    assert response.status_code == 200
    assert response.json()["suscripcion_id"] == primera
    suscripciones = filas(push_db, "c02_push_suscripcion")
    assert len(suscripciones) == 1
    fila = suscripciones[0]
    assert fila["usuario"] == "usuario-dos"
    assert (fila["p256dh"], fila["auth"]) == (P256DH_2, AUTH_SECRET_2)
    assert fila["user_agent"] == "Edge en Windows"
    assert fila["baja_en"] is None


def test_baja_es_idempotente_y_no_altera_baja_previas(push_db):
    with TestClient(crear_app_push(push_db)) as client:
        suscribir(client)
        primera = client.post(
            "/api/ensayo/push/baja", json={"endpoint": ENDPOINT_FCM}, headers=encabezados()
        )
        assert primera.status_code == 200
        assert primera.json() == {"dada_de_baja": True}
        baja_original = filas(push_db, "c02_push_suscripcion")[0]["baja_en"]
        assert baja_original is not None

        segunda = client.post(
            "/api/ensayo/push/baja", json={"endpoint": ENDPOINT_FCM}, headers=encabezados()
        )
        assert segunda.status_code == 200
        assert segunda.json() == {"dada_de_baja": False}
        assert filas(push_db, "c02_push_suscripcion")[0]["baja_en"] == baja_original

        inexistente = client.post(
            "/api/ensayo/push/baja",
            json={"endpoint": "https://fcm.googleapis.com/fcm/send/otro"},
            headers=encabezados(),
        )
        assert inexistente.status_code == 200
        assert inexistente.json() == {"dada_de_baja": False}
        invalido = client.post(
            "/api/ensayo/push/baja", json={"endpoint": "http://fcm.googleapis.com/x"},
            headers=encabezados(),
        )
        assert invalido.status_code == 422
    assert len(filas(push_db, "c02_push_suscripcion")) == 1


def test_probar_sin_suscripciones_activas_responde_404(push_db):
    with TestClient(crear_app_push(push_db)) as client:
        sin_datos = client.post(
            "/api/ensayo/push/probar", json={"usuario": "nadie"}, headers=encabezados()
        )
        assert sin_datos.status_code == 404
        suscribir(client)
        client.post("/api/ensayo/push/baja", json={"endpoint": ENDPOINT_FCM}, headers=encabezados())
        todas_de_baja = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
        assert todas_de_baja.status_code == 404
        otro_usuario = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-dos"}, headers=encabezados()
        )
        assert otro_usuario.status_code == 404


def test_probar_envia_payload_registra_envio_y_no_filtra_secretos(
    push_db, monkeypatch, caplog
):
    caplog.set_level(logging.DEBUG)
    llamadas = []
    monkeypatch.setattr("ensayo.backend.api.webpush", fake_exito(201, llamadas))
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
        antes = datetime.now(UTC)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
        despues = datetime.now(UTC)
    assert response.status_code == 200
    body = response.json()
    assert len(body["resultados"]) == 1
    resultado = body["resultados"][0]
    assert resultado == {"suscripcion_id": suscripcion_id, "status_code": 201, "estado": "enviado"}
    assert UUID(body["clave"]).version == 4
    enviado = datetime.fromisoformat(body["enviado_en"])
    assert enviado.utcoffset().total_seconds() == 0
    assert antes <= enviado <= despues

    assert len(llamadas) == 1
    llamada = llamadas[0]
    assert llamada["subscription_info"] == {
        "endpoint": ENDPOINT_FCM, "keys": {"p256dh": P256DH, "auth": AUTH_SECRET}
    }
    assert llamada["vapid_private_key"] == VAPID_PRIVADA
    assert llamada["vapid_claims"] == {"sub": VAPID_SUBJECT}
    assert llamada["ttl"] == 600
    assert llamada["timeout"] == 10
    assert llamada["headers"] == {"Urgency": "high"}
    assert isinstance(llamada["data"], str)
    payload = json.loads(llamada["data"])
    assert set(payload) == {"titulo", "cuerpo", "enviado_en", "clave", "tipo"}
    assert payload["tipo"] == "prueba"
    assert payload["clave"] == body["clave"]
    assert datetime.fromisoformat(payload["enviado_en"]) == enviado
    assert payload["cuerpo"] == (
        f"Prueba enviada {enviado.strftime('%Y-%m-%d %H:%M:%S')} UTC"
    )
    assert isinstance(payload["titulo"], str) and payload["titulo"].strip()

    envios = filas(push_db, "c02_push_envio")
    assert len(envios) == 1
    envio = envios[0]
    assert envio["suscripcion_id"] == suscripcion_id
    assert envio["clave_idempotencia"] == body["clave"]
    assert envio["tipo"] == "prueba"
    assert envio["intento"] == 1
    assert envio["enviado_en"] == enviado
    assert envio["status_code"] == 201
    assert envio["error"] is None
    for secreto in SECRETOS:
        assert secreto not in response.text
        assert secreto not in caplog.text


def test_probar_dos_dispositivos_envia_y_registra_cada_uno_con_claims_frescos(
    push_db, monkeypatch
):
    llamadas = []
    infos = []
    datos = []
    ids_claims = []

    def webpush(subscription_info, data, vapid_private_key, vapid_claims, **kwargs):
        assert vapid_claims == {"sub": VAPID_SUBJECT}
        ids_claims.append(id(vapid_claims))
        infos.append(subscription_info)
        datos.append(json.loads(data))
        llamadas.append(kwargs)
        vapid_claims["aud"] = "mutado-por-llamada"
        vapid_claims["exp"] = 1
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr("ensayo.backend.api.webpush", webpush)
    with TestClient(crear_app_push(push_db)) as client:
        id_fcm = suscribir(client)
        id_wns = suscribir(
            client, endpoint=ENDPOINT_WNS, p256dh=P256DH_2, auth=AUTH_SECRET_2,
            user_agent="Edge Windows",
        )
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
    assert response.status_code == 200
    body = response.json()
    assert body["resultados"] == [
        {"suscripcion_id": id_fcm, "status_code": 201, "estado": "enviado"},
        {"suscripcion_id": id_wns, "status_code": 201, "estado": "enviado"},
    ]
    assert UUID(body["clave"]).version == 4
    assert len(infos) == 2 and len(datos) == 2 and len(ids_claims) == 2
    assert ids_claims[0] != ids_claims[1]
    assert [info["endpoint"] for info in infos] == [ENDPOINT_FCM, ENDPOINT_WNS]
    assert [info["keys"] for info in infos] == [
        {"p256dh": P256DH, "auth": AUTH_SECRET},
        {"p256dh": P256DH_2, "auth": AUTH_SECRET_2},
    ]
    assert all(payload["clave"] == body["clave"] for payload in datos)
    assert all(payload["tipo"] == "prueba" for payload in datos)
    assert all(
        llamada == {"ttl": 600, "timeout": 10, "headers": {"Urgency": "high"}}
        for llamada in llamadas
    )
    assert body["enviado_en"] in {payload["enviado_en"] for payload in datos}

    envios = filas(push_db, "c02_push_envio")
    assert len(envios) == 2
    por_suscripcion = {envio["suscripcion_id"]: envio for envio in envios}
    id_por_endpoint = {
        fila["endpoint"]: fila["id"] for fila in filas(push_db, "c02_push_suscripcion")
    }
    for info, payload in zip(infos, datos):
        envio = por_suscripcion[id_por_endpoint[info["endpoint"]]]
        assert envio["clave_idempotencia"] == body["clave"]
        assert envio["tipo"] == "prueba"
        assert envio["intento"] == 1
        assert envio["enviado_en"] == datetime.fromisoformat(payload["enviado_en"])
        assert envio["status_code"] == 201
        assert envio["error"] is None
    for secreto in SECRETOS + (ENDPOINT_WNS, P256DH_2, AUTH_SECRET_2):
        assert secreto not in response.text


@pytest.mark.parametrize("codigo", [404, 410])
def test_webpush_404_o_410_da_de_baja_y_registra_error_sanitizado(
    push_db, monkeypatch, caplog, codigo
):
    caplog.set_level(logging.DEBUG)
    from pywebpush import WebPushException

    def webpush(*_, **__):
        raise WebPushException(
            f"fallo {codigo}", response=SimpleNamespace(status_code=codigo, headers={}, text="")
        )

    monkeypatch.setattr("ensayo.backend.api.webpush", webpush)
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
        assert response.status_code == 200
        body = response.json()
        assert body["resultados"] == [
            {"suscripcion_id": suscripcion_id, "status_code": codigo, "estado": "baja"}
        ]
        assert filas(push_db, "c02_push_suscripcion")[0]["baja_en"] is not None
        envios = filas(push_db, "c02_push_envio")
        assert len(envios) == 1
        envio = envios[0]
        assert envio["status_code"] == codigo
        assert envio["error"] and ENDPOINT_FCM not in envio["error"]
        assert envio["tipo"] == "prueba"
        assert envio["clave_idempotencia"] == body["clave"]
        for secreto in SECRETOS:
            assert secreto not in response.text
            assert secreto not in envio["error"]
            assert secreto not in caplog.text
        otra = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
        assert otra.status_code == 404


def test_webpush_403_registra_error_sin_dar_de_baja(push_db, monkeypatch):
    from pywebpush import WebPushException

    def webpush(*_, **__):
        raise WebPushException(
            "forbidden", response=SimpleNamespace(status_code=403, headers={}, text="")
        )

    monkeypatch.setattr("ensayo.backend.api.webpush", webpush)
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
        assert response.status_code == 200
        assert response.json()["resultados"] == [
            {"suscripcion_id": suscripcion_id, "status_code": 403, "estado": "error"}
        ]
        assert filas(push_db, "c02_push_suscripcion")[0]["baja_en"] is None
        envio = filas(push_db, "c02_push_envio")[0]
        assert envio["status_code"] == 403
        assert envio["error"] and ENDPOINT_FCM not in envio["error"]

        monkeypatch.setattr(
            "ensayo.backend.api.webpush",
            fake_exito(202),
        )
        reintento = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
        assert reintento.status_code == 200
        assert reintento.json()["resultados"][0]["estado"] == "enviado"
        assert reintento.json()["resultados"][0]["status_code"] == 202
        assert len(filas(push_db, "c02_push_envio")) == 2


@pytest.mark.parametrize("exc", [
    error_webpush(None, "sin respuesta"),
    ConnectionError(
        f"fallo de red en {ENDPOINT_FCM} con {P256DH} {AUTH_SECRET} {TOKEN_PUSH} {VAPID_PRIVADA}"
    ),
])
def test_webpush_sin_codigo_o_error_de_red_no_da_de_baja_ni_filtra_secretos(
    push_db, monkeypatch, caplog, exc
):
    caplog.set_level(logging.DEBUG)

    def webpush(*_, **__):
        raise exc

    monkeypatch.setattr("ensayo.backend.api.webpush", webpush)
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
        assert response.status_code == 200
        assert response.json()["resultados"] == [
            {"suscripcion_id": suscripcion_id, "status_code": None, "estado": "error"}
        ]
        assert filas(push_db, "c02_push_suscripcion")[0]["baja_en"] is None
        envio = filas(push_db, "c02_push_envio")[0]
        assert envio["status_code"] is None
        assert envio["error"]
        assert len(envio["error"]) <= 500
        assert type(exc).__name__ in envio["error"] or isinstance(exc, ConnectionError)
        for secreto in SECRETOS:
            assert secreto not in envio["error"]
            assert secreto not in response.text
            assert secreto not in caplog.text


def test_probar_continua_con_otros_dispositivos_si_uno_falla(push_db, monkeypatch):
    from pywebpush import WebPushException

    def webpush(subscription_info, data, vapid_private_key, vapid_claims, **kwargs):
        if subscription_info["endpoint"] == ENDPOINT_WNS:
            raise WebPushException(
                "gone", response=SimpleNamespace(status_code=410, headers={}, text="")
            )
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr("ensayo.backend.api.webpush", webpush)
    with TestClient(crear_app_push(push_db)) as client:
        id_fcm = suscribir(client)
        id_wns = suscribir(
            client, endpoint=ENDPOINT_WNS, p256dh=P256DH_2, auth=AUTH_SECRET_2
        )
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
    assert response.status_code == 200
    assert response.json()["resultados"] == [
        {"suscripcion_id": id_fcm, "status_code": 201, "estado": "enviado"},
        {"suscripcion_id": id_wns, "status_code": 410, "estado": "baja"},
    ]
    suscripciones = {fila["id"]: fila for fila in filas(push_db, "c02_push_suscripcion")}
    assert suscripciones[id_fcm]["baja_en"] is None
    assert suscripciones[id_wns]["baja_en"] is not None
    envios = filas(push_db, "c02_push_envio")
    assert len(envios) == 2
    assert {envio["suscripcion_id"]: envio["status_code"] for envio in envios} == {
        id_fcm: 201, id_wns: 410
    }


def test_esquema_de_push_tiene_restricciones_y_cascada(push_db):
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
    ahora = datetime.now(UTC)
    with psycopg.connect(push_db.url, autocommit=True) as conn:
        conn.execute(
            """
            INSERT INTO c02_push_envio (
                suscripcion_id, clave_idempotencia, tipo, intento, enviado_en,
                status_code, error
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (suscripcion_id, "clave-1", "prueba", 1, ahora, 201, None),
        )
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(
                """
                INSERT INTO c02_push_envio (
                    suscripcion_id, clave_idempotencia, tipo, intento, enviado_en
                ) VALUES (%s, %s, %s, %s, %s)
                """,
                (suscripcion_id, "clave-1", "prueba", 1, ahora),
            )
        assert conn.execute(
            """
            INSERT INTO c02_push_envio (
                suscripcion_id, clave_idempotencia, tipo, intento, enviado_en
            ) VALUES (%s, %s, %s, %s, %s)
            """,
            (suscripcion_id, "clave-1", "prueba", 2, ahora),
        ).rowcount == 1
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(
                """
                INSERT INTO c02_push_envio (
                    suscripcion_id, clave_idempotencia, tipo, intento, enviado_en
                ) VALUES (%s, %s, %s, %s, %s)
                """,
                (suscripcion_id, "clave-2", "prueba", 0, ahora),
            )
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            conn.execute(
                """
                INSERT INTO c02_push_envio (
                    suscripcion_id, clave_idempotencia, tipo, intento, enviado_en
                ) VALUES (%s, %s, %s, %s, %s)
                """,
                (suscripcion_id + 999, "clave-3", "prueba", 1, ahora),
            )
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(
                """
                INSERT INTO c02_push_suscripcion (usuario, endpoint, p256dh, auth)
                VALUES (%s, %s, %s, %s)
                """,
                ("otro", ENDPOINT_FCM, "otra", "otra"),
            )
        conn.execute("DELETE FROM c02_push_suscripcion WHERE id = %s", (suscripcion_id,))
        assert conn.execute("SELECT count(*) FROM c02_push_envio").fetchone()[0] == 0


def test_suscripcion_y_envio_persisten_al_recrear_la_app(push_db, monkeypatch):
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
    monkeypatch.setattr("ensayo.backend.api.webpush", fake_exito(201))
    with TestClient(crear_app_push(push_db)) as client:
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
    assert response.status_code == 200
    assert response.json()["resultados"] == [
        {"suscripcion_id": suscripcion_id, "status_code": 201, "estado": "enviado"}
    ]


def test_app_from_env_configura_web_push(push_db, monkeypatch):
    from ensayo.backend.api import app_from_env

    monkeypatch.setenv("C02_DATABASE_URL", push_db.url)
    monkeypatch.setenv("C02_WRITE_TOKEN", "escritura-prueba")
    monkeypatch.setenv("C02_PUSH_TOKEN", TOKEN_PUSH)
    monkeypatch.setenv("C02_VAPID_PRIVATE_KEY", VAPID_PRIVADA)
    monkeypatch.setenv("C02_VAPID_SUBJECT", VAPID_SUBJECT)
    monkeypatch.delenv("C02_BZZOIRO_TOKEN", raising=False)
    monkeypatch.delenv("C02_BZZOIRO_EVENTO", raising=False)
    monkeypatch.delenv("C02_CORS_ORIGINS", raising=False)
    llamadas = []
    monkeypatch.setattr("ensayo.backend.api.webpush", fake_exito(201, llamadas))
    with TestClient(app_from_env()) as client:
        suscripcion_id = suscribir(client)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
    assert response.status_code == 200
    assert response.json()["resultados"][0]["suscripcion_id"] == suscripcion_id
    assert len(llamadas) == 1
    assert llamadas[0]["vapid_private_key"] == VAPID_PRIVADA
    assert llamadas[0]["vapid_claims"] == {"sub": VAPID_SUBJECT}


@pytest.mark.parametrize("overrides", [
    {"push_token": None},
    {"push_token": "   "},
    {"vapid_private_key": None},
    {"vapid_private_key": ""},
    {"vapid_subject": None},
    {"vapid_subject": "  "},
])
def test_configuracion_parcial_de_push_responde_503(push_db, overrides):
    client = TestClient(crear_app_push(push_db, **overrides))
    response = client.post(
        "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
    )
    assert response.status_code == 503


def test_token_de_escritura_no_autoriza_push(push_db):
    with TestClient(crear_app_push(push_db)) as client:
        response = client.post(
            "/api/ensayo/push/suscripcion",
            json=datos_suscripcion(),
            headers=encabezados("escritura-prueba"),
        )
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("cambios", "esperado"),
    [
        ({"p256dh": "x" * 513}, 422),
        ({"auth": "x" * 513}, 422),
        ({"user_agent": "x" * 513}, 422),
    ],
)
def test_alta_respeta_limites_de_claves_y_user_agent(push_db, cambios, esperado):
    with TestClient(crear_app_push(push_db)) as client:
        response = client.post(
            "/api/ensayo/push/suscripcion",
            json=datos_suscripcion(**cambios),
            headers=encabezados(),
        )
    assert response.status_code == esperado


def test_enviado_en_se_registra_antes_de_invocar_webpush(push_db, monkeypatch):
    from time import sleep

    despues_de_enviar = []

    def webpush(subscription_info, data, vapid_private_key, vapid_claims, **kwargs):
        sleep(0.05)
        despues_de_enviar.append(datetime.now(UTC))
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr("ensayo.backend.api.webpush", webpush)
    with TestClient(crear_app_push(push_db)) as client:
        suscribir(client)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
    assert response.status_code == 200
    body = response.json()
    enviado = datetime.fromisoformat(body["enviado_en"])
    assert len(despues_de_enviar) == 1
    assert (despues_de_enviar[0] - enviado).total_seconds() >= 0.04
    envio = filas(push_db, "c02_push_envio")[0]
    assert envio["enviado_en"] == enviado


def test_error_webpush_sanitiza_cuerpo_con_secretos_y_trunca(push_db, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    texto = (
        f"detalle {ENDPOINT_FCM} {P256DH} {AUTH_SECRET} "
        f"Bearer {TOKEN_PUSH} {VAPID_PRIVADA} {'z' * 800}"
    )

    def webpush(*_, **__):
        raise error_webpush(500, texto)

    monkeypatch.setattr("ensayo.backend.api.webpush", webpush)
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
    assert response.status_code == 200
    assert response.json()["resultados"] == [
        {"suscripcion_id": suscripcion_id, "status_code": 500, "estado": "error"}
    ]
    envio = filas(push_db, "c02_push_envio")[0]
    assert envio["status_code"] == 500
    assert 0 < len(envio["error"]) <= 500
    assert "fcm.googleapis.com" in envio["error"]
    assert filas(push_db, "c02_push_suscripcion")[0]["baja_en"] is None
    for secreto in SECRETOS:
        assert secreto not in envio["error"]
        assert secreto not in response.text
        assert secreto not in caplog.text


def test_exito_sin_status_code_explicito_queda_como_201(push_db, monkeypatch):
    monkeypatch.setattr("ensayo.backend.api.webpush", lambda *_, **__: None)
    with TestClient(crear_app_push(push_db)) as client:
        suscripcion_id = suscribir(client)
        response = client.post(
            "/api/ensayo/push/probar", json={"usuario": "usuario-uno"}, headers=encabezados()
        )
    assert response.status_code == 200
    assert response.json()["resultados"] == [
        {"suscripcion_id": suscripcion_id, "status_code": 201, "estado": "enviado"}
    ]
    assert filas(push_db, "c02_push_envio")[0]["status_code"] == 201
    assert filas(push_db, "c02_push_envio")[0]["error"] is None


