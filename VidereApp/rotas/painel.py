from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

import utilizador
from dependencias import exige_autenticacao, render

router = APIRouter(tags=["painel"])


@router.get("/painel", response_class=HTMLResponse)
async def painel_get(request: Request, user_id: int = Depends(exige_autenticacao)):
    u = utilizador.UTILIZADORES_ATIVOS.get(user_id)
    vds_id = u.obtem_camaras_ligacao() if u else {}
    return render(request, "painel.html", vds_id=vds_id)


@router.post("/painel")
async def painel_post(user_id: int = Depends(exige_autenticacao)):
    del user_id
    return RedirectResponse(url="/novacamara", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/pg{feed}")
async def progresso(feed: str, request: Request):
    if "user_id" not in request.session:
        return {"progresso": -1}
    v = utilizador.obtem_video(request.session["user_id"], feed)
    if v is None:
        return {"progresso": -1}
    return {"progresso": v.progresso()}


@router.get("/video{feed}", response_class=HTMLResponse)
async def video_pagina(feed: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    del user_id
    return render(request, "videoResultado.html", feed=feed)
