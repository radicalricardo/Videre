"""Seleção automática do melhor dispositivo de inferência disponível.

Suporta CUDA (NVIDIA), ROCm (AMD no Linux, aparece como 'cuda' no PyTorch-ROCm),
MPS (Apple Silicon / Metal), XPU (Intel Arc) e CPU como fallback.
"""
from __future__ import annotations

import logging
import platform
from dataclasses import dataclass
from typing import Literal

TipoDispositivo = Literal["cuda", "rocm", "mps", "xpu", "cpu"]

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Dispositivo:
    tipo: TipoDispositivo
    string_torch: str
    nome: str

    @property
    def acelerado(self) -> bool:
        return self.tipo != "cpu"


def _detetar_rocm() -> bool:
    try:
        import torch

        versao = getattr(torch.version, "hip", None)
        return versao is not None and versao != ""
    except Exception:
        return False


def _tem_mps() -> bool:
    try:
        import torch

        return (
            platform.system() == "Darwin"
            and hasattr(torch.backends, "mps")
            and torch.backends.mps.is_available()
            and torch.backends.mps.is_built()
        )
    except Exception:
        return False


def _tem_xpu() -> bool:
    try:
        import torch

        return hasattr(torch, "xpu") and torch.xpu.is_available()
    except Exception:
        return False


def _tem_cuda() -> bool:
    try:
        import torch

        return torch.cuda.is_available()
    except Exception:
        return False


def detetar_melhor() -> Dispositivo:
    if _tem_cuda():
        import torch

        if _detetar_rocm():
            nome = torch.cuda.get_device_name(0) if torch.cuda.device_count() else "AMD ROCm"
            return Dispositivo(tipo="rocm", string_torch="cuda", nome=f"ROCm / {nome}")
        nome = torch.cuda.get_device_name(0) if torch.cuda.device_count() else "NVIDIA CUDA"
        return Dispositivo(tipo="cuda", string_torch="cuda", nome=f"CUDA / {nome}")

    if _tem_mps():
        return Dispositivo(tipo="mps", string_torch="mps", nome="Apple Metal (MPS)")

    if _tem_xpu():
        return Dispositivo(tipo="xpu", string_torch="xpu", nome="Intel XPU")

    return Dispositivo(tipo="cpu", string_torch="cpu", nome="CPU")


def resolver(preferencia: str) -> Dispositivo:
    """Resolve a preferência do utilizador para um dispositivo concreto.

    Se o pedido for 'auto' ou inválido, cai em detetar_melhor().
    """
    pref = (preferencia or "auto").lower()
    if pref == "auto":
        escolhido = detetar_melhor()
    elif pref == "cuda" and _tem_cuda() and not _detetar_rocm():
        escolhido = Dispositivo(tipo="cuda", string_torch="cuda", nome="CUDA (forçado)")
    elif pref == "rocm" and _tem_cuda() and _detetar_rocm():
        escolhido = Dispositivo(tipo="rocm", string_torch="cuda", nome="ROCm (forçado)")
    elif pref == "mps" and _tem_mps():
        escolhido = Dispositivo(tipo="mps", string_torch="mps", nome="MPS (forçado)")
    elif pref == "xpu" and _tem_xpu():
        escolhido = Dispositivo(tipo="xpu", string_torch="xpu", nome="XPU (forçado)")
    elif pref == "cpu":
        escolhido = Dispositivo(tipo="cpu", string_torch="cpu", nome="CPU (forçado)")
    else:
        _log.warning("Dispositivo pedido '%s' indisponível; a cair para deteção automática.", pref)
        escolhido = detetar_melhor()

    _log.info("Dispositivo selecionado: %s (torch='%s')", escolhido.nome, escolhido.string_torch)
    return escolhido
