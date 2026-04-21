from __future__ import annotations

import uuid

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from fastapi.responses import HTMLResponse, RedirectResponse

import dataset
import utilizador
from config import definicoes
from dependencias import exige_autenticacao, flash, render

router = APIRouter(tags=["carregar"])


_FORMATOS_IMAGEM = {".png", ".jpg", ".jpeg"}
_FORMATOS_VIDEO = {".mp4"}


@router.get("/carregar", response_class=HTMLResponse)
async def carregar_get(request: Request, user_id: int = Depends(exige_autenticacao)):
    return render(request, "carregarFicheiro.html", classes=dataset.classes)


@router.post("/carregar")
async def carregar_post(
    request: Request,
    file: UploadFile = File(...),
    user_id: int = Depends(exige_autenticacao),
):
    form = await request.form()
    if not file or file.filename in ("", None):
        flash(request, "Nenhum ficheiro selecionado")
        return RedirectResponse(url="/carregar", status_code=status.HTTP_303_SEE_OTHER)

    nome = (file.filename or "").lower()
    ext = "." + nome.rsplit(".", 1)[-1] if "." in nome else ""
    if ext not in _FORMATOS_IMAGEM | _FORMATOS_VIDEO:
        flash(request, "Formato não suportado. Use PNG, JPG, JPEG ou MP4.")
        return RedirectResponse(url="/carregar", status_code=status.HTTP_303_SEE_OTHER)

    filtros: list[int] = []
    for chave in dataset.classes.keys():
        if form.get(str(chave)) == "on":
            filtros.append(int(chave))

    if not filtros:
        flash(request, "Não há nenhum filtro selecionado para iniciar a deteção.")
        return RedirectResponse(url="/carregar", status_code=status.HTTP_303_SEE_OTHER)

    u = utilizador.UTILIZADORES_ATIVOS.get(user_id)
    if u is None:
        u = utilizador.Utilizador(id=user_id)
        utilizador.UTILIZADORES_ATIVOS[user_id] = u

    if ext in _FORMATOS_IMAGEM:
        buffer = await file.read()
        frame = cv2.imdecode(np.frombuffer(buffer, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            flash(request, "Não foi possível ler a imagem.")
            return RedirectResponse(url="/carregar", status_code=status.HTTP_303_SEE_OTHER)
        img = u.cria_processo_imagem(frame, filtros)
        link = await img.processar()
        return RedirectResponse(url=f"/verimagem/{link}", status_code=status.HTTP_303_SEE_OTHER)

    vid = uuid.uuid4().hex
    destino = definicoes.pasta_uploads / f"{vid}.mp4"
    with destino.open("wb") as out:
        while chunk := await file.read(1 << 20):
            out.write(chunk)

    await u.cria_processo_video(vid, filtros)
    return RedirectResponse(url=f"/video{vid}", status_code=status.HTTP_303_SEE_OTHER)
