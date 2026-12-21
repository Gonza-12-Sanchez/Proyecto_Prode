import os
import secrets
import shutil
import socket
import subprocess
from datetime import datetime
from pathlib import Path
from time import perf_counter

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

import pytest
from fastapi.testclient import TestClient


def pg_command(name: str) -> str:
    pg_bin = os.getenv("PRODE_TEST_PG_BIN")
    executable = shutil.which(name, path=pg_bin)
    if executable is None:
        pytest.fail(f"No se encontró {name}. Configurá PRODE_TEST_PG_BIN o PATH.")
    return executable


class PostgresPrueba:
    def __init__(self, directory: Path, port: int, password: str):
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


@pytest.fixture
def postgres(tmp_path):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

    password_file = tmp_path / "password"
    password = secrets.token_urlsafe(24)
    password_file.write_text(password + "\n", encoding="ascii")
    database = PostgresPrueba(tmp_path, port, password)
    try:
        subprocess.run(
            [
                pg_command("initdb"), "-D", str(database.data), "-U", "prode_c02",
                "--auth=scram-sha-256", "--pwfile", str(password_file),
                "--encoding=UTF8", "--no-locale",
            ],
            check=True,
            timeout=45,
        )
    finally:
        password_file.unlink()
    database.start()
    try:
        yield database
    finally:
        database.stop()


def test_actualiza_el_partido_y_conserva_el_resultado_al_reiniciar(postgres):
    from ensayo.backend.api import create_app

    token = secrets.token_urlsafe(24)
    with TestClient(create_app(postgres.url, token)) as client:
        initial = client.get("/api/ensayo/partido")
        assert initial.status_code == 200
        before = initial.json()
        assert before["estado"] == "programado"
        assert before["goles_local"] is None

        update = client.put(
            "/api/ensayo/partido",
            json={"estado": "en_juego", "goles_local": 1, "goles_visitante": 0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert update.status_code == 200
        match = update.json()
        assert (match["estado"], match["goles_local"], match["goles_visitante"]) == ("en_juego", 1, 0)
        assert match["actualizado_en"] != before["actualizado_en"]

    postgres.stop()
    postgres.start()

    with TestClient(create_app(postgres.url, token)) as restarted:
        response = restarted.get("/api/ensayo/partido")
        assert response.status_code == 200
        assert response.json() == match


def test_rechaza_escrituras_invalidas_y_conserva_el_partido(postgres):
    from ensayo.backend.api import create_app

    token = secrets.token_urlsafe(24)
    with TestClient(create_app(postgres.url, token)) as client:
        before = client.get("/api/ensayo/partido").json()
        match = {"estado": "en_juego", "goles_local": 1, "goles_visitante": 0}
        unauthorized = client.put("/api/ensayo/partido", json=match)
        assert unauthorized.status_code == 401

        forbidden_token = client.put(
            "/api/ensayo/partido", json=match, headers={"Authorization": "Bearer incorrecto"}
        )
        assert forbidden_token.status_code == 401

        invalid = client.put(
            "/api/ensayo/partido",
            json={**match, "goles_local": -1},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert invalid.status_code == 422
        assert client.get("/api/ensayo/partido").json() == before


def test_restaura_un_respaldo_en_otra_base_y_lee_el_marcador(postgres, tmp_path):
    from ensayo.backend.api import create_app

    token = secrets.token_urlsafe(24)
    ruta = "/api/ensayo/partido"
    headers = {"Authorization": f"Bearer {token}"}
    archivo = tmp_path / "ensayo.dump"
    destino = make_conninfo(postgres.url, dbname="c02_restaurada")
    conexion = conninfo_to_dict(postgres.url)
    pg_env = {
        **os.environ, "PGHOST": conexion["host"], "PGPORT": conexion["port"],
        "PGUSER": conexion["user"], "PGPASSWORD": conexion["password"],
    }

    def actualizar(client, goles_local):
        response = client.put(
            ruta, headers=headers,
            json={"estado": "finalizado", "goles_local": goles_local, "goles_visitante": 1},
        )
        assert response.status_code == 200
        return response.json()

    def consultar(dsn):
        with psycopg.connect(dsn) as conn:
            filas = conn.execute("SELECT * FROM c02_partido ORDER BY id").fetchall()
            restricciones = conn.execute("""
                SELECT conname, pg_get_constraintdef(oid)
                FROM pg_constraint WHERE conrelid = 'c02_partido'::regclass ORDER BY conname
                """).fetchall()
        return filas, restricciones

    with psycopg.connect(postgres.url, autocommit=True) as conn:
        conn.execute("CREATE DATABASE c02_restaurada")

    with TestClient(create_app(postgres.url, token)) as origen:
        esperado = actualizar(origen, 2)
        contenido = consultar(postgres.url)
        inicio = perf_counter()
        subprocess.run(
            [pg_command("pg_dump"), "--dbname=postgres", "--format=custom", "--no-password",
             "--file", str(archivo)],
            env=pg_env, check=True, timeout=30,
        )
        duracion_respaldo = perf_counter() - inicio
        posterior = actualizar(origen, 3)
        diferencia = (
            datetime.fromisoformat(posterior["actualizado_en"])
            - datetime.fromisoformat(esperado["actualizado_en"])
        ).total_seconds()

        inicio = perf_counter()
        subprocess.run(
            [pg_command("pg_restore"), "--dbname=c02_restaurada", "--single-transaction",
             "--no-owner", "--no-acl", "--no-password", str(archivo)],
            env=pg_env, check=True, timeout=30,
        )
        recuperado = consultar(destino)
        with TestClient(create_app(destino, token)) as cliente_restaurado:
            response = cliente_restaurado.get(ruta)
        duracion_recuperacion = perf_counter() - inicio

        assert recuperado == contenido
        assert response.status_code == 200
        assert response.json() == esperado
        assert (esperado["puntos_prueba"], posterior["puntos_prueba"]) == (3, 1)
        assert origen.get(ruta).json() == posterior
        print(
            f"Respaldo {duracion_respaldo:.3f} s, recuperación y lectura {duracion_recuperacion:.3f} s, "
            f"escritura posterior excluida, {diferencia:.3f} s después de la recuperada, "
            f"archivo {archivo.stat().st_size} bytes, filas {len(recuperado[0])}, "
            f"restricciones {len(recuperado[1])}"
        )


def test_sondeo_del_servidor_persiste_y_expone_el_partido(postgres, monkeypatch, caplog):
    import logging
    import time
    from datetime import UTC, datetime

    from ensayo.backend.api import create_app
    from ensayo.backend.bzzoiro import PartidoBzzoiro, ResultadoSondeo, SondeoBzzoiro

    async def consultar(self):
        return ResultadoSondeo(
            evento=42, recibido_en=datetime(2026, 12, 10, 18, tzinfo=UTC),
            peticiones=3, cuota_restante=7400, http=200, espera_segundos=30,
            partido=PartidoBzzoiro(
                local="Local", visitante="Visitante", estado="finalizado",
                goles_local=2, goles_visitante=1,
            ),
        )

    monkeypatch.setattr(SondeoBzzoiro, "consultar", consultar)
    caplog.set_level(logging.INFO, logger="uvicorn.error.ensayo.backend.bzzoiro")
    with TestClient(create_app(postgres.url, "manual", bzzoiro=("proveedor", 42))) as client:
        for _ in range(40):
            response = client.get("/api/ensayo/partido")
            if response.status_code == 200:
                break
            time.sleep(0.05)
        assert response.status_code == 200
        partido = response.json()
        assert partido["local"] == "Local"
        assert partido["puntos_prueba"] == 3
        assert client.put(
            "/api/ensayo/partido",
            json={"estado": "en_juego", "goles_local": 1, "goles_visitante": 0},
            headers={"Authorization": "Bearer manual"},
        ).status_code == 409

    assert '"evento":42' in caplog.text
    assert '"escrito_en":' in caplog.text
    assert "proveedor" not in caplog.text
    with TestClient(create_app(postgres.url, "manual")) as client:
        assert client.get("/api/ensayo/partido").json()["local"] == "Local de prueba"


@pytest.mark.parametrize(
    ("estado", "local", "visitante", "puntos"),
    [
        ("en_juego", 2, 1, None),
        ("finalizado", None, None, None),
        ("finalizado", 2, 1, 3),
        ("finalizado", 3, 0, 1),
        ("finalizado", 0, 0, 0),
    ],
)
def test_puntos_del_pronostico_sintetico(estado, local, visitante, puntos):
    from datetime import datetime, timezone

    from ensayo.backend.api import Partido

    partido = Partido(
        local="Local de prueba",
        visitante="Visitante de prueba",
        estado=estado,
        goles_local=local,
        goles_visitante=visitante,
        actualizado_en=datetime.now(timezone.utc),
    )
    assert partido.model_dump()["puntos_prueba"] == puntos
