from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

import dataset
import utilizador
from dependencias import exige_autenticacao, flash, render

router = APIRouter(tags=["nova_camara"])


@router.get("/novacamara", response_class=HTMLResponse)
async def nova_get(request: Request, user_id: int = Depends(exige_autenticacao)):
    return render(request, "novaCamara.html", classes=dataset.classes)


@router.post("/novacamara")
async def nova_post(request: Request, user_id: int = Depends(exige_autenticacao)):
    form = await request.form()
    if "novacmr" not in form:
        return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)

    link = str(form.get("linkCamara", "")).strip()
    nome = str(form.get("nomeCamara", "")).strip()

    filtros: list[int] = []
    for chave in dataset.classes.keys():
        if form.get(str(chave)) == "on":
            filtros.append(int(chave))

    erros = 0
    if not link:
        flash(request, "Link da câmara vazio. É necessário inserir um.")
        erros += 1
    if not nome:
        flash(request, "Nome da câmara vazio. É necessário inserir um.")
        erros += 1
    if not filtros:
        flash(request, "Não há nenhum objeto selecionado para instruir a deteção.")
        erros += 1
    if utilizador.existe_cmr(user_id, nome):
        flash(request, "Já existe uma câmara com este nome.")
        erros += 1

    if erros > 0:
        return RedirectResponse(url="/novacamara", status_code=status.HTTP_303_SEE_OTHER)

    u = utilizador.UTILIZADORES_ATIVOS.get(user_id)
    if u is None:
        u = utilizador.Utilizador(id=user_id)
        utilizador.UTILIZADORES_ATIVOS[user_id] = u

    await u.cria_camara(link, nome, filtros)
    return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)
