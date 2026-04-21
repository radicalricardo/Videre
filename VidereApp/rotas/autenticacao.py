from __future__ import annotations

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

import videredb
from dependencias import flash, render

router = APIRouter(tags=["autenticacao"])


@router.get("/", response_class=HTMLResponse)
async def login_get(request: Request):
    if request.session.get("user_id"):
        return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)
    return render(request, "login.html")


@router.post("/")
async def login_post(
    request: Request,
    userNome: str = Form(...),
    userSenha: str = Form(...),
):
    user_nome = userNome.strip()
    senha = userSenha

    if " " in senha or " " in user_nome:
        flash(request, "Credenciais inválidas")
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    user_id = await videredb.verifica_utilizador(user_nome, senha)
    if user_id is None:
        flash(request, "Credenciais inválidas")
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    import utilizador

    if user_id not in utilizador.UTILIZADORES_ATIVOS:
        utilizador.UTILIZADORES_ATIVOS[user_id] = utilizador.Utilizador(id=user_id)

    request.session["user_nome"] = user_nome
    request.session["user_id"] = user_id
    return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/registo", response_class=HTMLResponse)
async def registo_get(request: Request):
    if request.session.get("user_id"):
        return RedirectResponse(url="/painel", status_code=status.HTTP_303_SEE_OTHER)
    return render(request, "registo.html")


@router.post("/registo")
async def registo_post(
    request: Request,
    nomeUser: str = Form(...),
    senhaUser: str = Form(...),
):
    nome = nomeUser.strip()
    senha = senhaUser

    if not nome:
        flash(request, "Nome de utilizador está vazio.")
        return RedirectResponse(url="/registo", status_code=status.HTTP_303_SEE_OTHER)
    if " " in senha:
        flash(request, "Uma senha não pode conter espaços em branco")
        return RedirectResponse(url="/registo", status_code=status.HTTP_303_SEE_OTHER)
    if " " in nome:
        flash(request, "Um nome não pode conter espaços em branco")
        return RedirectResponse(url="/registo", status_code=status.HTTP_303_SEE_OTHER)
    if len(senha) <= 5:
        flash(request, "A senha precisa de ter mais que 5 caracteres.")
        return RedirectResponse(url="/registo", status_code=status.HTTP_303_SEE_OTHER)
    if not await videredb.verifica_disponibilidade_user(nome):
        flash(request, "Este utilizador já existe")
        return RedirectResponse(url="/registo", status_code=status.HTTP_303_SEE_OTHER)

    await videredb.inserir_utilizador(nome, senha)
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/terminarsessao")
async def terminar(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/sobre", response_class=HTMLResponse)
async def sobre(request: Request):
    barra = bool(request.session.get("user_id"))
    return render(request, "sobre.html", barra=barra)


@router.get("/usernome", response_class=HTMLResponse)
async def nome(request: Request):
    return HTMLResponse(request.session.get("user_nome", ""))
