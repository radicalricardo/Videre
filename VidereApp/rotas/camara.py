from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response, StreamingResponse

import dataset
import utilizador
import videredb
from dependencias import exige_autenticacao, render

router = APIRouter(tags=["camara"])


@router.get("/cm{feed}", response_class=HTMLResponse)
async def janela_camara(feed: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    if not await videredb.verifica_criador(user_id, feed):
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    cmr = utilizador.obtem_crm(user_id, feed)
    if cmr is None:
        return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)

    import json as _json

    return render(
        request,
        "camera.html",
        vd_id=feed,
        camara_nome=cmr.nome,
        brilho=int(cmr.brilho),
        contraste=int(cmr.contraste),
        classes=dataset.classes,
        selecionados=_json.dumps(cmr.filtros),
    )


@router.post("/cm{feed}")
async def post_camara(
    feed: str,
    request: Request,
    user_id: int = Depends(exige_autenticacao),
):
    if not await videredb.verifica_criador(user_id, feed):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

    form = await request.form()
    if "apagarCmr" in form:
        await utilizador.apaga_camara(user_id, feed)
        await videredb.delete_stream_url(feed, user_id)
        return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)

    cmr = utilizador.obtem_crm(user_id, feed)
    if cmr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    try:
        payload = await request.json()
    except Exception:
        return Response(status_code=status.HTTP_400_BAD_REQUEST)

    tipo = payload.get("tipo")
    valor = payload.get("valor")

    if tipo == "b":
        cmr.brilho = round(int(valor) * 255 / 100)
    elif tipo == "c":
        cmr.contraste = round(int(valor) * 255 / 100)
    elif tipo == "f":
        cmr.filtros = [int(x) for x in valor]
    return Response(status_code=status.HTTP_200_OK)


@router.get("/vd{feed}")
async def transmitir_imagem(feed: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    cmr = utilizador.obtem_crm(user_id, feed)
    if cmr is None:
        return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)
    return StreamingResponse(
        cmr.stream(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.get("/tb{feed}")
async def thumbnail(feed: str, request: Request, user_id: int = Depends(exige_autenticacao)):
    cmr = utilizador.obtem_crm(user_id, feed)
    if cmr is None:
        return RedirectResponse(url="/static/img/eyetumb.gif", status_code=status.HTTP_302_FOUND)
    tb = cmr.thumbnail()
    if tb is None:
        return RedirectResponse(url="/static/img/eyetumb.gif", status_code=status.HTTP_302_FOUND)
    return Response(content=tb, media_type="image/jpeg")
