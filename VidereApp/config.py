from __future__ import annotations

import secrets
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ_APP = Path(__file__).resolve().parent


class Definicoes(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VIDERE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "0.0.0.0"
    port: int = 5000
    debug: bool = False
    reload: bool = False

    chave_sessao: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    tempo_sessao_segundos: int = 60 * 60 * 12

    pasta_frames: Path = RAIZ_APP / "frames"
    pasta_videos: Path = RAIZ_APP / "videos"
    pasta_uploads: Path = RAIZ_APP / "uploads"

    base_dados: str = f"sqlite+aiosqlite:///{(RAIZ_APP / 'videre.db').as_posix()}"

    modelo_yolo: str = "yolov8n.pt"
    dispositivo: Literal["auto", "cuda", "rocm", "mps", "xpu", "cpu"] = "auto"

    confianca_camara: float = 0.5
    confianca_video: float = 0.5
    confianca_imagem: float = 0.5
    iou_nms: float = 0.45

    resolucao_inferencia_camara: int = 320
    resolucao_inferencia_video: int = 512
    resolucao_inferencia_imagem: int = 640

    intervalo_guardar_frame_seg: float = 5.0

    def preparar_pastas(self) -> None:
        for pasta in (self.pasta_frames, self.pasta_videos, self.pasta_uploads):
            pasta.mkdir(parents=True, exist_ok=True)


definicoes = Definicoes()
