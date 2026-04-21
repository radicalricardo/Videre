from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

import dataset
import videredb
from config import definicoes
from dependencias import exige_autenticacao, render

router = APIRouter(tags=["galeria"])


@router.get("/galeria", response_class=HTMLResponse)
async def galeria_get(request: Request, user_id: int = Depends(exige_autenticacao)):
    fotos = await videredb.obtem_frames(user_id)
    videos = await videredb.obtem_videos(user_id)
    return render(
        request,
        "galeria.html",
        classes=list(dataset.classes.values()),
        fotos=fotos,
        videos=videos,
    )


@router.get("/foto/{img}")
async def obter_foto(img: str, user_id: int = Depends(exige_autenticacao)):
    caminho = definicoes.pasta_frames / f"{img}.png"
    if not caminho.exists():
        return RedirectResponse(url="/galeria", status_code=status.HTTP_303_SEE_OTHER)
    return FileResponse(caminho, media_type="image/png")


@router.get("/vdc{feed}")
async def obter_video(feed: str, user_id: int = Depends(exige_autenticacao)):
    caminho = definicoes.pasta_videos / f"{feed}.webm"
    if not caminho.exists():
        return RedirectResponse(url="/galeria", status_code=status.HTTP_303_SEE_OTHER)
    return FileResponse(caminho, media_type="video/webm")


@router.get("/verimagem/{img}", response_class=HTMLResponse)
async def ver_imagem(img: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    dono = await videredb.user_dono_frame(img, user_id)
    data = await videredb.obtem_data_frame(user_id, img) if dono else ""
    return render(request, "verImagem.html", img=img, data=data, dono=dono)


@router.post("/verimagem/{img}")
async def apagar_imagem(img: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    form = await request.form()
    if "apagaimg" in form:
        if not await videredb.remove_frame(img, user_id):
            return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        return RedirectResponse(url="/galeria", status_code=status.HTTP_303_SEE_OTHER)
    return RedirectResponse(url="/galeria", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/vervideo/{feed}", response_class=HTMLResponse)
async def ver_video(feed: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    dono = await videredb.user_dono_video(feed, user_id)
    return render(request, "verVideo.html", feed=feed, dono=dono)


@router.post("/vervideo/{feed}")
async def apagar_video(feed: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    form = await request.form()
    if "apagavid" in form:
        await videredb.remove_video(feed, user_id)
    return RedirectResponse(url="/galeria", status_code=status.HTTP_303_SEE_OTHER)
