"""Camada de acesso à base de dados (async, via SQLAlchemy 2.x)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import AsyncIterator

import bcrypt
import cv2
import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

import dataset
from config import definicoes
from modelos import Base, Frame, ObjetoDetetado, ObjetoVideo, StreamURL, Utilizador, Video

_log = logging.getLogger(__name__)

engine = create_async_engine(definicoes.base_dados, echo=False, future=True)
_Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def iniciar_base_dados() -> None:
    async with engine.begin() as con:
        await con.run_sync(Base.metadata.create_all)
    _log.info("Base de dados pronta em %s", definicoes.base_dados)


async def apaga_tabela_streams() -> None:
    async with _Session() as ses:
        await ses.execute(delete(StreamURL))
        await ses.commit()


async def sessao() -> AsyncIterator[AsyncSession]:
    async with _Session() as ses:
        yield ses


# Utilizadores ---------------------------------------------------------------


async def inserir_utilizador(username: str, password: str) -> int:
    hash_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    async with _Session() as ses:
        u = Utilizador(username=username, password=hash_pw)
        ses.add(u)
        await ses.commit()
        await ses.refresh(u)
        return u.id


async def verifica_utilizador(username: str, password: str) -> int | None:
    async with _Session() as ses:
        res = await ses.execute(select(Utilizador).where(Utilizador.username == username))
        u = res.scalar_one_or_none()
        if u and bcrypt.checkpw(password.encode(), u.password.encode()):
            return u.id
        return None


async def verifica_disponibilidade_user(username: str) -> bool:
    async with _Session() as ses:
        res = await ses.execute(select(Utilizador.id).where(Utilizador.username == username))
        return res.scalar_one_or_none() is None


# Streams --------------------------------------------------------------------


async def inserir_stream(user_id: int, videre_url: str) -> None:
    async with _Session() as ses:
        ses.add(StreamURL(user_id=user_id, videre_url=videre_url))
        await ses.commit()


async def verifica_criador(user_id: int, videre_url: str) -> bool:
    async with _Session() as ses:
        res = await ses.execute(
            select(StreamURL).where(
                StreamURL.user_id == user_id, StreamURL.videre_url == videre_url
            )
        )
        return res.scalar_one_or_none() is not None


async def delete_stream_url(videre_url: str, user_id: int) -> None:
    async with _Session() as ses:
        await ses.execute(
            delete(StreamURL).where(
                StreamURL.videre_url == videre_url, StreamURL.user_id == user_id
            )
        )
        await ses.commit()


# Frames ---------------------------------------------------------------------


async def guarda_frame(
    frame_jpeg: bytes,
    user_id: int,
    timestamp: float,
    objetos: list[dict],
) -> None:
    dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    nome_frame = f"{user_id}-{dt.strftime('%Y%m%d_%H%M%S_%f')}"
    caminho = definicoes.pasta_frames / f"{nome_frame}.png"

    img = cv2.imdecode(np.frombuffer(frame_jpeg, np.uint8), cv2.IMREAD_UNCHANGED)
    if img is not None:
        cv2.imwrite(str(caminho), img)

    async with _Session() as ses:
        f = Frame(
            timestamp=dt.replace(tzinfo=None),
            user_id=user_id,
            frame_path=nome_frame,
        )
        ses.add(f)
        await ses.flush()

        for obj in objetos:
            ses.add(
                ObjetoDetetado(
                    frame_id=f.id,
                    object_id=int(obj["object_id"]),
                    confianca=float(obj["confianca"]),
                    top_left=list(obj["topLeft"]),
                    bottom_right=list(obj["bottomRight"]),
                )
            )
        await ses.commit()


async def obtem_frames(user_id: int) -> dict[str, str]:
    async with _Session() as ses:
        res = await ses.execute(
            select(Frame)
            .where(Frame.user_id == user_id)
            .options(selectinload(Frame.objetos))
        )
        fotos: dict[str, list[str]] = {}
        for frame in res.scalars():
            labels: list[str] = []
            for o in frame.objetos:
                nome = dataset.classes.get(o.object_id, str(o.object_id))
                if nome not in labels:
                    labels.append(nome)
            fotos[frame.frame_path] = labels

    return {k: " ".join(v) for k, v in fotos.items()}


async def obtem_data_frame(user_id: int, frame_path: str) -> str | None:
    async with _Session() as ses:
        res = await ses.execute(
            select(Frame.timestamp).where(
                Frame.user_id == user_id, Frame.frame_path == frame_path
            )
        )
        ts = res.scalar_one_or_none()
        return f"{ts} UTC" if ts else None


async def remove_frame(frame_path: str, user_id: int) -> bool:
    async with _Session() as ses:
        res = await ses.execute(
            select(Frame).where(Frame.frame_path == frame_path, Frame.user_id == user_id)
        )
        f = res.scalar_one_or_none()
        if not f:
            return False
        await ses.delete(f)
        await ses.commit()

    caminho = definicoes.pasta_frames / f"{frame_path}.png"
    if caminho.exists():
        try:
            caminho.unlink()
        except OSError:
            _log.warning("Falhou remover %s", caminho)
    return True


async def user_dono_frame(frame_path: str, user_id: int) -> bool:
    async with _Session() as ses:
        res = await ses.execute(
            select(Frame.id).where(Frame.frame_path == frame_path, Frame.user_id == user_id)
        )
        return res.scalar_one_or_none() is not None


# Videos ---------------------------------------------------------------------


async def guarda_video(nome_video: str, user_id: int, objetos: list[int]) -> None:
    async with _Session() as ses:
        v = Video(
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
            user_id=user_id,
            frame_path=nome_video,
        )
        ses.add(v)
        await ses.flush()
        for class_id in set(objetos):
            ses.add(ObjetoVideo(video_id=v.id, object_id=int(class_id)))
        await ses.commit()


async def obtem_videos(user_id: int) -> dict[str, str]:
    async with _Session() as ses:
        res = await ses.execute(
            select(Video)
            .where(Video.user_id == user_id)
            .options(selectinload(Video.objetos))
        )
        videos: dict[str, list[str]] = {}
        for v in res.scalars():
            labels: list[str] = []
            for o in v.objetos:
                nome = dataset.classes.get(o.object_id, str(o.object_id))
                if nome not in labels:
                    labels.append(nome)
            videos[v.frame_path] = labels
    return {k: " ".join(v) for k, v in videos.items()}


async def remove_video(video_path: str, user_id: int) -> bool:
    async with _Session() as ses:
        res = await ses.execute(
            select(Video).where(Video.frame_path == video_path, Video.user_id == user_id)
        )
        v = res.scalar_one_or_none()
        if not v:
            return False
        await ses.delete(v)
        await ses.commit()

    caminho = definicoes.pasta_videos / f"{video_path}.webm"
    if caminho.exists():
        try:
            caminho.unlink()
        except OSError:
            _log.warning("Falhou remover %s", caminho)
    return True


async def user_dono_video(video_path: str, user_id: int) -> bool:
    async with _Session() as ses:
        res = await ses.execute(
            select(Video.id).where(
                Video.frame_path == video_path, Video.user_id == user_id
            )
        )
        return res.scalar_one_or_none() is not None
