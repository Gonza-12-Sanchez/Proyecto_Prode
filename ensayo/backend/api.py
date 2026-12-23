import asyncio
import json
import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager, suppress
from datetime import datetime
from os import environ
from secrets import compare_digest
from typing import Annotated, Literal

import httpx
import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.rows import dict_row
from pydantic import computed_field

from ensayo.backend.bzzoiro import Marcador, PartidoBzzoiro, SondeoBzzoiro

logger = logging.getLogger("uvicorn.error.ensayo.backend.bzzoiro")


class Partido(Marcador):
    local: str
    visitante: str
    actualizado_en: datetime
    fuente: Literal["sintetica", "bzzoiro"] = "sintetica"

    @computed_field
    @property
    def puntos_prueba(self) -> int | None:
        if self.estado != "finalizado" or self.goles_local is None or self.goles_visitante is None:
            return None
        if (self.goles_local, self.goles_visitante) == (2, 1):
            return 3
        return 1 if self.goles_local > self.goles_visitante else 0


def create_app(
    database_url: str,
    write_token: str,
    *,
    bzzoiro: tuple[str, int] | None = None,
    cors_origins: Sequence[str] = (),
) -> FastAPI:
    if not write_token:
        raise ValueError("Falta el token de escritura del ensayo.")
    partido_id = 1
    if bzzoiro is not None:
        token, evento = bzzoiro
        if not token.strip() or not 1 <= evento <= 2147483647:
            raise ValueError("Configurá un token y un identificador de evento válidos.")
        partido_id = -evento

    def connect():
        return psycopg.connect(
            database_url, row_factory=dict_row, connect_timeout=5, options="-c timezone=UTC"
        )

    def guardar_sondeo(partido: PartidoBzzoiro) -> datetime | None:
        with connect() as conn:
            row = conn.execute(
                """
                INSERT INTO c02_partido (id, local, visitante, estado, goles_local, goles_visitante)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET local = EXCLUDED.local, visitante = EXCLUDED.visitante,
                    estado = EXCLUDED.estado, goles_local = EXCLUDED.goles_local,
                    goles_visitante = EXCLUDED.goles_visitante, actualizado_en = CURRENT_TIMESTAMP
                WHERE (c02_partido.local, c02_partido.visitante, c02_partido.estado,
                       c02_partido.goles_local, c02_partido.goles_visitante)
                    IS DISTINCT FROM
                      (EXCLUDED.local, EXCLUDED.visitante, EXCLUDED.estado,
                       EXCLUDED.goles_local, EXCLUDED.goles_visitante)
                RETURNING actualizado_en
                """,
                (partido_id, partido.local, partido.visitante, partido.estado,
                 partido.goles_local, partido.goles_visitante),
            ).fetchone()
        return row["actualizado_en"] if row else None

    async def sondear(token: str, evento: int) -> None:
        async with httpx.AsyncClient(timeout=8, trust_env=False) as client:
            proveedor = SondeoBzzoiro(client, token, evento)
            while True:
                resultado = await proveedor.consultar()
                evidencia = resultado.model_dump(mode="json")
                evidencia["escrito_en"] = None
                if resultado.partido is not None:
                    try:
                        escrito = await asyncio.to_thread(guardar_sondeo, resultado.partido)
                        evidencia["escrito_en"] = escrito.isoformat() if escrito else None
                    except psycopg.Error:
                        evidencia["error_escritura"] = True
                logger.info("%s", json.dumps(evidencia, ensure_ascii=True, separators=(",", ":")))
                await asyncio.sleep(resultado.espera_segundos)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        with connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS c02_partido (
                    id integer PRIMARY KEY,
                    local text NOT NULL,
                    visitante text NOT NULL,
                    estado text NOT NULL CHECK (estado IN ('programado', 'en_juego', 'finalizado')),
                    goles_local smallint CHECK (goles_local BETWEEN 0 AND 99),
                    goles_visitante smallint CHECK (goles_visitante BETWEEN 0 AND 99),
                    actualizado_en timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """)
            conn.execute("""
                INSERT INTO c02_partido (id, local, visitante, estado)
                VALUES (1, 'Local de prueba', 'Visitante de prueba', 'programado')
                ON CONFLICT (id) DO NOTHING
                """)
        if bzzoiro is None:
            yield
            return
        tarea = asyncio.create_task(sondear(*bzzoiro))
        try:
            yield
        finally:
            tarea.cancel()
            with suppress(asyncio.CancelledError):
                await tarea

    app = FastAPI(title="PRODE · Ensayo C-02", lifespan=lifespan)
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(cors_origins),
            allow_credentials=False,
            allow_methods=["GET"],
            allow_headers=[],
        )
    bearer = HTTPBearer(auto_error=False)

    def authorize_write(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> None:
        if credentials is None or not compare_digest(
            credentials.credentials.encode("utf-8"), write_token.encode("utf-8")
        ):
            raise HTTPException(
                status_code=401, detail="Credencial inválida.", headers={"WWW-Authenticate": "Bearer"}
            )

    @app.get("/api/ensayo/partido")
    def get_partido() -> Partido:
        with connect() as conn:
            row = conn.execute("""
                SELECT local, visitante, estado, goles_local, goles_visitante, actualizado_en
                FROM c02_partido WHERE id = %s
                """, (partido_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=503, detail="Esperando el primer dato de Bzzoiro.")
        return Partido.model_validate({**row, "fuente": "bzzoiro" if bzzoiro else "sintetica"})

    @app.put("/api/ensayo/partido", dependencies=[Depends(authorize_write)])
    def update_partido(marcador: Marcador) -> Partido:
        if bzzoiro is not None:
            raise HTTPException(status_code=409, detail="El partido se actualiza desde Bzzoiro.")
        with connect() as conn:
            row = conn.execute(
                """
                UPDATE c02_partido
                SET estado = %s, goles_local = %s, goles_visitante = %s,
                    actualizado_en = CURRENT_TIMESTAMP
                WHERE id = 1
                RETURNING local, visitante, estado, goles_local, goles_visitante, actualizado_en
                """,
                (marcador.estado, marcador.goles_local, marcador.goles_visitante),
            ).fetchone()
        return Partido.model_validate(row)

    return app


def app_from_env() -> FastAPI:
    token = environ.get("C02_BZZOIRO_TOKEN")
    evento = environ.get("C02_BZZOIRO_EVENTO")
    bzzoiro = (token or "", int(evento or "0")) if token or evento else None
    cors_origins = [
        origen.strip()
        for origen in environ.get("C02_CORS_ORIGINS", "").split(",")
        if origen.strip()
    ]
    return create_app(
        environ["C02_DATABASE_URL"],
        environ["C02_WRITE_TOKEN"],
        bzzoiro=bzzoiro,
        cors_origins=cors_origins,
    )
