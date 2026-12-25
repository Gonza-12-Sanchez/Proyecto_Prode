import asyncio
import ipaddress
import json
import logging
import re
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from os import environ
from secrets import compare_digest
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import psycopg
import pywebpush
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, computed_field, field_validator
from pywebpush import WebPushException, webpush

from ensayo.backend.bzzoiro import Marcador, PartidoBzzoiro, SondeoBzzoiro

logger = logging.getLogger("uvicorn.error.ensayo.backend.bzzoiro")
push_logger = logging.getLogger("uvicorn.error.ensayo.backend.push")
_WEBPUSH_ORIGINAL = webpush
_URL_RE = re.compile(r"https?://[^\s'\"<>]+", re.IGNORECASE)
_BEARER_RE = re.compile(r"\bBearer\s+\S+", re.IGNORECASE)
PUSH_HOSTS = frozenset({"fcm.googleapis.com", "updates.push.services.mozilla.com"})
PUSH_HOST_SUFFIXES = ("push.apple.com", "notify.windows.com")
ENDPOINT_PUSH_INVALIDO = "Endpoint de push inválido."
_HOST_LABEL_RE = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def validar_endpoint_push(endpoint: str) -> str:
    if not isinstance(endpoint, str) or not endpoint or len(endpoint) > 4096:
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    if (
        endpoint != endpoint.strip()
        or "\\" in endpoint
        or any(ord(c) <= 0x20 or ord(c) == 0x7F for c in endpoint)
    ):
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    try:
        url = urlsplit(endpoint)
        puerto = url.port
        host = url.hostname
    except ValueError as exc:
        raise ValueError(ENDPOINT_PUSH_INVALIDO) from exc
    if url.scheme.lower() != "https" or not host:
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    if url.username is not None or url.password is not None or "@" in url.netloc:
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    if puerto not in (None, 443):
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    if host.endswith(".") or host.startswith(".") or ".." in host:
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    if len(host) > 253 or any(
        not _HOST_LABEL_RE.fullmatch(etiqueta) for etiqueta in host.split(".")
    ):
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    permitido = host in PUSH_HOSTS or any(
        host == sufijo or host.endswith("." + sufijo) for sufijo in PUSH_HOST_SUFFIXES
    )
    if not permitido:
        raise ValueError(ENDPOINT_PUSH_INVALIDO)
    return endpoint


def host_de_endpoint(endpoint: str) -> str:
    try:
        return urlsplit(endpoint).hostname or ""
    except ValueError:
        return ""


def sanitizar_error(exc: Exception, secretos: Sequence[str]) -> str:
    if isinstance(exc, WebPushException):
        codigo = exc.status_code if isinstance(exc.status_code, int) else None
        base = (
            f"WebPushException: HTTP {codigo}" if codigo is not None
            else "WebPushException: sin respuesta"
        )
    else:
        base = type(exc).__name__
    detalle = str(exc)

    def reemplazar_url(match: re.Match) -> str:
        host = host_de_endpoint(match.group(0))
        return f"host {host}" if host else "[url-redactada]"

    detalle = _URL_RE.sub(reemplazar_url, detalle)
    detalle = _BEARER_RE.sub("Bearer [redactado]", detalle)
    for secreto in sorted((s for s in secretos if s), key=len, reverse=True):
        detalle = detalle.replace(secreto, "[redactado]")
    detalle = re.sub(r"[\x00-\x1f\x7f]+", " ", detalle)
    detalle = re.sub(r"\s+", " ", detalle).strip()
    return (f"{base}: {detalle}" if detalle else base)[:500]


def _validar_usuario(valor: str) -> str:
    if not valor.strip():
        raise ValueError("El usuario no puede estar vacío.")
    return valor


class ClavesPush(BaseModel):
    p256dh: str = Field(min_length=1, max_length=512)
    auth: str = Field(min_length=1, max_length=512)


class SuscripcionNavegador(BaseModel):
    endpoint: str = Field(min_length=1, max_length=4096)
    keys: ClavesPush

    @field_validator("endpoint")
    @classmethod
    def endpoint_permitido(cls, valor: str) -> str:
        return validar_endpoint_push(valor)


class AltaSuscripcionPush(BaseModel):
    usuario: str = Field(min_length=1, max_length=100)
    suscripcion: SuscripcionNavegador
    user_agent: str | None = Field(default=None, max_length=512)

    @field_validator("usuario")
    @classmethod
    def usuario_valido(cls, valor: str) -> str:
        return _validar_usuario(valor)


class BajaPush(BaseModel):
    endpoint: str = Field(min_length=1, max_length=4096)

    @field_validator("endpoint")
    @classmethod
    def endpoint_permitido(cls, valor: str) -> str:
        return validar_endpoint_push(valor)


class PruebaPush(BaseModel):
    usuario: str = Field(min_length=1, max_length=100)

    @field_validator("usuario")
    @classmethod
    def usuario_valido(cls, valor: str) -> str:
        return _validar_usuario(valor)


class SuscripcionPushRespuesta(BaseModel):
    suscripcion_id: int
    usuario: str
    host: str
    activa: bool = True


class BajaPushRespuesta(BaseModel):
    dada_de_baja: bool


class ResultadoEnvioPush(BaseModel):
    suscripcion_id: int
    status_code: int | None
    estado: Literal["enviado", "baja", "error"]


class PruebaPushRespuesta(BaseModel):
    clave: str
    enviado_en: str
    resultados: list[ResultadoEnvioPush]


def _status_code_exito(respuesta: object) -> int:
    status = respuesta if isinstance(respuesta, int) else getattr(respuesta, "status_code", None)
    if isinstance(status, int) and 100 <= status <= 599:
        return status
    return 201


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
    push_token: str | None = None,
    vapid_private_key: str | None = None,
    vapid_subject: str | None = None,
) -> FastAPI:
    if not write_token:
        raise ValueError("Falta el token de escritura del ensayo.")
    push_token_val = push_token or ""
    vapid_private_key_val = vapid_private_key or ""
    vapid_subject_val = vapid_subject or ""
    push_configurado = bool(
        push_token_val.strip() and vapid_private_key_val.strip() and vapid_subject_val.strip()
    )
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
            conn.execute("""
                CREATE TABLE IF NOT EXISTS c02_push_suscripcion (
                    id bigserial PRIMARY KEY,
                    usuario text NOT NULL CHECK (char_length(usuario) BETWEEN 1 AND 100),
                    endpoint text NOT NULL UNIQUE,
                    p256dh text NOT NULL,
                    auth text NOT NULL,
                    user_agent text,
                    creada_en timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    baja_en timestamptz
                )
                """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS c02_push_envio (
                    id bigserial PRIMARY KEY,
                    suscripcion_id bigint NOT NULL
                        REFERENCES c02_push_suscripcion(id) ON DELETE CASCADE,
                    clave_idempotencia text NOT NULL,
                    tipo text NOT NULL,
                    intento smallint NOT NULL DEFAULT 1 CHECK (intento >= 1),
                    enviado_en timestamptz NOT NULL,
                    status_code smallint,
                    error text,
                    UNIQUE (clave_idempotencia, suscripcion_id, intento)
                )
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
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type"],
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

    def require_push() -> None:
        if not push_configurado:
            raise HTTPException(status_code=503, detail="Web Push no está configurado.")

    def authorize_push(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> None:
        if credentials is None or not compare_digest(
            credentials.credentials.encode("utf-8"), push_token_val.encode("utf-8")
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

    @app.post(
        "/api/ensayo/push/suscripcion",
        dependencies=[Depends(require_push), Depends(authorize_push)],
    )
    def alta_suscripcion_push(datos: AltaSuscripcionPush) -> SuscripcionPushRespuesta:
        endpoint = datos.suscripcion.endpoint
        host = host_de_endpoint(endpoint)
        with connect() as conn:
            row = conn.execute(
                """
                INSERT INTO c02_push_suscripcion (usuario, endpoint, p256dh, auth, user_agent)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (endpoint) DO UPDATE SET
                    usuario = EXCLUDED.usuario,
                    p256dh = EXCLUDED.p256dh,
                    auth = EXCLUDED.auth,
                    user_agent = EXCLUDED.user_agent,
                    baja_en = NULL
                RETURNING id, usuario
                """,
                (
                    datos.usuario,
                    endpoint,
                    datos.suscripcion.keys.p256dh,
                    datos.suscripcion.keys.auth,
                    datos.user_agent,
                ),
            ).fetchone()
        push_logger.info("%s", json.dumps(
            {
                "evento": "push_suscripcion",
                "suscripcion_id": row["id"],
                "host": host,
            },
            ensure_ascii=True,
            separators=(",", ":"),
        ))
        return SuscripcionPushRespuesta(
            suscripcion_id=row["id"], usuario=row["usuario"], host=host, activa=True
        )

    @app.post(
        "/api/ensayo/push/baja",
        dependencies=[Depends(require_push), Depends(authorize_push)],
    )
    def baja_suscripcion_push(datos: BajaPush) -> BajaPushRespuesta:
        with connect() as conn:
            row = conn.execute(
                """
                UPDATE c02_push_suscripcion
                SET baja_en = CURRENT_TIMESTAMP
                WHERE endpoint = %s AND baja_en IS NULL
                RETURNING id
                """,
                (datos.endpoint,),
            ).fetchone()
        dada_de_baja = row is not None
        push_logger.info("%s", json.dumps(
            {
                "evento": "push_baja",
                "host": host_de_endpoint(datos.endpoint),
                "dada_de_baja": dada_de_baja,
            },
            ensure_ascii=True,
            separators=(",", ":"),
        ))
        return BajaPushRespuesta(dada_de_baja=dada_de_baja)

    @app.post(
        "/api/ensayo/push/probar",
        dependencies=[Depends(require_push), Depends(authorize_push)],
    )
    def probar_push(datos: PruebaPush) -> PruebaPushRespuesta:
        with connect() as conn:
            filas = conn.execute(
                """
                SELECT id, endpoint, p256dh, auth
                FROM c02_push_suscripcion
                WHERE usuario = %s AND baja_en IS NULL
                ORDER BY id
                """,
                (datos.usuario,),
            ).fetchall()
        if not filas:
            raise HTTPException(
                status_code=404, detail="No hay suscripciones activas para el usuario."
            )
        secretos = [
            push_token_val,
            vapid_private_key_val,
            vapid_subject_val,
            *(
                valor
                for fila in filas
                for valor in (fila["endpoint"], fila["p256dh"], fila["auth"])
            ),
        ]
        clave = str(uuid4())
        resultados: list[ResultadoEnvioPush] = []
        enviado_en_respuesta: datetime | None = None
        for fila in filas:
            enviado_en = datetime.now(UTC)
            if enviado_en_respuesta is None:
                enviado_en_respuesta = enviado_en
            payload = {
                "titulo": "Aviso de prueba",
                "cuerpo": f"Prueba enviada {enviado_en.strftime('%Y-%m-%d %H:%M:%S')} UTC",
                "enviado_en": enviado_en.isoformat(),
                "clave": clave,
                "tipo": "prueba",
            }
            suscripcion_info = {
                "endpoint": fila["endpoint"],
                "keys": {"p256dh": fila["p256dh"], "auth": fila["auth"]},
            }
            estado: Literal["enviado", "baja", "error"]
            status_code: int | None = None
            error: str | None = None
            try:
                funcion_webpush = (
                    webpush if webpush is not _WEBPUSH_ORIGINAL else pywebpush.webpush
                )
                respuesta = funcion_webpush(
                    subscription_info=suscripcion_info,
                    data=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                    vapid_private_key=vapid_private_key_val,
                    vapid_claims={"sub": vapid_subject_val},
                    ttl=600,
                    timeout=10,
                    headers={"Urgency": "high"},
                )
                status_code = _status_code_exito(respuesta)
                estado = "enviado"
            except WebPushException as exc:
                status_code = exc.status_code if isinstance(exc.status_code, int) else None
                error = sanitizar_error(exc, secretos)
                estado = "baja" if status_code in (404, 410) else "error"
            except Exception as exc:
                status_code = None
                error = sanitizar_error(exc, secretos)
                estado = "error"
            with connect() as conn:
                if estado == "baja":
                    conn.execute(
                        """
                        UPDATE c02_push_suscripcion
                        SET baja_en = CURRENT_TIMESTAMP
                        WHERE id = %s AND baja_en IS NULL
                        """,
                        (fila["id"],),
                    )
                conn.execute(
                    """
                    INSERT INTO c02_push_envio (
                        suscripcion_id, clave_idempotencia, tipo, intento,
                        enviado_en, status_code, error
                    ) VALUES (%s, %s, 'prueba', 1, %s, %s, %s)
                    """,
                    (fila["id"], clave, enviado_en, status_code, error),
                )
            resultados.append(ResultadoEnvioPush(
                suscripcion_id=fila["id"], status_code=status_code, estado=estado
            ))
            push_logger.info("%s", json.dumps(
                {
                    "evento": "push_prueba",
                    "suscripcion_id": fila["id"],
                    "host": host_de_endpoint(fila["endpoint"]),
                    "clave": clave,
                    "estado": estado,
                    "status_code": status_code,
                },
                ensure_ascii=True,
                separators=(",", ":"),
            ))
        assert enviado_en_respuesta is not None
        return PruebaPushRespuesta(
            clave=clave,
            enviado_en=enviado_en_respuesta.isoformat(),
            resultados=resultados,
        )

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
        push_token=environ.get("C02_PUSH_TOKEN"),
        vapid_private_key=environ.get("C02_VAPID_PRIVATE_KEY"),
        vapid_subject=environ.get("C02_VAPID_SUBJECT"),
    )
