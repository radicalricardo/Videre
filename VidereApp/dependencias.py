"""Dependências comuns do FastAPI: templates, autenticação, sessão."""
from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.templating import _TemplateResponse

import utilizador
from detector import obter_detector

RAIZ_APP = Path(__file__).resolve().parent

templates = Jinja2Templates(directory=str(RAIZ_APP / "templates"))


def render(request: Request, nome_template: str, **contexto) -> _TemplateResponse:
    """Wrapper para TemplateResponse compatível com a nova assinatura do Starlette."""
    return templates.TemplateResponse(request, nome_template, contexto_base(request, **contexto))


def _flash_pop(request: Request) -> list[str]:
    mensagens = request.session.pop("_flash", [])
    if isinstance(mensagens, str):
        mensagens = [mensagens]
    return list(mensagens)


def flash(request: Request, mensagem: str) -> None:
    actual = request.session.get("_flash", [])
    if isinstance(actual, str):
        actual = [actual]
    actual.append(mensagem)
    request.session["_flash"] = actual


def contexto_base(request: Request, **kwargs) -> dict:
    detector = obter_detector()
    base = {
        "request": request,
        "user_nome": request.session.get("user_nome", ""),
        "user_id": request.session.get("user_id"),
        "get_flashed_messages": lambda: _flash_pop(request),
        "dispositivo_ativo": detector.dispositivo.nome if detector._dispositivo else "—",
    }
    base.update(kwargs)
    return base


def exige_autenticacao(request: Request) -> int:
    user_id = request.session.get("user_id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/"},
            detail="Sem sessão",
        )
    if user_id not in utilizador.UTILIZADORES_ATIVOS:
        utilizador.UTILIZADORES_ATIVOS[user_id] = utilizador.Utilizador(id=user_id)
    return user_id


def redirecionar_login() -> RedirectResponse:
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
