"""Motor de inferência baseado em Ultralytics YOLO.

Wrapper fino que esconde a chamada ao modelo, faz inferência numa thread-pool
(para não bloquear o event loop) e devolve deteções já estruturadas.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Iterable

import cv2
import numpy as np

from config import definicoes
from dataset import cor_bgr
from dispositivo import Dispositivo, resolver

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Detecao:
    class_id: int
    confianca: float
    top_left: tuple[int, int]
    bottom_right: tuple[int, int]

    def como_dict(self) -> dict:
        return {
            "object_id": self.class_id,
            "confianca": float(self.confianca),
            "topLeft": [int(self.top_left[0]), int(self.top_left[1])],
            "bottomRight": [int(self.bottom_right[0]), int(self.bottom_right[1])],
        }


class Detector:
    """Singleton-style wrapper do modelo YOLO."""

    def __init__(self) -> None:
        self._modelo = None
        self._nomes: dict[int, str] = {}
        self._dispositivo: Dispositivo | None = None

    @property
    def dispositivo(self) -> Dispositivo:
        if self._dispositivo is None:
            raise RuntimeError("Detector ainda não foi inicializado.")
        return self._dispositivo

    @property
    def nomes(self) -> dict[int, str]:
        return self._nomes

    def inicializar(self) -> None:
        from ultralytics import YOLO

        self._dispositivo = resolver(definicoes.dispositivo)
        _log.info("A carregar modelo '%s' em %s...", definicoes.modelo_yolo, self._dispositivo.nome)
        self._modelo = YOLO(definicoes.modelo_yolo)
        try:
            self._modelo.to(self._dispositivo.string_torch)
        except Exception as err:
            _log.warning("Falhou mover modelo para %s (%s). A usar CPU.", self._dispositivo.nome, err)
            self._dispositivo = resolver("cpu")
            self._modelo.to("cpu")

        self._nomes = dict(self._modelo.names) if hasattr(self._modelo, "names") else {}

    def inferir(
        self,
        frame: np.ndarray,
        filtros: Iterable[int] | None,
        *,
        imgsz: int,
        conf: float,
    ) -> list[Detecao]:
        if self._modelo is None:
            raise RuntimeError("Detector não inicializado.")

        classes_pedidas = list(filtros) if filtros else None

        resultados = self._modelo.predict(
            source=frame,
            device=self._dispositivo.string_torch,
            imgsz=imgsz,
            conf=conf,
            iou=definicoes.iou_nms,
            classes=classes_pedidas,
            verbose=False,
            stream=False,
        )

        detecoes: list[Detecao] = []
        if not resultados:
            return detecoes

        r = resultados[0]
        if r.boxes is None:
            return detecoes

        xyxy = r.boxes.xyxy.cpu().numpy().astype(int)
        confs = r.boxes.conf.cpu().numpy()
        cids = r.boxes.cls.cpu().numpy().astype(int)

        for (x1, y1, x2, y2), c, cid in zip(xyxy, confs, cids):
            detecoes.append(
                Detecao(
                    class_id=int(cid),
                    confianca=float(c),
                    top_left=(int(x1), int(y1)),
                    bottom_right=(int(x2), int(y2)),
                )
            )

        return detecoes

    async def inferir_async(self, frame, filtros, *, imgsz, conf) -> list[Detecao]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            None, lambda: self.inferir(frame, filtros, imgsz=imgsz, conf=conf)
        )


_detector = Detector()


def obter_detector() -> Detector:
    return _detector


def desenhar_detecoes(frame: np.ndarray, detecoes: Iterable[Detecao]) -> np.ndarray:
    """Desenha caixas e etiquetas sobre o frame (in-place)."""
    det = obter_detector()
    altura, comprimento = frame.shape[:2]
    for d in detecoes:
        x1, y1 = d.top_left
        x2, y2 = d.bottom_right
        cor = cor_bgr(d.class_id)
        cv2.rectangle(frame, (x1, y1), (x2, y2), cor, 2)

        nome = det.nomes.get(d.class_id, str(d.class_id))
        etiqueta = f"{nome} {d.confianca:.2f}"

        y_texto = y1 - 10
        if y_texto < 20:
            y_texto = y1 + 25
        x_texto = x1 if x1 >= 5 else 5
        largura_aprox = (len(etiqueta) + 2) * 11
        if x_texto + largura_aprox > comprimento:
            x_texto = max(5, comprimento - largura_aprox)

        cv2.putText(
            frame, etiqueta, (x_texto - 1, y_texto),
            cv2.FONT_HERSHEY_DUPLEX, 0.75, (0, 0, 0), 3, cv2.LINE_AA,
        )
        cv2.putText(
            frame, etiqueta, (x_texto, y_texto),
            cv2.FONT_HERSHEY_DUPLEX, 0.75, cor, 1, cv2.LINE_AA,
        )
    return frame
