"""Estado em memória dos utilizadores ativos e das suas streams/vídeos."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncIterator

import cv2
import numpy as np

import videredb
from config import definicoes
from detector import desenhar_detecoes, obter_detector

_log = logging.getLogger(__name__)

UTILIZADORES_ATIVOS: dict[int, "Utilizador"] = {}


def obtem_crm(user_id: int, vid: str) -> "Camara | None":
    u = UTILIZADORES_ATIVOS.get(user_id)
    return u.camaras.get(vid) if u else None


def obtem_video(user_id: int, vid: str) -> "Video | None":
    u = UTILIZADORES_ATIVOS.get(user_id)
    return u.videos.get(vid) if u else None


def existe_cmr(user_id: int, nome: str) -> bool:
    u = UTILIZADORES_ATIVOS.get(user_id)
    if not u:
        return False
    return any(c.nome == nome for c in u.camaras.values())


async def apaga_camara(user_id: int, vid: str) -> None:
    u = UTILIZADORES_ATIVOS.get(user_id)
    if not u or vid not in u.camaras:
        return
    cam = u.camaras[vid]
    await cam.parar()
    del u.camaras[vid]


def _ajusta_imagem(frame: np.ndarray, brilho: float, contraste: float) -> np.ndarray:
    if brilho == 0 and contraste == 0:
        return frame
    img = frame.astype(np.int16)
    img = img * (contraste / 127 + 1) - contraste + brilho
    return np.clip(img, 0, 255).astype(np.uint8)


def _frame_espera() -> bytes:
    caminho = Path(__file__).resolve().parent / "static" / "img" / "espera.png"
    if caminho.exists():
        img = cv2.imread(str(caminho))
    else:
        img = np.zeros((360, 640, 3), dtype=np.uint8)
        cv2.putText(img, "A aguardar...", (160, 180),
                    cv2.FONT_HERSHEY_DUPLEX, 1.2, (255, 255, 255), 2, cv2.LINE_AA)
    ok, buffer = cv2.imencode(".jpg", img)
    return buffer.tobytes() if ok else b""


_FRAME_ESPERA_CACHE: bytes | None = None


def frame_espera() -> bytes:
    global _FRAME_ESPERA_CACHE
    if _FRAME_ESPERA_CACHE is None:
        _FRAME_ESPERA_CACHE = _frame_espera()
    return _FRAME_ESPERA_CACHE


@dataclass
class Utilizador:
    id: int
    camaras: dict[str, "Camara"] = field(default_factory=dict)
    videos: dict[str, "Video"] = field(default_factory=dict)

    async def cria_camara(self, lnk: str, nome: str, filtros: list[int]) -> str:
        vid = uuid.uuid4().hex
        cam = Camara(link=lnk, vid=vid, id_user=self.id, nome=nome, filtros=filtros)
        await videredb.inserir_stream(self.id, vid)
        self.camaras[vid] = cam
        cam.tarefa = asyncio.create_task(cam.processa(), name=f"camara-{vid}")
        return vid

    def cria_processo_imagem(self, imagem: np.ndarray, filtros: list[int]) -> "Imagem":
        return Imagem(id_user=self.id, filtros=filtros, imagem=imagem)

    async def cria_processo_video(self, video_id: str, filtros: list[int]) -> "Video":
        v = Video(id_user=self.id, filtros=filtros, video_id=video_id)
        self.videos[video_id] = v
        v.tarefa = asyncio.create_task(v.processa(), name=f"video-{video_id}")
        return v

    def obtem_camaras_ligacao(self) -> dict[str, str]:
        return {c.nome: vid for vid, c in self.camaras.items()}


class Camara:
    def __init__(self, link: str, vid: str, id_user: int, nome: str, filtros: list[int]) -> None:
        self.link = link
        self.id = vid
        self.id_user = id_user
        self.nome = nome
        self.filtros = filtros
        self.brilho = 0.0
        self.contraste = 0.0
        self.frame_atual: np.ndarray | None = None
        self.tempo_inicial = time.time()
        self.tempo_passado = 0.0
        self.tarefa: asyncio.Task | None = None
        self._parar = asyncio.Event()
        self._captura: cv2.VideoCapture | None = None

    async def parar(self) -> None:
        self._parar.set()
        if self.tarefa:
            with contextlib.suppress(asyncio.CancelledError):
                self.tarefa.cancel()
                await self.tarefa
        if self._captura is not None:
            self._captura.release()

    def _abrir(self) -> cv2.VideoCapture:
        fonte: str | int = self.link
        if isinstance(fonte, str) and fonte.isdigit():
            fonte = int(fonte)
        return cv2.VideoCapture(fonte)

    async def processa(self) -> None:
        loop = asyncio.get_running_loop()
        detector = obter_detector()
        self._captura = await loop.run_in_executor(None, self._abrir)

        try:
            while not self._parar.is_set():
                ok, frame = await loop.run_in_executor(None, self._captura.read)
                if not ok or frame is None:
                    await asyncio.sleep(0.25)
                    break

                frame = _ajusta_imagem(frame, self.brilho, self.contraste)

                detecoes = await detector.inferir_async(
                    frame,
                    self.filtros,
                    imgsz=definicoes.resolucao_inferencia_camara,
                    conf=definicoes.confianca_camara,
                )

                objetos_dict = [d.como_dict() for d in detecoes]
                desenhar_detecoes(frame, detecoes)
                self.frame_atual = frame

                agora = time.time()
                self.tempo_passado = agora - self.tempo_inicial
                if self.tempo_passado > definicoes.intervalo_guardar_frame_seg and detecoes:
                    self.tempo_inicial = agora
                    ok, buf = cv2.imencode(".jpg", frame)
                    if ok:
                        await videredb.guarda_frame(
                            buf.tobytes(), self.id_user, agora, objetos_dict
                        )
        except asyncio.CancelledError:
            raise
        except Exception:
            _log.exception("Erro no processamento da camara %s", self.id)
        finally:
            if self._captura is not None:
                self._captura.release()

    async def stream(self) -> AsyncIterator[bytes]:
        limite = b"--frame"
        header = b"\r\nContent-Type: image/jpeg\r\n\r\n"
        while True:
            frame = self.frame_atual
            if frame is None:
                payload = frame_espera()
            else:
                ok, buf = cv2.imencode(".jpg", frame)
                payload = buf.tobytes() if ok else frame_espera()

            yield limite + header + payload + b"\r\n"
            await asyncio.sleep(1 / 20)

    def thumbnail(self) -> bytes | None:
        if self.frame_atual is None:
            return None
        ok, buf = cv2.imencode(".jpg", self.frame_atual)
        return buf.tobytes() if ok else None


class Imagem:
    def __init__(self, id_user: int, filtros: list[int], imagem: np.ndarray) -> None:
        self.id_user = id_user
        self.filtros = filtros
        self.imagem = imagem

    async def processar(self) -> str:
        detector = obter_detector()
        detecoes = await detector.inferir_async(
            self.imagem,
            self.filtros,
            imgsz=definicoes.resolucao_inferencia_imagem,
            conf=definicoes.confianca_imagem,
        )
        desenhar_detecoes(self.imagem, detecoes)

        ok, buf = cv2.imencode(".jpg", self.imagem)
        if not ok:
            raise RuntimeError("Falhou codificar imagem processada")

        tempo = time.time()
        dt = datetime.fromtimestamp(tempo, tz=timezone.utc)
        nome = f"{self.id_user}-{dt.strftime('%Y%m%d_%H%M%S_%f')}"

        objetos_dict = [d.como_dict() for d in detecoes]
        await videredb.guarda_frame(buf.tobytes(), self.id_user, tempo, objetos_dict)
        return nome


class Video:
    def __init__(self, id_user: int, filtros: list[int], video_id: str) -> None:
        self.id_user = id_user
        self.filtros = filtros
        self.video_id = video_id
        self.objetos: list[int] = []
        self.frame_numero = 0
        self.frame_totais = 0
        self.tarefa: asyncio.Task | None = None
        self.pronto = False

    def progresso(self) -> int:
        if self.pronto:
            return 100
        if self.frame_totais == 0:
            return 0
        return min(99, round((self.frame_numero / self.frame_totais) * 100))

    async def processa(self) -> None:
        loop = asyncio.get_running_loop()
        detector = obter_detector()
        caminho_entrada = definicoes.pasta_uploads / f"{self.video_id}.mp4"
        caminho_saida = definicoes.pasta_videos / f"{self.video_id}.webm"

        cap = await loop.run_in_executor(None, lambda: cv2.VideoCapture(str(caminho_entrada)))
        try:
            self.frame_totais = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS) or 25
            largura = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            altura = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            fourcc = cv2.VideoWriter_fourcc(*"vp80")
            out = cv2.VideoWriter(str(caminho_saida), fourcc, fps, (largura, altura))
            try:
                while True:
                    ok, frame = await loop.run_in_executor(None, cap.read)
                    if not ok or frame is None:
                        break

                    self.frame_numero += 1
                    detecoes = await detector.inferir_async(
                        frame,
                        self.filtros,
                        imgsz=definicoes.resolucao_inferencia_video,
                        conf=definicoes.confianca_video,
                    )
                    for d in detecoes:
                        if d.class_id not in self.objetos:
                            self.objetos.append(d.class_id)

                    desenhar_detecoes(frame, detecoes)
                    out.write(frame)
            finally:
                out.release()
        except Exception:
            _log.exception("Erro no processamento do video %s", self.video_id)
        finally:
            cap.release()

        await videredb.guarda_video(self.video_id, self.id_user, self.objetos)
        self.pronto = True

        if caminho_entrada.exists():
            with contextlib.suppress(OSError):
                caminho_entrada.unlink()

        u = UTILIZADORES_ATIVOS.get(self.id_user)
        if u and self.video_id in u.videos:
            del u.videos[self.video_id]
