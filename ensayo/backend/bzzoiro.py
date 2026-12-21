from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, Field


INTERVALO_SEGUNDOS = 30
BASE_URL = "https://sports.bzzoiro.com/api/v2"
Estado = Literal["programado", "en_juego", "finalizado"]
Goles = Annotated[int, Field(strict=True, ge=0, le=99)]


class Marcador(BaseModel):
    estado: Estado
    goles_local: Goles | None
    goles_visitante: Goles | None


class PartidoBzzoiro(Marcador):
    local: str
    visitante: str


class ResultadoSondeo(BaseModel):
    evento: int
    recibido_en: datetime
    peticiones: int
    cuota_restante: int | None
    http: int | None
    espera_segundos: float
    partido: PartidoBzzoiro | None


ESTADOS: dict[str, Estado] = {
    "upcoming": "programado",
    "notstarted": "programado",
    "live": "en_juego",
    "inprogress": "en_juego",
    "1st_half": "en_juego",
    "halftime": "en_juego",
    "2nd_half": "en_juego",
    "penalties": "en_juego",
    "finished": "finalizado",
}


def leer_marcador(local: object, visitante: object) -> tuple[int, int] | tuple[None, None]:
    if type(local) is int and type(visitante) is int and 0 <= local <= 99 and 0 <= visitante <= 99:
        return local, visitante
    return None, None


def leer_final(incidentes: list) -> tuple[int, int] | tuple[None, None]:
    marcadores = {
        leer_marcador(incidente.get("homeScore"), incidente.get("awayScore"))
        for incidente in incidentes
        if isinstance(incidente, dict) and incidente.get("type") == "period" and incidente.get("text") == "FT"
    }
    return marcadores.pop() if len(marcadores) == 1 else (None, None)


def segundos_retry_after(valor: str, ahora: datetime) -> float:
    if valor.isascii() and valor.isdecimal() and len(valor) <= 12:
        return max(INTERVALO_SEGUNDOS, int(valor))
    try:
        reinicio = parsedate_to_datetime(valor)
        return max(INTERVALO_SEGUNDOS, (reinicio - ahora).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return 60


def leer_equipo(datos: dict, lado: str) -> str:
    nombre = datos.get(f"{lado}_team")
    if not isinstance(nombre, str) or not nombre.strip() or len(nombre) > 200:
        raise ValueError("Nombre de equipo inválido.")
    return nombre.strip()


class SondeoBzzoiro:
    def __init__(self, client: httpx.AsyncClient, token: str, evento: int):
        self.client = client
        self.headers = {"Authorization": f"Token {token}", "Accept": "application/json"}
        self.evento = evento

    async def consultar(self, reloj: datetime | None = None) -> ResultadoSondeo:
        peticiones = 0
        cuota_restante = None
        codigo = None
        espera = INTERVALO_SEGUNDOS
        partido = None

        async def obtener(ruta: str, **parametros: int) -> dict:
            nonlocal peticiones, cuota_restante, codigo, espera
            peticiones += 1
            codigo = None
            respuesta = await self.client.get(
                f"{BASE_URL}{ruta}", headers=self.headers, params=parametros, follow_redirects=False
            )
            codigo = respuesta.status_code
            cuota = respuesta.headers.get("X-RateLimit-Remaining", "")
            if cuota.isascii() and cuota.isdecimal() and len(cuota) <= 12:
                cuota_restante = int(cuota)
            if codigo == 429:
                espera = segundos_retry_after(
                    respuesta.headers.get("Retry-After", ""), reloj or datetime.now(UTC)
                )
            respuesta.raise_for_status()
            datos = respuesta.json()
            if not isinstance(datos, dict):
                raise ValueError("Respuesta de Bzzoiro inválida.")
            return datos

        try:
            lista = (await obtener("/events/live/", league_id=85)).get("events")
            if not isinstance(lista, list):
                raise ValueError("Listado de Bzzoiro inválido.")
            datos = next(
                (evento for evento in lista if isinstance(evento, dict) and evento.get("id") == self.evento),
                None,
            )
            ruta = f"/events/{self.evento}/"
            if datos is None:
                datos = await obtener(ruta)
            estado = ESTADOS.get(datos.get("status")) if isinstance(datos.get("status"), str) else None
            if datos.get("id") == self.evento and datos.get("league_id") == 85 and estado is not None:
                local = leer_equipo(datos, "home")
                visitante = leer_equipo(datos, "away")
                goles = leer_marcador(datos.get("home_score"), datos.get("away_score"))
                if estado == "finalizado":
                    incidentes = (await obtener(f"{ruta}incidents/")).get("incidents")
                    if not isinstance(incidentes, list):
                        raise ValueError("Incidentes de Bzzoiro inválidos.")
                    goles = leer_final(incidentes)
                partido = PartidoBzzoiro(
                    local=local, visitante=visitante, estado=estado,
                    goles_local=goles[0], goles_visitante=goles[1],
                )
        except (httpx.HTTPError, ValueError):
            pass

        return ResultadoSondeo(
            evento=self.evento, recibido_en=reloj or datetime.now(UTC), partido=partido,
            peticiones=peticiones, cuota_restante=cuota_restante, http=codigo, espera_segundos=espera,
        )
