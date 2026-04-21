"""Aplicação FastAPI Videre — servidor web para deteção de objetos em vídeo e imagem."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

import videredb
from config import definicoes
from detector import obter_detector
from rotas import autenticacao, camara, carregar_ficheiros, galeria, nova_camara, painel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
_log = logging.getLogger("videre")

RAIZ = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(_app: FastAPI):
    definicoes.preparar_pastas()
    await videredb.iniciar_base_dados()
    await videredb.apaga_tabela_streams()
    obter_detector().inicializar()
    _log.info("Videre pronto.")
    yield
    _log.info("Videre a encerrar.")


def criar_app() -> FastAPI:
    app = FastAPI(
        title="Videre",
        description="Servidor web de deteção de objetos com YOLO (Ultralytics).",
        version="2.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        SessionMiddleware,
        secret_key=definicoes.chave_sessao,
        max_age=definicoes.tempo_sessao_segundos,
        same_site="lax",
        https_only=False,
    )

    app.mount("/static", StaticFiles(directory=str(RAIZ / "static")), name="static")

    app.include_router(autenticacao.router)
    app.include_router(painel.router)
    app.include_router(camara.router)
    app.include_router(nova_camara.router)
    app.include_router(galeria.router)
    app.include_router(carregar_ficheiros.router)

    return app


app = criar_app()
