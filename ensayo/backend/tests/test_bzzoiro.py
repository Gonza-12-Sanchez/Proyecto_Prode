import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from ensayo.backend.bzzoiro import SondeoBzzoiro


@pytest.mark.parametrize(
    ("detalle", "incidentes", "esperado"),
    [
        ({"status": "finished", "home_score": 2, "away_score": 2},
         [{"type": "period", "text": "FT", "homeScore": 1, "awayScore": 1}], (1, 1)),
        ({"status": "finished", "home_score": 0, "away_score": 0},
         [{"type": "period", "text": "FT", "homeScore": 0, "awayScore": 0}], (0, 0)),
        ({"status": "finished", "home_score": 2, "away_score": 1}, [], (None, None)),
        ({"status": "finished", "home_score": 2, "away_score": 1},
         [{"type": "period", "text": "FT", "homeScore": 2}], (None, None)),
        ({"status": "finished", "home_score": 2, "away_score": 1},
         [{"type": "period", "text": "FT", "homeScore": True, "awayScore": 1}], (None, None)),
    ],
)
def test_final_usa_solo_el_incidente_reglamentario(detalle, incidentes, esperado):
    def responder(request):
        assert request.headers["Authorization"] == "Token credencial-de-prueba"
        if request.url.path.endswith("/live/"):
            assert request.url.params["league_id"] == "85"
            return httpx.Response(200, json={"events": [{"id": 999}]})
        if request.url.path.endswith("/incidents/"):
            return httpx.Response(200, json={"incidents": incidentes})
        assert request.url.path == "/api/v2/events/42/"
        return httpx.Response(200, json={
            "id": 42, "league_id": 85, "home_team": "Local", "away_team": "Visitante", **detalle
        })

    async def ejecutar():
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
            resultado = await SondeoBzzoiro(client, "credencial-de-prueba", 42).consultar()
        assert resultado.partido.estado == "finalizado"
        assert (resultado.partido.goles_local, resultado.partido.goles_visitante) == esperado
        assert resultado.peticiones == 3
        assert "credencial-de-prueba" not in resultado.model_dump_json()

    asyncio.run(ejecutar())


def test_consulta_un_solo_listado_y_usa_marcador_en_vivo():
    def responder(request):
        assert request.url.path == "/api/v2/events/live/"
        return httpx.Response(200, headers={"X-RateLimit-Remaining": "7400"}, json={
            "events": [{
                "id": 42, "league_id": 85, "home_team": "Local", "away_team": "Visitante",
                "status": "penalties", "home_score": 1, "away_score": 1,
                "extra_time_score": {"home": 1, "away": 1},
            }],
        })

    async def ejecutar():
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
            resultado = await SondeoBzzoiro(client, "credencial-de-prueba", 42).consultar()
        assert (resultado.partido.estado, resultado.partido.goles_local) == ("en_juego", 1)
        assert resultado.peticiones == 1
        assert resultado.cuota_restante == 7400

    asyncio.run(ejecutar())


@pytest.mark.parametrize(
    ("respuesta", "espera"),
    [
        (httpx.Response(429, headers={"Retry-After": "120"}), 120),
        (httpx.Response(429, headers={"Retry-After": "Thu, 10 Dec 2026 18:01:15 GMT"}), 75),
        (httpx.Response(429, headers={"Retry-After": "invalid"}), 60),
        (httpx.Response(503), 30),
        (httpx.Response(200, json={"events": "inválido"}), 30),
        (httpx.ReadTimeout("detalle con credencial-de-prueba"), 30),
    ],
)
def test_error_o_cuota_no_actualizan_marcador(respuesta, espera):
    def responder(_):
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    async def ejecutar():
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
            sondeo = SondeoBzzoiro(client, "credencial-de-prueba", 42)
            resultado = await sondeo.consultar(datetime(2026, 12, 10, 18, tzinfo=UTC))
        assert resultado.partido is None
        assert resultado.espera_segundos == espera
        assert resultado.peticiones == 1
        assert "credencial-de-prueba" not in resultado.model_dump_json()

    asyncio.run(ejecutar())


def test_reproduce_muestra_de_sondeo():
    respuestas = iter([
        httpx.Response(200, json={"events": [{
            "id": 42, "league_id": 85, "home_team": "Local", "away_team": "Visitante",
            "status": "inprogress", "home_score": 2, "away_score": 1,
        }]}),
        httpx.Response(429, headers={"Retry-After": "90", "X-RateLimit-Remaining": "0"}),
        httpx.Response(200, json={"events": []}),
        httpx.Response(200, json={
            "id": 42, "league_id": 85, "home_team": "Local", "away_team": "Visitante",
            "status": "finished", "home_score": 3, "away_score": 1,
        }),
        httpx.Response(200, json={"incidents": [
            {"type": "period", "text": "FT", "homeScore": 2, "awayScore": 1}
        ]}),
    ])

    async def reproducir():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: next(respuestas))) as client:
            sondeo = SondeoBzzoiro(client, "credencial-de-prueba", 42)
            instantes = [
                datetime(2026, 12, 10, 18, tzinfo=UTC),
                datetime(2026, 12, 10, 18, 0, 30, tzinfo=UTC),
                datetime(2026, 12, 10, 18, 2, tzinfo=UTC),
            ]
            return [(await sondeo.consultar(instante)).model_dump(mode="json") for instante in instantes]

    muestra = Path(__file__).resolve().parents[2] / "muestras" / "bzzoiro-simulado.jsonl"
    assert asyncio.run(reproducir()) == [json.loads(linea) for linea in muestra.read_text().splitlines()]
